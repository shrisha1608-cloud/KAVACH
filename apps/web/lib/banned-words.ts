/**
 * Phrase-aware banned-word lint across all 5 Kavach locales.
 * "not guaranteed" and its translations are explicitly allowed.
 */

const ALLOWED_PHRASES: readonly RegExp[] = [
  /\bnot\s+guaranteed\b/gi,
  /உறுதி\s+இல்லை/g,
  /गारंटी\s+नहीं\s+है/g,
  /హామీ\s+లేదు/g,
  /ഉറപ്പില്ല/g,
];

export const BANNED_PATTERNS: Record<string, readonly RegExp[]> = {
  en: [
    /\bsafe\b/i,
    /\bgenuine\b/i,
    /\blegit\b/i,
    /\blegitimate\b/i,
    /100\s*%/i,
    /\bguaranteed\b/i,
    /\bverified\s+(?:safe|genuine)\b/i,
  ],
  ta: [/பாதுகாப்பானது/, /உண்மையானது/],
  hi: [/सुरक्षित/, /असली\s+है/],
  te: [/సురక్షితం/, /నిజమైనది/],
  ml: [/സുരക്ഷിതം/, /യഥാർത്ഥമാണ്/],
};

export function findBannedWords(text: string, locale?: string): string[] {
  let scrubbed = text || "";
  for (const allow of ALLOWED_PHRASES) {
    scrubbed = scrubbed.replace(allow, " ");
  }

  const localesToCheck = locale && BANNED_PATTERNS[locale] ? [locale, "en"] : Object.keys(BANNED_PATTERNS);
  const hits: string[] = [];
  for (const loc of new Set(localesToCheck)) {
    for (const rx of BANNED_PATTERNS[loc] ?? []) {
      const m = rx.exec(scrubbed);
      if (m) {
        hits.push(`${loc}:${m[0]}`);
      }
    }
  }
  return hits;
}
