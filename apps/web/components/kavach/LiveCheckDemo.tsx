"use client";

import React, { useState } from "react";
import { Loader2, Send } from "lucide-react";
import { VerdictType } from "@/components/kavach/VerdictBadge";
import { WhatsAppReplyPreview } from "@/components/kavach/WhatsAppReplyPreview";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

interface SimResponse {
  check_id: string;
  verdict: VerdictType;
  checked: string[];
  not_checked: string[];
  reply: string;
  latency_ms: number;
  decided_by: string;
}

const PRESETS = [
  {
    label: "SEBI 3% daily returns",
    text: "SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis",
  },
  {
    label: "Digital arrest CBI threat",
    text: "CBI officer calling: digital arrest warrant issued in money laundering case, transfer Rs 25000",
  },
  {
    label: "Urgent KYC link",
    text: "Your SBI KYC expired today. Update at https://sbi-kyc-help.xyz/verify",
  },
  {
    label: "Family dinner (no money)",
    text: "Good morning Amma, family dinner on Sunday evening at 7pm.",
  },
];

export function LiveCheckDemo({ locale }: { locale: string }) {
  const [text, setText] = useState(PRESETS[0].text);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SimResponse | null>(null);

  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";

  async function runCheck(inputText?: string) {
    const query = (inputText ?? text).trim();
    if (!query) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch(`${apiBase}/simulate/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: query,
          reply_lang: locale === "ta" ? "ta" : "en",
        }),
      });
      if (!resp.ok) {
        throw new Error(`API returned ${resp.status}`);
      }
      const data = (await resp.json()) as SimResponse;
      setResult(data);
    } catch {
      setError("Could not reach the local Kavach API on port 8000.");
    } finally {
      setLoading(false);
    }
  }

  function extractAction(reply: string): string {
    const lines = reply.split("\n");
    const last = lines[lines.length - 1] || reply;
    return last.replace(/^(What to do now:|இப்போது செய்ய வேண்டியது:)\s*/i, "").trim();
  }

  return (
    <Card className="space-y-5">
      <div className="space-y-1">
        <span
          className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block"
          style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
        >
          Live Simulator · Rules Engine
        </span>
        <h2 className="text-2xl font-semibold" style={{ color: "var(--ink)" }}>
          Test a doubtful message right now
        </h2>
        <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
          Runs directly against your local FastAPI deterministic verdict engine (`POST /simulate/message`).
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {PRESETS.map((p) => (
          <button
            key={p.label}
            type="button"
            onClick={() => {
              setText(p.text);
              void runCheck(p.text);
            }}
            className="min-h-[40px] px-3 py-1.5 rounded-xl border text-xs font-semibold transition-colors"
            style={{
              backgroundColor: "var(--surface-subtle)",
              borderColor: "var(--border)",
              color: "var(--ink)",
            }}
          >
            {p.label}
          </button>
        ))}
      </div>

      <div className="space-y-3">
        <label htmlFor="kavach-sim-input" className="sr-only">
          Message to check
        </label>
        <textarea
          id="kavach-sim-input"
          rows={3}
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="w-full rounded-2xl border p-3.5 text-base resize-y"
          style={{
            backgroundColor: "var(--bg)",
            borderColor: "var(--border)",
            color: "var(--ink)",
          }}
        />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Button variant="primary" onClick={() => void runCheck()} disabled={loading}>
            {loading ? (
              <Loader2 size={18} className="animate-spin" aria-hidden="true" />
            ) : (
              <Send size={18} aria-hidden="true" />
            )}
            <span>{loading ? "Checking..." : "Check with Kavach"}</span>
          </Button>
          {result ? (
            <span className="text-xs font-semibold" style={{ color: "var(--ink-muted)" }}>
              Decided by: {result.decided_by} · {result.latency_ms} ms · ID: {result.check_id}
            </span>
          ) : null}
        </div>
      </div>

      {error ? (
        <p
          role="alert"
          className="text-sm font-semibold rounded-xl p-3 border"
          style={{
            backgroundColor: "var(--verdict-pause-bg)",
            borderColor: "var(--verdict-pause-border)",
            color: "var(--verdict-pause)",
          }}
        >
          {error}
        </p>
      ) : null}

      {result ? (
        <WhatsAppReplyPreview
          verdict={result.verdict}
          locale={locale}
          forwardedSnippet={text}
          checked={result.checked}
          notChecked={result.not_checked}
          action={extractAction(result.reply)}
        />
      ) : null}
    </Card>
  );
}
