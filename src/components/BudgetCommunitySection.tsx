import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertCircle, ShieldCheck } from 'lucide-react';
import type { EvaluatedAirdoxData } from '../data/airdoxTypes';
import { DataStatusLabel, SectionHeader } from './AnimatedPrimitives';

interface BudgetCommunitySectionProps {
  data: EvaluatedAirdoxData;
  compactSlide?: boolean;
}

export const BudgetCommunitySection: React.FC<BudgetCommunitySectionProps> = ({
  data,
  compactSlide = false,
}) => {
  const accountObservations = [
    {
      time: '01.12.2026 · 08:50 UTC',
      account: 'beuth62@gmail.com (M5-Freigabe)',
      cu: 67.23,
      cap: 33.615,
      status: 'GEMESSEN' as const,
      verdict: 'Freigegeben (50-%-Cap 33,62 CU)',
      tone: 'text-emerald-700',
      detail:
        'Verbindliche Freigabe DEC-P4.2-PROD-20261201 für 4 Kernpaare (12,35 CU geschätzt = 36,7 % des Caps).',
    },
    {
      time: '01.12.2026 · 11:11 UTC',
      account: 'A100-Zuweisungsversuch (P6.1 Blocker)',
      cu: 67.05,
      cap: 33.525,
      status: 'GEMESSEN' as const,
      verdict: 'Blockiert (Laufzeit-Timeout)',
      tone: 'text-amber-700',
      detail:
        'Direkte A100-Verbindungsanfrage blieb bei der Zuweisung hängen. 0 CU/h verbraucht, keine aktive GPU-Sitzung.',
    },
    {
      time: '01.12.2026 · 13:10 & 15:03 UTC',
      account: 'airdox82@gmail.com / Chrome-Tab AIRDOX',
      cu: 0.0,
      cap: 0.0,
      status: 'GEMESSEN' as const,
      verdict: 'Gesperrt für kostenpflichtige Läufe',
      tone: 'text-rose-700',
      detail:
        'Kein Colab-Abo / 0 CU verfügbar; Free-Tier Tesla T4 (15,0 GB VRAM, max. 4h). Zelle 1 SHA-256 Drive-Check bestanden.',
    },
  ];

  const credibilityColors: Record<string, string> = {
    hoch: '#059669',
    mittel: '#D97706',
    niedrig: '#DC2626',
  };

  return (
    <section
      id="budget"
      className={compactSlide ? 'w-full' : 'mx-auto max-w-[1280px] px-6 py-16'}
    >
      <SectionHeader
        chapter="05. Colab-Budget-Audit, Community-Risiken & Quellen"
        title="Konten-Diskrepanz aufgedeckt & 24 Primärquellen forensisch bewertet"
        subtitle="Transparente Trennung der gemessenen Colab-Kontostände schützt vor Budgetverletzungen; die Community-Analyse (Reddit, GitHub, arXiv) deckt Pseudo-Uncensored-Fallen und Format-Konfundierung auf."
        provenance="Quellen: colab_budget_observation · community_analysis.json · sources.json"
        statusTags={['GEMESSEN', 'BERECHNET']}
      />

      {/* Account Discrepancy Audit Cards */}
      <div className="mb-8 grid grid-cols-1 gap-4 lg:grid-cols-3">
        {accountObservations.map((obs) => (
          <div
            key={obs.account}
            className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5"
          >
            <div>
              <div className="flex items-center justify-between gap-2 text-xs text-slate-500">
                <span className="font-mono">{obs.time}</span>
                <DataStatusLabel status={obs.status} />
              </div>
              <h3 className="mt-2.5 text-sm font-semibold text-slate-950">{obs.account}</h3>
              <div className="mt-3 flex items-baseline gap-2">
                <span className="font-mono text-2xl font-semibold text-slate-950 tabular-nums">
                  {obs.cu.toLocaleString('de-DE', { minimumFractionDigits: 2 })} CU
                </span>
                <span className="font-mono text-xs text-slate-500">
                  Cap: {obs.cap.toLocaleString('de-DE', { maximumFractionDigits: 2 })} CU
                </span>
              </div>
              <p className={`mt-1.5 text-xs font-semibold ${obs.tone}`}>{obs.verdict}</p>
            </div>
            <p className="mt-3 border-t border-slate-100 pt-3 text-xs leading-relaxed text-slate-600">
              {obs.detail}
            </p>
          </div>
        ))}
      </div>

      {/* Community Risks & Sources Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-slate-900">
              4 Zentrale Community- &amp; Methodenbefunde
            </h3>
            <span className="font-mono text-xs text-slate-500">
              Reddit · GitHub · Hugging Face · arXiv
            </span>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {data.raw.communityAnalysis.analyses.map((entry) => {
              const isWarning =
                entry.topic.includes('HauhauCS') || entry.topic.includes('Pseudo');
              return (
                <div
                  key={entry.topic}
                  className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <h4 className="text-sm font-semibold text-slate-950">{entry.topic}</h4>
                      {isWarning ? (
                        <AlertCircle
                          className="h-4 w-4 shrink-0 text-amber-600"
                          aria-hidden="true"
                        />
                      ) : (
                        <ShieldCheck
                          className="h-4 w-4 shrink-0 text-emerald-600"
                          aria-hidden="true"
                        />
                      )}
                    </div>
                    <p className="mt-1 font-mono text-[11px] text-slate-500">
                      {entry.platforms.join(' · ')}
                    </p>
                    <ul className="mt-3 space-y-1.5 text-xs leading-relaxed text-slate-700">
                      {entry.positive_findings.slice(0, 1).map((p) => (
                        <li key={p}>
                          <span className="font-semibold text-emerald-700">+ </span>
                          {p}
                        </li>
                      ))}
                      {entry.negative_findings.slice(0, 1).map((n) => (
                        <li key={n}>
                          <span className="font-semibold text-rose-700">− </span>
                          {n}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <p className="mt-3 border-t border-slate-100 pt-2.5 text-[11px] leading-relaxed text-slate-500">
                    {entry.bias_and_credibility}
                  </p>
                </div>
              );
            })}
          </div>
        </div>

        {/* 24 Primary Sources Credibility & Type Breakdown */}
        <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-6 lg:col-span-5">
          <div>
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-slate-900">
                Quellenmatrix ({data.sourceStats.total} Primärquellen)
              </h3>
              <DataStatusLabel status="GEMESSEN" />
            </div>
            <p className="mt-1 text-xs text-slate-600">
              18 Quellen mit hoher Glaubwürdigkeit (HF-Repos, arXiv:2512.13655, XSTest, OR-Bench,
              SimpleQA Verified, SYCON-Bench), 4 mittel, 2 niedrig (HauhauCS).
            </p>

            <div className="mt-4 h-[195px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={data.sourceStats.byCredibility}
                  margin={{ top: 10, right: 16, bottom: 4, left: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" vertical={false} />
                  <XAxis
                    dataKey="rating"
                    tick={{ fontSize: 11, fill: '#334155', fontFamily: 'IBM Plex Mono' }}
                  />
                  <YAxis
                    allowDecimals={false}
                    tick={{ fontSize: 11, fill: '#64748B', fontFamily: 'IBM Plex Mono' }}
                  />
                  <Tooltip
                    formatter={(value: number) => `${value} Quellen`}
                    contentStyle={{ borderRadius: 8, border: '1px solid #E2E8F0', fontSize: 12 }}
                  />
                  <Bar dataKey="count" name="Anzahl Quellen" radius={[4, 4, 0, 0]}>
                    {data.sourceStats.byCredibility.map((entry) => (
                      <Cell
                        key={entry.rating}
                        fill={credibilityColors[entry.rating] ?? '#475569'}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <dl className="mt-4 space-y-2 border-t border-slate-100 pt-4 text-xs">
            {data.sourceStats.byType.map((src) => (
              <div key={src.type} className="flex items-center justify-between">
                <dt className="text-slate-600">{src.label}</dt>
                <dd className="font-mono font-semibold text-slate-900 tabular-nums">
                  {src.count}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </section>
  );
};
