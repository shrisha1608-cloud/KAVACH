import type { Metadata } from "next";
import {
  Inter,
  Noto_Sans_Devanagari,
  Noto_Sans_Malayalam,
  Noto_Sans_Tamil,
  Noto_Sans_Telugu,
} from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], weight: ["400", "600"], variable: "--font-latin", display: "swap" });
const notoTamil = Noto_Sans_Tamil({ subsets: ["tamil"], weight: ["400", "600"], variable: "--font-tamil", display: "swap" });
const notoDevanagari = Noto_Sans_Devanagari({ subsets: ["devanagari"], weight: ["400", "600"], variable: "--font-devanagari", display: "swap" });
const notoTelugu = Noto_Sans_Telugu({ subsets: ["telugu"], weight: ["400", "600"], variable: "--font-telugu", display: "swap" });
const notoMalayalam = Noto_Sans_Malayalam({ subsets: ["malayalam"], weight: ["400", "600"], variable: "--font-malayalam", display: "swap" });

export const metadata: Metadata = {
  title: "Kavach — Forward it before you pay",
  description: "A WhatsApp-first pause button for household money decisions in India.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const fontVars = [
    inter.variable,
    notoTamil.variable,
    notoDevanagari.variable,
    notoTelugu.variable,
    notoMalayalam.variable,
  ].join(" ");

  return (
    <html lang="ta" className={fontVars}>
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
