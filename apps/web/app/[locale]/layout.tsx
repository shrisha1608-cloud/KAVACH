import Link from "next/link";
import { PhoneCall } from "lucide-react";
import { KavachShieldLogo } from "@/components/kavach/KavachShieldLogo";
import { LanguageSwitcher } from "@/components/kavach/LanguageSwitcher";
import { ThemeToggle } from "@/components/kavach/ThemeToggle";
import { LOCALE_CODES, getLocaleConfig } from "@/i18n/locales";
import { getMessages } from "@/lib/messages";

export function generateStaticParams() {
  return LOCALE_CODES.map((locale) => ({ locale }));
}

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const cfg = getLocaleConfig(locale);
  const t = getMessages(cfg.code);

  return (
    <div lang={cfg.code} data-script={cfg.script} className="min-h-screen flex flex-col">
      {/* Slim Emergency 1930 Bar */}
      <div
        className="w-full px-4 py-2 text-xs sm:text-sm"
        style={{ backgroundColor: "#0F1D3A", color: "#F4F6FA" }}
      >
        <div className="max-w-6xl mx-auto flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-semibold">
            <PhoneCall size={14} aria-hidden="true" style={{ color: "#2DD4BF" }} />
            <span>Already sent money to a suspected scammer? Act within 15 minutes.</span>
          </div>
          <div className="flex items-center gap-4">
            <a href="tel:1930" className="underline font-semibold" style={{ color: "#2DD4BF" }}>
              Call 1930
            </a>
            <Link href={`/${cfg.code}/help/paid`} className="underline">
              Emergency Recovery →
            </Link>
          </div>
        </div>
      </div>

      {/* Crisp Fintech-Grade Sticky Header */}
      <header
        className="sticky top-0 z-30 border-b backdrop-blur-md"
        style={{
          backgroundColor: "color-mix(in srgb, var(--surface) 92%, transparent)",
          borderColor: "var(--border)",
        }}
      >
        <div className="max-w-6xl mx-auto px-4 py-3 flex flex-col gap-2.5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Link
              href={`/${cfg.code}`}
              className="inline-flex items-center gap-2.5 min-h-[44px]"
              style={{ color: "var(--ink)" }}
            >
              <KavachShieldLogo size={36} />
              <div className="leading-tight">
                <span className="font-semibold text-lg tracking-tight block">KAVACH</span>
                <span className="text-[11px] font-semibold tracking-wider uppercase" style={{ color: "var(--accent)" }}>
                  Pause · Verify · Protect
                </span>
              </div>
            </Link>

            <nav aria-label="Main navigation" className="flex flex-wrap items-center gap-1 text-sm font-semibold">
              <Link href={`/${cfg.code}`} className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-75">
                {t.nav.home}
              </Link>
              <Link
                href={`/${cfg.code}/check`}
                className="min-h-[44px] px-3.5 rounded-xl inline-flex items-center"
                style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
              >
                Check Fraud
              </Link>
              <Link href={`/${cfg.code}/how-it-works`} className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-75">
                How It Works
              </Link>
              <Link href={`/${cfg.code}/guardian`} className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-75">
                Family Protection
              </Link>
              <Link href={`/${cfg.code}/help/paid`} className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-75">
                Emergency Help
              </Link>
              <ThemeToggle />
            </nav>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <LanguageSwitcher activeLocale={cfg.code} />
            <div className="flex flex-wrap items-center gap-2.5 text-xs font-semibold" style={{ color: "var(--ink-muted)" }}>
              <span
                className="px-2 py-0.5 rounded-md text-[10px] uppercase tracking-wider"
                style={{ backgroundColor: "var(--surface-subtle)", color: "var(--accent)" }}
              >
                Judge &amp; Technical
              </span>
              <Link href={`/${cfg.code}/demo`} className="hover:underline">Intelligence Engine</Link>
              <span>·</span>
              <Link href={`/${cfg.code}/operator`} className="hover:underline">Operator</Link>
              <span>·</span>
              <Link href={`/${cfg.code}/admin`} className="hover:underline">Admin &amp; Eval</Link>
            </div>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-8 sm:py-12">{children}</main>

      <footer
        className="border-t mt-14"
        style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
      >
        <div className="max-w-6xl mx-auto px-4 py-10 grid grid-cols-1 md:grid-cols-12 gap-8 text-sm">
          <div className="md:col-span-5 space-y-2.5">
            <div className="flex items-center gap-2.5">
              <KavachShieldLogo size={28} />
              <span className="font-semibold text-base tracking-tight">KAVACH</span>
            </div>
            <p className="text-xs leading-relaxed" style={{ color: "var(--ink-muted)" }}>
              Pause. Verify. Protect. Financial fraud first-responder for Indian families. Kavach never declares any request risk-free and cannot block payments.
            </p>
            <p className="text-xs font-semibold" style={{ color: "var(--ink)" }}>
              {t.recover.noGuarantee}
            </p>
          </div>

          <div className="md:col-span-4 space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
              Product
            </p>
            <div className="flex flex-col gap-1.5 font-semibold">
              <Link href={`/${cfg.code}/check`}>Fraud Check Workspace</Link>
              <Link href={`/${cfg.code}/how-it-works`}>How KAVACH Works</Link>
              <Link href={`/${cfg.code}/guardian`}>Family Protection Dashboard</Link>
              <Link href={`/${cfg.code}/help/paid`}>Emergency Recovery (1930)</Link>
            </div>
          </div>

          <div className="md:col-span-3 space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
              Trust &amp; Governance
            </p>
            <div className="flex flex-col gap-1.5 font-semibold">
              <Link href={`/${cfg.code}/consent`}>{t.nav.consent}</Link>
              <Link href={`/${cfg.code}/privacy`}>{t.nav.privacy}</Link>
              <Link href={`/${cfg.code}/admin`}>Admin &amp; Eval Metrics</Link>
              <Link href={`/${cfg.code}/design-system`}>Design System</Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
