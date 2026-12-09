export interface LocaleConfig {
  code: string;
  nativeName: string;
  englishName: string;
  intlLocale: string;
  script: "latin" | "indic";
  fontVar: string;
}

/**
 * Single source of truth for supported locales.
 * To add a 6th language or swap ml -> kn, update this array, add messages/<code>.json, and load its next/font.
 */
export const LOCALES: readonly LocaleConfig[] = [
  {
    code: "ta",
    nativeName: "தமிழ்",
    englishName: "Tamil",
    intlLocale: "ta-IN",
    script: "indic",
    fontVar: "--font-tamil",
  },
  {
    code: "en",
    nativeName: "English",
    englishName: "English",
    intlLocale: "en-IN",
    script: "latin",
    fontVar: "--font-latin",
  },
  {
    code: "hi",
    nativeName: "हिन्दी",
    englishName: "Hindi",
    intlLocale: "hi-IN",
    script: "indic",
    fontVar: "--font-devanagari",
  },
  {
    code: "te",
    nativeName: "తెలుగు",
    englishName: "Telugu",
    intlLocale: "te-IN",
    script: "indic",
    fontVar: "--font-telugu",
  },
  {
    code: "ml",
    nativeName: "മലയാളം",
    englishName: "Malayalam",
    intlLocale: "ml-IN",
    script: "indic",
    fontVar: "--font-malayalam",
  },
] as const;

export type LocaleCode = (typeof LOCALES)[number]["code"];

export const DEFAULT_LOCALE: LocaleCode = "ta";

export const LOCALE_CODES: readonly string[] = LOCALES.map((l) => l.code);

export function getLocaleConfig(code: string): LocaleConfig {
  return LOCALES.find((l) => l.code === code) ?? LOCALES[0];
}
