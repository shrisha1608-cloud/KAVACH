import Link from "next/link";
import {
  AlertOctagon,
  ArrowRight,
  CheckCircle2,
  EyeOff,
  FileSearch,
  Lock,
  MessageSquareWarning,
  PhoneCall,
  ShieldAlert,
  Users,
  XCircle,
} from "lucide-react";
import { InteractiveVerdictTabs } from "@/components/kavach/InteractiveVerdictTabs";
import { KavachShieldLogo } from "@/components/kavach/KavachShieldLogo";
import { VerdictBadge } from "@/components/kavach/VerdictBadge";
import { Card } from "@/components/ui/Card";
import { LOCALES, getLocaleConfig } from "@/i18n/locales";
import { getMessages } from "@/lib/messages";

export default async function LandingPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const cfg = getLocaleConfig(locale);
  const t = getMessages(cfg.code);

  return (
    <div className="space-y-16">
      {/* HERO: Asymmetric Fintech-Security Editorial Layout */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center pt-2">
        <div className="lg:col-span-6 space-y-6">
          <div
            className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border text-xs font-semibold"
            style={{
              backgroundColor: "var(--accent-tint)",
              borderColor: "var(--border)",
              color: "var(--accent)",
            }}
          >
            <KavachShieldLogo size={18} />
            <span>Pause. Verify. Protect. · Indian Families</span>
          </div>

          <h1
            className="text-4xl sm:text-5xl font-semibold tracking-tight leading-[1.12]"
            style={{ color: "var(--ink)" }}
          >
            Think Twice.
            <br />
            Transfer Once.
          </h1>

          <p className="text-lg leading-relaxed" style={{ color: "var(--ink-muted)" }}>
            KAVACH helps senior citizens and Indian families verify suspicious investment messages, UPI requests, KYC links, and screenshots{" "}
            <strong style={{ color: "var(--ink)" }}>before</strong> sending money—and guides immediate 1930 recovery steps if money was already sent.
          </p>

          <div className="flex flex-wrap gap-3 pt-1">
            <Link
              href={`/${cfg.code}/check`}
              className="min-h-[54px] px-6 py-3.5 rounded-2xl font-semibold inline-flex items-center gap-2.5 transition-opacity hover:opacity-95"
              style={{ backgroundColor: "var(--brand)", color: "var(--brand-ink)" }}
            >
              <span>Check a Suspicious Message</span>
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
            <Link
              href={`/${cfg.code}/how-it-works`}
              className="min-h-[54px] px-6 py-3.5 rounded-2xl border font-semibold inline-flex items-center gap-2 transition-colors"
              style={{
                backgroundColor: "var(--surface)",
                borderColor: "var(--border)",
                color: "var(--ink)",
              }}
            >
              <span>See How It Works</span>
            </Link>
          </div>

          <div
            className="grid grid-cols-3 gap-3 pt-3 border-t text-xs"
            style={{ borderColor: "var(--border)" }}
          >
            <div>
              <p className="font-semibold text-base" style={{ color: "var(--ink)" }}>Rules First</p>
              <p style={{ color: "var(--ink-muted)" }}>Deterministic verdict</p>
            </div>
            <div>
              <p className="font-semibold text-base" style={{ color: "var(--ink)" }}>Tamil &amp; EN</p>
              <p style={{ color: "var(--ink-muted)" }}>+ HI, TE, ML ready</p>
            </div>
            <div>
              <p className="font-semibold text-base" style={{ color: "var(--ink)" }}>Zero Spying</p>
              <p style={{ color: "var(--ink-muted)" }}>Consent-gated alerts</p>
            </div>
          </div>
        </div>

        {/* HERO VISUAL: Realistic KAVACH Product Analysis Preview */}
        <div className="lg:col-span-6">
          <div
            className="rounded-3xl border overflow-hidden"
            style={{
              backgroundColor: "var(--surface)",
              borderColor: "var(--border)",
              boxShadow: "0 18px 45px -20px rgba(15, 29, 58, 0.22)",
            }}
          >
            {/* Top preview bar */}
            <div
              className="px-5 py-3.5 border-b flex items-center justify-between"
              style={{ backgroundColor: "#0F1D3A", color: "#FFFFFF", borderColor: "var(--border)" }}
            >
              <div className="flex items-center gap-2">
                <KavachShieldLogo size={24} />
                <span className="text-sm font-semibold">KAVACH Risk Analysis</span>
              </div>
              <span
                className="text-xs font-semibold px-2.5 py-0.5 rounded-full"
                style={{ backgroundColor: "rgba(45, 212, 191, 0.16)", color: "#2DD4BF" }}
              >
                Sample Preview
              </span>
            </div>

            <div className="p-5 sm:p-6 space-y-5">
              {/* Suspicious incoming message */}
              <div
                className="rounded-2xl border p-4 space-y-1.5"
                style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
              >
                <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
                  Forwarded WhatsApp Message
                </p>
                <p className="text-sm font-medium leading-relaxed" style={{ color: "var(--ink)" }}>
                  &ldquo;SEBI-registered VIP trading advisor. Guaranteed 3% daily return. Transfer ₹25,000 today to{" "}
                  <span className="font-mono font-semibold">trade.profit@okaxis</span>.&rdquo;
                </p>
              </div>

              {/* Risk Classification Header */}
              <div
                className="rounded-2xl border-2 p-4 space-y-3"
                style={{
                  backgroundColor: "var(--verdict-stop-bg)",
                  borderColor: "var(--verdict-stop)",
                }}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span
                    className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full"
                    style={{ backgroundColor: "var(--verdict-stop)", color: "var(--verdict-stop-ink)" }}
                  >
                    HIGH RISK
                  </span>
                  <VerdictBadge verdict="STOP" locale={cfg.code} size="sm" />
                </div>

                <ul className="space-y-1.5 text-sm" style={{ color: "var(--ink)" }}>
                  <li className="flex items-start gap-2">
                    <XCircle size={16} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-stop)" }} />
                    <span>Claims SEBI registration, but UPI handle is not an official <code>@valid</code> handle.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <XCircle size={16} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-stop)" }} />
                    <span>Promises fixed 3% daily returns — a classic investment fraud pattern.</span>
                  </li>
                </ul>
              </div>

              {/* Next Action */}
              <div
                className="rounded-2xl border p-4 flex items-start justify-between gap-3"
                style={{ backgroundColor: "var(--brand-tint)", borderColor: "var(--border)" }}
              >
                <div className="space-y-0.5">
                  <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--brand)" }}>
                    Recommended Next Action
                  </p>
                  <p className="text-sm font-semibold" style={{ color: "var(--ink)" }}>
                    Do not transfer money. Verify any advisor on SEBI Check and alert your family guardian.
                  </p>
                </div>
                <Link
                  href={`/${cfg.code}/check`}
                  className="shrink-0 text-xs font-semibold px-3 py-2 rounded-xl"
                  style={{ backgroundColor: "var(--brand)", color: "var(--brand-ink)" }}
                >
                  Try Live →
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 1: The Problem KAVACH Solves */}
      <section className="space-y-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--accent)" }}>
            Why KAVACH Exists
          </p>
          <h2 className="text-2xl sm:text-3xl font-semibold">
            Scammers rely on urgency and isolation. A 15-second pause breaks the spell.
          </h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {[
            {
              icon: <MessageSquareWarning size={22} />,
              title: "Fake Investment & Trading Groups",
              desc: "WhatsApp groups impersonating SEBI-registered advisors promising 3% daily returns to personal UPI handles.",
            },
            {
              icon: <AlertOctagon size={22} />,
              title: "Digital Arrest & KYC Panic",
              desc: "Threats from fake CBI/TRAI officers or urgent bank-account suspension links engineered to stop victims from asking family.",
            },
            {
              icon: <ShieldAlert size={22} />,
              title: "Malicious APKs & Refund Traps",
              desc: "Fake .apk files, screen-sharing apps (AnyDesk), and UPI collect requests disguised as cashback or refunds.",
            },
          ].map((card) => (
            <Card key={card.title} className="space-y-3">
              <span
                className="w-11 h-11 rounded-2xl inline-flex items-center justify-center"
                style={{ backgroundColor: "var(--verdict-stop-bg)", color: "var(--verdict-stop)" }}
              >
                {card.icon}
              </span>
              <h3 className="text-lg font-semibold">{card.title}</h3>
              <p className="text-sm leading-relaxed" style={{ color: "var(--ink-muted)" }}>
                {card.desc}
              </p>
            </Card>
          ))}
        </div>
      </section>

      {/* SECTION 2: Check -> Protect -> Recover */}
      <section className="space-y-6">
        <div className="max-w-2xl space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--accent)" }}>
            Three Core Experiences
          </p>
          <h2 className="text-2xl sm:text-3xl font-semibold">Check → Protect → Recover</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <Card className="space-y-4 flex flex-col justify-between">
            <div className="space-y-3">
              <span
                className="w-11 h-11 rounded-2xl inline-flex items-center justify-center"
                style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
              >
                <FileSearch size={22} />
              </span>
              <h3 className="text-xl font-semibold">1. Check Before You Pay</h3>
              <p className="text-sm leading-relaxed" style={{ color: "var(--ink-muted)" }}>
                Paste text, upload a screenshot, check a URL, or upload a voice note. Deterministic rules inspect UPI handles, scam scripts, and links in seconds.
              </p>
            </div>
            <Link href={`/${cfg.code}/check`} className="text-sm font-semibold inline-flex items-center gap-1.5" style={{ color: "var(--accent)" }}>
              Open Fraud Check <ArrowRight size={15} />
            </Link>
          </Card>

          <Card className="space-y-4 flex flex-col justify-between">
            <div className="space-y-3">
              <span
                className="w-11 h-11 rounded-2xl inline-flex items-center justify-center"
                style={{ backgroundColor: "var(--accent-tint)", color: "var(--accent)" }}
              >
                <Users size={22} />
              </span>
              <h3 className="text-xl font-semibold">2. Protect Family (With Consent)</h3>
              <p className="text-sm leading-relaxed" style={{ color: "var(--ink-muted)" }}>
                On HIGH RISK alerts, a trusted adult child receives a privacy-preserving alert—without seeing private messages unless explicitly shared.
              </p>
            </div>
            <Link href={`/${cfg.code}/guardian`} className="text-sm font-semibold inline-flex items-center gap-1.5" style={{ color: "var(--accent)" }}>
              View Family Dashboard <ArrowRight size={15} />
            </Link>
          </Card>

          <Card className="space-y-4 flex flex-col justify-between">
            <div className="space-y-3">
              <span
                className="w-11 h-11 rounded-2xl inline-flex items-center justify-center"
                style={{ backgroundColor: "var(--verdict-pause-bg)", color: "var(--verdict-pause)" }}
              >
                <PhoneCall size={22} />
              </span>
              <h3 className="text-xl font-semibold">3. Emergency Recovery Pack</h3>
              <p className="text-sm leading-relaxed" style={{ color: "var(--ink-muted)" }}>
                Already paid? Get a step-by-step 15-minute checklist, 1930 call script, bank fraud guidance, and NCRP complaint draft—with zero false promises.
              </p>
            </div>
            <Link href={`/${cfg.code}/help/paid`} className="text-sm font-semibold inline-flex items-center gap-1.5" style={{ color: "var(--accent)" }}>
              Open Emergency Help <ArrowRight size={15} />
            </Link>
          </Card>
        </div>
      </section>

      {/* SECTION 3: Interactive Verdict Explainer */}
      <section className="space-y-5">
        <div className="space-y-1">
          <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--accent)" }}>
            Transparent Evidence Format
          </p>
          <h2 className="text-2xl sm:text-3xl font-semibold">Clear verdicts built for elders</h2>
          <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
            Every verdict states what was checked, what could not be checked, and one concrete action.
          </p>
        </div>
        <InteractiveVerdictTabs locale={cfg.code} />
      </section>

      {/* SECTION 4: Privacy, Trust & Languages */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <Card className="lg:col-span-7 space-y-4">
          <div className="flex items-center gap-2.5">
            <Lock size={20} style={{ color: "var(--accent)" }} />
            <h2 className="text-xl font-semibold">Privacy &amp; Trust by Design</h2>
          </div>
          <ul className="space-y-2.5 text-sm">
            {[
              "Never labels any payment request as risk-free or guarantees legitimacy.",
              "Deterministic rules decide every verdict; AI only extracts and explains evidence.",
              "Guardians see zero activity feeds, zero contacts, and zero content unless shared per incident.",
              "Raw screenshots and voice notes auto-delete after 24 hours; DELETE MY DATA erases records.",
            ].map((line) => (
              <li key={line} className="flex items-start gap-2.5">
                <CheckCircle2 size={18} className="shrink-0 mt-0.5" style={{ color: "var(--accent)" }} />
                <span>{line}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card className="lg:col-span-5 space-y-4 flex flex-col justify-between">
          <div className="space-y-2">
            <div className="flex items-center gap-2.5">
              <EyeOff size={20} style={{ color: "var(--accent)" }} />
              <h2 className="text-xl font-semibold">Supported Languages</h2>
            </div>
            <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
              Designed for Tamil &amp; English first, with Hindi, Telugu, and Malayalam built into the same script-aware typography system.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {LOCALES.map((loc) => (
              <Link
                key={loc.code}
                href={`/${loc.code}`}
                className="min-h-[44px] px-4 py-2 rounded-xl border text-sm font-semibold inline-flex items-center"
                style={{
                  backgroundColor: loc.code === cfg.code ? "var(--brand)" : "var(--surface-subtle)",
                  color: loc.code === cfg.code ? "var(--brand-ink)" : "var(--ink)",
                  borderColor: "var(--border)",
                }}
              >
                {loc.nativeName}
              </Link>
            ))}
          </div>
        </Card>
      </section>

      {/* FINAL CTA */}
      <section
        className="rounded-3xl p-8 sm:p-10 text-center space-y-5"
        style={{ backgroundColor: "#0F1D3A", color: "#FFFFFF" }}
      >
        <h2 className="text-2xl sm:text-3xl font-semibold">
          Received a doubtful payment request just now?
        </h2>
        <p className="text-sm sm:text-base max-w-xl mx-auto" style={{ color: "#CBD5E1" }}>
          Check it in seconds before you transfer money. Share with a family guardian only if you choose.
        </p>
        <div className="flex flex-wrap justify-center gap-3 pt-1">
          <Link
            href={`/${cfg.code}/check`}
            className="min-h-[52px] px-7 py-3.5 rounded-2xl font-semibold inline-flex items-center gap-2"
            style={{ backgroundColor: "#0D7A72", color: "#FFFFFF" }}
          >
            <span>Check a Suspicious Message</span>
            <ArrowRight size={18} />
          </Link>
          <Link
            href={`/${cfg.code}/help/paid`}
            className="min-h-[52px] px-6 py-3.5 rounded-2xl border font-semibold inline-flex items-center gap-2"
            style={{ borderColor: "rgba(255,255,255,0.28)", color: "#FFFFFF" }}
          >
            <PhoneCall size={17} />
            <span>Already Paid? 1930 Help</span>
          </Link>
        </div>
      </section>
    </div>
  );
}
