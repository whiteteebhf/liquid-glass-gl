'use client';

import { useEffect, useRef } from 'react';
import createLiquidGlass, {
  type LiquidGlassInstance,
  type LiquidGlassMode,
  type LiquidGlassSource,
} from 'liquid-glass-gl';

const DEFAULT_ACCENT: [number, number, number] = [47 / 255, 95 / 255, 238 / 255];

export interface GlassTabItem {
  id: string;
  label: string;
  href?: string;
}

export interface LiquidGlassTabsProps {
  tabs: readonly GlassTabItem[];
  activeIndex: number;
  onSelect: (index: number) => void;
  source?: LiquidGlassSource | null;
  sourceRef?: React.RefObject<LiquidGlassSource | null>;
  mode?: LiquidGlassMode;
  transparent?: boolean;
  syncRect?: boolean;
  hoverSlide?: boolean;
  accent?: [number, number, number];
  className?: string;
}

/** StrictMode-safe React / Next.js wrapper for liquid-glass-gl. */
export function LiquidGlassTabs({
  tabs,
  activeIndex,
  onSelect,
  source,
  sourceRef,
  mode = 'dark',
  transparent = true,
  syncRect = true,
  hoverSlide = true,
  accent,
  className,
}: LiquidGlassTabsProps) {
  const navRef = useRef<HTMLElement>(null);
  const instRef = useRef<LiquidGlassInstance | null>(null);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;

  const tabIds = tabs.map((t) => `${t.id}:${t.href ? 'a' : 'b'}`).join('|');
  const tabLabels = tabs.map((t) => t.label).join('|');
  const activeSource = source ?? sourceRef?.current ?? null;

  useEffect(() => {
    const nav = navRef.current;
    if (!nav || !tabs.length) return;
    const glass = createLiquidGlass(nav, {
      source: activeSource,
      textLabels: true,
      mode,
      transparent,
      syncRect,
      hoverSlide,
      ...(accent !== undefined ? { accent } : {}),
      onSelect: (idx: number) => onSelectRef.current(idx),
    });
    nav.style.aspectRatio = `${glass.dimensions.width} / ${glass.dimensions.height}`;
    instRef.current = glass;
    let alive = true;
    document.fonts?.ready.then(() => {
      if (alive) glass.refreshAtlas();
    });
    return () => {
      alive = false;
      instRef.current = null;
      glass.destroy();
    };
  }, [tabIds, transparent, syncRect, hoverSlide]);

  useEffect(() => {
    instRef.current?.refreshAtlas();
  }, [tabLabels]);

  useEffect(() => {
    const g = instRef.current;
    if (!g) return;
    g.state.mode = mode;
    g.state.accent = accent ?? DEFAULT_ACCENT;
    if (activeSource !== g.state.source) g.setSource(activeSource, { mode });
    else g.wake();
  }, [mode, accent, activeSource]);

  useEffect(() => {
    const g = instRef.current;
    if (g && g.selected !== activeIndex) g.select(activeIndex, true);
  }, [activeIndex]);

  if (!tabs.length) return null;
  return (
    <nav
      ref={navRef}
      aria-label="Primary navigation"
      className={className}
      style={{ width: 'min(480px, 100%)' }}
    >
      {tabs.map((tab, i) =>
        tab.href ? (
          <a key={tab.id} href={tab.href} aria-current={i === activeIndex ? 'page' : undefined}>
            {tab.label}
          </a>
        ) : (
          <button key={tab.id} type="button" aria-current={i === activeIndex ? 'page' : undefined}>
            {tab.label}
          </button>
        ),
      )}
    </nav>
  );
}
