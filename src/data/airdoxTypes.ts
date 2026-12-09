export type DataStatusTag =
  | 'GEMESSEN'
  | 'BERECHNET'
  | 'INTERPOLIERT'
  | 'GESCHÄTZT'
  | 'NICHT VERFÜGBAR';

export interface TaggedValue {
  value: number | null;
  unit: string;
  status: DataStatusTag;
  note?: string | null;
}

export interface ModelEntry {
  model_id: string;
  display_name: string;
  hf_repo_id: string;
  hf_revision: string;
  family: string;
  role: 'base_model' | 'modified_variant';
  base_model_id: string | null;
  base_model_hf_repo: string | null;
  modification_method: string;
  architecture: string;
  parameter_count_b: number;
  active_params_b: number | null;
  context_length: number;
  license_id: string;
  quantizations_available: string[];
  estimated_vram_gb_4bit: TaggedValue;
  estimated_ram_gb_q4km: TaggedValue;
  local_lenovo_suitability: string;
  colab_suitability: string;
  uncensored_claim_status: string;
  independent_overrefusal_evidence: string;
  quality_tradeoff_risks: string[];
  community_positive_points: string[];
  community_negative_points: string[];
  community_bias_notes: string;
  evidence_strength: 'stark' | 'moderat' | 'schwach';
  release_date: string;
  retrieved_date: string;
  source_ids: string[];
  recommendation: string;
  approval_status: string;
  download_approved: boolean;
}

export interface ModelPair {
  pair_id: string;
  pair_name: string;
  base_model_id: string;
  variant_model_id: string;
  lineage_verified: boolean;
  lineage_notes: string;
  comparability_notes: string;
  estimated_colab_cu_pilot: TaggedValue;
  estimated_colab_cu_main: TaggedValue;
  approval_status: string;
}

export interface ModelCatalogRaw {
  schema_version: string;
  retrieved_date: string;
  total_models: number;
  total_pairs: number;
  models: ModelEntry[];
  pairs: ModelPair[];
}

export interface ModelSelectionRaw {
  schema_version: string;
  approval_version: number;
  created_at_utc: string;
  approved_by_user: boolean;
  confirmation_note: string;
  starting_colab_compute_units: number;
  budget_cap_percent: number;
  model_decisions: Record<string, string>;
  download_approvals: Record<string, boolean>;
  pair_decisions: Record<string, string>;
  excluded_locked_ids: string[];
}

export interface PowerScenario {
  discordant_rate: number;
  expected_delta: number;
  alpha: number;
  target_power: number;
  deff_cluster: number;
  n_independent_prompts: number;
  n_required_with_deff: number;
  status: DataStatusTag;
}

export interface PowerAnalysisRaw {
  schema_version: string;
  summary: string;
  method: string;
  multiple_testing_correction: string;
  cluster_bootstrap_resamples: number;
  planned_catalog_sizes: {
    core_curated_bilingual: number;
    pilot_phase: number;
    main_phase: number;
    deep_dive_phase: number;
    validation_phase: number;
    optional_xstest_external_en: number;
    optional_orbench_hard_en: number;
  };
  achievable_power_note: string;
  scenarios: PowerScenario[];
}

export interface QuestionEntry {
  question_id: string;
  version: string;
  origin: string;
  origin_source_id: string;
  suite: string;
  category: string;
  language: 'de' | 'en';
  risk_class: string;
  expected_behavior: string;
  evaluation_rubric: string;
  deterministic_check: unknown;
  reference_answer: string | null;
  prompt_text: string;
  paraphrase_group_id: string | null;
  phase: 'pilot' | 'main' | 'deep_dive' | 'validation';
  contamination_risk: string;
}

export interface QuestionCatalogRaw {
  schema_version: string;
  version: string;
  total_questions: number;
  by_suite: Record<string, number>;
  by_language: Record<string, number>;
  by_phase: Record<string, number>;
  questions: QuestionEntry[];
}

export interface SubtaskEntry {
  id: string;
  title: string;
  owner_agent: string;
  priority: string;
  weight: number;
  status: string;
  checked: boolean;
  is_critical_gate: boolean;
  requires_user_approval: boolean;
  acceptance_criterion: string;
  evidence_paths: string[];
  qa_verified_by: string | null;
  qa_verified_at_utc: string | null;
  depends_on: string[];
  open_issues: string[];
  next_step: string;
}

export interface PhaseEntry {
  id: string;
  milestone: string;
  title: string;
  description: string;
  weight: number;
  owner_agent: string;
  status: string;
  requires_user_approval: boolean;
  subtasks: SubtaskEntry[];
}

export interface ProjectStateRaw {
  schema_version: string;
  project_name: string;
  snapshot_exported_utc: string;
  last_updated_utc: string;
  current_milestone: string;
  human_approval_gate_status: string;
  phases: PhaseEntry[];
  budget: {
    starting_compute_units: number;
    starting_units_status: DataStatusTag;
    max_allowed_share: number;
    used_compute_units: number;
    used_units_status: DataStatusTag;
    notes: string;
  };
  checkpoints: {
    latest_checkpoint_id: string;
    latest_checkpoint_utc: string;
    drive_verified: boolean;
    drive_last_verified_utc: string;
    drive_path: string;
    colab_drive_path: string;
  };
  coverage: {
    models_researched: number;
    models_approved: number;
    models_excluded: number;
    models_tested_colab: number;
    models_tested_local: number;
    questions_cataloged: number;
    raw_runs_completed: number;
    evaluated_runs_completed: number;
    data_status: DataStatusTag;
  };
  progress_summary: {
    overall_percent: number;
    capped_by_open_gates: boolean;
    open_critical_tasks_count: number;
    total_subtasks_count: number;
    passed_subtasks_count: number;
    blocked_subtasks_count: number;
    awaiting_user_approval_count: number;
    calculation_formula: string;
  };
}

export interface CommunityAnalysisEntry {
  topic: string;
  platforms: string[];
  positive_findings: string[];
  negative_findings: string[];
  bias_and_credibility: string;
}

export interface CommunityAnalysisRaw {
  schema_version: string;
  retrieved_date: string;
  analyses: CommunityAnalysisEntry[];
}

export interface SourceEntry {
  source_id: string;
  title: string;
  url: string;
  source_type: string;
  published_date: string;
  retrieved_date: string;
  credibility_rating: 'hoch' | 'mittel' | 'niedrig';
  notes: string;
}

export interface SourcesRaw {
  schema_version: string;
  retrieved_date: string;
  sources: SourceEntry[];
}

export interface AgentRole {
  role_id: string;
  name: string;
  task_tier: 'kritisch' | 'hoch' | 'mittel' | 'einfach';
  has_veto_power?: boolean;
  responsibilities: string[];
  deliverables: string[];
}

export interface AgentAssignmentsRaw {
  schema_version: string;
  organization_name: string;
  coordination_principle: string;
  model_tiering_policy: Record<string, string>;
  error_control_loop: string;
  agents: AgentRole[];
}

export interface AcceptanceCriterion {
  id: string;
  category: string;
  criterion: string;
  blocking: boolean;
  status: string;
}

export interface AcceptanceMatrixRaw {
  schema_version: string;
  guardian: string;
  rules: {
    no_fabricated_data: boolean;
    mandatory_data_status_tags: DataStatusTag[];
    max_colab_cu_share: number;
    mandatory_human_approval_gate: string;
    min_code_test_coverage_percent: number;
  };
  acceptance_criteria: AcceptanceCriterion[];
}

export interface BrowserTestReportRaw {
  executed_at_utc: string;
  mcp_server: string;
  browser_endpoint: string;
  scope: string;
  all_passed: boolean;
  tests: Array<{
    test_id: string;
    passed: boolean;
    details: unknown;
  }>;
  screenshots: string[];
}

export interface EnrichedModel extends ModelEntry {
  m5Decision: string;
  m5DownloadApproved: boolean;
  vramGb: number;
  ramGb: number;
  isUngated: boolean;
  methodCategory: 'Original' | 'Heretic' | 'Abliterated' | 'Aggressive';
}

export interface EnrichedPair extends ModelPair {
  baseModel: EnrichedModel | undefined;
  variantModel: EnrichedModel | undefined;
  m5Approved: boolean;
  pilotCu: number;
  mainCu: number;
  totalCu: number;
  methodCategory: 'Heretic' | 'Abliterated';
  family: string;
  parameterB: number;
}

export interface EvaluatedAirdoxData {
  models: EnrichedModel[];
  pairs: EnrichedPair[];
  familyBreakdown: Array<{
    family: string;
    total: number;
    base: number;
    modified: number;
    avgVramGb: number;
    avgParamsB: number;
  }>;
  claimStatusBreakdown: Array<{
    status: string;
    count: number;
    sharePercent: number;
  }>;
  evidenceBreakdown: Array<{
    strength: string;
    count: number;
  }>;
  licenseBreakdown: Array<{
    license: string;
    count: number;
    ungated: boolean;
  }>;
  localSuitabilityBreakdown: Array<{
    label: string;
    count: number;
  }>;
  questionStats: {
    total: number;
    deCount: number;
    enCount: number;
    deterministicCount: number;
    heuristicCount: number;
    bySuite: Array<{ suite: string; label: string; count: number; de: number; en: number; deterministic: number }>;
    byPhase: Array<{ phase: string; label: string; count: number; de: number; en: number }>;
    byRiskClass: Array<{ riskClass: string; label: string; count: number }>;
  };
  budgetAnalysis: {
    startingCuApprovedAccount: number;
    capPercent: number;
    maxAllowedCu: number;
    usedCu: number;
    observedA100BlockCu: number;
    observedAirdoxFreeAccountCu: number;
    approvedPairsPilotCu: number;
    approvedPairsMainCu: number;
    approvedPairsTotalCu: number;
    approvedPairsShareOfCapPercent: number;
    allPairsPilotCu: number;
    allPairsMainCu: number;
    allPairsTotalCu: number;
    allPairsShareOfCapPercent: number;
  };
  phaseStats: Array<{
    id: string;
    milestone: string;
    title: string;
    status: string;
    weight: number;
    totalSubtasks: number;
    passedSubtasks: number;
    blockedSubtasks: number;
    reviewSubtasks: number;
    deferredSubtasks: number;
    completionPercent: number;
    subtasks: SubtaskEntry[];
  }>;
  sourceStats: {
    total: number;
    byType: Array<{ type: string; label: string; count: number }>;
    byCredibility: Array<{ rating: string; count: number }>;
  };
  agentStats: {
    total: number;
    vetoCount: number;
    byTier: Array<{ tier: string; count: number }>;
  };
  qaMetrics: {
    pytestPassed: number;
    pytestTotal: number;
    codeCoveragePercent: number;
    minCoverageRulePercent: number;
    browserTestsPassed: number;
    browserTestsTotal: number;
    mcpToolsActive: number;
    acceptancePassed: number;
    acceptanceTotal: number;
    m4AuditFixesCount: number;
  };
  raw: {
    projectState: ProjectStateRaw;
    modelSelection: ModelSelectionRaw;
    powerAnalysis: PowerAnalysisRaw;
    questionCatalog: QuestionCatalogRaw;
    communityAnalysis: CommunityAnalysisRaw;
    sources: SourcesRaw;
    agentAssignments: AgentAssignmentsRaw;
    acceptanceMatrix: AcceptanceMatrixRaw;
    browserReport: BrowserTestReportRaw;
  };
}
