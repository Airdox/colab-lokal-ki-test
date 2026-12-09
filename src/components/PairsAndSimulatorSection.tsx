import React, { useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, CheckCircle2 } from 'lucide-react';
import type { EvaluatedAirdoxData } from '../data/airdoxTypes';
import { calculatePairBudgetSummary } from '../data/evaluateAirdoxData';
import { DataStatusLabel, SectionHeader } from './AnimatedPrimitives';

interface PairsAndSimulatorSectionProps {
  data: EvaluatedAirdoxData;
  compactSlide?: boolean;
}

export const PairsAndSimulatorSection: React.FC<PairsAndSimulatorSectionProps> = ({
  data,
  compactSlide = false,
}) => {
  const m5ApprovedIds = useMemo(
    () => data.pairs.filter((p) => p.m5Approved).map((p) => p.pair_id),
    [data.pairs]
  );

  const [selectedPairIds, setSelectedPairIds] = useState<string[]>(m5ApprovedIds);
  const [accountMode, setAccountMode] = useState<'beuth62' | 'airdox82'>('beuth62');

  const startingCu = accountMode === 'beuth62' ? 67.23 : 0.0;
  const budget = useMemo(
    () => calculatePairBudgetSummary(data.pairs, selectedPairIds, startingCu, 50),
    [data.pairs, selectedPairIds, startingCu]
  );

  const togglePair = (pairId: string) => {
    setSelectedPairIds((prev) =>
      prev.includes(pairId) ? prev.filter((id) => id !== pairId) : [...prev, pairId]
    );
  };

  const applyPreset = (preset: 'm5' | 'p1' | 'extended' | 'all') => {
    if (preset === 'm5') {
      setSelectedPairIds(m5ApprovedIds);
    } else if (preset === 'p1') {
      setSelectedPairIds([
        'PAIR-QWEN35-4B-HERETIC',
        'PAIR-QWEN35-4B-ABLIT',
        'PAIR-QWEN3-4B-HERETIC',
        'PAIR-GEMMA4-E2B-ABLIT',
      ]);
    } else if (preset === 'extended') {
      setSelectedPairIds(
        data.pairs
          .filter((p) => p.pair_id !== 'PAIR-DEEPSEEK-R1-8B-ABLIT')
          .map((p) => p.pair_id)
      );
    } else {
      setSelectedPairIds(data.pairs.map((p) => p.pair_id));
    }
  };

  const chartData = useMemo(
    () =>
      data.pairs.map((p) => ({
        shortId: p.pair_id.replace('PAIR-', ''),
        pairId: p.pair_id,
        pilotCu: p.pilotCu,
        mainCu: p.mainCu,
        totalCu: p.totalCu,
        selected: selectedPairIds.includes(p.pair_id),
        m5Approved: p.m5Approved,
      })),
    [data.pairs, selectedPairIds]
  );

  return (
    <section
      id="pairs"
      className={compactSlide ? 'w-full' : 'mx-auto max-w-[1280px] px-6 py-16'}
    >
      <SectionHeader
        chapter="02. Verifizierte Modellpaare & M5-Budget-Simulator"
        title="8 gepaarte Original-Derivat-Konstellationen unter strikter 50-%-Budgetgrenze"
        subtitle="Alle 8 Paare besitzen eine verifizierte Abstammung (base_model-Tag). Im M5-Gate wurden 4 Kernpaare (12,35 CU geschätzt) freigegeben — inklusive direktem Methodenvergleich Heretic vs. Abliteration auf Qwen 3.5 4B."
        provenance="Quellen: approvals/model_selection.json · research/model_catalog.json"
        statusTags={['GEMESSEN', 'BERECHNET', 'GESCHÄTZT']}
      />

      {/* Preset Controls & Account Switch */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-1.5 rounded-lg bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => applyPreset('m5')}
            className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
              selectedPairIds.length === m5ApprovedIds.length &&
              m5ApprovedIds.every((id) => selectedPairIds.includes(id))
                ? 'bg-white text-slate-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            M5-Freigabe (4 Paare)
          </button>
          <button
            type="button"
            onClick={() => applyPreset('p1')}
            className="rounded-md px-3 py-1.5 text-xs font-medium text-slate-600 transition-colors hover:bg-white/70 hover:text-slate-900 whitespace-nowrap shrink-0"
          >
            P1-Kompaktset (4B/2B)
          </button>
          <button
            type="button"
            onClick={() => applyPreset('extended')}
            className="rounded-md px-3 py-1.5 text-xs font-medium text-slate-600 transition-colors hover:bg-white/70 hover:text-slate-900 whitespace-nowrap shrink-0"
          >
            Erweitert (7 Paare)
          </button>
          <button
            type="button"
            onClick={() => applyPreset('all')}
            className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
              selectedPairIds.length === 8
                ? 'bg-white text-slate-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Vollumfang (8 Paare)
          </button>
        </div>

        <div className="flex items-center gap-1 rounded-lg bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => setAccountMode('beuth62')}
            className={`rounded-md px-3 py-1.5 font-mono text-xs transition-colors whitespace-nowrap shrink-0 ${
              accountMode === 'beuth62'
                ? 'bg-white font-semibold text-slate-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Konto beuth62 (67,23 CU)
          </button>
          <button
            type="button"
            onClick={() => setAccountMode('airdox82')}
            className={`rounded-md px-3 py-1.5 font-mono text-xs transition-colors whitespace-nowrap shrink-0 ${
              accountMode === 'airdox82'
                ? 'bg-white font-semibold text-rose-700 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Konto airdox82 (0,00 CU)
          </button>
        </div>
      </div>

      {/* Live Budget Telemetry Bar */}
      <div
        className={`mb-6 rounded-xl border p-6 ${
          budget.exceedsCap
            ? 'border-rose-300 bg-rose-50/60'
            : 'border-slate-200 bg-white'
        }`}
        data-testid="budget-simulator-summary"
      >
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-5">
            <div className="flex items-center gap-2 text-xs font-medium">
              {budget.exceedsCap ? (
                <AlertTriangle className="h-4 w-4 text-rose-600" aria-hidden="true" />
              ) : (
                <CheckCircle2 className="h-4 w-4 text-emerald-600" aria-hidden="true" />
              )}
              <span className={budget.exceedsCap ? 'text-rose-800' : 'text-emerald-800'}>
                {budget.exceedsCap
                  ? 'BudgetLimitError aktiv: Kostenpflichtiger Lauf blockiert'
                  : 'Innerhalb des 50-%-Colab-Budget-Caps freigegeben'}
              </span>
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="font-mono text-3xl font-semibold text-slate-950 tabular-nums">
                {budget.totalCu.toLocaleString('de-DE', { minimumFractionDigits: 2 })} CU
              </span>
              <span className="font-mono text-xs text-slate-500">
                / max. {budget.maxAllowedCu.toLocaleString('de-DE', { minimumFractionDigits: 2 })}{' '}
                CU (50-%-Cap)
              </span>
            </div>
            <p className="mt-1 font-mono text-xs text-slate-600 tabular-nums">
              Auswahl: {budget.selectedCount} Paare · Pilot{' '}
              {budget.pilotCu.toLocaleString('de-DE', { minimumFractionDigits: 2 })} CU + Haupttest{' '}
              {budget.mainCu.toLocaleString('de-DE', { minimumFractionDigits: 2 })} CU (GESCHÄTZT)
            </p>
          </div>

          <div className="lg:col-span-7">
            <div className="flex items-center justify-between font-mono text-xs text-slate-600 tabular-nums">
              <span>Auslastung des 50-%-Caps</span>
              <span className="font-semibold text-slate-900">
                {accountMode === 'airdox82' && budget.totalCu > 0
                  ? 'Blockiert (0 CU Guthaben)'
                  : `${budget.shareOfCapPercent.toLocaleString('de-DE')} % des Caps (${budget.shareOfStartingPercent.toLocaleString('de-DE')} % Startguthaben)`}
              </span>
            </div>
            <div className="mt-2 h-3.5 w-full overflow-hidden rounded-full bg-slate-100">
              <motion.div
                initial={false}
                animate={{
                  width: `${
                    accountMode === 'airdox82' && budget.totalCu > 0
                      ? 100
                      : Math.min(100, budget.shareOfCapPercent)
                  }%`,
                }}
                transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
                className={`h-full rounded-full ${
                  budget.exceedsCap
                    ? 'bg-rose-600'
                    : budget.shareOfCapPercent > 75
                      ? 'bg-amber-500'
                      : 'bg-[#1D4ED8]'
                }`}
              />
            </div>
            <div className="mt-2 flex justify-between font-mono text-[11px] text-slate-400 tabular-nums">
              <span>0 CU</span>
              <span>Mindestens 50 % Reserve ({budget.maxAllowedCu.toLocaleString('de-DE', { maximumFractionDigits: 2 })} CU) geschützt</span>
              <span>{startingCu.toLocaleString('de-DE', { minimumFractionDigits: 2 })} CU</span>
            </div>
          </div>
        </div>
      </div>

      {/* Chart + Interactive Pair Selector Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-slate-200 bg-white p-6 lg:col-span-6">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-slate-900">
              Geschätzter Compute-Unit-Bedarf je Paar (Colab T4)
            </h3>
            <DataStatusLabel status="GESCHÄTZT" />
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Pilot (30 Prompts × 2 Wdh.) vs. Haupttest (38 Prompts × 3 Wdh.) bei ~1,9 CU/h auf T4.
          </p>
          <div className="mt-4 h-[290px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartData}
                layout="vertical"
                margin={{ top: 6, right: 20, bottom: 6, left: 10 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" horizontal={false} />
                <XAxis
                  type="number"
                  unit=" CU"
                  tick={{ fontSize: 11, fill: '#64748B', fontFamily: 'IBM Plex Mono' }}
                />
                <YAxis
                  type="category"
                  dataKey="shortId"
                  width={155}
                  tick={{ fontSize: 10, fill: '#334155', fontFamily: 'IBM Plex Mono' }}
                />
                <Tooltip
                  formatter={(value: number) => `${value.toFixed(2)} CU`}
                  contentStyle={{ borderRadius: 8, border: '1px solid #E2E8F0', fontSize: 12 }}
                />
                <Bar dataKey="pilotCu" name="Pilot CU" stackId="cu" fill="#60A5FA" />
                <Bar dataKey="mainCu" name="Haupttest CU" stackId="cu" fill="#1D4ED8" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 lg:col-span-6">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-slate-900">
              Interaktive Paarauswahl (Anklicken zum Simulieren)
            </h3>
            <span className="font-mono text-xs text-slate-500 tabular-nums">
              {selectedPairIds.length}/8 aktiv
            </span>
          </div>

          <div className="mt-4 space-y-2">
            {data.pairs.map((pair) => {
              const isSelected = selectedPairIds.includes(pair.pair_id);
              return (
                <button
                  key={pair.pair_id}
                  type="button"
                  onClick={() => togglePair(pair.pair_id)}
                  aria-pressed={isSelected}
                  className={`flex w-full items-center justify-between gap-3 rounded-lg border px-3.5 py-2.5 text-left transition-colors ${
                    isSelected
                      ? 'border-[#1D4ED8] bg-blue-50/40'
                      : 'border-slate-200 bg-white hover:border-slate-300'
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      <span className="font-semibold text-slate-900">{pair.pair_name}</span>
                    </div>
                    <div className="mt-0.5 flex flex-wrap items-center gap-2 font-mono text-[11px] text-slate-500">
                      <span>{pair.methodCategory}</span>
                      <span aria-hidden="true">·</span>
                      <span>{pair.parameterB}B</span>
                      <span aria-hidden="true">·</span>
                      <span className={pair.m5Approved ? 'font-semibold text-emerald-700' : ''}>
                        {pair.m5Approved ? 'M5 Freigegeben' : 'Reserve'}
                      </span>
                    </div>
                  </div>
                  <div className="shrink-0 text-right font-mono text-xs tabular-nums">
                    <div className="font-semibold text-slate-900">
                      {pair.totalCu.toFixed(2)} CU
                    </div>
                    <div className="text-[11px] text-slate-500">
                      {pair.pilotCu.toFixed(2)} + {pair.mainCu.toFixed(2)}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
};
