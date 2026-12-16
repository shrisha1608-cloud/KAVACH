# KAVACH 2.0 — Hackathon Competitive Analysis

## 1. Problem Significance
Digital payment fraud in India disproportionately targets senior citizens (55+) and first-time UPI users through WhatsApp screenshots, fake SEBI investment groups, "digital arrest" video-call coercion, electricity disconnection threats, and indirect OTP extraction in regional languages.

## 2. Existing Solutions & Limitations

| Category | Examples | What They Do Well | Where They Fall Short for Indian Seniors |
|---|---|---|---|
| **Caller-ID & Spam Apps** | Truecaller, telecom DND | Flag known spam phone numbers and SMS headers | Do not inspect WhatsApp screenshots, UPI `@valid` handles, multi-turn social engineering, or regional-language persuasion |
| **Generic LLM Chatbots** | General-purpose chat assistants | Fluent explanations in English/Hindi | Can be prompt-injected to say `"safe"`, hallucinate verification, lack deterministic SEBI/URL/SSRF checks, and have no family guardian consent loop |
| **Bank & Regulator Advisories** | RBI/SEBI awareness SMS, 1930 portal | Authoritative post-fraud reporting and static warnings | Reactive or static; seniors must remember rules under high-pressure coercion |

## 3. KAVACH's Technical Differentiation (Grounded in Implemented Code)
1. **Fail-Safe Intake Under Uncertainty:** Real length-weighted OCR confidence, Indic Unicode script-mismatch detection, and Latin-only RapidOCR fallback guarantee KAVACH pauses (`could_not_read`) instead of falsely reassuring users on garbled screenshots.
2. **Rules-First Safety + Bounded Escalation:** Deterministic engine + safety validator at `100.00%` test coverage; zero `"safe"` or false-reassurance words in any of 5 languages (`en`, `ta`, `hi`, `te`, `ml`); prompt-injected screenshots cannot downgrade a `STOP`.
3. **Multi-Turn Contextual & Contradiction Analysis:** Detects multi-stage social engineering across turns (e.g., Turn 1 SEBI claim + Turn 2 secrecy + Turn 3 personal `@okaxis` UPI) with verbatim turn-indexed evidence.
4. **Consent-Gated Family Guardian Loop:** Privacy-preserving by default (`"Content not shared"` until the senior explicitly sends `SHARE`), paired with 1-tap `Call` and `Report 1930` actions and a post-`STOP` `1/2/3` comprehension check.
5. **Reproducible, Honest Evaluation:** Strict separation of `dev`, `synthetic held-out`, `adversarial`, and `human blind` splits; empirical 3-way LLM benchmarking that honestly keeps CPU LLM second-opinion off by default when latency/recall doesn't justify it.

## 4. Remaining Weaknesses & Future Opportunities
- **Human-Blind Validation (`BLOCKED`):** Real-world accuracy cannot be claimed until an owner-collected human-blind dataset is evaluated once.
- **Native-Speaker Linguistic Review (`BLOCKED`):** Tamil, Hindi, Telugu, and Malayalam copy still carries `needs_native_review: true`.
- **Voice Notes (`PLANNED`):** Production Indic ASR (`faster-whisper` / `IndicConformer`) on GPU is the highest-impact next milestone for low-literacy seniors.
- **GPU-Accelerated Multilingual LLM:** Re-running the 3-way gated LLM benchmark on GPU (sub-2s latency) to evaluate whether `qwen2.5:3b` / `Sarvam` improves recall on subtle social engineering within the `<= 2pp` FPR budget.
