"use client";

import React, { useState } from "react";
import { ChevronDown, ChevronUp, Cpu, Loader2, Send } from "lucide-react";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { WhatsAppReplyPreview } from "@/components/kavach/WhatsAppReplyPreview";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

interface DemoResult {
  command?: string;
  check_id?: string;
  verdict?: VerdictType;
  scam_type?: string | null;
  checked?: string[];
  not_checked?: string[];
  reply: string;
  entities?: { kind: string; value_redacted: string }[];
  checks?: { name: string; status: string; source: string }[];
  models_used?: Record<string, string>;
  stage_timings_ms?: Record<string, number>;
  fallback_used?: boolean;
  judge?: { checked: boolean; violation: boolean; reason: string };
  guardian_alert_id?: string | null;
  latency_ms?: number;
  decided_by?: string;
}

const DEMO_CASES = [
  { label: "TA: SEBI 3% daily", lang: "ta", text: "SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis" },
  { label: "HI: KYC SMS link", lang: "hi", text: "आपका SBI खाता बंद हो जाएगा, केवाईसी अपडेट करें https://sbi-kyc-help.xyz/verify" },
  { label: "TE: Digital arrest", lang: "te", text: "డిజిటల్ అరెస్ట్ వారెంట్ సీబీఐ కేసు వెంటనే రూ.50000 పంపండి officer@ybl" },
  { label: "ML: Job reg fee", lang: "ml", text: "ജോലി രജിസ്ട്രേഷൻ ഫീസ് രൂ.2000 ഉടൻ അയയ്ക്കുക hr.desk@okaxis" },
  { label: "EN: Benign reminder", lang: "en", text: "Good morning, electricity bill reading is scheduled tomorrow morning. No link or payment needed." },
  { label: "EN: @valid broker", lang: "en", text: "SEBI registered broker invoice payment to acme.broking@validhdfc" },
];

const QUICK_COMMANDS = ["PAID ₹20,000", "SHARE", "GUARDIAN ADD +919000000010", "ALERTS ON", "LANG TA", "HELP"];

export default function DemoSimulatorPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = React.use(params);
  const [text, setText] = useState(DEMO_CASES[0].text);
  const [replyLang, setReplyLang] = useState(locale || "ta");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DemoResult | null>(null);
  const [showHood, setShowHood] = useState(true);

  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";

  async function sendToSim(customText?: string, customLang?: string) {
    const payloadText = (customText ?? text).trim();
    if (!payloadText) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch(`${apiBase}/sim/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: payloadText,
          reply_lang: customLang ?? replyLang,
          sender_phone: "+919000000001",
        }),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = (await resp.json()) as DemoResult;
      setResult(data);
    } catch {
      setError("Local Kavach API is not reachable at http://127.0.0.1:8000.");
    } finally {
      setLoading(false);
    }
  }

  function extractAction(reply: string): string {
    const lines = reply.split("\n");
    return (lines[lines.length - 1] || reply).replace(/^[^:]+:\s*/, "").trim();
  }

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <span
          className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block"
          style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
        >
          Primary Judge Demo Surface · Live FastAPI
        </span>
        <h1 className="text-3xl font-semibold">Kavach WhatsApp Simulator</h1>
        <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
          Test all 5 Indian languages, WhatsApp commands, and inspect deterministic checks + LLM safety telemetry under the hood.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: Input + Quick Demo Artefacts */}
        <Card className="lg:col-span-6 space-y-4">
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
              6 Seeded Demo Artefacts (Synthetic)
            </p>
            <div className="flex flex-wrap gap-2">
              {DEMO_CASES.map((c) => (
                <button
                  key={c.label}
                  type="button"
                  onClick={() => {
                    setText(c.text);
                    setReplyLang(c.lang);
                    void sendToSim(c.text, c.lang);
                  }}
                  className="min-h-[40px] px-3 py-1.5 rounded-xl border text-xs font-semibold"
                  style={{
                    backgroundColor: "var(--surface-subtle)",
                    borderColor: "var(--border)",
                    color: "var(--ink)",
                  }}
                >
                  {c.label}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
              Quick WhatsApp Commands
            </p>
            <div className="flex flex-wrap gap-1.5">
              {QUICK_COMMANDS.map((cmd) => (
                <button
                  key={cmd}
                  type="button"
                  onClick={() => {
                    setText(cmd);
                    void sendToSim(cmd);
                  }}
                  className="min-h-[36px] px-2.5 py-1 rounded-lg border text-xs font-mono font-semibold"
                  style={{
                    backgroundColor: "var(--brand-tint)",
                    borderColor: "var(--border)",
                    color: "var(--brand)",
                  }}
                >
                  {cmd}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <label htmlFor="demo-msg" className="text-sm font-semibold block">
              Forwarded message or command
            </label>
            <textarea
              id="demo-msg"
              rows={3}
              value={text}
              onChange={(e) => setText(e.target.value)}
              className="w-full rounded-2xl border p-3 text-base"
              style={{ backgroundColor: "var(--bg)", borderColor: "var(--border)", color: "var(--ink)" }}
            />
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <select
              aria-label="Reply language"
              value={replyLang}
              onChange={(e) => setReplyLang(e.target.value)}
              className="min-h-[48px] px-3 rounded-xl border text-sm font-semibold"
              style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--ink)" }}
            >
              <option value="ta">தமிழ் (TA)</option>
              <option value="en">English (EN)</option>
              <option value="hi">हिन्दी (HI)</option>
              <option value="te">తెలుగు (TE)</option>
              <option value="ml">മലയാളം (ML)</option>
            </select>
            <Button variant="primary" onClick={() => void sendToSim()} disabled={loading}>
              {loading ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
              <span>{loading ? "Checking..." : "Send to Kavach"}</span>
            </Button>
          </div>

          {error ? (
            <p className="text-sm font-semibold" style={{ color: "var(--verdict-pause)" }}>
              {error}
            </p>
          ) : null}
        </Card>

        {/* Right: WhatsApp Bubble + Under the Hood Panel */}
        <div className="lg:col-span-6 space-y-4">
          {result?.verdict ? (
            <WhatsAppReplyPreview
              verdict={result.verdict}
              locale={replyLang}
              forwardedSnippet={text}
              checked={result.checked ?? []}
              notChecked={result.not_checked ?? []}
              action={extractAction(result.reply)}
            />
          ) : result ? (
            <Card className="space-y-2">
              <span className="text-xs font-semibold uppercase" style={{ color: "var(--brand)" }}>
                Command Response: {result.command}
              </span>
              <pre className="text-sm whitespace-pre-wrap font-sans" style={{ color: "var(--ink)" }}>
                {result.reply}
              </pre>
            </Card>
          ) : (
            <WhatsAppReplyPreview
              verdict="STOP"
              locale={replyLang}
              forwardedSnippet={DEMO_CASES[0].text}
              checked={["sebi_valid_handle: failed", "scam_rule:guaranteed_returns: failed"]}
              notChecked={["SEBI Check (https://siportal.sebi.gov.in/intermediary/sebi-check)"]}
              action="Tap any demo artefact or Send to Kavach to run a live check."
            />
          )}

          {/* Collapsible Under-the-Hood Judge Panel */}
          {result && result.verdict ? (
            <Card className="space-y-3">
              <button
                type="button"
                onClick={() => setShowHood(!showHood)}
                className="w-full flex items-center justify-between font-semibold text-sm min-h-[44px]"
              >
                <span className="inline-flex items-center gap-2">
                  <Cpu size={18} aria-hidden="true" style={{ color: "var(--brand)" }} />
                  Under the Hood (Judges&apos; Telemetry)
                </span>
                {showHood ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
              </button>

              {showHood ? (
                <div className="space-y-3 text-xs border-t pt-3" style={{ borderColor: "var(--border)" }}>
                  <div className="flex flex-wrap gap-2 items-center">
                    <VerdictBadge verdict={result.verdict} locale={replyLang} size="sm" />
                    <span className="font-mono">decided_by={result.decided_by}</span>
                    <span className="font-mono">fallback={String(result.fallback_used)}</span>
                    <span className="font-mono">total={result.latency_ms}ms</span>
                  </div>

                  {result.entities && result.entities.length > 0 ? (
                    <div>
                      <p className="font-semibold mb-1">Extracted Entities (Redacted):</p>
                      <div className="flex flex-wrap gap-1.5">
                        {result.entities.map((e, i) => (
                          <span
                            key={`${e.kind}-${i}`}
                            className="px-2 py-0.5 rounded border font-mono"
                            style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}
                          >
                            {e.kind}: {e.value_redacted}
                          </span>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  {result.checks ? (
                    <div>
                      <p className="font-semibold mb-1">Deterministic Checks:</p>
                      <ul className="space-y-1 font-mono">
                        {result.checks.map((c, idx) => (
                          <li key={`${c.name}-${idx}`}>
                            [{c.status.toUpperCase()}] {c.name} — {c.source}
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}

                  {result.stage_timings_ms ? (
                    <div>
                      <p className="font-semibold mb-1">Per-Stage Latency (ms):</p>
                      <p className="font-mono" style={{ color: "var(--ink-muted)" }}>
                        {Object.entries(result.stage_timings_ms)
                          .map(([k, v]) => `${k}=${v}ms`)
                          .join(" · ")}
                      </p>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </Card>
          ) : null}
        </div>
      </div>
    </div>
  );
}
