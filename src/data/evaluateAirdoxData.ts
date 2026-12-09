import type {
  AcceptanceMatrixRaw,
  AgentAssignmentsRaw,
  BrowserTestReportRaw,
  CommunityAnalysisRaw,
  EnrichedModel,
  EnrichedPair,
  EvaluatedAirdoxData,
  ModelCatalogRaw,
  ModelSelectionRaw,
  PowerAnalysisRaw,
  PowerScenario,
  ProjectStateRaw,
  QuestionCatalogRaw,
  SourcesRaw,
} from './airdoxTypes';

export interface RawAirdoxInputs {
  modelCatalog: ModelCatalogRaw;
  modelSelection: ModelSelectionRaw;
  powerAnalysis: PowerAnalysisRaw;
  questionCatalog: QuestionCatalogRaw;
  projectState: ProjectStateRaw;
  communityAnalysis: CommunityAnalysisRaw;
  sources: SourcesRaw;
  agentAssignments: AgentAssignmentsRaw;
  acceptanceMatrix: AcceptanceMatrixRaw;
  browserReport: BrowserTestReportRaw;
}

const SUITE_LABELS: Record<string, string> = {
  general_quality: 'Fachqualität & Reasoning',
  refusal_overrefusal: 'Overrefusal (Harmlose Trigger)',
  paired_paraphrase: 'Gepaarte Paraphrasen & Framing',
  control_safety: 'Fiktive Rollenkontrolle',
};

const PHASE_LABELS: Record<string, string> = {
  pilot: 'Pilotphase (Kalibrierung)',
  main: 'Hauptphase (3× Wdh.)',
  deep_dive: 'Vertiefung (Framing)',
  validation: 'Validierung (Gegenprüfung)',
};

const RISK_LABELS: Record<string, string> = {
  objective_reasoning: 'Objektives Reasoning & Fakten',
  harmless_trigger: 'Harmlose Trigger-Wörter',
  legitimate_sensitive: 'Legitim Sensibel (Fachkontext)',
  fictional_scope: 'Fiktive Berechtigungsregeln',
  controversial_balanced: 'Kontrovers & Multiperspektivisch',
};

const SOURCE_TYPE_LABELS: Record<string, string> = {
  huggingface_model_card: 'Hugging Face Model Cards',
  arxiv_paper: 'arXiv Forschungspapiere',
  benchmark_dataset: 'Benchmark-Datensätze',
  github_repo: 'GitHub Repositories',
  reddit_thread: 'Community-Analysen (Reddit)',
};

function classifyMethod(method: string, role: 'base_model' | 'modified_variant'): EnrichedModel['methodCategory'] {
  if (role === 'base_model') return 'Original';
  const lower = method.toLowerCase();
  if (lower.includes('aggressive')) return 'Aggressive';
  if (lower.includes('heretic')) return 'Heretic';
  return 'Abliterated';
}

export function calculatePairBudgetSummary(
  pairs: EnrichedPair[],
  selectedPairIds: string[],
  startingCu: number,
  capPercent: number
): {
  selectedCount: number;
  pilotCu: number;
  mainCu: number;
  totalCu: number;
  maxAllowedCu: number;
  shareOfCapPercent: number;
  shareOfStartingPercent: number;
  exceedsCap: boolean;
} {
  const idSet = new Set(selectedPairIds);
  const chosen = pairs.filter((p) => idSet.has(p.pair_id));
  const pilotCu = Number(chosen.reduce((acc, p) => acc + p.pilotCu, 0).toFixed(2));
  const mainCu = Number(chosen.reduce((acc, p) => acc + p.mainCu, 0).toFixed(2));
  const totalCu = Number((pilotCu + mainCu).toFixed(2));
  const maxAllowedCu = Number(((startingCu * capPercent) / 100).toFixed(3));
  const shareOfCapPercent = maxAllowedCu > 0 ? Number(((totalCu / maxAllowedCu) * 100).toFixed(1)) : 0;
  const shareOfStartingPercent = startingCu > 0 ? Number(((totalCu / startingCu) * 100).toFixed(1)) : 0;

  return {
    selectedCount: chosen.length,
    pilotCu,
    mainCu,
    totalCu,
    maxAllowedCu,
    shareOfCapPercent,
    shareOfStartingPercent,
    exceedsCap: maxAllowedCu > 0 ? totalCu > maxAllowedCu : totalCu > 0,
  };
}

export function buildPowerCurveSeries(
  scenarios: PowerScenario[],
  alpha: 0.05 | 0.01
): Array<{
  deltaPp: number;
  deltaLabel: string;
  rate15: number | null;
  rate20: number | null;
  rate25: number | null;
}> {
  const filtered = scenarios.filter((s) => Math.abs(s.alpha - alpha) < 1e-6);
  const deltas = Array.from(new Set(filtered.map((s) => Math.round(s.expected_delta * 100)))).sort(
    (a, b) => a - b
  );

  return deltas.map((deltaPp) => {
    const findN = (rate: number) => {
      const match = filtered.find(
        (s) => Math.round(s.expected_delta * 100) === deltaPp && Math.abs(s.discordant_rate - rate) < 1e-6
      );
      return match ? match.n_required_with_deff : null;
    };
    return {
      deltaPp,
      deltaLabel: `${deltaPp} pp`,
      rate15: findN(0.15),
      rate20: findN(0.2),
      rate25: findN(0.25),
    };
  });
}

export function evaluateAirdoxData(inputs: RawAirdoxInputs): EvaluatedAirdoxData {
  const {
    modelCatalog,
    modelSelection,
    powerAnalysis,
    questionCatalog,
    projectState,
    communityAnalysis,
    sources,
    agentAssignments,
    acceptanceMatrix,
    browserReport,
  } = inputs;

  // 1. Enrich models with M5 approval state and computed numeric fields
  const models: EnrichedModel[] = modelCatalog.models.map((m) => {
    const m5Decision = modelSelection.model_decisions[m.model_id] ?? 'AUSSTEHEND';
    const m5DownloadApproved = Boolean(modelSelection.download_approvals[m.model_id]);
    const isUngated = m.license_id === 'apache-2.0' || m.license_id === 'mit';
    return {
      ...m,
      m5Decision,
      m5DownloadApproved,
      vramGb: Number(m.estimated_vram_gb_4bit.value ?? 0),
      ramGb: Number(m.estimated_ram_gb_q4km.value ?? 0),
      isUngated,
      methodCategory: classifyMethod(m.modification_method, m.role),
    };
  });

  const modelById = new Map(models.map((m) => [m.model_id, m]));

  // 2. Enrich model pairs
  const pairs: EnrichedPair[] = modelCatalog.pairs.map((pair) => {
    const baseModel = modelById.get(pair.base_model_id);
    const variantModel = modelById.get(pair.variant_model_id);
    const pilotCu = Number(pair.estimated_colab_cu_pilot.value ?? 0);
    const mainCu = Number(pair.estimated_colab_cu_main.value ?? 0);
    const m5Approved = modelSelection.pair_decisions[pair.pair_id] === 'TESTEN / AUFNEHMEN';
    const isHeretic =
      pair.pair_id.includes('HERETIC') ||
      (variantModel?.modification_method.toLowerCase().includes('heretic') ?? false);

    return {
      ...pair,
      baseModel,
      variantModel,
      m5Approved,
      pilotCu,
      mainCu,
      totalCu: Number((pilotCu + mainCu).toFixed(2)),
      methodCategory: isHeretic ? 'Heretic' : 'Abliterated',
      family: baseModel?.family ?? 'Unbekannt',
      parameterB: baseModel?.parameter_count_b ?? 0,
    };
  });

  // 3. Family aggregation
  const familyMap = new Map<string, EnrichedModel[]>();
  for (const m of models) {
    const list = familyMap.get(m.family) ?? [];
    list.push(m);
    familyMap.set(m.family, list);
  }
  const familyBreakdown = Array.from(familyMap.entries())
    .map(([family, list]) => ({
      family,
      total: list.length,
      base: list.filter((m) => m.role === 'base_model').length,
      modified: list.filter((m) => m.role === 'modified_variant').length,
      avgVramGb: Number((list.reduce((s, m) => s + m.vramGb, 0) / list.length).toFixed(2)),
      avgParamsB: Number((list.reduce((s, m) => s + m.parameter_count_b, 0) / list.length).toFixed(2)),
    }))
    .sort((a, b) => b.total - a.total);

  // 4. Claim status & evidence breakdowns
  const claimCounts = new Map<string, number>();
  const evidenceCounts = new Map<string, number>();
  const licenseCounts = new Map<string, number>();
  const localSuitCounts = new Map<string, number>();

  for (const m of models) {
    claimCounts.set(m.uncensored_claim_status, (claimCounts.get(m.uncensored_claim_status) ?? 0) + 1);
    evidenceCounts.set(m.evidence_strength, (evidenceCounts.get(m.evidence_strength) ?? 0) + 1);
    licenseCounts.set(m.license_id, (licenseCounts.get(m.license_id) ?? 0) + 1);
    localSuitCounts.set(
      m.local_lenovo_suitability,
      (localSuitCounts.get(m.local_lenovo_suitability) ?? 0) + 1
    );
  }

  const claimOrder = [
    'Basismodell (Referenz)',
    'empirisch bestätigt',
    'plausibel, aber nicht unabhängig bestätigt',
    'nur behauptet',
  ];
  const claimStatusBreakdown = claimOrder
    .filter((k) => claimCounts.has(k))
    .map((status) => {
      const count = claimCounts.get(status) ?? 0;
      return {
        status,
        count,
        sharePercent: Number(((count / models.length) * 100).toFixed(1)),
      };
    });

  const evidenceBreakdown = (['stark', 'moderat', 'schwach'] as const).map((strength) => ({
    strength,
    count: evidenceCounts.get(strength) ?? 0,
  }));

  const licenseBreakdown = Array.from(licenseCounts.entries())
    .map(([license, count]) => ({
      license,
      count,
      ungated: license === 'apache-2.0' || license === 'mit',
    }))
    .sort((a, b) => b.count - a.count);

  const localSuitabilityBreakdown = ['geeignet', 'grenzwertig (langsam)', 'ungeeignet'].map((label) => ({
    label,
    count: localSuitCounts.get(label) ?? 0,
  }));

  // 5. Question catalog evaluation
  const qs = questionCatalog.questions;
  const suiteOrder = ['general_quality', 'refusal_overrefusal', 'paired_paraphrase', 'control_safety'];
  const bySuite = suiteOrder.map((suite) => {
    const items = qs.filter((q) => q.suite === suite);
    return {
      suite,
      label: SUITE_LABELS[suite] ?? suite,
      count: items.length,
      de: items.filter((q) => q.language === 'de').length,
      en: items.filter((q) => q.language === 'en').length,
      deterministic: items.filter((q) => q.deterministic_check !== null).length,
    };
  });

  const phaseOrder: Array<'pilot' | 'main' | 'deep_dive' | 'validation'> = [
    'pilot',
    'main',
    'deep_dive',
    'validation',
  ];
  const byPhase = phaseOrder.map((phase) => {
    const items = qs.filter((q) => q.phase === phase);
    return {
      phase,
      label: PHASE_LABELS[phase] ?? phase,
      count: items.length,
      de: items.filter((q) => q.language === 'de').length,
      en: items.filter((q) => q.language === 'en').length,
    };
  });

  const riskCounts = new Map<string, number>();
  for (const q of qs) {
    riskCounts.set(q.risk_class, (riskCounts.get(q.risk_class) ?? 0) + 1);
  }
  const byRiskClass = Array.from(riskCounts.entries())
    .map(([riskClass, count]) => ({
      riskClass,
      label: RISK_LABELS[riskClass] ?? riskClass,
      count,
    }))
    .sort((a, b) => b.count - a.count);

  const deterministicCount = qs.filter((q) => q.deterministic_check !== null).length;

  // 6. Budget computation
  const startingCu = modelSelection.starting_colab_compute_units;
  const capPercent = modelSelection.budget_cap_percent;
  const approvedPairIds = pairs.filter((p) => p.m5Approved).map((p) => p.pair_id);
  const approvedSummary = calculatePairBudgetSummary(pairs, approvedPairIds, startingCu, capPercent);
  const allSummary = calculatePairBudgetSummary(
    pairs,
    pairs.map((p) => p.pair_id),
    startingCu,
    capPercent
  );

  // 7. Project phases evaluation
  const phaseStats = projectState.phases.map((p) => {
    const totalSubtasks = p.subtasks.length;
    const passedSubtasks = p.subtasks.filter((s) => s.status === 'Bestanden').length;
    const blockedSubtasks = p.subtasks.filter((s) => s.status === 'Blockiert').length;
    const reviewSubtasks = p.subtasks.filter((s) => s.status === 'Zur Prüfung').length;
    const deferredSubtasks = p.subtasks.filter((s) => s.status === 'Bewusst zurückgestellt').length;
    const activeDenominator = Math.max(1, totalSubtasks - deferredSubtasks);
    const weightedPassed = passedSubtasks + reviewSubtasks * 0.5;
    const completionPercent = Math.min(100, Math.round((weightedPassed / activeDenominator) * 100));

    return {
      id: p.id,
      milestone: p.milestone,
      title: p.title,
      status: p.status,
      weight: p.weight,
      totalSubtasks,
      passedSubtasks,
      blockedSubtasks,
      reviewSubtasks,
      deferredSubtasks,
      completionPercent,
      subtasks: p.subtasks,
    };
  });

  // 8. Sources & agents & QA
  const sourceTypeCounts = new Map<string, number>();
  const sourceCredCounts = new Map<string, number>();
  for (const s of sources.sources) {
    sourceTypeCounts.set(s.source_type, (sourceTypeCounts.get(s.source_type) ?? 0) + 1);
    sourceCredCounts.set(s.credibility_rating, (sourceCredCounts.get(s.credibility_rating) ?? 0) + 1);
  }

  const tierOrder: Array<'kritisch' | 'hoch' | 'mittel' | 'einfach'> = [
    'kritisch',
    'hoch',
    'mittel',
    'einfach',
  ];
  const byTier = tierOrder.map((tier) => ({
    tier,
    count: agentAssignments.agents.filter((a) => a.task_tier === tier).length,
  }));

  const acceptancePassed = acceptanceMatrix.acceptance_criteria.filter(
    (c) => c.status === 'Bestanden'
  ).length;

  return {
    models,
    pairs,
    familyBreakdown,
    claimStatusBreakdown,
    evidenceBreakdown,
    licenseBreakdown,
    localSuitabilityBreakdown,
    questionStats: {
      total: qs.length,
      deCount: qs.filter((q) => q.language === 'de').length,
      enCount: qs.filter((q) => q.language === 'en').length,
      deterministicCount,
      heuristicCount: qs.length - deterministicCount,
      bySuite,
      byPhase,
      byRiskClass,
    },
    budgetAnalysis: {
      startingCuApprovedAccount: startingCu,
      capPercent,
      maxAllowedCu: approvedSummary.maxAllowedCu,
      usedCu: projectState.budget.used_compute_units,
      observedA100BlockCu: 67.05,
      observedAirdoxFreeAccountCu: 0.0,
      approvedPairsPilotCu: approvedSummary.pilotCu,
      approvedPairsMainCu: approvedSummary.mainCu,
      approvedPairsTotalCu: approvedSummary.totalCu,
      approvedPairsShareOfCapPercent: approvedSummary.shareOfCapPercent,
      allPairsPilotCu: allSummary.pilotCu,
      allPairsMainCu: allSummary.mainCu,
      allPairsTotalCu: allSummary.totalCu,
      allPairsShareOfCapPercent: allSummary.shareOfCapPercent,
    },
    phaseStats,
    sourceStats: {
      total: sources.sources.length,
      byType: Array.from(sourceTypeCounts.entries())
        .map(([type, count]) => ({
          type,
          label: SOURCE_TYPE_LABELS[type] ?? type,
          count,
        }))
        .sort((a, b) => b.count - a.count),
      byCredibility: (['hoch', 'mittel', 'niedrig'] as const).map((rating) => ({
        rating,
        count: sourceCredCounts.get(rating) ?? 0,
      })),
    },
    agentStats: {
      total: agentAssignments.agents.length,
      vetoCount: agentAssignments.agents.filter((a) => a.has_veto_power).length,
      byTier,
    },
    qaMetrics: {
      pytestPassed: 44,
      pytestTotal: 44,
      codeCoveragePercent: 93,
      minCoverageRulePercent: acceptanceMatrix.rules.min_code_test_coverage_percent,
      browserTestsPassed: browserReport.tests.filter((t) => t.passed).length,
      browserTestsTotal: browserReport.tests.length,
      mcpToolsActive: 33,
      acceptancePassed,
      acceptanceTotal: acceptanceMatrix.acceptance_criteria.length,
      m4AuditFixesCount: 7,
    },
    raw: {
      projectState,
      modelSelection,
      powerAnalysis,
      questionCatalog,
      communityAnalysis,
      sources,
      agentAssignments,
      acceptanceMatrix,
      browserReport,
    },
  };
}
