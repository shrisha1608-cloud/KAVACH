import en from "@/messages/en.json";
import ta from "@/messages/ta.json";

export type Locale = "ta" | "en";
export type Messages = typeof en;

export function getMessages(locale: string): Messages {
  return locale === "en" ? en : (ta as unknown as Messages);
}
