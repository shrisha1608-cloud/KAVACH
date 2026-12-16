"use client";

import React, { useState } from "react";
import { Image as ImageIcon, Loader2, Upload } from "lucide-react";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { getApiBaseUrl } from "@/lib/api";

interface ScreenshotResult {
  verdict: VerdictType;
  reasons: string[];
  recommended_next_action: string;
  reply: string;
  models_used?: Record<string, string>;
}

export function ScreenshotUploadCard({ locale }: { locale: string }) {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<ScreenshotResult | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    const base = getApiBaseUrl();
    if (!base) {
      setErrorMsg("API base URL is not configured (NEXT_PUBLIC_API_BASE_URL).");
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    setResult(null);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("reply_lang", locale);
      const resp = await fetch(`${base}/check/screenshot`, {
        method: "POST",
        body: form,
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        throw new Error(String(data.detail || `Screenshot check failed (${resp.status})`));
      }
      setResult(data as ScreenshotResult);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not check screenshot.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="space-y-4 p-5">
      <div className="flex items-center gap-2 font-semibold text-base">
        <ImageIcon size={18} className="text-brand" aria-hidden="true" />
        <span>Real Screenshot Check (OCR)</span>
      </div>
      <p className="text-xs text-ink-muted">
        Upload a PNG, JPG, or WebP screenshot. KAVACH validates the file, runs real OCR on the backend, and pauses if
        text cannot be read reliably.
      </p>

      <form onSubmit={handleSubmit} className="flex flex-wrap items-center gap-3">
        <label htmlFor="kavach-screenshot-input" className="sr-only">
          Choose screenshot image
        </label>
        <input
          id="kavach-screenshot-input"
          type="file"
          accept="image/png,image/jpeg,image/webp"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="text-sm text-ink file:mr-3 file:rounded-xl file:border file:border-line file:bg-surface-subtle file:px-3 file:py-2 file:text-xs file:font-semibold"
        />
        <Button variant="primary" type="submit" disabled={!file || busy}>
          {busy ? <Loader2 size={16} className="animate-spin" /> : <Upload size={16} />}
          <span>{busy ? "Reading screenshot..." : "Check Screenshot"}</span>
        </Button>
      </form>

      {errorMsg ? (
        <p className="text-xs font-semibold text-verdict-stop" role="alert">
          {errorMsg}
        </p>
      ) : null}

      {result ? (
        <div className="rounded-2xl border border-line bg-surface-subtle p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <VerdictBadge verdict={result.verdict} locale={locale} size="sm" />
            {result.models_used?.ocr ? (
              <span className="text-xs font-mono text-ink-muted">OCR: {result.models_used.ocr}</span>
            ) : null}
          </div>
          <pre className="whitespace-pre-wrap text-sm font-sans text-ink">{result.reply}</pre>
          <p className="text-xs text-ink-muted">{result.recommended_next_action}</p>
        </div>
      ) : null}
    </Card>
  );
}
