"use client";

import React, { useState } from "react";
import { AlertTriangle, Check, CheckCircle2, Copy, ExternalLink, PhoneCall } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { getMessages } from "@/lib/messages";

const RECOVERY_STEPS = [
  {
    id: "call_1930",
    title: "1. Call India's Cybercrime Helpline 1930 immediately",
    desc: "Report the unauthorized/fraudulent transfer with your 12-digit UPI Ref / UTR number and exact transfer time.",
  },
  {
    id: "call_bank",
    title: "2. Call your bank's official fraud helpline",
    desc: "Use the number printed on the back of your debit/credit card or inside your official bank app to log a fraud dispute.",
  },
  {
    id: "file_ncrp",
    title: "3. File a formal complaint on the NCRP Portal",
    desc: "Submit your transaction details and screenshots at https://cybercrime.gov.in using the pre-filled draft below.",
  },
  {
    id: "preserve_evidence",
    title: "4. Preserve all transaction evidence",
    desc: "Save screenshots of the WhatsApp chat, beneficiary UPI ID, bank SMS alerts, and UPI payment receipt.",
  },
  {
    id: "block_scammer",
    title: "5. Block the sender & inform your family",
    desc: "Do not pay any 'release fee' or 'refund fee'. Inform a trusted family member right away.",
  },
];

export default function AlreadyPaidPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = React.use(params);
  const t = getMessages(locale);

  const [completed, setCompleted] = useState<Record<string, boolean>>({});
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const doneCount = Object.values(completed).filter(Boolean).length;
  const pct = Math.round((doneCount / RECOVERY_STEPS.length) * 100);

  const callScript =
    "Hello, I am reporting an urgent digital financial fraud payment of ₹[AMOUNT] " +
    "made at [TIME] via UPI Ref/UTR [12-DIGIT UTR] to beneficiary [UPI ID / ACCOUNT]. " +
    "Please register a 1930 cyber fraud complaint immediately.";

  const ncrpDraft =
    "Incident Summary: Suspected financial fraud transfer.\n" +
    "Amount: ₹[AMOUNT] | Date & Time: [DATE_TIME] | UPI Ref / UTR: [12-DIGIT UTR]\n" +
    "Beneficiary UPI ID / Account: [BENEFICIARY]\n" +
    "My Bank: [BANK_NAME] | Reported to 1930 & Bank Fraud Desk.\n" +
    "Evidence screenshots attached.";

  function copyText(key: string, value: string) {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      void navigator.clipboard.writeText(value);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 1800);
    }
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Emergency Hero Banner */}
      <div
        className="rounded-3xl border-2 p-6 sm:p-8 space-y-5"
        style={{
          backgroundColor: "var(--verdict-stop-bg)",
          borderColor: "var(--verdict-stop)",
        }}
      >
        <div className="flex items-start gap-3.5">
          <AlertTriangle
            size={30}
            className="shrink-0 mt-1"
            style={{ color: "var(--verdict-stop)" }}
            aria-hidden="true"
          />
          <div className="space-y-2">
            <span
              className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block"
              style={{ backgroundColor: "var(--verdict-stop)", color: "var(--verdict-stop-ink)" }}
            >
              Emergency Financial Fraud Recovery
            </span>
            <h1 className="text-2xl sm:text-3xl font-semibold" style={{ color: "var(--ink)" }}>
              Already transferred money? Complete these 5 steps within 15 minutes.
            </h1>
            <p className="text-base font-semibold" style={{ color: "var(--verdict-stop)" }}>
              {t.recover.noGuarantee}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-3">
          <a
            href="tel:1930"
            className="min-h-[54px] px-7 py-3.5 rounded-2xl font-semibold inline-flex items-center gap-2 text-base"
            style={{ backgroundColor: "var(--verdict-stop)", color: "var(--verdict-stop-ink)" }}
          >
            <PhoneCall size={20} aria-hidden="true" />
            <span>Call 1930 Helpline Now</span>
          </a>
          <a
            href="https://cybercrime.gov.in"
            target="_blank"
            rel="noopener noreferrer"
            className="min-h-[54px] px-6 py-3.5 rounded-2xl border font-semibold inline-flex items-center gap-2 text-base"
            style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--ink)" }}
          >
            <span>Open NCRP Portal (cybercrime.gov.in)</span>
            <ExternalLink size={18} aria-hidden="true" />
          </a>
        </div>
      </div>

      {/* Interactive Step-by-Step Progress Tracker */}
      <Card className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-xl font-semibold">Action Checklist ({doneCount} of {RECOVERY_STEPS.length} completed)</h2>
            <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
              Tap each step as you complete it to track your progress.
            </p>
          </div>
          <span className="text-sm font-semibold font-mono" style={{ color: "var(--accent)" }}>
            {pct}%
          </span>
        </div>

        <div className="h-2.5 w-full rounded-full overflow-hidden" style={{ backgroundColor: "var(--surface-subtle)" }}>
          <div
            className="h-full transition-all"
            style={{ width: `${pct}%`, backgroundColor: "var(--accent)" }}
          />
        </div>

        <div className="space-y-2.5">
          {RECOVERY_STEPS.map((step) => {
            const isDone = Boolean(completed[step.id]);
            return (
              <button
                key={step.id}
                type="button"
                onClick={() => setCompleted((prev) => ({ ...prev, [step.id]: !prev[step.id] }))}
                className="w-full text-left rounded-2xl border p-4 flex items-start gap-3 transition-colors"
                style={{
                  backgroundColor: isDone ? "var(--accent-tint)" : "var(--surface)",
                  borderColor: isDone ? "var(--accent)" : "var(--border)",
                }}
              >
                <CheckCircle2
                  size={22}
                  className="shrink-0 mt-0.5"
                  style={{ color: isDone ? "var(--accent)" : "var(--ink-muted)" }}
                />
                <div className="space-y-0.5">
                  <p className={`font-semibold text-base ${isDone ? "line-through opacity-75" : ""}`}>
                    {step.title}
                  </p>
                  <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
                    {step.desc}
                  </p>
                </div>
              </button>
            );
          })}
        </div>
      </Card>

      {/* Ready-to-Use 1930 Script & NCRP Draft */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <Card className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-lg font-semibold">1930 Call Script</h2>
            <button
              type="button"
              onClick={() => copyText("script", callScript)}
              className="min-h-[40px] px-3 rounded-xl border text-xs font-semibold inline-flex items-center gap-1.5"
              style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}
            >
              {copiedKey === "script" ? <Check size={14} /> : <Copy size={14} />}
              <span>{copiedKey === "script" ? "Copied" : "Copy"}</span>
            </button>
          </div>
          <p
            className="rounded-xl border p-3.5 text-sm leading-relaxed"
            style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
          >
            {callScript}
          </p>
        </Card>

        <Card className="space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-lg font-semibold">Pre-Filled NCRP Draft</h2>
            <button
              type="button"
              onClick={() => copyText("ncrp", ncrpDraft)}
              className="min-h-[40px] px-3 rounded-xl border text-xs font-semibold inline-flex items-center gap-1.5"
              style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}
            >
              {copiedKey === "ncrp" ? <Check size={14} /> : <Copy size={14} />}
              <span>{copiedKey === "ncrp" ? "Copied" : "Copy"}</span>
            </button>
          </div>
          <pre
            className="rounded-xl border p-3.5 text-xs whitespace-pre-wrap font-mono leading-relaxed"
            style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
          >
            {ncrpDraft}
          </pre>
        </Card>
      </div>
    </div>
  );
}
