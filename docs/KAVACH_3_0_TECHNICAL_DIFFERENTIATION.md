# KAVACH 3.0 — Technical Differentiation

## 1. Core Engineering Contributions (Grounded in Verified Code)
1. **Fail-Safe Intake Under Uncertainty (`VERIFIED`):** Length-weighted Tesseract confidence (`image_to_data`), Indic Unicode script-mismatch checks (<30% Indic share → `low_confidence`), Latin-only RapidOCR entity extraction, and fail-safe `PAUSE` (`could_not_read` + `"type the message or call 1930"`) across text, image, voice, and shortened links.
2. **Negation-Aware & Awareness-Aware False-Positive Control (`VERIFIED`):** Distinguishes passive third-person news/awareness circulars and negated 5-language bank warnings (e.g., Hindi `"मत बताएं"`, English `"never tell anyone"`, Tanglish `"solla vendam"`) from coercive scams — reducing synthetic `heldout_v2` FPR from `15.0%` → **`0.0%`** and `adversarial` FPR from `20.0%` → **`0.0%`** while keeping `95%` / `100%` recall.
3. **Evidence-Grounded Multi-Turn Conversation Intelligence (`VERIFIED`):** Detects 3-stage social engineering plus cross-turn contradictions (`authority_vs_personal_upi`, `authority_vs_secrecy`, `contradictory_identities`, `payment_redirection`), citing exact turn indices and verbatim spans without false-alarming on benign family discussions of scam news.
4. **Rules-First Safety + Honest Gated LLM Architecture (`VERIFIED`):** `100.00%` coverage on `verdict/engine.py`, `verdict/escalation.py`, and `safety/validator.py`. Gated LLM second opinion is empirically benchmarked 3-way and honestly kept **OFF by default on CPU** (`24,077 ms` p95 vs `17.7 ms` FastAPI rules p50) until GPU inference is provisioned.
5. **Senior-First UX & Consent-Gated Guardian Loop (`VERIFIED`):** `<= 3` short lines + 1 action with emoji anchors (`🛑`/`⏸️`/`✅`), post-`STOP` `1/2/3` comprehension check, real multipart screenshot upload (`POST /check/screenshot`), and mobile-first Guardian alerts (`Content not shared` by default + 1-tap `Call` & `Report 1930`).

## 2. Qualitative Comparison Against Existing Approaches (No Invented Competitor Metrics)
| Capability | Caller-ID / SMS Spam Apps | Generic LLM Chatbots | KAVACH 3.0 |
|---|---|---|---|
| Inspects WhatsApp screenshots & fails safe on garbled Indic OCR | No | Unreliable (can hallucinate "safe") | **Yes** (`POST /check/screenshot`, fail-safe `PAUSE`) |
| Deterministic SEBI `@valid` UPI & SSRF-guarded link/RDAP checks | No | No | **Yes** (100%-tested verdict engine) |
| Multi-turn contradiction detection with turn-indexed evidence | No | Unstructured / prompt-injectable | **Yes** (`POST /check/conversation`) |
| Consent-gated family guardian alert + 1930 recovery pack | No | No | **Yes** (`Content not shared` default + `1/2/3` check) |
| Empirical, split-separated, non-fabricated evaluation | Proprietary | Rarely published | **Yes** (6-bucket taxonomy + pending human-blind) |
