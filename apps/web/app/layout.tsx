import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Kavach — Forward it before you pay",
  description: "A WhatsApp-first pause button for household money decisions in India.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ta">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
