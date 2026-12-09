import React from "react";
import Link from "next/link";
import { LOCALES } from "@/i18n/locales";

export function LanguageSwitcher({
  activeLocale,
  subpath = "",
}: {
  activeLocale: string;
  subpath?: string;
}) {
  return (
    <nav
      aria-label="Language switcher"
      className="inline-flex flex-wrap items-center gap-1 p-1 rounded-2xl border"
      style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
    >
      {LOCALES.map((loc) => {
        const isCurrent = loc.code === activeLocale;
        const href = `/${loc.code}${subpath}`;
        return (
          <Link
            key={loc.code}
            href={href}
            hrefLang={loc.code}
            aria-current={isCurrent ? "true" : undefined}
            className="min-h-[40px] px-3 py-1.5 rounded-xl text-sm font-semibold transition-all inline-flex items-center justify-center"
            style={
              isCurrent
                ? {
                    backgroundColor: "var(--brand)",
                    color: "var(--brand-ink)",
                    boxShadow: "0 1px 2px rgba(27,29,42,0.12)",
                  }
                : {
                    backgroundColor: "transparent",
                    color: "var(--ink)",
                  }
            }
          >
            {loc.nativeName}
          </Link>
        );
      })}
    </nav>
  );
}
