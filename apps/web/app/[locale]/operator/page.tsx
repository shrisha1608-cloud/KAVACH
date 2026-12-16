"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, LogOut, RefreshCw } from "lucide-react";
import { OtpLoginCard } from "@/components/kavach/OtpLoginCard";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { KavachSession, authFetch, getStoredSession, logoutSession } from "@/lib/auth";
import { findBannedWords } from "@/lib/banned-words";

interface ApiQueueItem {
  check_id: string;
  received_at: string;
  input_type: string;
  language: string;
  suggested_verdict: VerdictType;
  scam_type: string | null;
  entities: Array<{ kind: string; value_redacted: string }>;
  reply_preview: string;
  reviewed: boolean;
  final_verdict?: string;
}

export default function OperatorConsolePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = React.use(params);
  const [session, setSession] = useState<KavachSession | null>(null);
  const [queue, setQueue] = useState<ApiQueueItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [overrideVerdict, setOverrideVerdict] = useState<VerdictType>("PAUSE");
  const [overrideReason, setOverrideReason] = useState("");
  const [draftReply, setDraftReply] = useState("");
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    setSession(getStoredSession());
  }, []);

  const loadQueue = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await authFetch<{ count: number; items: ApiQueueItem[] }>("/operator/queue");
      const items = res.items || [];
      setQueue(items);
      if (items.length > 0) {
        setSelectedId((prev) => prev ?? items[0].check_id);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to load operator queue (operator/admin role required).");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (session) {
      void loadQueue();
    }
  }, [session, loadQueue]);

  const selected = queue.find((q) => q.check_id === selectedId) ?? queue[0] ?? null;

  useEffect(() => {
    if (selected) {
      setDraftReply(selected.reply_preview || "");
      setOverrideVerdict(selected.suggested_verdict);
    }
  }, [selected]);

  const bannedHits = selected ? findBannedWords(draftReply, selected.language) : [];

  async function submitReview(finalVerdict: VerdictType, notes: string) {
    if (!selected) return;
    setErrorMsg(null);
    setNotice(null);
    try {
      await authFetch(`/operator/checks/${selected.check_id}/review`, {
        method: "POST",
        body: JSON.stringify({ final_verdict: finalVerdict, notes }),
      });
      setOverrideReason("");
      setNotice(`Recorded review for ${selected.check_id} (${finalVerdict}).`);
      await loadQueue();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not submit review.");
    }
  }

  async function handleLogout() {
    await logoutSession();
    setSession(null);
    setQueue([]);
  }

  if (!session) {
    return (
      <OtpLoginCard
        title="Operator Review Queue"
        subtitle="Sign in with an allowlisted operator or admin phone number via OTP to review checks."
        onAuthenticated={setSession}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block bg-brand-tint text-brand">
            Operator Console · Live API ({session.role})
          </span>
          <h1 className="text-3xl font-semibold mt-1">Operator Review Queue ({queue.length})</h1>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => void loadQueue()} disabled={loading}>
            <RefreshCw size={15} />
            <span>{loading ? "Refreshing..." : "Refresh"}</span>
          </Button>
          <Button variant="secondary" onClick={() => void handleLogout()}>
            <LogOut size={15} />
            <span>Sign Out</span>
          </Button>
        </div>
      </div>

      {errorMsg ? (
        <Card className="p-4 border-verdict-stop text-sm text-verdict-stop">
          <p role="alert">{errorMsg}</p>
        </Card>
      ) : null}
      {notice ? <Card className="p-3 text-sm text-ink">{notice}</Card> : null}

      {queue.length === 0 ? (
        <Card className="p-6 text-sm text-ink-muted">No checks in the operator queue yet.</Card>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          <div className="lg:col-span-4 space-y-2.5">
            {queue.map((item) => (
              <button
                key={item.check_id}
                type="button"
                onClick={() => setSelectedId(item.check_id)}
                className="w-full text-left rounded-2xl border p-4 space-y-2 transition-colors"
                style={{
                  backgroundColor: item.check_id === selected?.check_id ? "var(--brand-tint)" : "var(--surface)",
                  borderColor: item.check_id === selected?.check_id ? "var(--brand)" : "var(--border)",
                }}
              >
                <div className="flex items-center justify-between text-xs font-semibold">
                  <span className="font-mono">
                    {item.check_id} · {item.language.toUpperCase()}
                  </span>
                  <span className="text-ink-muted">{item.input_type}</span>
                </div>
                <VerdictBadge verdict={item.suggested_verdict} locale={locale} size="sm" />
                <p className="text-xs font-semibold uppercase text-ink-muted">
                  Status: {item.reviewed ? `reviewed (${item.final_verdict ?? item.suggested_verdict})` : "pending"}
                </p>
              </button>
            ))}
          </div>

          {selected ? (
            <Card className="lg:col-span-8 space-y-5">
              <div className="space-y-2">
                <h2 className="text-lg font-semibold">Evidence ({selected.check_id})</h2>
                <div className="flex flex-wrap gap-1.5">
                  {selected.entities.map((e, idx) => (
                    <span
                      key={`${e.kind}-${idx}`}
                      className="text-xs font-mono px-2.5 py-1 rounded-lg border border-line"
                    >
                      {e.kind}: {e.value_redacted}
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
                  className="w-full rounded-xl border border-line bg-bg p-3 text-sm text-ink"
                />
                {bannedHits.length > 0 ? (
                  <p className="text-xs font-semibold flex items-center gap-1.5 text-verdict-stop">
                    <AlertTriangle size={15} />
                    Blocked banned word detected: {bannedHits.join(", ")}
                  </p>
                ) : (
                  <p className="text-xs font-semibold flex items-center gap-1.5 text-verdict-check">
                    <CheckCircle2 size={15} />
                    Zero banned words detected
                  </p>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label htmlFor="op-verdict" className="text-xs font-semibold block">
                    Override verdict
                  </label>
                  <select
                    id="op-verdict"
                    value={overrideVerdict}
                    onChange={(e) => setOverrideVerdict(e.target.value as VerdictType)}
                    className="w-full min-h-[44px] rounded-xl border border-line bg-bg px-3 text-sm text-ink"
                  >
                    <option value="STOP">STOP</option>
                    <option value="PAUSE">PAUSE</option>
                    <option value="PROCEED_AFTER_NAMED_CHECK">PROCEED_AFTER_NAMED_CHECK</option>
                    <option value="NO_MONEY_OR_DATA_REQUEST">NO_MONEY_OR_DATA_REQUEST</option>
                  </select>
                </div>
                <div className="space-y-1">
                  <label htmlFor="op-reason" className="text-xs font-semibold block">
                    Reason (required for overrides)
                  </label>
                  <input
                    id="op-reason"
                    type="text"
                    value={overrideReason}
                    onChange={(e) => setOverrideReason(e.target.value)}
                    placeholder="Explain why the rule verdict was overridden..."
                    className="w-full min-h-[44px] rounded-xl border border-line bg-bg px-3 text-sm text-ink"
                  />
                </div>
              </div>

              <div className="flex flex-wrap gap-3">
                <Button
                  variant="primary"
                  disabled={bannedHits.length > 0}
                  onClick={() => void submitReview(selected.suggested_verdict, overrideReason.trim() || "Approved")}
                >
                  Approve Suggested Verdict
                </Button>
                <Button
                  variant="secondary"
                  disabled={
                    bannedHits.length > 0 ||
                    overrideVerdict === selected.suggested_verdict ||
                    !overrideReason.trim()
                  }
                  onClick={() => void submitReview(overrideVerdict, overrideReason.trim())}
                >
                  Submit Override
                </Button>
              </div>
            </Card>
          ) : null}
        </div>
      )}
    </div>
  );
}
