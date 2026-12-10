"use client";

import React from "react";

export interface AnnotatedSpan {
  text: string;
  start: number;
  end: number;
  label: string;
  source_kind: string;
  meaning: string;
  related_check: string;
  verification_status: string;
}

function underlineClass(sp: AnnotatedSpan): string {
  if (sp.verification_status === "not_verified") {
    return "decoration-verdict-stop bg-verdict-stop-bg text-verdict-stop";
  }
  if (sp.source_kind === "model_inference") {
    return "decoration-brand bg-brand-tint text-brand";
  }
  if (sp.verification_status === "verified") {
    return "decoration-verdict-check bg-verdict-check-bg text-verdict-check";
  }
  return "decoration-verdict-pause bg-verdict-pause-bg text-verdict-pause";
}

export function AnnotatedMessage({
  text,
  spans,
  selectedSpan,
  onSelectSpan,
}: {
  text: string;
  spans: AnnotatedSpan[];
  selectedSpan: AnnotatedSpan | null;
  onSelectSpan: (sp: AnnotatedSpan) => void;
}) {
  if (!spans.length) {
    return <p className="text-sm leading-relaxed text-ink">{text}</p>;
  }

  const ordered = [...spans].sort((a, b) => a.start - b.start);
  const nodes: React.ReactNode[] = [];
  let cursor = 0;

  for (let i = 0; i < ordered.length; i++) {
    const sp = ordered[i];
    if (sp.start < cursor || sp.start < 0 || sp.end > text.length) continue;
    if (sp.start > cursor) {
      nodes.push(<span key={`t-${i}`}>{text.slice(cursor, sp.start)}</span>);
    }
    const isActive = selectedSpan?.start === sp.start && selectedSpan?.end === sp.end;
    const tooltip = `${sp.related_check} · ${sp.source_kind} (${sp.verification_status})`;
    nodes.push(
      <button
        key={`s-${i}`}
        type="button"
        title={tooltip}
        onClick={() => onSelectSpan(sp)}
        className={`inline px-1.5 py-0.5 mx-0.5 rounded font-semibold underline decoration-2 underline-offset-4 ${underlineClass(sp)} ${isActive ? "ring-2 ring-brand" : ""}`}
      >
        {text.slice(sp.start, sp.end)}
      </button>
    );
    cursor = sp.end;
  }

  if (cursor < text.length) {
    nodes.push(<span key="t-end">{text.slice(cursor)}</span>);
  }

  return (
    <div className="space-y-2">
      <p className="text-sm leading-loose text-ink">{nodes}</p>
      <div className="flex flex-wrap gap-2 text-[11px] text-ink-muted">
        <span className="inline-flex items-center gap-1">
          <span className="w-2.5 h-2.5 rounded-full bg-verdict-stop inline-block" /> Failed check
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="w-2.5 h-2.5 rounded-full bg-brand inline-block" /> Model inference
        </span>
        <span className="inline-flex items-center gap-1">
          <span className="w-2.5 h-2.5 rounded-full bg-verdict-check inline-block" /> Passed check
        </span>
      </div>
    </div>
  );
}
