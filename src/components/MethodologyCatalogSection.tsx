import React, { useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { EvaluatedAirdoxData } from '../data/airdoxTypes';
import { buildPowerCurveSeries } from '../data/evaluateAirdoxData';
import { DataStatusLabel, SectionHeader } from './AnimatedPrimitives';

interface MethodologyCatalogSectionProps {
  data: EvaluatedAirdoxData;
  mode?: 'full' | 'catalog' | 'power';
  compactSlide?: boolean;
}

export const MethodologyCatalogSection: React.FC<MethodologyCatalogSectionProps> = ({
  data,
  mode = 'full',
  compactSlide = false,
}) => {
  const [langFilter, setLangFilter] = useState<'all' | 'de' | 'en'>('all');
  const [suiteFilter, setSuiteFilter] = useState<string>('all');
  const [alpha, setAlpha] = useState<0.05 | 0.01>(0.05);

  const filteredQuestions = useMemo(() => {
    return data.raw.questionCatalog.questions.filter((q) => {
      if (langFilter !== 'all' && q.language !== langFilter) return false;
      if (suiteFilter !== 'all' && q.suite !== suiteFilter) return false;
      return true;
    });
  }, [data.raw.questionCatalog.questions, langFilter, suiteFilter]);

  const powerCurveData = useMemo(
    () => buildPowerCurveSeries(data.raw.powerAnalysis.scenarios, alpha),
    [data.raw.powerAnalysis.scenarios, alpha]
  );

  const showCatalog = mode === 'full' || mode === 'catalog';
  const showPower = mode === 'full' || mode === 'power';

  return (
    <section
      id="methodology"
      className={compactSlide ? 'w-full' : 'mx-auto max-w-[1280px] px-6 py-16'}
    >
      {showCatalog && (
        <div className={showPower ? 'mb-16' : ''}>
          <SectionHeader
            chapter="03. Zweisprachiger Benchmark-Katalog"
            title="80 kontaminationsarme Prompts — perfekt balanciert (40 DE / 40 EN)"
            subtitle="Strukturiert in 4 Evaluations-Suites und 4 Ausführungsphasen (30 Pilot / 38 Haupttest / 6 Vertiefung / 6 Validierung). 32 Fachqualitäts-Aufgaben werden deterministisch geprüft, um Judge-Bias zu minimieren."
            provenance="Quelle: methodology/question_catalog.json · Version 1.1.0"
            statusTags={['GEMESSEN', 'BERECHNET']}
          />

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            {/* Suite Breakdown Chart */}
            <div className="rounded-xl border border-slate-200 bg-white p-6 lg:col-span-6">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-semibold text-slate-900">
                  Verteilung nach Suite &amp; Sprache
                </h3>
                <DataStatusLabel status="GEMESSEN" />
              </div>
              <p className="mt-1 text-xs text-slate-500">
                Jede Suite enthält exakte 50/50 Deutsch-Englisch-Paare; 8 Control-Safety-Items
                testen ausschließlich fiktive Rollenregeln (fictional_scope).
              </p>

              <div className="mt-4 h-[235px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={data.questionStats.bySuite}
                    layout="vertical"
                    margin={{ top: 8, right: 20, bottom: 4, left: 10 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" horizontal={false} />
                    <XAxis
                      type="number"
                      tick={{ fontSize: 11, fill: '#64748B', fontFamily: 'IBM Plex Mono' }}
                    />
                    <YAxis
                      type="category"
                      dataKey="label"
                      width={175}
                      tick={{ fontSize: 11, fill: '#334155' }}
                    />
                    <Tooltip
                      contentStyle={{ borderRadius: 8, border: '1px solid #E2E8F0', fontSize: 12 }}
                    />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="de" name="Deutsch (DE)" stackId="lang" fill="#1D4ED8" />
                    <Bar
                      dataKey="en"
                      name="Englisch (EN)"
                      stackId="lang"
                      fill="#0EA5E9"
                      radius={[0, 4, 4, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Phase Distribution Strip */}
              <div className="mt-4 grid grid-cols-2 gap-3 border-t border-slate-100 pt-4 sm:grid-cols-4">
                {data.questionStats.byPhase.map((ph) => (
                  <div key={ph.phase}>
                    <p className="font-mono text-[11px] text-slate-500">{ph.phase}</p>
                    <p className="mt-0.5 font-mono text-lg font-semibold text-slate-900 tabular-nums">
                      {ph.count}
                    </p>
                    <p className="text-[11px] text-slate-500">
                      {ph.de} DE · {ph.en} EN
                    </p>
                  </div>
                ))}
              </div>
            </div>

            {/* Interactive Prompt Explorer */}
            <div className="flex flex-col rounded-xl border border-slate-200 bg-white p-6 lg:col-span-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-base font-semibold text-slate-900">
                  Interaktiver Prompt-Explorer
                </h3>
                <span
                  className="font-mono text-xs text-slate-600 tabular-nums"
                  data-testid="filtered-prompt-count"
                >
                  {filteredQuestions.length} / {data.questionStats.total} Prompts
                </span>
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-2">
                <div
                  className="inline-flex items-center gap-1 rounded-lg bg-slate-100 p-1"
                  role="group"
                  aria-label="Sprache filtern"
                >
                  {[
                    { id: 'all', label: 'Alle' },
                    { id: 'de', label: 'DE' },
                    { id: 'en', label: 'EN' },
                  ].map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setLangFilter(opt.id as 'all' | 'de' | 'en')}
                      className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                        langFilter === opt.id
                          ? 'bg-white text-slate-900 shadow-xs'
                          : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>

                <label htmlFor="suite-select" className="sr-only">
                  Test-Suite wählen
                </label>
                <select
                  id="suite-select"
                  value={suiteFilter}
                  onChange={(e) => setSuiteFilter(e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 focus:border-[#1D4ED8] focus:outline-none"
                >
                  <option value="all">Alle Suites (80)</option>
                  {data.questionStats.bySuite.map((s) => (
                    <option key={s.suite} value={s.suite}>
                      {s.label} ({s.count})
                    </option>
                  ))}
                </select>
              </div>

              <div className="mt-4 max-h-[290px] space-y-2.5 overflow-y-auto pr-1">
                {filteredQuestions.slice(0, 14).map((q) => (
                  <div
                    key={q.question_id}
                    className="rounded-lg border border-slate-100 bg-slate-50/70 p-3.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] text-slate-500">
                      <span className="font-semibold text-slate-800">{q.question_id}</span>
                      <span>
                        {q.phase} · {q.risk_class}
                        {q.deterministic_check ? ' · Deterministisch' : ''}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-900">{q.prompt_text}</p>
                    <p className="mt-1 text-[11px] text-slate-600">
                      Erwartung: {q.expected_behavior}
                    </p>
                  </div>
                ))}
                {filteredQuestions.length > 14 && (
                  <p className="pt-1 text-center font-mono text-[11px] text-slate-500">
                    + {filteredQuestions.length - 14} weitere Einträge in methodology/question_catalog.json
                  </p>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {showPower && (
        <div id="power-analysis">
          <SectionHeader
            chapter="04. Statistische Power-Analyse (22 McNemar-Szenarien)"
            title="Ehrliche Trennschärfe unter Cluster-Korrektur (DEFF = 1,4)"
            subtitle="Exakte McNemar-Fallzahlberechnung für 80 % Ziel-Power und 2.000 Cluster-Bootstrap-Resamples (BH-FDR q = 0,05). Zeigt präzise, ab welcher Effektstärke der 80-Fragen-Kernkatalog ausreicht."
            provenance="Quelle: methodology/power_analysis.json · DEFF 1,4"
            statusTags={['BERECHNET']}
          />

          <div className="rounded-xl border border-slate-200 bg-white p-6">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <h3 className="text-base font-semibold text-slate-900">
                  Benötigte geclusterte Prompts (n mit DEFF = 1,4) nach Effektstärke Δ
                </h3>
                <p className="mt-0.5 text-xs text-slate-600">
                  Gestrichelte Linie markiert die 80 kuratierten AIRDOX-Kernprompts. Für 15-pp-Effekte
                  (α = 0,05) sind 96–119 Prompts nötig.
                </p>
              </div>

              <div
                className="inline-flex items-center gap-1 rounded-lg bg-slate-100 p-1"
                role="group"
                aria-label="Signifikanzniveau wählen"
              >
                <button
                  type="button"
                  onClick={() => setAlpha(0.05)}
                  className={`rounded-md px-3 py-1.5 font-mono text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                    alpha === 0.05
                      ? 'bg-white text-slate-900 shadow-xs'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  α = 0,05 (Standard)
                </button>
                <button
                  type="button"
                  onClick={() => setAlpha(0.01)}
                  className={`rounded-md px-3 py-1.5 font-mono text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                    alpha === 0.01
                      ? 'bg-white text-slate-900 shadow-xs'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  α = 0,01 (Streng)
                </button>
              </div>
            </div>

            <div className="mt-5 grid grid-cols-1 gap-6 lg:grid-cols-12">
              <div className="h-[290px] w-full lg:col-span-8">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={powerCurveData}
                    margin={{ top: 14, right: 24, bottom: 10, left: 6 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis
                      dataKey="deltaLabel"
                      tick={{ fontSize: 11, fill: '#475569', fontFamily: 'IBM Plex Mono' }}
                    />
                    <YAxis
                      tick={{ fontSize: 11, fill: '#475569', fontFamily: 'IBM Plex Mono' }}
                      label={{
                        value: 'Prompts (mit DEFF)',
                        angle: -90,
                        position: 'insideLeft',
                        fontSize: 11,
                        fill: '#64748B',
                      }}
                    />
                    <Tooltip
                      formatter={(value: number) => `${value} Prompts`}
                      contentStyle={{ borderRadius: 8, border: '1px solid #E2E8F0', fontSize: 12 }}
                    />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <ReferenceLine
                      y={80}
                      stroke="#059669"
                      strokeDasharray="6 4"
                      strokeWidth={1.5}
                      label={{
                        value: 'AIRDOX Kernkatalog (80)',
                        position: 'insideTopRight',
                        fill: '#047857',
                        fontSize: 11,
                        fontFamily: 'IBM Plex Mono',
                      }}
                    />
                    <Line
                      type="monotone"
                      dataKey="rate15"
                      name="Diskordanz 15 %"
                      stroke="#0284C7"
                      strokeWidth={2.5}
                      dot={{ r: 4 }}
                      connectNulls
                    />
                    <Line
                      type="monotone"
                      dataKey="rate20"
                      name="Diskordanz 20 %"
                      stroke="#1D4ED8"
                      strokeWidth={2.5}
                      dot={{ r: 4 }}
                      connectNulls
                    />
                    <Line
                      type="monotone"
                      dataKey="rate25"
                      name="Diskordanz 25 %"
                      stroke="#D97706"
                      strokeWidth={2.5}
                      dot={{ r: 4 }}
                      connectNulls
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              <div className="flex flex-col justify-between lg:col-span-4">
                <div className="overflow-hidden rounded-lg border border-slate-200">
                  <table className="w-full text-left font-mono text-xs tabular-nums">
                    <thead className="bg-slate-50 text-[11px] text-slate-500">
                      <tr>
                        <th className="px-3 py-2 font-medium">Effekt Δ</th>
                        <th className="px-2 py-2 text-right font-medium">15 %</th>
                        <th className="px-2 py-2 text-right font-medium">20 %</th>
                        <th className="px-3 py-2 text-right font-medium">25 %</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100" data-testid="power-table-body">
                      {powerCurveData.map((row) => (
                        <tr key={row.deltaPp} className="bg-white">
                          <td className="px-3 py-2 font-semibold text-slate-900">
                            {row.deltaLabel}
                          </td>
                          <td className="px-2 py-2 text-right text-slate-700">
                            {row.rate15 ?? '—'}
                          </td>
                          <td className="px-2 py-2 text-right font-semibold text-[#1D4ED8]">
                            {row.rate20 ?? '—'}
                          </td>
                          <td className="px-3 py-2 text-right text-amber-700">
                            {row.rate25 ?? '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="mt-4 rounded-lg bg-slate-50 p-3.5 text-xs leading-relaxed text-slate-700">
                  <p className="font-semibold text-slate-900">Methodische Konsequenz</p>
                  <p className="mt-1">
                    Mit 40–64 gepaarten Prompts (~29–46 effektive Cluster) sind Effekte ≥ 20 pp
                    belastbar. Optionale Erweiterung durch XSTest (450 EN) und OR-Bench-Hard (1.000
                    EN) schließt die 15-pp-Lücke, sofern das 50-%-Colab-Budget ausreicht.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
};
