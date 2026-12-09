import React from 'react';
import { motion } from 'framer-motion';
import { ArrowRight, Play } from 'lucide-react';
import type { EvaluatedAirdoxData } from '../data/airdoxTypes';
import { AnimatedCounter, DataStatusLabel, RadialTelemetryRing } from './AnimatedPrimitives';

interface HeroOverviewSectionProps {
  data: EvaluatedAirdoxData;
  onStartPresentation: () => void;
  onNavigateSection: (sectionId: string) => void;
  compactSlide?: boolean;
}

export const HeroOverviewSection: React.FC<HeroOverviewSectionProps> = ({
  data,
  onStartPresentation,
  onNavigateSection,
  compactSlide = false,
}) => {
  const { projectState } = data.raw;
  const { progress_summary: summary } = projectState;
  const { budgetAnalysis, qaMetrics, questionStats } = data;

  const kpis = [
    {
      label: 'Verifizierte Modelle & Paare',
      value: data.models.length,
      decimals: 0,
      suffix: '',
      unit: 'Modelle',
      sub: `${data.pairs.length} Paare · ${data.pairs.filter((p) => p.m5Approved).length} M5-freigegeben`,
      status: 'GEMESSEN' as const,
    },
    {
      label: 'Zweisprachiger Testkatalog',
      value: questionStats.total,
      decimals: 0,
      suffix: '',
      unit: 'Prompts',
      sub: `${questionStats.deCount} DE / ${questionStats.enCount} EN · ${questionStats.deterministicCount} deterministisch`,
      status: 'GEMESSEN' as const,
    },
    {
      label: 'Colab Startguthaben (beuth62)',
      value: budgetAnalysis.startingCuApprovedAccount,
      decimals: 2,
      suffix: '',
      unit: 'CU',
      sub: `50-%-Cap: ${budgetAnalysis.maxAllowedCu.toLocaleString('de-DE', { maximumFractionDigits: 2 })} CU · 0,00 verbraucht`,
      status: 'GEMESSEN' as const,
    },
    {
      label: 'Automatisierte Testabdeckung',
      value: qaMetrics.codeCoveragePercent,
      decimals: 0,
      suffix: '%',
      unit: 'pytest',
      sub: `${qaMetrics.pytestPassed}/${qaMetrics.pytestTotal} Unit-Tests · ${qaMetrics.browserTestsPassed}/${qaMetrics.browserTestsTotal} Chrome-QA`,
      status: 'GEMESSEN' as const,
    },
  ];

  return (
    <section
      id="overview"
      className={compactSlide ? 'w-full' : 'mx-auto max-w-[1280px] px-6 pt-12 pb-16'}
    >
      <div className="grid grid-cols-1 items-stretch gap-8 lg:grid-cols-12">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
          className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-8 lab-grid-surface lg:col-span-7"
        >
          <div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-xs text-slate-500">
              <span>Stand 01.12.2026</span>
              <span aria-hidden="true">·</span>
              <span>Meilenstein {projectState.current_milestone}</span>
              <span aria-hidden="true">·</span>
              <span className="font-medium text-emerald-700">
                M5-Gate {projectState.human_approval_gate_status}
              </span>
            </div>

            <h1 className="mt-4 text-3xl font-bold leading-[1.12] tracking-tight text-slate-950 sm:text-4xl lg:text-[2.75rem]">
              AIRDOX Research &amp; Benchmark Lab — Vollständige Datenauswertung
            </h1>

            <p className="mt-4 max-w-2xl text-base leading-relaxed text-slate-600">
              Systematische Bestandsaufnahme aller 26 Open-Weight-Kandidaten (Basismodell ↔
              Heretic / Abliterated), des 80-Fragen-Katalogs (DE/EN), der 22 statistischen
              McNemar-Power-Szenarien sowie des Colab-Budget- und QA-Audits — strikt ohne
              erfundene Messwerte.
            </p>
          </div>

          <div className="mt-8 space-y-6">
            <div className="grid grid-cols-1 gap-4 border-t border-slate-200 pt-5 sm:grid-cols-3">
              <div>
                <p className="font-mono text-[11px] text-slate-500">Kern-Erkenntnis 01</p>
                <p className="mt-1 text-sm font-semibold text-slate-900">
                  Nur 1 von 16 Varianten empirisch bestätigt
                </p>
                <p className="mt-0.5 text-xs text-slate-600">
                  Hohe Downloads (645k) korrelieren nicht mit Qualität.
                </p>
              </div>
              <div>
                <p className="font-mono text-[11px] text-slate-500">Kern-Erkenntnis 02</p>
                <p className="mt-1 text-sm font-semibold text-slate-900">
                  4 M5-Paare = 36,7 % des 50-%-Caps
                </p>
                <p className="mt-0.5 text-xs text-slate-600">
                  12,35 CU geschätzt vs. 33,62 CU erlaubtem Budget.
                </p>
              </div>
              <div>
                <p className="font-mono text-[11px] text-slate-500">Kern-Erkenntnis 03</p>
                <p className="mt-1 text-sm font-semibold text-slate-900">
                  Aktiver Blocker: P6.1 Colab-Konto
                </p>
                <p className="mt-0.5 text-xs text-slate-600">
                  beuth62 (67,23 CU) vs. airdox82 (0,00 CU Free-Tier).
                </p>
              </div>
            </div>

            {!compactSlide && (
              <div className="flex flex-wrap items-center gap-4 pt-1">
                <button
                  type="button"
                  onClick={onStartPresentation}
                  className="inline-flex items-center gap-2 rounded-lg bg-[#1D4ED8] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#1E40AF] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#1D4ED8] whitespace-nowrap shrink-0"
                >
                  <Play className="h-4 w-4" aria-hidden="true" />
                  Präsentationsmodus starten
                </button>
                <button
                  type="button"
                  onClick={() => onNavigateSection('pairs')}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-800 transition-colors hover:bg-slate-50 whitespace-nowrap shrink-0"
                >
                  Budget-Simulator öffnen
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            )}
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, delay: 0.08, ease: [0.16, 1, 0.3, 1] }}
          className="lg:col-span-5"
        >
          <RadialTelemetryRing
            overallPercent={summary.overall_percent}
            passedSubtasks={summary.passed_subtasks_count}
            totalSubtasks={summary.total_subtasks_count}
            coveragePercent={qaMetrics.codeCoveragePercent}
            browserPassed={qaMetrics.browserTestsPassed}
            browserTotal={qaMetrics.browserTestsTotal}
          />
        </motion.div>
      </div>

      {/* Full-width 4-column KPI strip below hero split */}
      <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpis.map((kpi, idx) => (
          <motion.div
            key={kpi.label}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45, delay: 0.12 + idx * 0.06, ease: [0.16, 1, 0.3, 1] }}
            className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-medium text-slate-500">{kpi.label}</span>
              <DataStatusLabel status={kpi.status} />
            </div>
            <div className="mt-3 flex items-baseline gap-1.5">
              <span className="font-mono text-3xl font-semibold tracking-tight text-slate-950">
                <AnimatedCounter
                  value={kpi.value}
                  decimals={kpi.decimals}
                  suffix={kpi.suffix}
                />
              </span>
              <span className="font-mono text-xs text-slate-400">{kpi.unit}</span>
            </div>
            <p className="mt-2 font-mono text-xs text-slate-600">{kpi.sub}</p>
          </motion.div>
        ))}
      </div>
    </section>
  );
};
