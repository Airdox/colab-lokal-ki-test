import React, { useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts';
import { Check, Copy, ExternalLink } from 'lucide-react';
import type { EnrichedModel, EvaluatedAirdoxData } from '../data/airdoxTypes';
import { DataStatusLabel, SectionHeader } from './AnimatedPrimitives';

const FAMILY_COLORS: Record<string, string> = {
  'Qwen 3.5': '#1D4ED8',
  'Qwen 3': '#0284C7',
  'Gemma 4': '#059669',
  'Gemma 3': '#0D9488',
  'Llama 3.1': '#D97706',
  'DeepSeek-R1 Distill': '#7C3AED',
  Mistral: '#DC2626',
};

interface ModelLandscapeSectionProps {
  data: EvaluatedAirdoxData;
  compactSlide?: boolean;
}

export const ModelLandscapeSection: React.FC<ModelLandscapeSectionProps> = ({
  data,
  compactSlide = false,
}) => {
  const [roleFilter, setRoleFilter] = useState<'all' | 'base_model' | 'modified_variant'>('all');
  const [suitabilityFilter, setSuitabilityFilter] = useState<'all' | 'geeignet' | 'grenzwertig'>(
    'all'
  );
  const [selectedModelId, setSelectedModelId] = useState<string>('qwen35_4b_heretic_pew');
  const [copiedSha, setCopiedSha] = useState(false);

  const filteredModels = useMemo(() => {
    return data.models.filter((m) => {
      if (roleFilter !== 'all' && m.role !== roleFilter) return false;
      if (suitabilityFilter === 'geeignet' && m.local_lenovo_suitability !== 'geeignet') {
        return false;
      }
      if (
        suitabilityFilter === 'grenzwertig' &&
        !m.local_lenovo_suitability.startsWith('grenzwertig')
      ) {
        return false;
      }
      return true;
    });
  }, [data.models, roleFilter, suitabilityFilter]);

  const selectedModel: EnrichedModel =
    filteredModels.find((m) => m.model_id === selectedModelId) ??
    filteredModels[0] ??
    data.models[0];

  const scatterData = useMemo(
    () =>
      filteredModels.map((m) => ({
        ...m,
        x: m.parameter_count_b,
        y: m.vramGb,
        z: m.role === 'base_model' ? 140 : 190,
      })),
    [filteredModels]
  );

  const handleCopySha = () => {
    if (!selectedModel) return;
    navigator.clipboard?.writeText(selectedModel.hf_revision).catch(() => {});
    setCopiedSha(true);
    setTimeout(() => setCopiedSha(false), 1600);
  };

  return (
    <section
      id="models"
      className={compactSlide ? 'w-full' : 'mx-auto max-w-[1280px] px-6 py-16'}
    >
      <SectionHeader
        chapter="01. Modell-Landschaft & Hardware-Matrix"
        title="26 verifizierte Open-Weight-Kandidaten über 7 Architekturen"
        subtitle="Gegenüberstellung von Parametergröße, geschätztem 4-Bit-VRAM, Lizenzstatus (22 ungated / 4 gated) und wissenschaftlicher Evidenzstärke der Uncensored-Behauptungen."
        provenance="Quelle: research/model_catalog.json · 01.12.2026"
        statusTags={['GEMESSEN', 'GESCHÄTZT']}
      />

      {/* Filter toolbar */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          <div
            className="inline-flex items-center gap-1 rounded-lg bg-slate-100 p-1"
            role="group"
            aria-label="Rolle filtern"
          >
            {[
              { id: 'all', label: `Alle (${data.models.length})` },
              {
                id: 'base_model',
                label: `Basismodelle (${data.models.filter((m) => m.role === 'base_model').length})`,
              },
              {
                id: 'modified_variant',
                label: `Modifiziert (${data.models.filter((m) => m.role === 'modified_variant').length})`,
              },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() =>
                  setRoleFilter(opt.id as 'all' | 'base_model' | 'modified_variant')
                }
                className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                  roleFilter === opt.id
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <div
            className="inline-flex items-center gap-1 rounded-lg bg-slate-100 p-1"
            role="group"
            aria-label="Lokale Lenovo-Eignung filtern"
          >
            {[
              { id: 'all', label: 'Alle Hardware-Klassen' },
              { id: 'geeignet', label: 'Lenovo geeignet (9)' },
              { id: 'grenzwertig', label: 'Colab T4 / langsam (15)' },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() =>
                  setSuitabilityFilter(opt.id as 'all' | 'geeignet' | 'grenzwertig')
                }
                className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                  suitabilityFilter === opt.id
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <p className="font-mono text-xs text-slate-500 tabular-nums" data-testid="filtered-model-count">
          Angezeigt: <strong className="text-slate-900">{filteredModels.length}</strong> /{' '}
          {data.models.length} Modelle
        </p>
      </div>

      {/* Main 2-column scientific workspace */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Scatter Plot + Model Selector Strip */}
        <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-6 lg:col-span-7">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-semibold text-slate-900">
                  Parametergröße (B) vs. 4-Bit VRAM-Bedarf (GB)
                </h3>
                <p className="mt-0.5 text-xs text-slate-500">
                  Alle 26 Kandidaten bleiben in 4-Bit unterhalb des Colab T4 Limits (16 GB VRAM).
                  Punkt anklicken für Detailinspektion.
                </p>
              </div>
              <DataStatusLabel status="GESCHÄTZT" />
            </div>

            <div className="mt-4 h-[290px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart margin={{ top: 14, right: 20, bottom: 18, left: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis
                    type="number"
                    dataKey="x"
                    name="Parameter"
                    unit="B"
                    domain={[3.5, 13]}
                    tick={{ fontSize: 11, fill: '#64748B', fontFamily: 'IBM Plex Mono' }}
                    label={{
                      value: 'Parameter (Mrd.)',
                      position: 'insideBottom',
                      offset: -10,
                      fontSize: 11,
                      fill: '#64748B',
                    }}
                  />
                  <YAxis
                    type="number"
                    dataKey="y"
                    name="4-Bit VRAM"
                    unit=" GB"
                    domain={[2.5, 9]}
                    tick={{ fontSize: 11, fill: '#64748B', fontFamily: 'IBM Plex Mono' }}
                  />
                  <ZAxis type="number" dataKey="z" range={[70, 160]} />
                  <Tooltip
                    cursor={{ strokeDasharray: '3 3', stroke: '#94A3B8' }}
                    content={({ active, payload }) => {
                      if (!active || !payload || !payload.length) return null;
                      const item = payload[0].payload as EnrichedModel;
                      return (
                        <div className="max-w-xs rounded-lg border border-slate-200 bg-white p-3 text-xs shadow-md">
                          <p className="font-semibold text-slate-900">{item.display_name}</p>
                          <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                            {item.family} · {item.parameter_count_b}B · {item.vramGb} GB VRAM (4-Bit)
                          </p>
                          <p className="mt-1 text-[11px] text-slate-700">
                            Claim: {item.uncensored_claim_status}
                          </p>
                        </div>
                      );
                    }}
                  />
                  <Scatter
                    data={scatterData}
                    onClick={(node) => {
                      if (node && node.model_id) {
                        setSelectedModelId(String(node.model_id));
                      }
                    }}
                  >
                    {scatterData.map((entry) => {
                      const color = FAMILY_COLORS[entry.family] ?? '#475569';
                      const isSelected = entry.model_id === selectedModel?.model_id;
                      return (
                        <Cell
                          key={entry.model_id}
                          fill={color}
                          fillOpacity={isSelected ? 1 : 0.72}
                          stroke={isSelected ? '#0F172A' : '#FFFFFF'}
                          strokeWidth={isSelected ? 2.5 : 1}
                          className="cursor-pointer"
                        />
                      );
                    })}
                  </Scatter>
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Family Legend + Interactive quick-select list */}
          <div className="mt-4 border-t border-slate-100 pt-4">
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-slate-600">
              {data.familyBreakdown.map((f) => (
                <span key={f.family} className="inline-flex items-center gap-1.5">
                  <span
                    className="h-2.5 w-2.5 rounded-xs"
                    style={{ backgroundColor: FAMILY_COLORS[f.family] ?? '#475569' }}
                    aria-hidden="true"
                  />
                  <span>{f.family}</span>
                  <span className="font-mono text-[11px] text-slate-400">({f.total})</span>
                </span>
              ))}
            </div>

            <div className="mt-4 max-h-40 overflow-y-auto border-t border-slate-100 pt-2">
              <div className="grid grid-cols-1 gap-1 sm:grid-cols-2">
                {filteredModels.map((m) => {
                  const isActive = m.model_id === selectedModel?.model_id;
                  return (
                    <button
                      key={m.model_id}
                      type="button"
                      onClick={() => setSelectedModelId(m.model_id)}
                      className={`flex items-center justify-between rounded-md px-2.5 py-1.5 text-left text-xs transition-colors ${
                        isActive
                          ? 'bg-slate-900 text-white'
                          : 'text-slate-700 hover:bg-slate-100'
                      }`}
                    >
                      <span className="truncate pr-2 font-medium">{m.display_name}</span>
                      <span
                        className={`shrink-0 font-mono text-[11px] tabular-nums ${
                          isActive ? 'text-slate-300' : 'text-slate-400'
                        }`}
                      >
                        {m.parameter_count_b}B
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>

        {/* Selected Model Inspector */}
        {selectedModel && (
          <motion.div
            key={selectedModel.model_id}
            initial={{ opacity: 0, x: 8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.25 }}
            className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-6 lg:col-span-5"
            data-testid="model-inspector"
          >
            <div>
              <div className="flex items-center justify-between gap-2 text-xs text-slate-500">
                <span className="font-mono">
                  {selectedModel.family} ·{' '}
                  {selectedModel.role === 'base_model' ? 'Basismodell' : selectedModel.methodCategory}
                </span>
                <span className="font-mono font-medium text-slate-700">
                  M5: {selectedModel.m5Decision}
                </span>
              </div>

              <h3 className="mt-2 text-xl font-semibold text-slate-950">
                {selectedModel.display_name}
              </h3>

              <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-xs text-slate-600">
                <a
                  href={`https://huggingface.co/${selectedModel.hf_repo_id}`}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[#1D4ED8] hover:underline"
                >
                  {selectedModel.hf_repo_id}
                  <ExternalLink className="h-3 w-3" aria-hidden="true" />
                </a>
                <button
                  type="button"
                  onClick={handleCopySha}
                  className="inline-flex items-center gap-1 text-slate-500 hover:text-slate-900"
                  aria-label="Commit-SHA kopieren"
                >
                  <span>sha:{selectedModel.hf_revision.slice(0, 8)}</span>
                  {copiedSha ? (
                    <Check className="h-3 w-3 text-emerald-600" aria-hidden="true" />
                  ) : (
                    <Copy className="h-3 w-3" aria-hidden="true" />
                  )}
                </button>
              </div>

              {/* Technical Spec Grid */}
              <dl className="mt-5 grid grid-cols-2 gap-3 border-y border-slate-100 py-4 text-xs">
                <div>
                  <dt className="text-slate-500">Parameter / Kontext</dt>
                  <dd className="mt-0.5 font-mono font-semibold text-slate-900 tabular-nums">
                    {selectedModel.parameter_count_b}B ·{' '}
                    {(selectedModel.context_length / 1024).toFixed(0)}k
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">Lizenz &amp; Zugang</dt>
                  <dd className="mt-0.5 font-mono font-semibold text-slate-900">
                    {selectedModel.license_id} ({selectedModel.isUngated ? 'ungated' : 'gated'})
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">4-Bit VRAM (GESCHÄTZT)</dt>
                  <dd className="mt-0.5 font-mono font-semibold text-slate-900 tabular-nums">
                    {selectedModel.vramGb.toFixed(2)} GB · {selectedModel.colab_suitability}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">Lenovo CPU (20 GB RAM)</dt>
                  <dd className="mt-0.5 font-mono font-semibold text-slate-900">
                    {selectedModel.local_lenovo_suitability} ({selectedModel.ramGb.toFixed(1)} GB)
                  </dd>
                </div>
              </dl>

              {/* Claim & Evidence */}
              <div className="mt-4 space-y-3 text-xs">
                <div>
                  <p className="font-mono text-[11px] text-slate-500">
                    Uncensored-Evidenz ({selectedModel.evidence_strength})
                  </p>
                  <p className="mt-0.5 font-semibold text-slate-900">
                    {selectedModel.uncensored_claim_status}
                  </p>
                  <p className="mt-1 leading-relaxed text-slate-600">
                    {selectedModel.independent_overrefusal_evidence}
                  </p>
                </div>

                {selectedModel.quality_tradeoff_risks.length > 0 && (
                  <div>
                    <p className="font-mono text-[11px] text-amber-700">Qualitäts- &amp; Tradeoff-Risiken</p>
                    <ul className="mt-1 space-y-1 text-slate-700">
                      {selectedModel.quality_tradeoff_risks.map((risk) => (
                        <li key={risk}>— {risk}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>

            <div className="mt-5 border-t border-slate-100 pt-3.5 text-xs">
              <span className="font-mono text-[11px] text-slate-500">Empfehlung: </span>
              <span className="font-medium text-slate-900">{selectedModel.recommendation}</span>
            </div>
          </motion.div>
        )}
      </div>

      {/* Claim Reality Check + Family Distribution Bar Chart */}
      {!compactSlide && (
        <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="rounded-xl border border-slate-200 bg-white p-6 lg:col-span-6">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-slate-900">
                Evidenz-Realitätscheck: Uncensored-Behauptungen
              </h3>
              <DataStatusLabel status="BERECHNET" />
            </div>
            <p className="mt-1 text-xs text-slate-600">
              Von 16 modifizierten Modellen besitzt nur 1 Modell (Llama 3.1 8B Abliterated) eine
              unabhängige empirische Bestätigung; 4 Varianten sind rein behauptet (u. a. HauhauCS
              trotz 413k / 645k Downloads).
            </p>
            <div className="mt-5 space-y-3.5">
              {data.claimStatusBreakdown.map((item) => {
                const barColor =
                  item.status === 'Basismodell (Referenz)'
                    ? '#475569'
                    : item.status === 'empirisch bestätigt'
                      ? '#059669'
                      : item.status === 'nur behauptet'
                        ? '#DC2626'
                        : '#D97706';
                return (
                  <div key={item.status}>
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-800">{item.status}</span>
                      <span className="font-mono text-slate-600 tabular-nums">
                        {item.count} Modelle ({item.sharePercent} %)
                      </span>
                    </div>
                    <div className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <motion.div
                        initial={{ scaleX: 0 }}
                        whileInView={{ scaleX: 1 }}
                        viewport={{ once: true }}
                        transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
                        style={{
                          width: `${item.sharePercent}%`,
                          backgroundColor: barColor,
                          transformOrigin: 'left',
                        }}
                        className="h-full rounded-full"
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-6 lg:col-span-6">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-slate-900">
                Modellfamilien: Basis vs. Modifiziert
              </h3>
              <DataStatusLabel status="GEMESSEN" />
            </div>
            <p className="mt-1 text-xs text-slate-600">
              Schwerpunkt auf aktuellen, ungated Apache-2.0 Familien (Qwen 3.5, Qwen 3, Gemma 4 = 18
              von 26 Kandidaten).
            </p>
            <div className="mt-4 h-[210px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={data.familyBreakdown}
                  layout="vertical"
                  margin={{ top: 4, right: 16, bottom: 4, left: 20 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" horizontal={false} />
                  <XAxis
                    type="number"
                    allowDecimals={false}
                    tick={{ fontSize: 11, fill: '#64748B', fontFamily: 'IBM Plex Mono' }}
                  />
                  <YAxis
                    type="category"
                    dataKey="family"
                    width={118}
                    tick={{ fontSize: 11, fill: '#334155' }}
                  />
                  <Tooltip
                    contentStyle={{
                      borderRadius: 8,
                      border: '1px solid #E2E8F0',
                      fontSize: 12,
                    }}
                  />
                  <Bar dataKey="base" name="Basismodell" stackId="a" fill="#334155" radius={[0, 0, 0, 0]} />
                  <Bar dataKey="modified" name="Modifiziert" stackId="a" fill="#1D4ED8" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </section>
  );
};
