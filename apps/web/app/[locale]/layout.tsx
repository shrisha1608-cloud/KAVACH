import Link from "next/link";
import { ChevronDown, PhoneCall } from "lucide-react";
import { FontSizeControl } from "@/components/kavach/FontSizeControl";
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
    <div lang={cfg.code} data-script={cfg.script} className="min-h-screen flex flex-col bg-canvas text-ink">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-3 focus:rounded-xl focus:bg-brand focus:text-brand-ink focus:font-bold"
      >
        Skip to main content
      </a>
      {/* Slim Emergency 1930 Bar */}
      <div className="w-full px-4 py-2 text-xs sm:text-sm bg-[#0F1D3A] text-[#F4F6FA]">
        <div className="max-w-6xl mx-auto flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-semibold">
            <PhoneCall size={14} aria-hidden="true" className="text-[#2DD4BF] shrink-0" />
            <span>{t.emergencyBar.text}</span>
          </div>
          <div className="flex items-center gap-4">
            <a href="tel:1930" className="underline font-semibold text-[#2DD4BF] min-h-[32px] inline-flex items-center">
              {t.emergencyBar.call}
            </a>
            <Link href={`/${cfg.code}/help/paid`} className="underline min-h-[32px] inline-flex items-center">
              {t.emergencyBar.link} →
            </Link>
          </div>
        </div>
      </div>

      {/* Single-Row Sticky Header with Judges Dropdown */}
      <header className="sticky top-0 z-30 border-b border-edge bg-surface/95 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-4 py-2.5 flex flex-wrap items-center justify-between gap-3">
          <Link
            href={`/${cfg.code}`}
            className="inline-flex items-center gap-2.5 min-h-[44px] text-ink shrink-0"
          >
            <KavachShieldLogo size={34} />
            <span className="font-display font-bold text-lg tracking-tight">{t.brand.name}</span>
          </Link>

          <nav aria-label="Main navigation" className="flex flex-wrap items-center gap-1 text-sm font-semibold">
            <Link href={`/${cfg.code}`} className="min-h-[44px] px-2.5 rounded-control inline-flex items-center hover:bg-surface-subtle">
              {t.nav.home}
            </Link>
            <Link
              href={`/${cfg.code}/check`}
              className="min-h-[44px] px-3 rounded-control inline-flex items-center bg-brand-tint text-brand"
            >
              {t.nav.check}
            </Link>
            <Link href={`/${cfg.code}/how-it-works`} className="min-h-[44px] px-2.5 rounded-control inline-flex items-center hover:bg-surface-subtle">
              {t.nav.howItWorks}
            </Link>
            <Link href={`/${cfg.code}/guardian`} className="min-h-[44px] px-2.5 rounded-control inline-flex items-center hover:bg-surface-subtle">
              {t.nav.guardian}
            </Link>
            <Link href={`/${cfg.code}/help/paid`} className="min-h-[44px] px-2.5 rounded-control inline-flex items-center hover:bg-surface-subtle">
              {t.nav.emergency}
            </Link>

            {/* Judges Dropdown Menu */}
            <details className="relative">
              <summary className="list-none cursor-pointer min-h-[44px] px-2.5 rounded-control inline-flex items-center gap-1 text-accent hover:bg-surface-subtle">
                <span>{t.nav.judges}</span>
                <ChevronDown size={15} aria-hidden="true" />
              </summary>
              <div className="absolute right-0 mt-1.5 w-48 rounded-card border border-edge bg-surface shadow-card p-1.5 z-40 flex flex-col text-xs font-semibold">
                <Link href={`/${cfg.code}/demo`} className="min-h-[44px] px-3 rounded-control flex items-center hover:bg-surface-subtle">
                  {t.nav.simulator}
                </Link>
                <Link href={`/${cfg.code}/operator`} className="min-h-[44px] px-3 rounded-control flex items-center hover:bg-surface-subtle">
                  {t.nav.operator}
                </Link>
                <Link href={`/${cfg.code}/admin`} className="min-h-[44px] px-3 rounded-control flex items-center hover:bg-surface-subtle">
                  {t.nav.admin}
                </Link>
                <Link href={`/${cfg.code}/design-system`} className="min-h-[44px] px-3 rounded-control flex items-center hover:bg-surface-subtle">
                  {t.nav.designSystem}
                </Link>
              </div>
            </details>

            <FontSizeControl />
            <ThemeToggle />
          </nav>

          <LanguageSwitcher activeLocale={cfg.code} />
        </div>
      </header>

      <main id="main-content" className="flex-1 max-w-6xl w-full mx-auto px-4 py-8 sm:py-10">{children}</main>

      <footer className="border-t border-edge bg-surface mt-12">
        <div className="max-w-6xl mx-auto px-4 py-8 grid grid-cols-1 md:grid-cols-12 gap-6 text-sm">
          <div className="md:col-span-6 space-y-2">
            <div className="flex items-center gap-2">
              <KavachShieldLogo size={26} />
              <span className="font-display font-bold text-base">{t.brand.name}</span>
            </div>
            <p className="text-xs text-ink-muted leading-relaxed">{t.brand.subtitle}</p>
            <p className="text-xs font-semibold text-ink">{t.recover.noGuarantee}</p>
          </div>
          <div className="md:col-span-3 flex flex-col gap-1.5 font-semibold text-xs">
            <Link href={`/${cfg.code}/check`} className="min-h-[36px] inline-flex items-center hover:underline">{t.nav.check}</Link>
            <Link href={`/${cfg.code}/how-it-works`} className="min-h-[36px] inline-flex items-center hover:underline">{t.nav.howItWorks}</Link>
            <Link href={`/${cfg.code}/guardian`} className="min-h-[36px] inline-flex items-center hover:underline">{t.nav.guardian}</Link>
            <Link href={`/${cfg.code}/help/paid`} className="min-h-[36px] inline-flex items-center hover:underline">{t.nav.emergency}</Link>
          </div>
          <div className="md:col-span-3 flex flex-col gap-1.5 font-semibold text-xs">
            <Link href={`/${cfg.code}/consent`} className="min-h-[36px] inline-flex items-center hover:underline">{t.nav.consent}</Link>
            <Link href={`/${cfg.code}/privacy`} className="min-h-[36px] inline-flex items-center hover:underline">{t.nav.privacy}</Link>
            <Link href={`/${cfg.code}/demo`} className="min-h-[36px] inline-flex items-center hover:underline">{t.nav.simulator}</Link>
            <Link href={`/${cfg.code}/admin`} className="min-h-[36px] inline-flex items-center hover:underline">{t.nav.admin}</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
