import React, { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronDown, ChevronRight, ShieldAlert } from 'lucide-react';
import type { EvaluatedAirdoxData } from '../data/airdoxTypes';
import { DataStatusLabel, SectionHeader } from './AnimatedPrimitives';

interface RoadmapGovernanceSectionProps {
  data: EvaluatedAirdoxData;
  compactSlide?: boolean;
}

export const RoadmapGovernanceSection: React.FC<RoadmapGovernanceSectionProps> = ({
  data,
  compactSlide = false,
}) => {
  const [expandedPhaseId, setExpandedPhaseId] = useState<string | null>('P6');
  const { qaMetrics, agentStats } = data;
  const { acceptanceMatrix, agentAssignments } = data.raw;

  const statusTone = (status: string) => {
    if (status === 'Bestanden') return 'text-emerald-700';
    if (status === 'Blockiert') return 'text-rose-700 font-semibold';
    if (status === 'Zur Prüfung') return 'text-amber-700';
    if (status === 'Bewusst zurückgestellt') return 'text-slate-500';
    return 'text-slate-600';
  };

  return (
    <section
      id="roadmap"
      className={compactSlide ? 'w-full' : 'mx-auto max-w-[1280px] px-6 py-16'}
    >
      <SectionHeader
        chapter="06. Projekt-Roadmap, QA-Nachweise & Governance"
        title="9 Phasen, 33 Unteraufgaben & 15-Agenten-Kontrollarchitektur"
        subtitle="Gesamtfortschritt 55,9 % (23/33 bestanden, gekappt durch 7 offene kritische Gates ab P6). Infrastruktur, Methodik, Browser-MCP-Steuerung und 93 % Code-Coverage sind vollständig verifiziert."
        provenance="Quellen: project_state.json · acceptance_matrix.json · agent_assignments.json"
        statusTags={['GEMESSEN', 'BERECHNET']}
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Interactive Expandable Phase List */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-base font-semibold text-slate-900">
              Phasen-Fortschritt (Klick zum Aufklappen der Unteraufgaben)
            </h3>
            <DataStatusLabel status="BERECHNET" />
          </div>

          <div className="divide-y divide-slate-100">
            {data.phaseStats.map((phase) => {
              const isOpen = expandedPhaseId === phase.id;
              return (
                <div key={phase.id} className="py-2.5">
                  <button
                    type="button"
                    onClick={() => setExpandedPhaseId(isOpen ? null : phase.id)}
                    aria-expanded={isOpen}
                    className="flex w-full items-center justify-between gap-3 rounded-lg px-2 py-2 text-left transition-colors hover:bg-slate-50"
                  >
                    <div className="flex min-w-0 items-center gap-2.5">
                      {isOpen ? (
                        <ChevronDown className="h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
                      ) : (
                        <ChevronRight className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
                      )}
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2 text-xs">
                          <span className="font-mono font-semibold text-[#1D4ED8]">{phase.id}</span>
                          <span className="font-semibold text-slate-900">{phase.title}</span>
                        </div>
                        <div className="mt-1 flex items-center gap-3">
                          <div className="h-1.5 w-32 overflow-hidden rounded-full bg-slate-100">
                            <div
                              style={{ width: `${phase.completionPercent}%` }}
                              className={`h-full rounded-full ${
                                phase.status === 'Bestanden'
                                  ? 'bg-emerald-600'
                                  : phase.status === 'Blockiert'
                                    ? 'bg-rose-600'
                                    : 'bg-amber-500'
                              }`}
                            />
                          </div>
                          <span className="font-mono text-[11px] text-slate-500 tabular-nums">
                            {phase.passedSubtasks}/{phase.totalSubtasks} Bestanden
                          </span>
                        </div>
                      </div>
                    </div>

                    <span className={`shrink-0 font-mono text-xs ${statusTone(phase.status)}`}>
                      {phase.status}
                    </span>
                  </button>

                  <AnimatePresence initial={false}>
                    {isOpen && (
                      <motion.div
                        initial={{ opacity: 0, y: -4 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -4 }}
                        transition={{ duration: 0.18 }}
                        className="mt-2 space-y-2 pl-7 pr-2"
                      >
                        {phase.subtasks.map((sub) => (
                          <div
                            key={sub.id}
                            className={`rounded-lg border p-3 text-xs ${
                              sub.status === 'Blockiert'
                                ? 'border-rose-200 bg-rose-50/50'
                                : 'border-slate-100 bg-slate-50/70'
                            }`}
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="font-semibold text-slate-900">
                                <span className="mr-1.5 font-mono text-slate-500">{sub.id}</span>
                                {sub.title}
                              </span>
                              <span className={`font-mono text-[11px] ${statusTone(sub.status)}`}>
                                {sub.status}
                              </span>
                            </div>
                            <p className="mt-1 text-[11px] text-slate-600">
                              Verantwortlich: {sub.owner_agent}
                              {sub.qa_verified_by ? ` · QA: ${sub.qa_verified_by}` : ''}
                            </p>
                            {sub.open_issues.length > 0 && (
                              <p className="mt-1.5 flex items-start gap-1.5 text-[11px] font-medium text-rose-800">
                                <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                                <span>{sub.open_issues[0]}</span>
                              </p>
                            )}
                          </div>
                        ))}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Column: QA Verification Scorecard + Acceptance & 15-Agent Governance */}
        <div className="flex flex-col gap-6 lg:col-span-5">
          {/* QA Evidence */}
          <div className="rounded-xl border border-slate-200 bg-white p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-slate-900">
                Verifizierte QA- &amp; Audit-Nachweise
              </h3>
              <DataStatusLabel status="GEMESSEN" />
            </div>

            <dl className="mt-4 grid grid-cols-2 gap-4 text-xs">
              <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3.5">
                <dt className="text-slate-500">Python Unit-/Resume-Tests</dt>
                <dd className="mt-1 font-mono text-xl font-semibold text-emerald-700 tabular-nums">
                  {qaMetrics.pytestPassed}/{qaMetrics.pytestTotal}
                </dd>
                <dd className="mt-0.5 text-[11px] text-slate-600">
                  {qaMetrics.codeCoveragePercent} % Coverage (Regel ≥ {qaMetrics.minCoverageRulePercent} %)
                </dd>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3.5">
                <dt className="text-slate-500">Sichtbare Chrome-QA</dt>
                <dd className="mt-1 font-mono text-xl font-semibold text-emerald-700 tabular-nums">
                  {qaMetrics.browserTestsPassed}/{qaMetrics.browserTestsTotal}
                </dd>
                <dd className="mt-0.5 text-[11px] text-slate-600">
                  {qaMetrics.mcpToolsActive} aktive Chrome-DevTools-MCP-Tools
                </dd>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3.5">
                <dt className="text-slate-500">M4 Audit-Korrekturen</dt>
                <dd className="mt-1 font-mono text-xl font-semibold text-[#1D4ED8] tabular-nums">
                  {qaMetrics.m4AuditFixesCount}/{qaMetrics.m4AuditFixesCount}
                </dd>
                <dd className="mt-0.5 text-[11px] text-slate-600">
                  XSS-Härtung, Claim-Downgrade, Phasen-Sync
                </dd>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50/70 p-3.5">
                <dt className="text-slate-500">Goal-Guardian-Matrix</dt>
                <dd className="mt-1 font-mono text-xl font-semibold text-slate-900 tabular-nums">
                  {qaMetrics.acceptancePassed}/{qaMetrics.acceptanceTotal}
                </dd>
                <dd className="mt-0.5 text-[11px] text-slate-600">
                  AC-01 &amp; AC-02 bestanden · 9 blockierend offen
                </dd>
              </div>
            </dl>
          </div>

          {/* 15-Agent Multi-Agent Governance */}
          <div className="rounded-xl border border-slate-200 bg-white p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-slate-900">
                Multi-Agenten-Architektur ({agentStats.total} Rollen)
              </h3>
              <span className="font-mono text-xs text-slate-500">
                {agentStats.vetoCount} Veto-Instanzen
              </span>
            </div>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              {agentAssignments.coordination_principle}
            </p>

            <div className="mt-4 grid grid-cols-4 gap-2 border-y border-slate-100 py-3 text-center font-mono">
              {agentStats.byTier.map((t) => (
                <div key={t.tier}>
                  <p className="text-lg font-semibold text-slate-900 tabular-nums">{t.count}</p>
                  <p className="text-[11px] text-slate-500">{t.tier}</p>
                </div>
              ))}
            </div>

            {!compactSlide && (
              <div className="mt-4 space-y-2 text-xs">
                <p className="font-mono text-[11px] text-slate-500">
                  Goal-Guardian Abnahmekriterien (Auszug)
                </p>
                <div className="max-h-40 space-y-1.5 overflow-y-auto pr-1">
                  {acceptanceMatrix.acceptance_criteria.map((ac) => (
                    <div
                      key={ac.id}
                      className="flex items-center justify-between gap-2 rounded-md bg-slate-50 px-2.5 py-1.5"
                    >
                      <span className="truncate text-slate-700">
                        <strong className="mr-1.5 font-mono text-slate-900">{ac.id}</strong>
                        {ac.category}
                      </span>
                      <span className={`shrink-0 font-mono text-[11px] ${statusTone(ac.status)}`}>
                        {ac.status}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
};
