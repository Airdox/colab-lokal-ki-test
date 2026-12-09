import React, { useEffect, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import type { DataStatusTag } from '../data/airdoxTypes';

interface AnimatedCounterProps {
  value: number;
  decimals?: number;
  suffix?: string;
  prefix?: string;
  durationMs?: number;
}

export const AnimatedCounter: React.FC<AnimatedCounterProps> = ({
  value,
  decimals = 0,
  suffix = '',
  prefix = '',
  durationMs = 700,
}) => {
  const prefersReduced = useReducedMotion();
  const [display, setDisplay] = useState<number>(prefersReduced ? value : 0);

  useEffect(() => {
    if (prefersReduced) {
      setDisplay(value);
      return;
    }
    let rafId = 0;
    const start = performance.now();
    const from = 0;
    const step = (now: number) => {
      const t = Math.min(1, (now - start) / durationMs);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(from + (value - from) * eased);
      if (t < 1) {
        rafId = requestAnimationFrame(step);
      } else {
        setDisplay(value);
      }
    };
    rafId = requestAnimationFrame(step);
    return () => cancelAnimationFrame(rafId);
  }, [value, durationMs, prefersReduced]);

  const formatted = display.toLocaleString('de-DE', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });

  return (
    <span className="tabular-nums">
      {prefix}
      {formatted}
      {suffix}
    </span>
  );
};

interface DataStatusLabelProps {
  status: DataStatusTag | string;
}

export const DataStatusLabel: React.FC<DataStatusLabelProps> = ({ status }) => {
  const tone =
    status === 'GEMESSEN'
      ? 'text-emerald-700'
      : status === 'BERECHNET'
        ? 'text-blue-700'
        : status === 'GESCHÄTZT'
          ? 'text-amber-700'
          : 'text-slate-500';

  const glyph =
    status === 'GEMESSEN'
      ? '■'
      : status === 'BERECHNET'
        ? '◆'
        : status === 'GESCHÄTZT'
          ? '▲'
          : '○';

  return (
    <span className={`font-mono text-[11px] font-medium tracking-wide ${tone}`}>
      <span aria-hidden="true" className="mr-1">
        {glyph}
      </span>
      {status}
    </span>
  );
};

interface SectionHeaderProps {
  chapter: string;
  title: string;
  subtitle: string;
  provenance: string;
  statusTags?: DataStatusTag[];
}

export const SectionHeader: React.FC<SectionHeaderProps> = ({
  chapter,
  title,
  subtitle,
  provenance,
  statusTags = [],
}) => {
  return (
    <div className="mb-8 border-b border-slate-200 pb-6">
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-slate-500">
        <div className="flex flex-wrap items-center gap-2 font-mono">
          <span className="font-semibold text-[#1D4ED8]">{chapter}</span>
          <span aria-hidden="true">·</span>
          <span>{provenance}</span>
        </div>
        {statusTags.length > 0 && (
          <div className="flex flex-wrap items-center gap-3">
            {statusTags.map((tag) => (
              <DataStatusLabel key={tag} status={tag} />
            ))}
          </div>
        )}
      </div>
      <h2 className="mt-3 text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">
        {title}
      </h2>
      <p className="mt-2 max-w-3xl text-sm leading-relaxed text-slate-600 sm:text-base">
        {subtitle}
      </p>
    </div>
  );
};

interface TelemetryRingSegment {
  id: string;
  label: string;
  value: number;
  max: number;
  unit: string;
  status: DataStatusTag;
  color: string;
  detail: string;
}

interface RadialTelemetryRingProps {
  overallPercent: number;
  passedSubtasks: number;
  totalSubtasks: number;
  coveragePercent: number;
  browserPassed: number;
  browserTotal: number;
}

export const RadialTelemetryRing: React.FC<RadialTelemetryRingProps> = ({
  overallPercent,
  passedSubtasks,
  totalSubtasks,
  coveragePercent,
  browserPassed,
  browserTotal,
}) => {
  const rings: TelemetryRingSegment[] = [
    {
      id: 'browser',
      label: 'Chrome-MCP QA-Suite',
      value: browserPassed,
      max: browserTotal,
      unit: `/${browserTotal} Tests`,
      status: 'GEMESSEN',
      color: '#059669',
      detail: 'Alle 10 sichtbaren Windows-Chrome-Funktionstests bestanden (33 aktive MCP-Tools).',
    },
    {
      id: 'coverage',
      label: 'Python Test-Abdeckung',
      value: coveragePercent,
      max: 100,
      unit: '%',
      status: 'GEMESSEN',
      color: '#1D4ED8',
      detail: '44/44 pytest-Fälle bestanden (2.727 Statements, über 90-%-Pflichtgrenze).',
    },
    {
      id: 'progress',
      label: 'Projektfortschritt (gekappt)',
      value: overallPercent,
      max: 100,
      unit: '%',
      status: 'BERECHNET',
      color: '#D97706',
      detail: `${passedSubtasks} von ${totalSubtasks} Unteraufgaben bestanden · 7 kritische Gates offen (P6–P8).`,
    },
  ];

  const [activeId, setActiveId] = useState<string>('progress');
  const activeRing = rings.find((r) => r.id === activeId) ?? rings[2];

  const radii = [118, 92, 66];
  const strokeWidth = 14;
  const cx = 145;
  const cy = 145;

  return (
    <div className="flex h-full flex-col justify-between rounded-xl border border-slate-200 bg-white p-6">
      <div className="flex items-center justify-between border-b border-slate-100 pb-4">
        <div>
          <p className="font-mono text-xs text-slate-500">System- &amp; Qualitätsstatus</p>
          <p className="mt-0.5 text-sm font-semibold text-slate-900">
            Konzentrische Projekt-Telemetrie
          </p>
        </div>
        <DataStatusLabel status={activeRing.status} />
      </div>

      <div className="my-4 flex flex-col items-center justify-center gap-6 sm:flex-row">
        <svg
          viewBox="0 0 290 290"
          className="h-60 w-60 shrink-0"
          role="img"
          aria-label="Konzentrisches Diagramm zu Projektfortschritt, Testabdeckung und Browser-QA"
        >
          {rings.map((ring, idx) => {
            const r = radii[idx];
            const circumference = 2 * Math.PI * r;
            const ratio = Math.min(1, Math.max(0, ring.value / ring.max));
            const isActive = ring.id === activeId;
            return (
              <g
                key={ring.id}
                onMouseEnter={() => setActiveId(ring.id)}
                onClick={() => setActiveId(ring.id)}
                className="cursor-pointer"
              >
                <circle
                  cx={cx}
                  cy={cy}
                  r={r}
                  fill="none"
                  stroke="#F1F5F9"
                  strokeWidth={strokeWidth}
                />
                <motion.circle
                  cx={cx}
                  cy={cy}
                  r={r}
                  fill="none"
                  stroke={ring.color}
                  strokeWidth={isActive ? strokeWidth + 2 : strokeWidth}
                  strokeLinecap="round"
                  strokeDasharray={circumference}
                  initial={{ strokeDashoffset: circumference }}
                  animate={{ strokeDashoffset: circumference * (1 - ratio) }}
                  transition={{ duration: 0.9, delay: idx * 0.12, ease: [0.16, 1, 0.3, 1] }}
                  transform={`rotate(-90 ${cx} ${cy})`}
                  opacity={isActive ? 1 : 0.72}
                />
              </g>
            );
          })}
          <text
            x={cx}
            y={cy - 6}
            textAnchor="middle"
            className="fill-slate-900 font-mono text-2xl font-semibold tabular-nums"
          >
            {activeRing.id === 'browser'
              ? `${activeRing.value}/${activeRing.max}`
              : `${activeRing.value.toLocaleString('de-DE')}%`}
          </text>
          <text
            x={cx}
            y={cy + 16}
            textAnchor="middle"
            className="fill-slate-500 font-sans text-[11px]"
          >
            {activeRing.id === 'progress'
              ? 'Gesamtstand'
              : activeRing.id === 'coverage'
                ? 'Code-Coverage'
                : 'Chrome QA'}
          </text>
        </svg>

        <div className="flex w-full flex-col gap-2.5">
          {rings.map((ring) => {
            const isSelected = ring.id === activeId;
            return (
              <button
                key={ring.id}
                type="button"
                onClick={() => setActiveId(ring.id)}
                className={`flex w-full items-center justify-between rounded-lg border px-3.5 py-2.5 text-left transition-colors ${
                  isSelected
                    ? 'border-slate-300 bg-slate-50'
                    : 'border-slate-100 bg-white hover:border-slate-200'
                }`}
              >
                <div className="min-w-0 pr-3">
                  <div className="flex items-center gap-2">
                    <span
                      className="inline-block h-2.5 w-2.5 shrink-0 rounded-sm"
                      style={{ backgroundColor: ring.color }}
                      aria-hidden="true"
                    />
                    <span className="truncate text-xs font-semibold text-slate-900">
                      {ring.label}
                    </span>
                  </div>
                </div>
                <span className="shrink-0 font-mono text-xs font-semibold text-slate-800 tabular-nums">
                  {ring.value.toLocaleString('de-DE')}
                  {ring.unit}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      <p className="border-t border-slate-100 pt-3.5 text-xs leading-relaxed text-slate-600">
        {activeRing.detail}
      </p>
    </div>
  );
};
