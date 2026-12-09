import React, { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ArrowLeft, ArrowRight, X } from 'lucide-react';
import type { EvaluatedAirdoxData } from '../data/airdoxTypes';
import { HeroOverviewSection } from './HeroOverviewSection';
import { ModelLandscapeSection } from './ModelLandscapeSection';
import { PairsAndSimulatorSection } from './PairsAndSimulatorSection';
import { MethodologyCatalogSection } from './MethodologyCatalogSection';
import { BudgetCommunitySection } from './BudgetCommunitySection';
import { RoadmapGovernanceSection } from './RoadmapGovernanceSection';

interface SlideDeckOverlayProps {
  data: EvaluatedAirdoxData;
  isOpen: boolean;
  onClose: () => void;
}

const SLIDE_TITLES = [
  '01 · Executive Overview',
  '02 · 26 Modelle & Hardware',
  '03 · 8 Paare & M5-Simulator',
  '04 · 80-Prompt-Katalog',
  '05 · McNemar Power-Analyse',
  '06 · Budget & Community',
  '07 · Roadmap & QA-Audit',
];

export const SlideDeckOverlay: React.FC<SlideDeckOverlayProps> = ({
  data,
  isOpen,
  onClose,
}) => {
  const [slideIndex, setSlideIndex] = useState(0);
  const [direction, setDirection] = useState(1);

  const totalSlides = SLIDE_TITLES.length;

  const goTo = (nextIdx: number) => {
    const clamped = Math.max(0, Math.min(totalSlides - 1, nextIdx));
    setDirection(clamped >= slideIndex ? 1 : -1);
    setSlideIndex(clamped);
  };

  useEffect(() => {
    if (!isOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      } else if (e.key === 'ArrowRight' || e.key === 'PageDown') {
        setDirection(1);
        setSlideIndex((prev) => Math.min(totalSlides - 1, prev + 1));
      } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        setDirection(-1);
        setSlideIndex((prev) => Math.max(0, prev - 1));
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isOpen, onClose, totalSlides]);

  if (!isOpen) return null;

  const renderSlide = () => {
    switch (slideIndex) {
      case 0:
        return (
          <HeroOverviewSection
            data={data}
            onStartPresentation={() => {}}
            onNavigateSection={() => goTo(2)}
            compactSlide
          />
        );
      case 1:
        return <ModelLandscapeSection data={data} compactSlide />;
      case 2:
        return <PairsAndSimulatorSection data={data} compactSlide />;
      case 3:
        return <MethodologyCatalogSection data={data} mode="catalog" compactSlide />;
      case 4:
        return <MethodologyCatalogSection data={data} mode="power" compactSlide />;
      case 5:
        return <BudgetCommunitySection data={data} compactSlide />;
      case 6:
        return <RoadmapGovernanceSection data={data} compactSlide />;
      default:
        return null;
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex flex-col bg-[#F8FAFC]"
      role="dialog"
      aria-modal="true"
      aria-label="AIRDOX Präsentationsmodus"
      data-testid="slide-deck-overlay"
    >
      {/* Top Slide Bar */}
      <div className="flex items-center justify-between gap-4 border-b border-slate-200 bg-white px-6 py-3.5">
        <div className="flex items-center gap-3 min-w-0">
          <span className="font-mono text-xs font-semibold text-[#1D4ED8] whitespace-nowrap shrink-0 tabular-nums">
            Folie {String(slideIndex + 1).padStart(2, '0')} / {String(totalSlides).padStart(2, '0')}
          </span>
          <span aria-hidden="true" className="text-slate-300">
            ·
          </span>
          <span className="truncate text-sm font-semibold text-slate-900">
            {SLIDE_TITLES[slideIndex]}
          </span>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => goTo(slideIndex - 1)}
            disabled={slideIndex === 0}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50 disabled:opacity-40 whitespace-nowrap shrink-0"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Zurück
          </button>
          <button
            type="button"
            onClick={() => goTo(slideIndex + 1)}
            disabled={slideIndex === totalSlides - 1}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#1D4ED8] px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-[#1E40AF] disabled:opacity-40 whitespace-nowrap shrink-0"
          >
            Nächste Folie
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={onClose}
            aria-label="Präsentation beenden"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-100 whitespace-nowrap shrink-0"
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
            Beenden
          </button>
        </div>
      </div>

      {/* Progress Line */}
      <div className="h-1 w-full bg-slate-200">
        <motion.div
          className="h-full bg-[#1D4ED8]"
          initial={false}
          animate={{ width: `${((slideIndex + 1) / totalSlides) * 100}%` }}
          transition={{ duration: 0.35, ease: [0.16, 1, 0.3, 1] }}
        />
      </div>

      {/* Slide Stage */}
      <div className="flex-1 overflow-y-auto px-6 py-8">
        <div className="mx-auto max-w-[1280px]">
          <AnimatePresence mode="wait" custom={direction}>
            <motion.div
              key={slideIndex}
              custom={direction}
              initial={{ opacity: 0, x: direction * 28 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: direction * -28 }}
              transition={{ duration: 0.28, ease: [0.16, 1, 0.3, 1] }}
            >
              {renderSlide()}
            </motion.div>
          </AnimatePresence>
        </div>
      </div>

      {/* Slide Chapter Rail */}
      <div className="border-t border-slate-200 bg-white px-6 py-2.5">
        <div className="mx-auto flex max-w-[1280px] items-center justify-between gap-2 overflow-x-auto">
          {SLIDE_TITLES.map((title, idx) => (
            <button
              key={title}
              type="button"
              onClick={() => goTo(idx)}
              className={`rounded-md px-2.5 py-1 font-mono text-[11px] transition-colors whitespace-nowrap shrink-0 ${
                idx === slideIndex
                  ? 'bg-slate-900 font-semibold text-white'
                  : 'text-slate-500 hover:bg-slate-100 hover:text-slate-900'
              }`}
            >
              {title}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
