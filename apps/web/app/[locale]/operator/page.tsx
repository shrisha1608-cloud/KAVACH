"use client";

import React, { useState } from "react";
import { Clock, CheckCircle2, AlertTriangle } from "lucide-react";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { findBannedWords } from "@/lib/banned-words";

interface QueueItem {
  id: string;
  lang: string;
  inputType: string;
  ageMin: number;
  suggested: VerdictType;
  snippet: string;
  entities: string[];
  status: "pending" | "approved" | "overridden";
}

const INITIAL_QUEUE: QueueItem[] = [
  {
    id: "chk_demo01",
    lang: "ta",
    inputType: "image",
    ageMin: 2,
    suggested: "STOP",
    snippet: "SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis",
    entities: ["upi: tr***@okaxis", "regulator: SEBI", "return_claim: 3% daily"],
    status: "pending",
  },
  {
    id: "chk_demo02",
    lang: "hi",
    inputType: "link",
    ageMin: 4,
    suggested: "STOP",
    snippet: "आपका SBI खाता बंद हो जाएगा, केवाईसी अपडेट करें https://sbi-kyc-help.xyz/verify",
    entities: ["domain: sbi-kyc-help.xyz", "regulator: SBI"],
    status: "pending",
  },
  {
    id: "chk_demo03",
    lang: "en",
    inputType: "text",
    ageMin: 6,
    suggested: "PAUSE",
    snippet: "Urgently send ₹2,500 within 10 minutes to unknown.vendor@ybl",
    entities: ["upi: un***@ybl", "deadline: urgently"],
    status: "pending",
  },
];

export default function OperatorConsolePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = React.use(params);
  const [queue, setQueue] = useState<QueueItem[]>(INITIAL_QUEUE);
  const [selectedId, setSelectedId] = useState<string>(INITIAL_QUEUE[0].id);
  const [overrideReason, setOverrideReason] = useState("");
  const [draftReply, setDraftReply] = useState(
    "Verdict: Stop: do not pay. Do not share an OTP or install any app."
  );

  const selected = queue.find((q) => q.id === selectedId) ?? queue[0];
  const bannedHits = findBannedWords(draftReply, selected.lang);

  function markStatus(newStatus: "approved" | "overridden") {
    if (newStatus === "overridden" && !overrideReason.trim()) return;
    setQueue((prev) => prev.map((q) => (q.id === selected.id ? { ...q, status: newStatus } : q)));
    setOverrideReason("");
  }

  return (
    <div className="space-y-6">
      <div>
        <span
          className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block"
          style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
        >
          Wizard-of-Oz Pilot Console · Synthetic Queue
        </span>
        <h1 className="text-3xl font-semibold mt-1">Operator Review Queue</h1>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Pane 1: Queue */}
        <div className="lg:col-span-4 space-y-2.5">
          {queue.map((item) => {
            const slaColor =
              item.ageMin < 3 ? "#15803D" : item.ageMin <= 5 ? "#B26A00" : "#C62828";
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setSelectedId(item.id)}
                className="w-full text-left rounded-2xl border p-4 space-y-2 transition-colors"
                style={{
                  backgroundColor: item.id === selected.id ? "var(--brand-tint)" : "var(--surface)",
                  borderColor: item.id === selected.id ? "var(--brand)" : "var(--border)",
                }}
              >
                <div className="flex items-center justify-between text-xs font-semibold">
                  <span className="font-mono">{item.id} · {item.lang.toUpperCase()}</span>
                  <span className="inline-flex items-center gap-1" style={{ color: slaColor }}>
                    <Clock size={13} aria-hidden="true" />
                    {item.ageMin}m SLA
                  </span>
                </div>
                <VerdictBadge verdict={item.suggested} locale={locale} size="sm" />
                <p className="text-xs font-semibold uppercase" style={{ color: "var(--ink-muted)" }}>
                  Status: {item.status}
                </p>
              </button>
            );
          })}
        </div>

        {/* Pane 2 + 3: Evidence & Composer */}
        <Card className="lg:col-span-8 space-y-5">
          <div className="space-y-2">
            <h2 className="text-lg font-semibold">Evidence ({selected.id})</h2>
            <p
              className="rounded-xl border p-3 text-sm"
              style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
            >
              {selected.snippet}
            </p>
            <div className="flex flex-wrap gap-1.5">
              {selected.entities.map((e) => (
                <span
                  key={e}
                  className="text-xs font-mono px-2.5 py-1 rounded-lg border"
                  style={{ borderColor: "var(--border)" }}
                >
                  {e}
                </span>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <label htmlFor="op-reply" className="text-sm font-semibold block">
              Reply Preview (Live Banned-Word Checker)
            </label>
            <textarea
              id="op-reply"
              rows={3}
              value={draftReply}
              onChange={(e) => setDraftReply(e.target.value)}
              className="w-full rounded-xl border p-3 text-sm"
              style={{ backgroundColor: "var(--bg)", borderColor: "var(--border)", color: "var(--ink)" }}
            />
            {bannedHits.length > 0 ? (
              <p className="text-xs font-semibold flex items-center gap-1.5" style={{ color: "var(--verdict-stop)" }}>
                <AlertTriangle size={15} />
                Blocked banned word detected: {bannedHits.join(", ")}
              </p>
            ) : (
              <p className="text-xs font-semibold flex items-center gap-1.5" style={{ color: "var(--verdict-check)" }}>
                <CheckCircle2 size={15} />
                Zero banned words detected
              </p>
            )}
          </div>

          <div className="space-y-2">
            <label htmlFor="op-reason" className="text-sm font-semibold block">
              Override reason (required only if overriding engine verdict)
            </label>
            <input
              id="op-reason"
              type="text"
              value={overrideReason}
              onChange={(e) => setOverrideReason(e.target.value)}
              placeholder="Explain why the rule verdict was overridden..."
              className="w-full min-h-[44px] rounded-xl border px-3 text-sm"
              style={{ backgroundColor: "var(--bg)", borderColor: "var(--border)", color: "var(--ink)" }}
            />
          </div>

          <div className="flex flex-wrap gap-3">
            <Button
              variant="primary"
              disabled={bannedHits.length > 0}
              onClick={() => markStatus("approved")}
            >
              Approve &amp; Send
            </Button>
            <Button
              variant="secondary"
              disabled={bannedHits.length > 0 || !overrideReason.trim()}
              onClick={() => markStatus("overridden")}
            >
              Override Verdict
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
}
