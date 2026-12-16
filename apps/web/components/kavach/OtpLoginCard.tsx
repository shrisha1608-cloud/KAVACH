"use client";

import React, { useState } from "react";
import { Lock, LogIn } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { KavachSession, requestOtp, verifyOtp } from "@/lib/auth";

export function OtpLoginCard({
  title,
  subtitle,
  onAuthenticated,
}: {
  title: string;
  subtitle: string;
  onAuthenticated: (session: KavachSession) => void;
}) {
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [step, setStep] = useState<"phone" | "code">("phone");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleRequestOtp(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setStatusMsg(null);
    setBusy(true);
    try {
      const res = await requestOtp(phone.trim());
      setStep("code");
      setStatusMsg(res.dev_hint ? `OTP sent (${res.dev_hint})` : "OTP sent to your phone number.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not request OTP.");
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyOtp(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setBusy(true);
    try {
      const session = await verifyOtp(phone.trim(), code.trim());
      onAuthenticated(session);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not verify OTP.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="max-w-lg mx-auto space-y-5 p-6">
      <div className="space-y-1.5">
        <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-brand">
          <Lock size={14} />
          <span>OTP Sign-In Required</span>
        </div>
        <h1 className="text-2xl font-semibold">{title}</h1>
        <p className="text-sm text-ink-muted">{subtitle}</p>
      </div>

      {step === "phone" ? (
        <form onSubmit={handleRequestOtp} className="space-y-3">
          <label htmlFor="kavach-otp-phone" className="text-sm font-semibold block">
            Phone number (with country code, e.g. +919876543210)
          </label>
          <input
            id="kavach-otp-phone"
            type="tel"
            required
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="+919876543210"
            className="w-full min-h-[44px] rounded-xl border border-line bg-bg px-3 text-sm text-ink"
          />
          <Button variant="primary" type="submit" disabled={busy || !phone.trim()} className="w-full">
            <LogIn size={16} />
            <span>{busy ? "Requesting OTP..." : "Send OTP"}</span>
          </Button>
        </form>
      ) : (
        <form onSubmit={handleVerifyOtp} className="space-y-3">
          <label htmlFor="kavach-otp-code" className="text-sm font-semibold block">
            Enter 6-digit OTP sent to {phone}
          </label>
          <input
            id="kavach-otp-code"
            type="text"
            inputMode="numeric"
            required
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="6-digit code"
            className="w-full min-h-[44px] rounded-xl border border-line bg-bg px-3 text-sm text-ink font-mono"
          />
          <div className="flex gap-2">
            <Button variant="primary" type="submit" disabled={busy || !code.trim()} className="flex-1">
              <span>{busy ? "Verifying..." : "Verify & Sign In"}</span>
            </Button>
            <Button variant="secondary" type="button" onClick={() => setStep("phone")}>
              Change Number
            </Button>
          </div>
        </form>
      )}

      {statusMsg ? <p className="text-xs text-ink-muted">{statusMsg}</p> : null}
      {errorMsg ? (
        <p className="text-xs font-semibold text-verdict-stop" role="alert">
          {errorMsg}
        </p>
      ) : null}
    </Card>
  );
}
