import { ExternalLink, PhoneCall, ShieldAlert } from "lucide-react";
import { AlertCard } from "@/components/kavach/AlertCard";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { getLocaleConfig } from "@/i18n/locales";
import { getMessages } from "@/lib/messages";

export default async function GuardianPreviewPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const cfg = getLocaleConfig(locale);
  const t = getMessages(cfg.code);

  return (
    <div className="space-y-6 max-w-2xl mx-auto">
      <div className="space-y-1">
        <span
          className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block"
          style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
        >
          Guardian Panel · Consent-Limited
        </span>
        <h1 className="text-2xl sm:text-3xl font-semibold" style={{ color: "var(--ink)" }}>
          Priya&apos;s Family Alerts
        </h1>
        <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
          You hear from Kavach only on STOP alerts when your family member has allowed notifications.
        </p>
      </div>

      <AlertCard
        locale={cfg.code}
        protectedUserName="Amma"
        scamType="investment_scam"
        sentAt="2026-12-09T10:15:00+05:30"
        actionStatus="none"
      />

      <Card className="space-y-4">
        <div
          className="rounded-xl border p-4 flex items-start gap-3"
          style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
        >
          <ShieldAlert size={20} className="shrink-0 mt-0.5" style={{ color: "var(--ink-muted)" }} aria-hidden="true" />
          <div className="space-y-1">
            <p className="font-semibold text-sm" style={{ color: "var(--ink)" }}>
              {t.alert.contentNotShared}
            </p>
            <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
              Amma&apos;s screenshot and message are private unless she sends SHARE on WhatsApp for this alert.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <a
            href="tel:+910000000000"
            className="min-h-[52px] px-5 py-3 rounded-2xl font-semibold inline-flex items-center justify-center gap-2"
            style={{ backgroundColor: "var(--brand)", color: "var(--brand-ink)" }}
          >
            <PhoneCall size={18} aria-hidden="true" />
            <span>Call Amma Now</span>
          </a>
          <a
            href="https://sancharsaathi.gov.in/sfc/"
            target="_blank"
            rel="noopener noreferrer"
            className="min-h-[52px] px-5 py-3 rounded-2xl border font-semibold inline-flex items-center justify-center gap-2"
            style={{
              backgroundColor: "var(--surface)",
              borderColor: "var(--border)",
              color: "var(--ink)",
            }}
          >
            <span>Report to Chakshu</span>
            <ExternalLink size={18} aria-hidden="true" />
          </a>
        </div>
        <Button variant="secondary" className="w-full">
          Mark as handled
        </Button>
      </Card>
    </div>
  );
}
