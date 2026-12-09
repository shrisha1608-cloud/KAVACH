import React from "react";
import { Check, Minus, Play, Volume2, X } from "lucide-react";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { getMessages } from "@/lib/messages";

export interface WhatsAppReplyPreviewProps {
  verdict: VerdictType;
  locale: string;
  checked: string[];
  notChecked: string[];
  action: string;
  forwardedSnippet?: string;
  voiceNote?: { durationSec: number } | null;
}

export function WhatsAppReplyPreview({
  verdict,
  locale,
  checked,
  notChecked,
  action,
  forwardedSnippet,
  voiceNote,
}: WhatsAppReplyPreviewProps) {
  const t = getMessages(locale);
  const proseLen = action.length + t.verdict.stop.length;
  const overLimit = proseLen > 600;

  return (
    <div
      className="rounded-3xl border overflow-hidden shadow-sm"
      style={{ borderColor: "var(--border)", backgroundColor: "var(--chat-bg)" }}
      aria-label="WhatsApp reply preview"
    >
      {/* Subtle chat header */}
      <div
        className="px-4 py-3 border-b flex items-center justify-between"
        style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)" }}
      >
        <div className="flex items-center gap-2.5">
          <span
            className="w-8 h-8 rounded-full inline-flex items-center justify-center font-semibold text-sm"
            style={{ backgroundColor: "var(--brand)", color: "var(--brand-ink)" }}
          >
            K
          </span>
          <div>
            <p className="text-sm font-semibold leading-tight" style={{ color: "var(--ink)" }}>
              {t.brand.name}
            </p>
            <p className="text-xs leading-tight" style={{ color: "var(--ink-muted)" }}>
              WhatsApp · &lt;15s
            </p>
          </div>
        </div>
        <span
          className="text-xs font-semibold px-2.5 py-1 rounded-full border"
          style={{
            backgroundColor: "var(--surface-subtle)",
            borderColor: "var(--border)",
            color: "var(--ink-muted)",
          }}
        >
          10:15 AM
        </span>
      </div>

      {/* Chat body */}
      <div className="p-4 space-y-3">
        {forwardedSnippet ? (
          <div className="flex justify-end">
            <div
              className="rounded-2xl rounded-tr-sm px-3.5 py-2.5 max-w-[90%] border text-sm"
              style={{
                backgroundColor: "var(--chat-outgoing)",
                borderColor: "var(--border)",
                color: "var(--ink)",
              }}
            >
              <p className="text-xs font-semibold mb-1" style={{ color: "var(--ink-muted)" }}>
                Forwarded
              </p>
              <p className="break-words">{forwardedSnippet}</p>
            </div>
          </div>
        ) : null}

        {/* Kavach reply bubble */}
        <div
          className="rounded-2xl rounded-tl-sm border p-4 space-y-3.5"
          style={{
            backgroundColor: "var(--chat-incoming)",
            borderColor: "var(--border)",
          }}
        >
          <div>
            <VerdictBadge verdict={verdict} locale={locale} size="sm" />
          </div>

          <dl className="space-y-3 text-sm">
            <div className="space-y-1">
              <dt className="font-semibold" style={{ color: "var(--ink)" }}>
                {t.reply.checkedLabel}:
              </dt>
              {checked.length ? (
                <dd className="space-y-1">
                  {checked.map((item) => {
                    const isFailed = item.toLowerCase().includes("failed");
                    return (
                      <div
                        key={item}
                        className="flex items-start gap-2 break-words"
                        style={{ color: "var(--ink-muted)" }}
                      >
                        {isFailed ? (
                          <X
                            size={16}
                            className="shrink-0 mt-0.5"
                            style={{ color: "var(--verdict-stop)" }}
                            aria-hidden="true"
                          />
                        ) : (
                          <Check
                            size={16}
                            className="shrink-0 mt-0.5"
                            style={{ color: "var(--verdict-check)" }}
                            aria-hidden="true"
                          />
                        )}
                        <span>{item}</span>
                      </div>
                    );
                  })}
                </dd>
              ) : (
                <dd style={{ color: "var(--ink-muted)" }}>{t.reply.none}</dd>
              )}
            </div>

            <div className="space-y-1">
              <dt className="font-semibold" style={{ color: "var(--ink)" }}>
                {t.reply.notCheckedLabel}:
              </dt>
              {notChecked.length ? (
                <dd className="space-y-1">
                  {notChecked.map((item) => (
                    <div
                      key={item}
                      className="flex items-start gap-2 break-words"
                      style={{ color: "var(--ink-muted)" }}
                    >
                      <Minus size={16} className="shrink-0 mt-0.5" aria-hidden="true" />
                      <span>{item}</span>
                    </div>
                  ))}
                </dd>
              ) : (
                <dd style={{ color: "var(--ink-muted)" }}>{t.reply.none}</dd>
              )}
            </div>

            <div
              className="rounded-xl p-3 border"
              style={{
                backgroundColor: "var(--surface-subtle)",
                borderColor: "var(--border)",
              }}
            >
              <dt className="text-xs font-semibold uppercase tracking-wide mb-1" style={{ color: "var(--ink-muted)" }}>
                {t.reply.actionLabel}
              </dt>
              <dd className="font-semibold break-words" style={{ color: "var(--ink)" }}>
                {action}
              </dd>
            </div>
          </dl>

          {voiceNote ? (
            <div
              className="flex items-center justify-between gap-3 rounded-xl border px-3 py-2 text-sm font-semibold min-h-[48px]"
              style={{
                backgroundColor: "var(--brand-tint)",
                borderColor: "var(--border)",
                color: "var(--brand)",
              }}
            >
              <div className="flex items-center gap-2">
                <span
                  className="w-7 h-7 rounded-full inline-flex items-center justify-center"
                  style={{ backgroundColor: "var(--brand)", color: "var(--brand-ink)" }}
                >
                  <Play size={14} aria-hidden="true" />
                </span>
                <span>{t.reply.voiceNote}</span>
              </div>
              <div className="flex items-center gap-1.5 text-xs">
                <Volume2 size={15} aria-hidden="true" />
                <span>{voiceNote.durationSec}s</span>
              </div>
            </div>
          ) : null}

          {overLimit ? (
            <p className="text-xs font-semibold" style={{ color: "var(--verdict-pause)" }}>
              {t.reply.charWarning} ({proseLen}/600)
            </p>
          ) : null}
        </div>
      </div>
    </div>
  );
}
