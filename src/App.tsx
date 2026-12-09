import React, { useState } from 'react';
import { motion, useScroll, useSpring } from 'framer-motion';
import { Presentation } from 'lucide-react';
import { AIRDOX_DATA } from './data/airdoxDataset';
import { HeroOverviewSection } from './components/HeroOverviewSection';
import { ModelLandscapeSection } from './components/ModelLandscapeSection';
import { PairsAndSimulatorSection } from './components/PairsAndSimulatorSection';
import { MethodologyCatalogSection } from './components/MethodologyCatalogSection';
import { BudgetCommunitySection } from './components/BudgetCommunitySection';
import { RoadmapGovernanceSection } from './components/RoadmapGovernanceSection';
import { SlideDeckOverlay } from './components/SlideDeckOverlay';

export const App: React.FC = () => {
  const [presentationOpen, setPresentationOpen] = useState(false);
  const { scrollYProgress } = useScroll();
  const smoothProgress = useSpring(scrollYProgress, {
    stiffness: 180,
    damping: 30,
    restDelta: 0.001,
  });

  const handleNavigateSection = (sectionId: string) => {
    const el = document.getElementById(sectionId);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      {/* Sticky Top Bar following strict 3-zone contract */}
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
        <div className="mx-auto flex h-16 max-w-[1280px] items-center justify-between gap-8 px-6">
          {/* Zone 1: Single text element Brand wordmark */}
          <a
            href="#overview"
            className="font-display text-lg font-bold tracking-tight text-slate-950 whitespace-nowrap shrink-0"
          >
            AIRDOX Lab
          </a>

          {/* Zone 2: 5 concise single-line nav links */}
          <nav
            aria-label="Hauptnavigation"
            className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex"
          >
            <a
              href="#overview"
              className="transition-colors hover:text-slate-950 whitespace-nowrap shrink-0"
            >
              Überblick
            </a>
            <a
              href="#models"
              className="transition-colors hover:text-slate-950 whitespace-nowrap shrink-0"
            >
              Modelle
            </a>
            <a
              href="#pairs"
              className="transition-colors hover:text-slate-950 whitespace-nowrap shrink-0"
            >
              Paare
            </a>
            <a
              href="#methodology"
              className="transition-colors hover:text-slate-950 whitespace-nowrap shrink-0"
            >
              Methodik
            </a>
            <a
              href="#roadmap"
              className="transition-colors hover:text-slate-950 whitespace-nowrap shrink-0"
            >
              Fortschritt
            </a>
          </nav>

          {/* Zone 3: 1 primary action */}
          <div className="flex items-center shrink-0">
            <button
              type="button"
              onClick={() => setPresentationOpen(true)}
              className="inline-flex items-center gap-2 rounded-lg bg-slate-950 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#1D4ED8] whitespace-nowrap shrink-0"
            >
              <Presentation className="h-3.5 w-3.5" aria-hidden="true" />
              Präsentationsmodus
            </button>
          </div>
        </div>

        {/* Reading Depth Progress Hairline */}
        <motion.div
          style={{ scaleX: smoothProgress, transformOrigin: '0% 50%' }}
          className="h-[2px] w-full bg-[#1D4ED8]"
        />
      </header>

      <main>
        <HeroOverviewSection
          data={AIRDOX_DATA}
          onStartPresentation={() => setPresentationOpen(true)}
          onNavigateSection={handleNavigateSection}
        />

        <div className="border-t border-slate-200 bg-white">
          <ModelLandscapeSection data={AIRDOX_DATA} />
        </div>

        <div className="border-t border-slate-200 bg-[#F8FAFC]">
          <PairsAndSimulatorSection data={AIRDOX_DATA} />
        </div>

        <div className="border-t border-slate-200 bg-white">
          <MethodologyCatalogSection data={AIRDOX_DATA} mode="full" />
        </div>

        <div className="border-t border-slate-200 bg-[#F8FAFC]">
          <BudgetCommunitySection data={AIRDOX_DATA} />
        </div>

        <div className="border-t border-slate-200 bg-white">
          <RoadmapGovernanceSection data={AIRDOX_DATA} />
        </div>
      </main>

      <footer className="border-t border-slate-200 bg-[#F8FAFC] py-10">
        <div className="mx-auto flex max-w-[1280px] flex-col items-start justify-between gap-4 px-6 text-xs text-slate-500 sm:flex-row sm:items-center">
          <p>
            AIRDOX AI Model Research &amp; Benchmark Lab · Datenstand 01.12.2026 · Schema v1.0.0 ·
            Keine erfundenen Messwerte
          </p>
          <button
            type="button"
            onClick={() => setPresentationOpen(true)}
            className="font-medium text-[#1D4ED8] hover:underline whitespace-nowrap shrink-0"
          >
            Als Vollbild-Folien präsentieren
          </button>
        </div>
      </footer>

      <SlideDeckOverlay
        data={AIRDOX_DATA}
        isOpen={presentationOpen}
        onClose={() => setPresentationOpen(false)}
      />
    </div>
  );
};

export default App;
