/**
 * Centralised API base URL helper.
 * Uses NEXT_PUBLIC_API_BASE_URL in production. Only falls back to local port 8000
 * when running on localhost/127.0.0.1 or non-production NODE_ENV.
 */
export function getApiBaseUrl(): string {
  const configured = (process.env.NEXT_PUBLIC_API_BASE_URL || "").trim().replace(/\/+$/, "");
  if (configured) {
    return configured;
  }
  if (typeof window !== "undefined" && (window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost")) {
    return "http://127.0.0.1:8000";
  }
  if (process.env.NODE_ENV !== "production") {
    return "http://127.0.0.1:8000";
  }
  return "";
}

export interface ConversationTurnInput {
  sender: "contact" | "user";
  text: string;
}

export interface GroundedContradictionResponse {
  kind: string;
  description: string;
  turn_indices: number[];
  evidence_spans: string[];
}

export interface ConversationAnalysisResponse {
  verdict: "STOP" | "PAUSE" | "PROCEED_AFTER_NAMED_CHECK" | "NO_MONEY_OR_DATA_REQUEST" | "CANNOT_READ_INPUT";
  multi_stage_social_engineering: boolean;
  stages_detected: string[];
  contradictions: GroundedContradictionResponse[];
  reasons: string[];
  turn_verdicts: Array<{ turn_index: number; sender: string; verdict: string; scam_type: string | null; reasons: string[] }>;
  recommended_next_action: string;
  reply: string;
}

export async function checkConversation(
  turns: ConversationTurnInput[],
  replyLang: string
): Promise<ConversationAnalysisResponse> {
  const base = getApiBaseUrl();
  const resp = await fetch(`${base}/check/conversation`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ turns, reply_lang: replyLang }),
  });
  const data = (await resp.json().catch(() => ({}))) as Partial<ConversationAnalysisResponse> & { detail?: string };
  if (!resp.ok || !data.verdict) {
    throw new Error(String(data.detail || `Conversation check failed (HTTP ${resp.status})`));
  }
  return data as ConversationAnalysisResponse;
}

export interface TTSSpeakResponse {
  status: "generated" | "fallback" | "unavailable";
  provider: string;
  language: string;
  mime_type: string;
  audio_base64: string | null;
  duration_ms: number;
  fallback_used: boolean;
  error?: string | null;
  is_playable_audio?: boolean;
}

export async function synthesizeSpeech(text: string, lang: string): Promise<TTSSpeakResponse> {
  const base = getApiBaseUrl();
  const resp = await fetch(`${base}/tts/speak`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, lang }),
  });
  const data = (await resp.json().catch(() => ({}))) as Partial<TTSSpeakResponse> & { detail?: string };
  if (!resp.ok) {
    throw new Error(String(data.detail || `TTS request failed (HTTP ${resp.status})`));
  }
  return data as TTSSpeakResponse;
}
