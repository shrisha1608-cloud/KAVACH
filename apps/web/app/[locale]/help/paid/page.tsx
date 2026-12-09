import { AlertTriangle, CheckSquare, ExternalLink, PhoneCall } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { getLocaleConfig } from "@/i18n/locales";
import { getMessages } from "@/lib/messages";

export default async function AlreadyPaidPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const cfg = getLocaleConfig(locale);
  const t = getMessages(cfg.code);

  const checklist = [
    "Exact amount transferred (e.g. ₹20,000) and date/time of payment",
    "UPI Reference Number / UTR (12 digits) from your UPI app",
    "Beneficiary name and UPI ID or bank account number",
    "Your bank name, account number, and payment screenshots",
  ];

  const ncrpDraft =
    "Incident Summary: Financial fraud payment reported immediately.\n" +
    "Amount: ₹[AMOUNT] | Time: [TIME] | UTR/UPI Ref: [UTR]\n" +
    "Beneficiary UPI ID: [UPI_ID] | Reported to 1930 & Bank Fraud Desk.\n" +
    "Requesting immediate lien/freeze action under NCRP.";

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <div
        className="rounded-2xl border-2 p-6 space-y-4"
        style={{
          backgroundColor: "var(--verdict-stop-bg)",
          borderColor: "var(--verdict-stop)",
        }}
      >
        <div className="flex items-start gap-3">
          <AlertTriangle
            size={28}
            className="shrink-0 mt-1"
            style={{ color: "var(--verdict-stop)" }}
            aria-hidden="true"
          />
          <div className="space-y-2">
            <h1 className="text-2xl sm:text-3xl font-semibold" style={{ color: "var(--ink)" }}>
              Already paid? Act in the next 15 minutes.
            </h1>
            <p className="text-base font-semibold" style={{ color: "var(--verdict-stop)" }}>
              {t.recover.noGuarantee}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-3 pt-1">
          <a
            href="tel:1930"
            className="min-h-[52px] px-6 py-3 rounded-2xl font-semibold inline-flex items-center gap-2"
            style={{ backgroundColor: "var(--verdict-stop)", color: "var(--verdict-stop-ink)" }}
          >
            <PhoneCall size={20} aria-hidden="true" />
            <span>Call 1930 Now</span>
          </a>
          <a
            href="https://cybercrime.gov.in"
            target="_blank"
            rel="noopener noreferrer"
            className="min-h-[52px] px-6 py-3 rounded-2xl border font-semibold inline-flex items-center gap-2"
            style={{
              backgroundColor: "var(--surface)",
              borderColor: "var(--border)",
              color: "var(--ink)",
            }}
          >
            <span>Open NCRP Portal</span>
            <ExternalLink size={18} aria-hidden="true" />
          </a>
        </div>
      </div>

      <Card className="space-y-4">
        <h2 className="text-xl font-semibold">1. Keep these details ready before calling</h2>
        <ul className="space-y-2.5">
          {checklist.map((item) => (
            <li key={item} className="flex items-start gap-2.5 text-base">
              <CheckSquare
                size={20}
                className="shrink-0 mt-1"
                style={{ color: "var(--brand)" }}
                aria-hidden="true"
              />
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </Card>

      <Card className="space-y-3">
        <h2 className="text-xl font-semibold">2. Call 1930 &amp; your bank&apos;s fraud line</h2>
        <p className="text-base" style={{ color: "var(--ink-muted)" }}>
          Call the number on the back of your debit/credit card or inside your official bank app immediately after 1930. Ask them to log a disputed fraud transaction with your UTR number.
        </p>
      </Card>

      <Card className="space-y-3">
        <h2 className="text-xl font-semibold">3. Pre-filled NCRP complaint draft</h2>
        <pre
          className="rounded-xl border p-4 text-sm whitespace-pre-wrap font-mono"
          style={{
            backgroundColor: "var(--surface-subtle)",
            borderColor: "var(--border)",
            color: "var(--ink)",
          }}
        >
          {ncrpDraft}
        </pre>
      </Card>
    </div>
  );
}
