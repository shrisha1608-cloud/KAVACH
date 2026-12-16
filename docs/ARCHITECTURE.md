# KAVACH 2.0 — System Architecture

## 1. End-to-End Pipeline

```mermaid
flowchart LR
    IN["Inputs: WhatsApp · Web /check · /check/screenshot · /check/conversation"] --> MED["Fail-Safe Intake\n(OCR weighted conf + Script check + Latin-only RapidOCR + 24h TTL)"]
    MED --> EXT["Entity & Linguistic Extractor\n(Obfuscation norm · 5-Lang Negation Guard · Indirect-OTP N=8 · Coercive Contact)"]
    EXT --> CHK["Parallel Deterministic Checks\n(SEBI @valid · Scam Rules · URL Brand Boundary · SSRF-Guarded Unshorten/RDAP/WebRisk)"]
    CHK --> VE["Pure Verdict Engine (100% Tested)\nSTOP | PAUSE | PROCEED_AFTER_NAMED_CHECK | NO_MONEY | CANNOT_READ"]
    VE -->|NO_MONEY or low-coverage PAUSE| LLM["Gated LLM Second Opinion (OFF by default on CPU)\nConstrained JSON · Escalate-Only (>=2 grounded spans)"]
    VE --> EXP["Senior-Friendly 5-Lang Templates\n(<=3 lines + 1 action · Emoji anchor · STOP 1/2/3 comprehension)"]
    LLM --> EXP
    EXP --> SV["Two-Layer Safety Validator (100% Tested)\n(5-Lang Banned Words + Contradiction Guard + Optional Judge)"]
    SV --> OUT["WhatsApp Reply / Web UI / Optional Indic TTS"]
    VE -->|STOP + Consent| GD["Guardian Panel (OTP Auth)\nContent Hidden Until SHARE · 1-Tap Call & 1930"]
    OUT -->|Reply 2 / PAID| REC["1930 / NCRP Recovery Pack\n(Explicit 'freeze not guaranteed')"]
```

## 2. Key Architectural Invariants
1. **Fail-Safe Under Uncertainty:** Unreadable screenshots, blank images, garbled Indic OCR (<30% Indic script share), unexpandable short links, and planned voice notes map to **`PAUSE` (`could_not_read`) + `"type the message or call 1930"`**, never `NO_MONEY_OR_DATA_REQUEST`.
2. **Rules Decide; LLMs Only Escalate:** `verdict/engine.py` is pure deterministic Python. `verdict/escalation.py` can only raise risk when grounded in verbatim spans (`>= 2` for `PAUSE → STOP`) and is gated off on rule-based `STOP`.
3. **Contextual Multi-Turn Intelligence (`extract/conversation.py`):** Evaluates cross-turn progression (authority setup → urgency/secrecy escalation → payment/OTP ask) and grounds every contradiction (`authority_vs_personal_upi`, `authority_vs_secrecy`) in exact turn indices and verbatim spans.
4. **Production State Isolation (`state/redis_store.py` + `db/models.py`):** Rate limits, webhook dedup, OTPs, and revoked JTIs live in Redis; households, consent, alerts, checks, operator queue, and audit log live in PostgreSQL via SQLAlchemy 2.0 + Alembic. `/ready` fails loud (`503`) if Postgres or Redis is missing in production.
