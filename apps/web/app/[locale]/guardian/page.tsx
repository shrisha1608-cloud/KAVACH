"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, ExternalLink, Lock, LogOut, RefreshCw, ShieldAlert } from "lucide-react";
import { AlertCard } from "@/components/kavach/AlertCard";
import { OtpLoginCard } from "@/components/kavach/OtpLoginCard";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { KavachSession, authFetch, getStoredSession, logoutSession } from "@/lib/auth";
import { getMessages } from "@/lib/messages";

interface GuardianAlertSummary {
  id: string;
  check_id: string;
  household_id: string;
  protected_user_name: string;
  verdict: string;
  scam_type: string;
  sent_at: string;
  opened_at: string | null;
  acknowledged_at: string | null;
  action: "none" | "called" | "reported" | "dismissed";
  content_shared: boolean;
  is_paid_event: boolean;
}

interface GuardianAlertDetail extends GuardianAlertSummary {
  shared_content: string | null;
  content_notice?: string;
  checked?: string[];
  not_checked?: string[];
}

interface ConsentEvent {
  household_id: string;
  actor: string;
  action: string;
  detail: string;
  at: string;
}

interface OptedInSummary {
  protected_name: string;
  total_checks: number;
  paused_payments: number;
}

export default function FamilyProtectionDashboardPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = React.use(params);
  const t = getMessages(locale);

  const [session, setSession] = useState<KavachSession | null>(null);
  const [alerts, setAlerts] = useState<GuardianAlertSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<GuardianAlertDetail | null>(null);
  const [consentHistory, setConsentHistory] = useState<ConsentEvent[]>([]);
  const [summaries, setSummaries] = useState<OptedInSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    setSession(getStoredSession());
  }, []);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const [alertsRes, histRes, sumRes] = await Promise.all([
        authFetch<{ count: number; alerts: GuardianAlertSummary[] }>("/guardian/alerts"),
        authFetch<{ count: number; events: ConsentEvent[] }>("/guardian/consent-history"),
        authFetch<{ opted_in_households: OptedInSummary[] }>("/guardian/summary"),
      ]);
      setAlerts(alertsRes.alerts || []);
      setConsentHistory(histRes.events || []);
      setSummaries(sumRes.opted_in_households || []);
      if (alertsRes.alerts && alertsRes.alerts.length > 0) {
        setSelectedId((prev) => prev ?? alertsRes.alerts[0].id);
      } else {
        setSelectedId(null);
        setDetail(null);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to load guardian data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (session) {
      void loadDashboard();
    }
  }, [session, loadDashboard]);

  useEffect(() => {
    if (!session || !selectedId) return;
    void authFetch<GuardianAlertDetail>(`/guardian/alerts/${selectedId}`)
      .then(setDetail)
      .catch((err) => setErrorMsg(err instanceof Error ? err.message : "Could not load alert detail."));
  }, [session, selectedId]);

  async function submitAction(alertId: string, action: "called" | "reported" | "dismissed") {
    try {
      await authFetch(`/guardian/alerts/${alertId}/action`, {
        method: "POST",
        body: JSON.stringify({ action }),
      });
      await loadDashboard();
      const refreshed = await authFetch<GuardianAlertDetail>(`/guardian/alerts/${alertId}`);
      setDetail(refreshed);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to record action.");
    }
  }

  async function handleLogout() {
    await logoutSession();
    setSession(null);
    setAlerts([]);
    setDetail(null);
  }

  if (!session) {
    return (
      <OtpLoginCard
        title="Family Protection Dashboard"
        subtitle="Sign in with your registered guardian phone number via OTP to view consent-gated STOP alerts."
        onAuthenticated={setSession}
      />
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1.5">
          <span className="text-xs font-semibold uppercase tracking-wider px-3 py-1 rounded-full inline-block bg-accent-tint text-accent">
            Family Protection Dashboard · Live API
          </span>
          <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">Guardian Alerts</h1>
          <p className="text-sm text-ink-muted">
            You hear from KAVACH only on STOP or PAID alerts permitted by your family member&apos;s consent settings.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => void loadDashboard()} disabled={loading}>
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

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7 space-y-4">
          <h2 className="text-xl font-semibold">Alerts ({alerts.length})</h2>
          {alerts.length === 0 ? (
            <Card className="p-6 text-sm text-ink-muted">
              No STOP or PAID alerts have been sent to this guardian account yet.
            </Card>
          ) : (
            <div className="space-y-3">
              {alerts.map((a) => (
                <button
                  key={a.id}
                  type="button"
                  onClick={() => setSelectedId(a.id)}
                  className="w-full text-left"
                >
                  <AlertCard
                    locale={locale}
                    protectedUserName={a.protected_user_name}
                    scamType={
                      (["investment_scam", "digital_arrest", "kyc_phishing", "apk_malware"].includes(a.scam_type)
                        ? a.scam_type
                        : "investment_scam") as "investment_scam" | "digital_arrest" | "kyc_phishing" | "apk_malware"
                    }
                    sentAt={a.sent_at}
                    actionStatus={a.action}
                  />
                </button>
              ))}
            </div>
          )}

          {detail ? (
            <Card className="space-y-5">
              {!detail.content_shared ? (
                <div className="rounded-2xl border border-line bg-surface-subtle p-4 flex items-start gap-3">
                  <Lock size={20} className="shrink-0 mt-0.5 text-ink-muted" />
                  <div className="space-y-1">
                    <p className="font-semibold text-sm">{t.alert.contentNotShared}</p>
                    <p className="text-xs leading-relaxed text-ink-muted">
                      Message content stays private by default and appears here only if the protected user sends{" "}
                      <code>SHARE {detail.check_id}</code> on WhatsApp.
                    </p>
                  </div>
                </div>
              ) : (
                <div className="rounded-2xl border border-verdict-stop bg-verdict-stop-bg p-4 space-y-2.5">
                  <p className="text-xs font-semibold uppercase tracking-wider text-verdict-stop">
                    Shared for this incident only
                  </p>
                  <p className="text-sm font-medium">{detail.shared_content}</p>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <a
                  href="tel:+919000000001"
                  onClick={() => void submitAction(detail.id, "called")}
                  className="min-h-[48px] px-4 py-2.5 rounded-2xl bg-brand text-brand-ink font-semibold inline-flex items-center justify-center gap-2 text-sm"
                >
                  <span>Call {detail.protected_user_name || "Amma"}</span>
                </a>
                <a
                  href="tel:1930"
                  onClick={() => void submitAction(detail.id, "reported")}
                  className="min-h-[48px] px-4 py-2.5 rounded-2xl bg-verdict-stop text-verdict-stop-ink font-semibold inline-flex items-center justify-center gap-2 text-sm"
                >
                  <span>Report 1930</span>
                </a>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <a
                  href="https://sancharsaathi.gov.in/sfc/"
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => void submitAction(detail.id, "reported")}
                  className="min-h-[44px] px-4 py-2 rounded-2xl border border-line bg-surface text-ink font-semibold inline-flex items-center justify-center gap-2 text-sm"
                >
                  <span>Chakshu Portal</span>
                  <ExternalLink size={15} />
                </a>
                <Button variant="secondary" onClick={() => void submitAction(detail.id, "dismissed")}>
                  <CheckCircle2 size={16} />
                  <span>Handled</span>
                </Button>
              </div>
            </Card>
          ) : null}
        </div>

        <div className="lg:col-span-5 space-y-4">
          <h2 className="text-xl font-semibold">Consent &amp; Opt-In Summary</h2>
          <Card className="space-y-4">
            {summaries.length === 0 ? (
              <p className="text-xs text-ink-muted">No households have opted into monthly aggregate summaries.</p>
            ) : (
              summaries.map((s) => (
                <div key={s.protected_name} className="rounded-xl border border-line bg-surface-subtle p-3.5 text-sm">
                  <p className="font-semibold">{s.protected_name}</p>
                  <p className="text-xs text-ink-muted">
                    {s.total_checks} checks · {s.paused_payments} paused/stopped
                  </p>
                </div>
              ))
            )}

            <div className="space-y-2 pt-2 border-t border-line">
              <p className="text-xs font-semibold uppercase text-ink-muted">Consent Audit Log ({consentHistory.length})</p>
              {consentHistory.length === 0 ? (
                <p className="text-xs text-ink-muted">No consent events recorded yet.</p>
              ) : (
                <ul className="space-y-1.5 text-xs">
                  {consentHistory.slice(-10).map((ev, idx) => (
                    <li key={`${ev.at}-${idx}`} className="flex justify-between gap-2">
                      <span className="font-mono font-semibold">{ev.action}</span>
                      <span className="text-ink-muted">{ev.detail}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="pt-2 border-t border-line text-xs flex items-start gap-2 text-ink-muted">
              <ShieldAlert size={15} className="shrink-0 mt-0.5" />
              <span>No contact upload, no GPS location, and no WhatsApp message history access.</span>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
