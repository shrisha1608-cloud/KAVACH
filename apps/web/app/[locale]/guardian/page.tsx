"use client";

import React, { useState } from "react";
import { CheckCircle2, ExternalLink, Lock, PhoneCall, ShieldAlert, SlidersHorizontal, Users } from "lucide-react";
import { AlertCard } from "@/components/kavach/AlertCard";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { getMessages } from "@/lib/messages";

export default function FamilyProtectionDashboardPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = React.use(params);
  const t = getMessages(locale);

  const [actionStatus, setActionStatus] = useState<"none" | "called" | "reported" | "dismissed">("none");
  const [contentSharedDemo, setContentSharedDemo] = useState(false);
  const [alertsEnabled, setAlertsEnabled] = useState(true);
  const [summaryOptIn, setSummaryOptIn] = useState(true);

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1.5">
          <span
            className="text-xs font-semibold uppercase tracking-wider px-3 py-1 rounded-full inline-block"
            style={{ backgroundColor: "var(--accent-tint)", color: "var(--accent)" }}
          >
            Family Protection Dashboard · Consent-Gated
          </span>
          <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">Priya&apos;s Family Protection</h1>
          <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
            You hear from KAVACH only on HIGH RISK alerts permitted by your family member&apos;s consent settings—never a live activity feed.
          </p>
        </div>
      </div>

      {/* Connected Family Members Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card className="flex items-center justify-between gap-4 p-5">
          <div className="flex items-center gap-3">
            <span
              className="w-11 h-11 rounded-2xl inline-flex items-center justify-center font-semibold"
              style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
            >
              <Users size={20} />
            </span>
            <div>
              <p className="font-semibold text-base">Amma (Age 64 · Tamil)</p>
              <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
                Consent v1 active · Alerts {alertsEnabled ? "ON" : "OFF"} · 1 active high-priority alert
              </p>
            </div>
          </div>
          <span
            className="text-xs font-semibold px-2.5 py-1 rounded-full"
            style={{ backgroundColor: "var(--verdict-stop-bg)", color: "var(--verdict-stop)" }}
          >
            1 STOP Alert
          </span>
        </Card>

        <Card className="flex items-center justify-between gap-4 p-5">
          <div className="flex items-center gap-3">
            <span
              className="w-11 h-11 rounded-2xl inline-flex items-center justify-center font-semibold"
              style={{ backgroundColor: "var(--surface-subtle)", color: "var(--ink-muted)" }}
            >
              <Users size={20} />
            </span>
            <div>
              <p className="font-semibold text-base">Appa (Age 68 · Tamil &amp; EN)</p>
              <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
                Consent v1 active · No high-risk alerts in the last 7 days
              </p>
            </div>
          </div>
          <span
            className="text-xs font-semibold px-2.5 py-1 rounded-full"
            style={{ backgroundColor: "var(--verdict-none-bg)", color: "var(--verdict-none)" }}
          >
            0 Alerts (7d)
          </span>
        </Card>
      </div>

      {/* Main Alert + Privacy Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7 space-y-4">
          <h2 className="text-xl font-semibold">High-Priority Alert</h2>
          <AlertCard
            locale={locale}
            protectedUserName="Amma"
            scamType="investment_scam"
            sentAt="2026-12-09T10:15:00+05:30"
            actionStatus={actionStatus}
          />

          <Card className="space-y-5">
            {/* Consent-Gated Content Block */}
            {!contentSharedDemo ? (
              <div
                className="rounded-2xl border p-4 flex items-start gap-3"
                style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
              >
                <Lock size={20} className="shrink-0 mt-0.5" style={{ color: "var(--ink-muted)" }} />
                <div className="space-y-1">
                  <p className="font-semibold text-sm">{t.alert.contentNotShared} by Amma</p>
                  <p className="text-xs leading-relaxed" style={{ color: "var(--ink-muted)" }}>
                    By default, Amma&apos;s screenshot and message stay private. Content appears here only if she explicitly sends <code>SHARE</code> on WhatsApp for this incident.
                  </p>
                </div>
              </div>
            ) : (
              <div
                className="rounded-2xl border p-4 space-y-2.5"
                style={{ backgroundColor: "var(--verdict-stop-bg)", borderColor: "var(--verdict-stop)" }}
              >
                <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--verdict-stop)" }}>
                  Shared by Amma for this incident only
                </p>
                <p className="text-sm font-medium">
                  &ldquo;SEBI-registered advisor, 3% daily returns, pay to <code>tr***@okaxis</code>&rdquo;
                </p>
                <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
                  Checks failed: SEBI @valid UPI Rule · Guaranteed daily returns rule · SEBI Check (deep link only)
                </p>
              </div>
            )}

            {/* Demo Toggle to illustrate per-incident consent */}
            <div className="flex items-center justify-between gap-3 text-xs">
              <span style={{ color: "var(--ink-muted)" }}>
                Prototype preview: simulate Amma tapping SHARE on WhatsApp
              </span>
              <button
                type="button"
                onClick={() => setContentSharedDemo(!contentSharedDemo)}
                className="min-h-[38px] px-3 py-1.5 rounded-xl border font-semibold"
                style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}
              >
                {contentSharedDemo ? "Reset to Private (Default)" : "Simulate SHARE Consent"}
              </button>
            </div>

            {/* 1-Tap Guardian Actions */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
              <a
                href="tel:+910000000000"
                onClick={() => setActionStatus("called")}
                className="min-h-[52px] px-5 py-3 rounded-2xl font-semibold inline-flex items-center justify-center gap-2"
                style={{ backgroundColor: "var(--brand)", color: "var(--brand-ink)" }}
              >
                <PhoneCall size={18} />
                <span>Call Amma Now</span>
              </a>
              <a
                href="https://sancharsaathi.gov.in/sfc/"
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => setActionStatus("reported")}
                className="min-h-[52px] px-5 py-3 rounded-2xl border font-semibold inline-flex items-center justify-center gap-2"
                style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--ink)" }}
              >
                <span>Report to Chakshu</span>
                <ExternalLink size={17} />
              </a>
            </div>
            <Button variant="secondary" className="w-full" onClick={() => setActionStatus("dismissed")}>
              <CheckCircle2 size={18} />
              <span>{actionStatus === "dismissed" ? "Marked as Handled ✓" : "Mark as Handled"}</span>
            </Button>
          </Card>
        </div>

        {/* Right: Privacy Settings & Opt-in Summary */}
        <div className="lg:col-span-5 space-y-4">
          <h2 className="text-xl font-semibold">Privacy &amp; Consent Settings</h2>
          <Card className="space-y-4">
            <div className="flex items-center gap-2 font-semibold text-sm">
              <SlidersHorizontal size={17} style={{ color: "var(--accent)" }} />
              <span>Guardian Preferences</span>
            </div>

            <label className="flex items-start justify-between gap-3 cursor-pointer">
              <span className="text-sm">
                <strong className="block">Receive STOP alerts</strong>
                <span className="text-xs" style={{ color: "var(--ink-muted)" }}>
                  Alert only on verified high-risk fraud indicators
                </span>
              </span>
              <input
                type="checkbox"
                checked={alertsEnabled}
                onChange={(e) => setAlertsEnabled(e.target.checked)}
                className="w-5 h-5 mt-1"
              />
            </label>

            <label className="flex items-start justify-between gap-3 cursor-pointer">
              <span className="text-sm">
                <strong className="block">Monthly aggregate summary</strong>
                <span className="text-xs" style={{ color: "var(--ink-muted)" }}>
                  Counts only (e.g. 6 checks · 2 paused)—never a message list
                </span>
              </span>
              <input
                type="checkbox"
                checked={summaryOptIn}
                onChange={(e) => setSummaryOptIn(e.target.checked)}
                className="w-5 h-5 mt-1"
              />
            </label>

            {summaryOptIn ? (
              <div
                className="rounded-xl border p-3.5 text-sm space-y-1"
                style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
              >
                <p className="text-xs font-semibold uppercase" style={{ color: "var(--accent)" }}>
                  Synthetic Monthly Summary (Opt-in)
                </p>
                <p className="font-semibold">6 checks · 2 paused payments · 0 surveillance logs</p>
              </div>
            ) : null}

            <div className="pt-2 border-t text-xs flex items-start gap-2" style={{ borderColor: "var(--border)", color: "var(--ink-muted)" }}>
              <ShieldAlert size={15} className="shrink-0 mt-0.5" />
              <span>No contact upload, no GPS location, and no WhatsApp message history access.</span>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
