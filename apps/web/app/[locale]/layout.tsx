import Link from "next/link";
import { getMessages } from "@/lib/messages";

export function generateStaticParams() {
  return [{ locale: "ta" }, { locale: "en" }];
}

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const activeLocale = locale === "en" ? "en" : "ta";
  const otherLocale = activeLocale === "en" ? "ta" : "en";
  const t = getMessages(activeLocale);

  return (
    <div lang={activeLocale} className="min-h-screen flex flex-col">
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-3xl mx-auto px-4 py-4 flex items-center justify-between gap-4">
          <Link href={`/${activeLocale}`} className="font-bold text-xl text-slate-900">
            {t.brand}
          </Link>
          <nav className="flex items-center gap-4 text-sm font-medium">
            <Link href={`/${activeLocale}`} className="text-slate-700 hover:text-slate-950">
              {t.nav.home}
            </Link>
            <Link href={`/${activeLocale}/consent`} className="text-slate-700 hover:text-slate-950">
              {t.nav.consent}
            </Link>
            <Link href={`/${activeLocale}/privacy`} className="text-slate-700 hover:text-slate-950">
              {t.nav.privacy}
            </Link>
            <Link
              href={`/${otherLocale}`}
              className="px-3 py-1 rounded border border-slate-400 text-slate-900 hover:bg-slate-100"
            >
              {t.nav.switchLang}
            </Link>
          </nav>
        </div>
      </header>
      <main className="flex-1 max-w-3xl w-full mx-auto px-4 py-8">{children}</main>
    </div>
  );
}
