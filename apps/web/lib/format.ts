import { getLocaleConfig } from "@/i18n/locales";

/**
 * Format INR currency with Indian grouping (₹1,00,000) and Western digits in every locale.
 */
export function formatInr(amount: number): string {
  const formatted = new Intl.NumberFormat("en-IN", {
    maximumFractionDigits: 0,
    numberingSystem: "latn",
  }).format(amount);
  return `₹${formatted}`;
}

/**
 * Format date/time using the active Indian Intl locale with Western digits.
 */
export function formatDateTime(date: Date | string, localeCode: string): string {
  const cfg = getLocaleConfig(localeCode);
  const d = typeof date === "string" ? new Date(date) : date;
  return new Intl.DateTimeFormat(`${cfg.intlLocale}-u-nu-latn`, {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(d);
}
