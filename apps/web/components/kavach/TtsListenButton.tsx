"use client";

import React, { useState } from "react";
import { Loader2, Square, Volume2, VolumeX } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { synthesizeSpeech } from "@/lib/api";
import { getMessages } from "@/lib/messages";

const SPEECH_LANG_MAP: Record<string, string> = {
  en: "en-IN",
  ta: "ta-IN",
  hi: "hi-IN",
  te: "te-IN",
  ml: "ml-IN",
};

export function TtsListenButton({ text, lang }: { text: string; lang: string }) {
  const t = getMessages(lang);
  const [loading, setLoading] = useState(false);
  const [unavailableReason, setUnavailableReason] = useState<string | null>(null);
  const [statusNote, setStatusNote] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);

  function stopBrowserSpeech() {
    if (typeof window !== "undefined" && "speechSynthesis" in window && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    setPlaying(false);
  }

  function tryBrowserSpeechFallback(cleanedText: string): boolean {
    if (
      typeof window === "undefined" ||
      !("speechSynthesis" in window) ||
      !window.speechSynthesis ||
      typeof window.SpeechSynthesisUtterance === "undefined"
    ) {
      return false;
    }
    try {
      window.speechSynthesis.cancel();
      const targetLang = SPEECH_LANG_MAP[lang] || "en-IN";
      const utterance = new window.SpeechSynthesisUtterance(cleanedText);
      utterance.lang = targetLang;
      utterance.rate = 0.92;
      const voices = typeof window.speechSynthesis.getVoices === "function" ? window.speechSynthesis.getVoices() : [];
      const prefix = targetLang.split("-")[0].toLowerCase();
      const matched =
        voices.find((v) => v.lang.toLowerCase() === targetLang.toLowerCase()) ||
        voices.find((v) => v.lang.toLowerCase().startsWith(prefix));
      if (matched) {
        utterance.voice = matched;
      }
      utterance.onend = () => setPlaying(false);
      utterance.onerror = () => {
        setPlaying(false);
        setStatusNote("Device voice could not read this language cleanly.");
      };
      setPlaying(true);
      setStatusNote(
        matched
          ? `Using device voice (${matched.lang}).`
          : `Using device voice fallback (${targetLang}; language voice may vary by device).`
      );
      window.speechSynthesis.speak(utterance);
      return true;
    } catch {
      return false;
    }
  }

  async function handleListen() {
    if (playing) {
      stopBrowserSpeech();
      return;
    }
    const cleaned = text.trim();
    if (!cleaned || unavailableReason) return;
    setLoading(true);
    setStatusNote(null);
    try {
      const res = await synthesizeSpeech(cleaned, lang);
      const playable =
        res.status === "generated" &&
        res.provider !== "fake" &&
        res.is_playable_audio !== false &&
        Boolean(res.audio_base64) &&
        res.mime_type.startsWith("audio/");

      if (!playable || !res.audio_base64) {
        if (tryBrowserSpeechFallback(cleaned)) {
          return;
        }
        setUnavailableReason(t.tts.unavailableUnconfigured);
        return;
      }

      const audio = new Audio(`data:${res.mime_type};base64,${res.audio_base64}`);
      setPlaying(true);
      audio.onended = () => setPlaying(false);
      audio.onerror = () => {
        setPlaying(false);
        setUnavailableReason(t.tts.unavailableDecode);
      };
      await audio.play();
    } catch {
      if (tryBrowserSpeechFallback(cleaned)) {
        return;
      }
      setUnavailableReason(t.tts.unavailableNetwork);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Button
        type="button"
        variant="secondary"
        disabled={loading || Boolean(unavailableReason) || !text.trim()}
        onClick={() => void handleListen()}
        aria-label={playing ? "Stop reading aloud" : lang === "en" ? t.tts.listen : `${t.tts.listen} (Listen)`}
        className="min-h-[48px]"
      >
        {loading ? (
          <Loader2 size={16} className="animate-spin" aria-hidden="true" />
        ) : playing ? (
          <Square size={15} aria-hidden="true" />
        ) : unavailableReason ? (
          <VolumeX size={16} aria-hidden="true" />
        ) : (
          <Volume2 size={16} aria-hidden="true" />
        )}
        <span>{playing ? t.tts.playing : loading ? t.tts.preparing : t.tts.listen}</span>
      </Button>
      {unavailableReason ? (
        <span className="text-sm text-ink-muted" role="status">
          {unavailableReason}
        </span>
      ) : statusNote ? (
        <span className="text-sm text-ink-muted" role="status">
          {statusNote}
        </span>
      ) : null}
    </div>
  );
}
