import { AlertCard } from "@/components/kavach/AlertCard";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { WhatsAppReplyPreview } from "@/components/kavach/WhatsAppReplyPreview";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { getLocaleConfig } from "@/i18n/locales";
import { formatInr } from "@/lib/format";
import { getMessages } from "@/lib/messages";

const ALL_VERDICTS: VerdictType[] = [
  "STOP",
  "PAUSE",
  "PROCEED_AFTER_NAMED_CHECK",
  "NO_MONEY_OR_DATA_REQUEST",
  "CANNOT_READ_INPUT",
];

export default async function DesignSystemPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const cfg = getLocaleConfig(locale);
  const t = getMessages(cfg.code);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold">
          {t.brand.name} — {t.nav.designSystem} ({cfg.nativeName})
        </h1>
        <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
          Script: {cfg.script} · Sample INR: {formatInr(100000)}
        </p>
      </div>

      <Card className="space-y-4">
        <h2 className="text-xl font-semibold">VerdictBadge (All 5 Verdicts)</h2>
        <div className="flex flex-col items-start gap-3">
          {ALL_VERDICTS.map((v) => (
            <VerdictBadge key={v} verdict={v} locale={cfg.code} size="md" />
          ))}
        </div>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-xl font-semibold">WhatsAppReplyPreview</h2>
        <WhatsAppReplyPreview
          verdict="STOP"
          locale={cfg.code}
          checked={["SEBI @valid UPI Rule: failed", "Guaranteed daily returns: failed"]}
          notChecked={["SEBI Check (https://siportal.sebi.gov.in/intermediary/sebi-check)"]}
          action={t.recover.noGuarantee}
          voiceNote={{ durationSec: 11 }}
        />
      </Card>

      <div className="space-y-3">
        <h2 className="text-xl font-semibold">AlertCard (No Content Preview)</h2>
        <AlertCard
          locale={cfg.code}
          protectedUserName="Amma"
          scamType="investment_scam"
          sentAt="2026-12-09T10:15:00+05:30"
          actionStatus="none"
        />
      </div>

      <Card className="space-y-3">
        <h2 className="text-xl font-semibold">Buttons (Min 48x48px)</h2>
        <div className="flex flex-wrap gap-3">
          <Button variant="primary">{t.ctaWhatsapp}</Button>
          <Button variant="secondary">{t.nav.consent}</Button>
          <Button variant="danger">{t.verdict.stop}</Button>
        </div>
      </Card>
    </div>
  );
}
