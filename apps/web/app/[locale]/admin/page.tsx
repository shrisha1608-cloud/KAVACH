"use client";

import React, { useCallback, useEffect, useState } from "react";
import { LogOut, RefreshCw } from "lucide-react";
import { OtpLoginCard } from "@/components/kavach/OtpLoginCard";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { LOCALES } from "@/i18n/locales";
import { KavachSession, authFetch, getStoredSession, logoutSession } from "@/lib/auth";

interface AdminMetricsResponse {
  synthetic_demo_data: boolean;
  total_checks: number;
  paused_payments: number;
  rules_decided_pct: number;
  safe_impressions: number;
  language_mix: Array<{ language: string; count: number }>;
}

interface RegistryEntry {
  name: string;
  access: string;
  url?: string;
  notes?: string;
}

interface RegistryResponse {
  count: number;
  registries: Record<string, RegistryEntry>;
}

export default function AdminDashboardPage() {
  const [session, setSession] = useState<KavachSession | null>(null);
  const [metrics, setMetrics] = useState<AdminMetricsResponse | null>(null);
  const [registries, setRegistries] = useState<Record<string, RegistryEntry>>({});
  const [evalLatest, setEvalLatest] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    setSession(getStoredSession());
  }, []);

  const loadAdmin = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const [m, r, e] = await Promise.all([
        authFetch<AdminMetricsResponse>("/admin/metrics"),
        authFetch<RegistryResponse>("/admin/registry-access"),
        authFetch<Record<string, unknown>>("/admin/eval/latest"),
      ]);
      setMetrics(m);
      setRegistries(r.registries || {});
      setEvalLatest(e);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to load admin metrics (admin role required).");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (session) {
      void loadAdmin();
    }
  }, [session, loadAdmin]);

  async function handleLogout() {
    await logoutSession();
    setSession(null);
    setMetrics(null);
  }

  if (!session) {
    return (
      <OtpLoginCard
        title="Admin Dashboard"
        subtitle="Sign in with an allowlisted admin phone number via OTP to inspect live metrics, registry access, and latest eval."
        onAuthenticated={setSession}
      />
    );
  }

  const kpis = metrics
    ? [
        { label: "Checks Logged (Live DB)", value: String(metrics.total_checks) },
        { label: "Payments Paused / Stopped", value: String(metrics.paused_payments) },
        { label: "Decided by Rules Alone", value: `${metrics.rules_decided_pct}%` },
        { label: '"Safe" Impressions (Target 0)', value: String(metrics.safe_impressions) },
      ]
    : [];

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <span className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block bg-brand-tint text-brand">
            Admin Dashboard · Live API ({session.role})
          </span>
          <h1 className="text-3xl font-semibold">Metrics, Eval &amp; Registry Access</h1>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => void loadAdmin()} disabled={loading}>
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

      {kpis.length > 0 ? (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {kpis.map((k) => (
            <Card key={k.label} className="space-y-1 p-5">
              <p className="text-xs font-semibold text-ink-muted">{k.label}</p>
              <p className="text-3xl font-semibold text-ink">{k.value}</p>
            </Card>
          ))}
        </div>
      ) : null}

      <Card className="space-y-4 overflow-x-auto">
        <div>
          <h2 className="text-xl font-semibold">Registry Access Matrix (No Scraping)</h2>
          <p className="text-xs text-ink-muted">Loaded live from GET /admin/registry-access</p>
        </div>
        <table className="w-full text-left text-sm border-collapse">
          <thead>
            <tr className="border-b border-line">
              <th className="py-2 pr-4 font-semibold">Source</th>
              <th className="py-2 pr-4 font-semibold">Access Type</th>
              <th className="py-2 pr-4 font-semibold">Notes</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(registries).map(([key, r]) => (
              <tr key={key} className="border-b border-line">
                <td className="py-2.5 pr-4 font-semibold">{r.name || key}</td>
                <td className="py-2.5 pr-4 font-mono text-xs">{r.access}</td>
                <td className="py-2.5 pr-4 text-xs text-ink-muted">{r.notes || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      {evalLatest ? (
        <Card className="space-y-2">
          <h2 className="text-xl font-semibold">Latest Offline Eval Snapshot</h2>
          <pre className="text-xs font-mono overflow-x-auto bg-surface-subtle p-3 rounded-xl border border-line">
            {JSON.stringify(evalLatest, null, 2)}
          </pre>
        </Card>
      ) : null}

      <Card className="space-y-3">
        <h2 className="text-xl font-semibold">Translation Native-Review Status (5 Locales)</h2>
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
          {LOCALES.map((loc) => (
            <div key={loc.code} className="rounded-xl border border-line bg-surface-subtle p-3 text-sm space-y-1">
              <p className="font-semibold">{loc.nativeName}</p>
              <p className="text-xs font-mono text-ink-muted">
                {loc.code === "en" ? "Source locale" : "needs_native_review"}
              </p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
