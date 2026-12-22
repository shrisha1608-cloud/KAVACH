import Link from "next/link";
import { ArrowRight, ExternalLink, Lock, MessageSquareText, PhoneCall, ShieldAlert, Users } from "lucide-react";
import { KavachShieldLogo } from "@/components/kavach/KavachShieldLogo";
import { ScreenshotUploadCard } from "@/components/kavach/ScreenshotUploadCard";
import { SeniorQuickCheck } from "@/components/kavach/SeniorQuickCheck";
import { getLocaleConfig } from "@/i18n/locales";
import { getMessages } from "@/lib/messages";

export default async function LandingPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const cfg = getLocaleConfig(locale);
  const t = getMessages(cfg.code);
  const sh = t.seniorHome;

  return (
    <div className="max-w-4xl mx-auto space-y-10">
      {/* PRIMARY SENIOR-FIRST HERO: One Clear Task */}
      <section className="space-y-4">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-edge bg-accent-tint text-accent text-sm font-semibold">
          <KavachShieldLogo size={20} />
          <span>{t.brand.name} · {t.brand.tagline}</span>
        </div>

        <h1 className="font-display text-3xl sm:text-4xl font-bold tracking-tight leading-tight text-ink">
          {sh.heading}
        </h1>

        <p className="text-lg leading-relaxed text-ink-muted">{sh.subtitle}</p>
      </section>

      {/* ONE PROMINENT MESSAGE INPUT + CHECK BUTTON + VERDICT + SHARE WITH FAMILY + LISTEN */}
      <section aria-label={sh.ariaCheckMessage}>
        <SeniorQuickCheck locale={cfg.code} />
      </section>

      {/* SCREENSHOT UPLOAD OPTION */}
      <section aria-label={sh.ariaCheckScreenshot}>
        <ScreenshotUploadCard locale={cfg.code} />
      </section>

      {/* CLEAR CYBERCRIME HELP SECTION (1930 + cybercrime.gov.in) */}
      <section aria-label={sh.ariaEmergency}>
        <div
          className="rounded-2xl p-6 sm:p-7 space-y-4 border-2"
          style={{ borderColor: "var(--verdict-stop)", backgroundColor: "var(--verdict-stop-bg)" }}
        >
          <div className="flex items-start gap-3">
            <ShieldAlert size={28} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-stop)" }} aria-hidden="true" />
            <div className="space-y-1.5">
              <h2 className="text-2xl font-bold text-ink">{sh.emergencyTitle}</h2>
              <p className="text-base text-ink">
                {sh.emergencyBody} {t.recover.noGuarantee}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-3">
            <a
              href="tel:1930"
              className="min-h-[54px] px-6 py-3 rounded-2xl font-bold inline-flex items-center gap-2 text-base"
              style={{ backgroundColor: "var(--verdict-stop)", color: "var(--verdict-stop-ink)" }}
            >
              <PhoneCall size={20} aria-hidden="true" />
              <span>{sh.call1930}</span>
            </a>
            <a
              href="https://cybercrime.gov.in/"
              target="_blank"
              rel="noopener noreferrer"
              className="min-h-[54px] px-6 py-3 rounded-2xl border-2 border-edge bg-surface text-ink font-semibold inline-flex items-center gap-2 text-base hover:bg-surface-subtle"
            >
              <span>{sh.reportPortal}</span>
              <ExternalLink size={18} aria-hidden="true" />
            </a>
            <Link
              href={`/${cfg.code}/help/paid`}
              className="min-h-[54px] px-5 py-3 rounded-2xl border border-edge bg-surface text-ink font-semibold inline-flex items-center gap-2 text-base hover:bg-surface-subtle"
            >
              <span>{sh.recoveryChecklist}</span>
              <ArrowRight size={16} aria-hidden="true" />
            </Link>
          </div>
        </div>
      </section>

      {/* CLEARLY ORGANIZED SECONDARY TOOLS (ADVANCED / FAMILY / PRIVACY) */}
      <section aria-label={sh.moreToolsAria} className="space-y-3">
        <h2 className="text-xl font-bold text-ink">{sh.moreToolsTitle}</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <Link
            href={`/${cfg.code}/check`}
            className="rounded-2xl border border-edge bg-surface p-5 space-y-2 hover:bg-surface-subtle min-h-[48px] block"
          >
            <div className="flex items-center gap-2 font-bold text-base text-brand">
              <MessageSquareText size={18} aria-hidden="true" />
              <span>{sh.toolCheckTitle}</span>
            </div>
            <p className="text-sm text-ink-muted">{sh.toolCheckDesc}</p>
          </Link>

          <Link
            href={`/${cfg.code}/guardian`}
            className="rounded-2xl border border-edge bg-surface p-5 space-y-2 hover:bg-surface-subtle min-h-[48px] block"
          >
            <div className="flex items-center gap-2 font-bold text-base text-brand">
              <Users size={18} aria-hidden="true" />
              <span>{sh.toolGuardianTitle}</span>
            </div>
            <p className="text-sm text-ink-muted">{sh.toolGuardianDesc}</p>
          </Link>

          <Link
            href={`/${cfg.code}/privacy`}
            className="rounded-2xl border border-edge bg-surface p-5 space-y-2 hover:bg-surface-subtle min-h-[48px] block"
          >
            <div className="flex items-center gap-2 font-bold text-base text-brand">
              <Lock size={18} aria-hidden="true" />
              <span>{sh.toolPrivacyTitle}</span>
            </div>
            <p className="text-sm text-ink-muted">{sh.toolPrivacyDesc}</p>
          </Link>
        </div>
      </section>
    </div>
  );
}
