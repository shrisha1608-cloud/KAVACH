import en from "@/messages/en.json";
import hi from "@/messages/hi.json";
import ml from "@/messages/ml.json";
import ta from "@/messages/ta.json";
import te from "@/messages/te.json";

export type Messages = typeof en;

const BUNDLES: Record<string, Messages> = {
  en,
  ta: ta as unknown as Messages,
  hi: hi as unknown as Messages,
  te: te as unknown as Messages,
  ml: ml as unknown as Messages,
};

export function getMessages(locale: string): Messages {
  return BUNDLES[locale] ?? BUNDLES.ta;
}
