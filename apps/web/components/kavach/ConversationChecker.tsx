"use client";

import React, { useState } from "react";
import { AlertTriangle, Loader2, MessageSquareText, Plus, Trash2 } from "lucide-react";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import {
  ConversationAnalysisResponse,
  ConversationTurnInput,
  checkConversation,
} from "@/lib/api";
import { getMessages } from "@/lib/messages";

export function ConversationChecker({ locale }: { locale: string }) {
  const t = getMessages(locale);
  const [turns, setTurns] = useState<ConversationTurnInput[]>([
    { sender: "contact", text: "" },
    { sender: "contact", text: "" },
  ]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<ConversationAnalysisResponse | null>(null);

  function updateTurn(index: number, patch: Partial<ConversationTurnInput>) {
    setTurns((prev) => prev.map((item, idx) => (idx === index ? { ...item, ...patch } : item)));
  }

  function addTurn() {
    setTurns((prev) => [...prev, { sender: "contact", text: "" }]);
  }

  function removeTurn(index: number) {
    setTurns((prev) => (prev.length <= 1 ? prev : prev.filter((_, idx) => idx !== index)));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const cleaned = turns
      .map((item) => ({ sender: item.sender, text: item.text.trim() }))
      .filter((item) => item.text.length > 0);

    if (cleaned.length === 0) {
      setErrorMsg(t.conversation.emptyError);
      setResult(null);
      return;
    }

    setLoading(true);
    setErrorMsg(null);
    setResult(null);
    try {
      const data = await checkConversation(cleaned, locale);
      setResult(data);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Conversation check could not be completed.";
      setErrorMsg(msg);
      // Fail-safe PAUSE on error (never imply anything is fine)
      setResult({
        verdict: "PAUSE",
        multi_stage_social_engineering: false,
        stages_detected: [],
        contradictions: [],
        reasons: [`Could not complete conversation check (${msg}). Pause and verify independently or call 1930.`],
        turn_verdicts: [],
        recommended_next_action: t.verdict.pause,
        reply: t.verdict.pause,
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="space-y-4 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 font-semibold text-base">
          <MessageSquareText size={18} className="text-brand" aria-hidden="true" />
          <span>{t.conversation.title}</span>
        </div>
        <Button type="button" variant="secondary" onClick={addTurn} disabled={loading}>
          <Plus size={14} />
          <span>{t.conversation.addTurn}</span>
        </Button>
      </div>

      <p className="text-xs text-ink-muted">{t.conversation.subtitle}</p>

      <form onSubmit={handleSubmit} className="space-y-3">
        {turns.map((turn, idx) => (
          <div key={idx} className="flex flex-col sm:flex-row gap-2 items-start">
            <select
              aria-label={`Turn ${idx + 1} sender`}
              value={turn.sender}
              onChange={(e) => updateTurn(idx, { sender: e.target.value as "contact" | "user" })}
              className="min-h-[42px] px-2.5 rounded-xl border text-xs font-semibold"
              style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--ink)" }}
            >
              <option value="contact">{t.conversation.sender}</option>
              <option value="user">{t.conversation.user}</option>
            </select>
            <input
              aria-label={`Turn ${idx + 1} message`}
              type="text"
              value={turn.text}
              onChange={(e) => updateTurn(idx, { text: e.target.value })}
              placeholder={`Turn ${idx + 1} message text...`}
              className="flex-1 w-full min-h-[42px] px-3 rounded-xl border text-sm"
              style={{ backgroundColor: "var(--bg)", borderColor: "var(--border)", color: "var(--ink)" }}
            />
            {turns.length > 1 ? (
              <button
                type="button"
                aria-label={`Remove turn ${idx + 1}`}
                onClick={() => removeTurn(idx)}
                className="min-h-[42px] px-2.5 rounded-xl border text-xs"
                style={{ borderColor: "var(--border)", color: "var(--ink-muted)" }}
              >
                <Trash2 size={14} />
              </button>
            ) : null}
          </div>
        ))}

        {errorMsg ? (
          <p role="alert" className="text-xs font-semibold flex items-center gap-1.5" style={{ color: "var(--verdict-pause)" }}>
            <AlertTriangle size={14} aria-hidden="true" />
            <span>{errorMsg}</span>
          </p>
        ) : null}

        <Button type="submit" variant="primary" disabled={loading}>
          {loading ? <Loader2 size={16} className="animate-spin" /> : <MessageSquareText size={16} />}
          <span>{loading ? t.conversation.analysing : t.conversation.analyse}</span>
        </Button>
      </form>

      {result ? (
        <div className="rounded-2xl border p-4 space-y-3" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}>
          <VerdictBadge verdict={result.verdict as VerdictType} locale={locale} />
          {result.stages_detected.length > 0 ? (
            <div className="text-xs space-y-1">
              <p className="font-semibold">{t.conversation.stagesLabel}</p>
              <p className="font-mono text-ink-muted">{result.stages_detected.join(" · ")}</p>
            </div>
          ) : null}
          {result.contradictions.length > 0 ? (
            <div className="text-xs space-y-1">
              <p className="font-semibold">{t.conversation.contradictionsLabel}</p>
              {result.contradictions.map((c, i) => (
                <p key={`${c.kind}-${i}`}>
                  <span className="font-mono font-semibold">{c.kind}</span>: {c.description}
                </p>
              ))}
            </div>
          ) : null}
          {result.reasons.length > 0 ? (
            <ul className="list-disc pl-5 text-xs space-y-1">
              {result.reasons.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          ) : null}
          <p className="text-xs font-semibold">{result.recommended_next_action}</p>
        </div>
      ) : null}
    </Card>
  );
}
