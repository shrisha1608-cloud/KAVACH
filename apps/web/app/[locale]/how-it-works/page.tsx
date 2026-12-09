import Link from "next/link";
import {
  ArrowRight,
  Cpu,
  FileSearch,
  Forward,
  MessageSquareWarning,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { Card } from "@/components/ui/Card";
import { getLocaleConfig } from "@/i18n/locales";

const STEPS = [
  {
    num: "01",
    icon: <MessageSquareWarning size={22} />,
    title: "Receive a suspicious request",
    desc: "A WhatsApp message, screenshot, KYC link, APK file, QR code, or urgent call asks for money, an OTP, or an app install.",
  },
  {
    num: "02",
    icon: <Forward size={22} />,
    title: "Forward it to KAVACH",
    desc: "Forward the message on WhatsApp or paste/upload it directly in KAVACH's Fraud Check workspace in Tamil or English.",
  },
  {
    num: "03",
    icon: <Cpu size={22} />,
    title: "AI analyses the content",
    desc: "KAVACH extracts UPI IDs, URLs, claimed regulators (like SEBI or CBI), promised returns, and pressure phrases—treating all input strictly as untrusted data.",
  },
  {
    num: "04",
    icon: <FileSearch size={22} />,
    title: "Deterministic verification checks run",
    desc: "Rules check SEBI @valid UPI patterns, homoglyph spoofs, brand impersonation domains, scam templates, and official registry links—with zero scraping.",
  },
  {
    num: "05",
    icon: <ShieldCheck size={22} />,
    title: "KAVACH explains the risk clearly",
    desc: "The deterministic engine sets the verdict (HIGH RISK / NEEDS VERIFICATION / NO KNOWN RED FLAGS) and lists exactly what was checked and what could not be checked.",
  },
  {
    num: "06",
    icon: <UserCheck size={22} />,
    title: "You choose the next action",
    desc: "Pause before paying, verify via an official link, alert your consented family guardian on STOP, or open the 1930 Emergency Recovery pack if money was already sent.",
  },
];

export default async function HowItWorksPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const cfg = getLocaleConfig(locale);

  return (
    <div className="space-y-10">
      <div className="max-w-3xl space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--accent)" }}>
          How KAVACH Works
        </p>
        <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">
          Six clear steps from suspicious message to confident family action
        </h1>
        <p className="text-base leading-relaxed" style={{ color: "var(--ink-muted)" }}>
          KAVACH combines deterministic fraud rules with plain-language explanations so senior citizens never have to decode technical jargon under pressure.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {STEPS.map((s) => (
          <Card key={s.num} className="space-y-3">
            <div className="flex items-center justify-between">
              <span
                className="w-11 h-11 rounded-2xl inline-flex items-center justify-center"
                style={{ backgroundColor: "var(--accent-tint)", color: "var(--accent)" }}
              >
                {s.icon}
              </span>
              <span className="text-xs font-mono font-semibold" style={{ color: "var(--ink-muted)" }}>
                STEP {s.num}
              </span>
            </div>
            <h2 className="text-lg font-semibold">{s.title}</h2>
            <p className="text-sm leading-relaxed" style={{ color: "var(--ink-muted)" }}>
              {s.desc}
            </p>
          </Card>
        ))}
      </div>

      <Card className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <h2 className="text-xl font-semibold">Rules decide. AI explains. Never guesses.</h2>
          <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
            Try forwarding a realistic scam example right now in our interactive Fraud Check workspace.
          </p>
        </div>
        <Link
          href={`/${cfg.code}/check`}
          className="min-h-[50px] px-6 py-3 rounded-2xl font-semibold inline-flex items-center gap-2 shrink-0"
          style={{ backgroundColor: "var(--brand)", color: "var(--brand-ink)" }}
        >
          <span>Open Fraud Check</span>
          <ArrowRight size={18} />
        </Link>
      </Card>
    </div>
  );
}
