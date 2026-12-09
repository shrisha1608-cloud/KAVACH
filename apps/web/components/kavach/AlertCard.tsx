import React from "react";
import { VerdictBadge } from "@/components/kavach/VerdictBadge";
import { Card } from "@/components/ui/Card";
import { formatDateTime } from "@/lib/format";
import { getMessages } from "@/lib/messages";

export interface AlertCardProps {
  locale: string;
  protectedUserName: string;
  scamType: "investment_scam" | "digital_arrest" | "kyc_phishing" | "apk_malware";
  sentAt: string;
  actionStatus: "none" | "called" | "reported" | "dismissed";
}

/**
 * Guardian alert card: shows STOP verdict, scam type, name, time, and status ONLY.
 * Never renders message or screenshot content.
 */
export function AlertCard({
  locale,
  protectedUserName,
  scamType,
  sentAt,
  actionStatus,
}: AlertCardProps) {
  const t = getMessages(locale);

  return (
    <Card className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <VerdictBadge verdict="STOP" locale={locale} size="sm" />
        <span
          className="text-sm font-semibold px-3 py-1 rounded-full border"
          style={{ borderColor: "var(--border)", color: "var(--ink)" }}
        >
          {t.alert.scamTypes[scamType]}
        </span>
      </div>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="font-semibold text-lg" style={{ color: "var(--ink)" }}>
          {protectedUserName}
        </p>
        <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
          {formatDateTime(sentAt, locale)}
        </p>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
        <span style={{ color: "var(--ink-muted)" }}>{t.alert.contentNotShared}</span>
        <span className="font-semibold" style={{ color: "var(--brand)" }}>
          {t.alert.status[actionStatus]}
        </span>
      </div>
    </Card>
  );
}
