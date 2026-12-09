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
      {/* Always-visible calm emergency strip */}
      <div
        className="w-full px-4 py-2 text-xs sm:text-sm"
        style={{ backgroundColor: "#1B1D2A", color: "#F4F2EC" }}
      >
        <div className="max-w-5xl mx-auto flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-semibold">
            <PhoneCall size={15} aria-hidden="true" />
            <span>Already paid? Call 1930 immediately.</span>
          </div>
          <div className="flex items-center gap-4">
            <a href="tel:1930" className="underline font-semibold">
              Call 1930
            </a>
            <Link href={`/${cfg.code}/help/paid`} className="underline">
              Emergency action pack →
            </Link>
          </div>
        </div>
      </div>

      {/* Sticky top navigation */}
      <header
        className="sticky top-0 z-30 border-b backdrop-blur-md"
        style={{
          backgroundColor: "color-mix(in srgb, var(--surface) 92%, transparent)",
          borderColor: "var(--border)",
        }}
      >
        <div className="max-w-5xl mx-auto px-4 py-3 flex flex-col gap-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Link
              href={`/${cfg.code}`}
              className="inline-flex items-center gap-2.5 font-semibold text-xl min-h-[44px]"
              style={{ color: "var(--ink)" }}
            >
              <KavachShieldLogo size={34} />
              <span>{t.brand.name}</span>
            </Link>

            <nav className="flex flex-wrap items-center gap-1 sm:gap-2 text-sm font-semibold">
              <Link
                href={`/${cfg.code}`}
                className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-80"
              >
                {t.nav.home}
              </Link>
              <Link
                href={`/${cfg.code}/demo`}
                className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-80"
              >
                Demo
              </Link>
              <Link
                href={`/${cfg.code}/guardian`}
                className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-80"
              >
                Guardian
              </Link>
              <Link
                href={`/${cfg.code}/operator`}
                className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-80"
              >
                Operator
              </Link>
              <Link
                href={`/${cfg.code}/admin`}
                className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-80"
              >
                Admin
              </Link>
              <Link
                href={`/${cfg.code}/help/paid`}
                className="min-h-[44px] px-3 rounded-xl inline-flex items-center hover:opacity-80"
              >
                1930 Help
              </Link>
              <ThemeToggle />
            </nav>
          </div>

          <div className="flex items-center justify-between gap-2">
            <LanguageSwitcher activeLocale={cfg.code} />
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-5xl w-full mx-auto px-4 py-8 sm:py-10">{children}</main>

      <footer
        className="border-t mt-12"
        style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
      >
        <div className="max-w-5xl mx-auto px-4 py-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-sm">
          <div className="flex items-center gap-2.5">
            <KavachShieldLogo size={26} />
            <div>
              <p className="font-semibold" style={{ color: "var(--ink)" }}>
                {t.brand.name}
              </p>
              <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
                {t.recover.noGuarantee}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-4 font-semibold" style={{ color: "var(--ink-muted)" }}>
            <Link href={`/${cfg.code}/consent`}>{t.nav.consent}</Link>
            <Link href={`/${cfg.code}/privacy`}>{t.nav.privacy}</Link>
            <Link href={`/${cfg.code}/help/paid`}>1930 Emergency</Link>
            <Link href={`/${cfg.code}/design-system`}>{t.nav.designSystem}</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
