"use client";

import React, { useState } from "react";
import { AlertTriangle, Info, Loader2, RefreshCw, ShieldCheck } from "lucide-react";
import { ShareWithFamilyButton } from "@/components/kavach/ShareWithFamilyButton";
import { TtsListenButton } from "@/components/kavach/TtsListenButton";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { getApiBaseUrl } from "@/lib/api";
import { getMessages } from "@/lib/messages";

interface QuickCheckResult {
  verdict: VerdictType;
  reasons: string[];
  not_checked: string[];
  recommended_next_action: string;
  reply: string;
}

export function SeniorQuickCheck({ locale }: { locale: string }) {
  const t = getMessages(locale);
  const qc = t.quickCheck;
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [networkError, setNetworkError] = useState<string | null>(null);
  const [result, setResult] = useState<QuickCheckResult | null>(null);

  async function runCheck() {
    const trimmed = message.trim();
    if (!trimmed) {
      setValidationError(qc.emptyError);
      setNetworkError(null);
      setResult(null);
      return;
    }

    setLoading(true);
    setValidationError(null);
    setNetworkError(null);
    setResult(null);
    try {
      const base = getApiBaseUrl();
      const resp = await fetch(`${base}/check/text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: trimmed,
          input_type: "text",
          reply_lang: locale,
          llm_provider: "fake",
        }),
      });
      const data = (await resp.json().catch(() => ({}))) as Partial<QuickCheckResult> & { detail?: string };
      if (!resp.ok || !data.verdict) {
        throw new Error(String(data.detail || `Could not complete check (HTTP ${resp.status})`));
      }
      setResult({
        verdict: data.verdict as VerdictType,
        reasons: Array.isArray(data.reasons) ? data.reasons : [],
        not_checked: Array.isArray(data.not_checked) ? data.not_checked : [],
        recommended_next_action: String(data.recommended_next_action || t.verdict.pause),
        reply: String(data.reply || ""),
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : qc.errorHeading;
      // Show an explicit "couldn't check, try again" state — never fabricate a fake verdict
      setNetworkError(msg);
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    await runCheck();
  }

  const resultTone = result
    ? result.verdict === "NO_MONEY_OR_DATA_REQUEST"
      ? "calm"
      : result.verdict === "PROCEED_AFTER_NAMED_CHECK"
        ? "check"
        : "warning"
    : null;

  const resultCardStyle: React.CSSProperties | undefined =
    resultTone === "calm"
      ? { borderColor: "var(--verdict-none)", backgroundColor: "var(--verdict-none-bg)" }
      : resultTone === "check"
        ? { borderColor: "var(--verdict-check)", backgroundColor: "var(--verdict-check-bg)" }
        : result?.verdict === "STOP"
          ? { borderColor: "var(--verdict-stop)", backgroundColor: "var(--verdict-stop-bg)" }
          : undefined;

  return (
    <Card className="p-6 sm:p-8 space-y-6 border-2 border-brand">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="space-y-2">
          <label htmlFor="senior-message-input" className="block text-xl font-bold text-ink">
            {qc.label}
          </label>
          <p className="text-base text-ink-muted">{qc.helper}</p>
        </div>

        <textarea
          id="senior-message-input"
          rows={5}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder={qc.placeholder}
          className="w-full rounded-2xl border-2 border-edge bg-canvas p-4 text-lg text-ink leading-relaxed"
        />

        {validationError ? (
          <p role="alert" className="text-base font-semibold flex items-center gap-2" style={{ color: "var(--verdict-pause)" }}>
            <AlertTriangle size={20} aria-hidden="true" />
            <span>{validationError}</span>
          </p>
        ) : null}

        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" variant="primary" disabled={loading} className="min-h-[56px] px-8 text-lg">
            {loading ? <Loader2 size={20} className="animate-spin" aria-hidden="true" /> : <ShieldCheck size={20} aria-hidden="true" />}
            <span>{loading ? qc.checkingBtn : qc.checkBtn}</span>
          </Button>
          {message ? (
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                setMessage("");
                setResult(null);
                setValidationError(null);
                setNetworkError(null);
              }}
              className="min-h-[56px] px-6 text-base"
            >
              {qc.clearBtn}
            </Button>
          ) : null}
        </div>
      </form>

      {networkError ? (
        <div
          role="alert"
          data-testid="check-error-state"
          className="rounded-2xl border-2 border-edge bg-surface-subtle p-5 sm:p-6 space-y-3"
        >
          <div className="flex items-start gap-3">
            <AlertTriangle size={22} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-pause)" }} aria-hidden="true" />
            <div className="space-y-1">
              <h3 className="text-lg font-bold text-ink">{qc.errorHeading}</h3>
              <p className="text-base text-ink-muted">{qc.errorReminder}</p>
              <p className="text-xs text-ink-muted">{networkError}</p>
            </div>
          </div>
          <div>
            <Button
              type="button"
              variant="secondary"
              onClick={() => void runCheck()}
              disabled={loading}
              className="min-h-[48px]"
            >
              <RefreshCw size={16} aria-hidden="true" />
              <span>{qc.tryAgainBtn}</span>
            </Button>
          </div>
        </div>
      ) : null}

      {result && resultTone ? (
        <div
          aria-live="polite"
          data-result-tone={resultTone}
          className="rounded-2xl border-2 border-edge bg-surface-subtle p-5 sm:p-6 space-y-5"
          style={resultCardStyle}
        >
          <div className="flex flex-wrap items-center justify-between gap-3">
            <VerdictBadge verdict={result.verdict} locale={locale} />
            <TtsListenButton text={result.reply || result.recommended_next_action} lang={locale} />
          </div>

          {resultTone === "calm" ? (
            <div className="rounded-xl border border-edge bg-surface p-4 flex items-start gap-3">
              <Info size={22} className="shrink-0 mt-0.5 text-ink-muted" aria-hidden="true" />
              <div className="space-y-1">
                <h3 className="text-lg font-bold text-ink">{qc.calmHeading}</h3>
                <p className="text-base text-ink-muted">{qc.calmDisclaimer}</p>
              </div>
            </div>
          ) : null}

          {resultTone === "check" && result.not_checked.length > 0 ? (
            <div className="rounded-xl border border-edge bg-surface p-4 space-y-2">
              <h3 className="text-lg font-bold text-ink">{qc.checkVerifyTitle}</h3>
              <ul className="list-disc pl-6 space-y-1 text-base text-ink">
                {result.not_checked.map((item, i) => (
                  <li key={`${item}-${i}`}>{item}</li>
                ))}
              </ul>
            </div>
          ) : null}

          {resultTone !== "calm" && result.reasons.length > 0 ? (
            <div className="space-y-2">
              <h3 className="text-lg font-bold text-ink">{qc.whyTitle}</h3>
              <ul className="list-disc pl-6 space-y-1.5 text-base text-ink">
                {result.reasons.slice(0, 4).map((r, i) => (
                  <li key={`${r}-${i}`}>{r}</li>
                ))}
              </ul>
            </div>
          ) : null}

          <div className="rounded-xl border border-edge bg-surface p-4 space-y-1">
            <h3 className="text-base font-bold text-ink">{qc.nextStepTitle}</h3>
            <p className="text-base text-ink">{result.recommended_next_action}</p>
          </div>

          <ShareWithFamilyButton
            verdict={result.verdict}
            locale={locale}
            reasons={result.reasons}
            nextStep={result.recommended_next_action}
          />
        </div>
      ) : null}
    </Card>
  );
}
