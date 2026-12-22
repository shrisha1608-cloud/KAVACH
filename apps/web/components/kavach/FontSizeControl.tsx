"use client";

import React, { useEffect, useState } from "react";
import { getMessages } from "@/lib/messages";

const STORAGE_KEY = "kavach_font_size_px";
const DEFAULT_PX = 18;
const MIN_PX = 16;
const MAX_PX = 24;
const STEP_PX = 2;

export function FontSizeControl({ locale = "en" }: { locale?: string }) {
  const t = getMessages(locale);
  const fz = t.fontSize;
  const [fontSize, setFontSize] = useState<number>(DEFAULT_PX);

  useEffect(() => {
    try {
      const saved = Number(window.localStorage.getItem(STORAGE_KEY));
      if (Number.isFinite(saved) && saved >= MIN_PX && saved <= MAX_PX) {
        setFontSize(saved);
        document.documentElement.style.fontSize = `${saved}px`;
      }
    } catch {
      // Ignore storage errors in restricted browser modes
    }
  }, []);

  function applySize(next: number) {
    const clamped = Math.max(MIN_PX, Math.min(MAX_PX, next));
    setFontSize(clamped);
    document.documentElement.style.fontSize = `${clamped}px`;
    try {
      window.localStorage.setItem(STORAGE_KEY, String(clamped));
    } catch {
      // Ignore storage errors
    }
  }

  return (
    <div
      className="inline-flex items-center gap-1 rounded-control border border-edge bg-surface-subtle p-1"
      role="group"
      aria-label={fz.groupAria}
    >
      <button
        type="button"
        onClick={() => applySize(fontSize - STEP_PX)}
        disabled={fontSize <= MIN_PX}
        aria-label={fz.decreaseAria}
        title={fz.decreaseAria}
        className="min-h-[44px] min-w-[44px] px-2 rounded-control text-sm font-bold text-ink hover:bg-surface disabled:opacity-40"
      >
        A-
      </button>
      <button
        type="button"
        onClick={() => applySize(DEFAULT_PX)}
        aria-label={fz.resetAria}
        title={`${fz.statusPrefix}: ${fontSize}px`}
        className="min-h-[44px] min-w-[44px] px-2 rounded-control text-sm font-bold text-ink hover:bg-surface"
      >
        A
      </button>
      <button
        type="button"
        onClick={() => applySize(fontSize + STEP_PX)}
        disabled={fontSize >= MAX_PX}
        aria-label={fz.increaseAria}
        title={fz.increaseAria}
        className="min-h-[44px] min-w-[44px] px-2 rounded-control text-sm font-bold text-ink hover:bg-surface disabled:opacity-40"
      >
        A+
      </button>
      <span className="sr-only" role="status" aria-live="polite">
        {fz.statusPrefix} {fontSize} pixels
      </span>
    </div>
  );
}
