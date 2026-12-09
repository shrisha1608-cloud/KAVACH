import React from "react";
import { ClipboardCheck, ImageOff, Info, OctagonX, PauseCircle } from "lucide-react";
import { getMessages } from "@/lib/messages";

export type VerdictType =
  | "STOP"
  | "PAUSE"
  | "PROCEED_AFTER_NAMED_CHECK"
  | "NO_MONEY_OR_DATA_REQUEST"
  | "CANNOT_READ_INPUT";

export interface VerdictBadgeProps {
  verdict: VerdictType;
  locale: string;
  size?: "sm" | "md" | "lg";
}

export function VerdictBadge({ verdict, locale, size = "md" }: VerdictBadgeProps) {
  const t = getMessages(locale);

  const sizeClass =
    size === "sm"
      ? "text-sm px-3 py-1.5"
      : size === "lg"
        ? "text-lg px-4 py-2.5"
        : "text-base px-3.5 py-2";
  const iconSize = size === "sm" ? 18 : size === "lg" ? 24 : 20;

  const config: Record<
    VerdictType,
    {
      label: string;
      icon: React.ReactNode;
      style: React.CSSProperties;
      extraClass: string;
      chip?: string;
    }
  > = {
    STOP: {
      label: t.verdict.stop,
      icon: <OctagonX size={iconSize} aria-hidden="true" className="shrink-0" />,
      style: {
        backgroundColor: "var(--verdict-stop)",
        color: "var(--verdict-stop-ink)",
        borderColor: "var(--verdict-stop)",
      },
      extraClass: "border-2",
    },
    PAUSE: {
      label: t.verdict.pause,
      icon: <PauseCircle size={iconSize} aria-hidden="true" className="shrink-0" />,
      style: {
        backgroundColor: "var(--verdict-pause-bg)",
        color: "var(--verdict-pause)",
        borderColor: "var(--verdict-pause-border)",
      },
      extraClass: "border-2",
    },
    PROCEED_AFTER_NAMED_CHECK: {
      label: t.verdict.check,
      icon: <ClipboardCheck size={iconSize} aria-hidden="true" className="shrink-0" />,
      style: {
        backgroundColor: "var(--verdict-check-bg)",
        color: "var(--verdict-check)",
        borderColor: "var(--verdict-check)",
      },
      extraClass: "border",
      chip: t.verdict.oneStepLeft,
    },
    NO_MONEY_OR_DATA_REQUEST: {
      label: t.verdict.none,
      icon: <Info size={iconSize} aria-hidden="true" className="shrink-0" />,
      style: {
        backgroundColor: "var(--verdict-none-bg)",
        color: "var(--verdict-none)",
        borderColor: "var(--verdict-none)",
      },
      extraClass: "border",
    },
    CANNOT_READ_INPUT: {
      label: t.verdict.cannotRead,
      icon: <ImageOff size={iconSize} aria-hidden="true" className="shrink-0" />,
      style: {
        backgroundColor: "var(--verdict-none-bg)",
        color: "var(--verdict-none)",
        borderColor: "var(--verdict-none)",
      },
      extraClass: "border-2 border-dashed",
    },
  };

  const c = config[verdict];

  return (
    <span
      role="status"
      data-verdict={verdict}
      className={`inline-flex flex-wrap items-center gap-2 rounded-2xl font-semibold whitespace-normal break-words leading-snug ${sizeClass} ${c.extraClass}`}
      style={c.style}
    >
      {c.icon}
      <span>{c.label}</span>
      {c.chip ? (
        <span
          className="text-xs px-2 py-0.5 rounded-full border font-semibold"
          style={{ borderColor: "var(--verdict-check)" }}
        >
          {c.chip}
        </span>
      ) : null}
    </span>
  );
}
