import Link from "next/link";
import {
  ArrowRight,
  Ban,
  BellRing,
  Clock,
  EyeOff,
  FileSearch,
  MessageSquareShare,
  ShieldAlert,
  UserCheck,
} from "lucide-react";
import { InteractiveVerdictTabs } from "@/components/kavach/InteractiveVerdictTabs";
import { KavachShieldLogo } from "@/components/kavach/KavachShieldLogo";
import { LiveCheckDemo } from "@/components/kavach/LiveCheckDemo";
import { WhatsAppReplyPreview } from "@/components/kavach/WhatsAppReplyPreview";
import { Card } from "@/components/ui/Card";
import { LOCALES, getLocaleConfig } from "@/i18n/locales";
import { getMessages } from "@/lib/messages";

export default async function LandingPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const cfg = getLocaleConfig(locale);
  const t = getMessages(cfg.code);

  const stepIcons = [
    <MessageSquareShare key="s1" size={22} aria-hidden="true" />,
    <FileSearch key="s2" size={22} aria-hidden="true" />,
    <BellRing key="s3" size={22} aria-hidden="true" />,
  ];

  const neverIcons = [
    <ShieldAlert key="n1" size={20} aria-hidden="true" />,
    <Ban key="n2" size={20} aria-hidden="true" />,
    <EyeOff key="n3" size={20} aria-hidden="true" />,
  ];

  return (
    <div className="space-y-12">
      {/* Editorial 2-column Hero */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-6 space-y-6">
          <div
            className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border text-xs font-semibold"
            style={{
              backgroundColor: "var(--brand-tint)",
              borderColor: "var(--border)",
              color: "var(--brand)",
            }}
          >
            <KavachShieldLogo size={18} />
            <span>WhatsApp-first · 5 Indian Languages</span>
          </div>

          <h1
            className="text-3xl sm:text-4xl font-semibold tracking-tight leading-tight"
            style={{ color: "var(--ink)" }}
          >
            {t.brand.tagline}
          </h1>

          <p className="text-lg leading-relaxed" style={{ color: "var(--ink-muted)" }}>
            {t.brand.subtitle}
          </p>

          <div className="flex flex-wrap gap-3 pt-1">
            <a
              href="https://wa.me/910000000000?text=HELP"
              className="min-h-[52px] px-6 py-3 rounded-2xl font-semibold inline-flex items-center gap-2 transition-opacity hover:opacity-95"
              style={{ backgroundColor: "var(--brand)", color: "var(--brand-ink)" }}
            >
              <span>{t.ctaWhatsapp}</span>
              <ArrowRight size={18} aria-hidden="true" />
            </a>
            <Link
              href={`/${cfg.code}/guardian`}
              className="min-h-[52px] px-6 py-3 rounded-2xl border font-semibold inline-flex items-center gap-2 transition-colors"
              style={{
                backgroundColor: "var(--surface)",
                borderColor: "var(--border)",
                color: "var(--ink)",
              }}
            >
              <UserCheck size={18} aria-hidden="true" />
              <span>I&apos;m a family guardian</span>
            </Link>
          </div>

          <div
            className="flex flex-wrap gap-x-5 gap-y-2 pt-2 text-xs font-semibold"
            style={{ color: "var(--ink-muted)" }}
          >
            <span className="inline-flex items-center gap-1.5">
              <Clock size={15} aria-hidden="true" />
              Under 15s reply
            </span>
            <span className="inline-flex items-center gap-1.5">
              <EyeOff size={15} aria-hidden="true" />
              Consent-first alerts
            </span>
            <span className="inline-flex items-center gap-1.5">
              <FileSearch size={15} aria-hidden="true" />
              Deterministic rules decide
            </span>
          </div>
        </div>

        <div className="lg:col-span-6">
          <WhatsAppReplyPreview
            verdict="STOP"
            locale={cfg.code}
            forwardedSnippet="SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis"
            checked={["sebi_valid_handle: failed", "scam_rule:guaranteed_returns: failed"]}
            notChecked={["SEBI Check (https://siportal.sebi.gov.in/intermediary/sebi-check)"]}
            action={t.verdict.stop}
            voiceNote={{ durationSec: 12 }}
          />
        </div>
      </section>

      {/* Live interactive simulator wired to real FastAPI backend */}
      <section aria-label="Interactive fraud check simulator">
        <LiveCheckDemo locale={cfg.code} />
      </section>

      {/* 3-Step Flow */}
      <section className="space-y-5">
        <h2 className="text-2xl font-semibold" style={{ color: "var(--ink)" }}>
          {t.howItWorksTitle}
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {t.steps.map((step, i) => (
            <Card key={step} className="space-y-3">
              <div className="flex items-center justify-between">
                <span
                  className="w-10 h-10 rounded-xl inline-flex items-center justify-center"
                  style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
                >
                  {stepIcons[i]}
                </span>
                <span className="text-xs font-semibold" style={{ color: "var(--ink-muted)" }}>
                  STEP 0{i + 1}
                </span>
              </div>
              <p className="text-base leading-relaxed" style={{ color: "var(--ink)" }}>
                {step.replace(/^\d+\.\s*/, "")}
              </p>
            </Card>
          ))}
        </div>
      </section>

      {/* Interactive 4-Tab Verdict Explainer */}
      <section className="space-y-5">
        <div className="space-y-1">
          <h2 className="text-2xl font-semibold" style={{ color: "var(--ink)" }}>
            How Kavach explains every verdict
          </h2>
          <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
            Every reply separates what was checked, what could not be checked, and one clear next step.
          </p>
        </div>
        <InteractiveVerdictTabs locale={cfg.code} />
      </section>

      {/* What Kavach Will Never Do */}
      <section className="space-y-5">
        <h2 className="text-2xl font-semibold" style={{ color: "var(--ink)" }}>
          {t.notTitle}
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {t.notItems.map((item, idx) => (
            <div
              key={item}
              className="rounded-2xl border p-5 space-y-2.5"
              style={{
                backgroundColor: "var(--verdict-pause-bg)",
                borderColor: "var(--verdict-pause-border)",
              }}
            >
              <span style={{ color: "var(--verdict-pause)" }}>{neverIcons[idx]}</span>
              <p className="text-sm font-semibold leading-relaxed" style={{ color: "var(--verdict-pause)" }}>
                {item}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Languages Strip */}
      <Card className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold" style={{ color: "var(--ink)" }}>
            Five Indian languages from day one
          </h2>
          <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
            Switch script anytime — no flags, native typography.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {LOCALES.map((l) => (
            <Link
              key={l.code}
              href={`/${l.code}`}
              className="min-h-[44px] px-4 py-2 rounded-xl border text-sm font-semibold inline-flex items-center"
              style={{
                backgroundColor: l.code === cfg.code ? "var(--brand)" : "var(--surface-subtle)",
                color: l.code === cfg.code ? "var(--brand-ink)" : "var(--ink)",
                borderColor: "var(--border)",
              }}
            >
              {l.nativeName}
            </Link>
          ))}
        </div>
      </Card>
    </div>
  );
}
