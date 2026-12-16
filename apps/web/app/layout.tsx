import type { Metadata } from "next";
import localFont from "next/font/local";
import "./globals.css";

const display = localFont({
  src: "../node_modules/@fontsource-variable/plus-jakarta-sans/files/plus-jakarta-sans-latin-wght-normal.woff2",
  weight: "400 700",
  variable: "--font-display",
  display: "swap",
});
const inter = localFont({
  src: "../node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
  weight: "400 700",
  variable: "--font-latin",
  display: "swap",
});
const notoTamil = localFont({
  src: "../node_modules/@fontsource-variable/noto-sans-tamil/files/noto-sans-tamil-tamil-wght-normal.woff2",
  weight: "400 700",
  variable: "--font-tamil",
  display: "swap",
});
const notoDevanagari = localFont({
  src: "../node_modules/@fontsource-variable/noto-sans-devanagari/files/noto-sans-devanagari-devanagari-wght-normal.woff2",
  weight: "400 700",
  variable: "--font-devanagari",
  display: "swap",
});
const notoTelugu = localFont({
  src: "../node_modules/@fontsource-variable/noto-sans-telugu/files/noto-sans-telugu-telugu-wght-normal.woff2",
  weight: "400 700",
  variable: "--font-telugu",
  display: "swap",
});
const notoMalayalam = localFont({
  src: "../node_modules/@fontsource-variable/noto-sans-malayalam/files/noto-sans-malayalam-malayalam-wght-normal.woff2",
  weight: "400 700",
  variable: "--font-malayalam",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Kavach — Forward it before you pay",
  description: "A WhatsApp-first pause button for household money decisions in India.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const fontVars = [
    display.variable,
    inter.variable,
    notoTamil.variable,
    notoDevanagari.variable,
    notoTelugu.variable,
    notoMalayalam.variable,
  ].join(" ");

  return (
    <html lang="ta" className={fontVars}>
      <body className="min-h-screen antialiased bg-canvas text-ink font-sans">{children}</body>
    </html>
  );
}
