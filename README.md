# Kavach

**Kavach — a WhatsApp-first pause button for household money decisions in India.**  
*Forward it before you pay.*

Kavach helps Indian senior citizens (55+) and first-time digital payers verify doubtful payment requests (screenshots, links, QR codes, APK names, and text messages) in **5 languages** (`ta` default, `en`, `hi`, `te`, `ml`), with consent-limited family guardian alerts on `STOP` and a thin `1930` / NCRP recovery pack on `PAID`.

> **Current status:** Voice notes are not yet supported (incoming voice notes receive an explicit notice asking for text or a screenshot). Screenshot OCR requires `pytesseract`+`Pillow` or `rapidocr-onnxruntime` installed in the runtime. Native-speaker review of `ta`/`hi`/`te`/`ml` strings and a human-written real-world evaluation dataset are still pending. See [REPORT.md](REPORT.md) for current measured numbers and limitations.

## Architecture

```mermaid
flowchart LR
    WA["WhatsApp Cloud API / Web Simulator (/demo)"] --> IN["Intake & 5-Lang Detector\n(TA/EN/HI/TE/ML + OCR + 24h TTL)"]
    IN --> EX["Entity & Intent Extractor\n(UPI, Homoglyphs, URLs, APKs, Amounts)"]
    EX --> CHK["Parallel Deterministic Checks\n(SEBI @valid, Scam Rules, URLs, RDAP, Web Risk)"]
    CHK --> VE["Pure Verdict Engine (100% Tested)\nSTOP | PAUSE | CHECK | NONE | UNREADABLE"]
    VE --> EXP["Explainer (5-Lang Template / Open-Source LLM)"]
    EXP --> SV["Two-Layer Safety Validator\n(5-Lang Banned Words + Contradiction + Judge)"]
    SV --> OUT["Structured WhatsApp Reply"]
    VE -->|STOP + Consent| GD["Guardian Panel (/guardian)\nOTP Login · Content Hidden Until SHARE"]
    WA -->|PAID| REC["Thin 1930 / NCRP Recover Pack (/help/paid)"]
```

## Quick Start (Local Development)

```bash
# 1. Backend API (port 8000, explicit development mode)
pip install -r apps/api/requirements-dev.txt
KAVACH_ENV=development python -m uvicorn kavach.main:app --app-dir apps/api --host 127.0.0.1 --port 8000

# 2. Frontend (port 3000, separate terminal)
cd apps/web
npm install
npm run build && npm run start -- -H 127.0.0.1 -p 3000
```

> **Production default:** `KAVACH_ENV` defaults to `production`. In production mode, unsigned WhatsApp webhooks return `401`, OTP login requires `KAVACH_OTP_SENDER_URL` (otherwise `503`), and admin/operator roles come strictly from server-side allowlists (`KAVACH_ADMIN_PHONES`, `KAVACH_OPERATOR_PHONES`).

Open:
- **Landing (5 languages):** `http://127.0.0.1:3000/ta` (or `/en`, `/hi`, `/te`, `/ml`)
- **Demo Simulator + Pipeline Trace:** `http://127.0.0.1:3000/ta/demo`
- **Guardian Panel (OTP login):** `http://127.0.0.1:3000/ta/guardian`
- **Operator Console (OTP login):** `http://127.0.0.1:3000/en/operator`
- **Admin Dashboard (OTP login):** `http://127.0.0.1:3000/en/admin`
- **1930 Emergency Pack:** `http://127.0.0.1:3000/ta/help/paid`

## Verify Tests, Coverage & Evaluations

```bash
python -m ruff check apps/api/kavach apps/api/tests eval tools scripts
python -m mypy apps/api/kavach
python -m pytest -p no:cacheprovider --cov=kavach.verdict --cov=kavach.safety.validator --cov-fail-under=100
python eval/run_eval.py --strict
python eval/run_unseen_eval.py
cd apps/web && npx tsc --noEmit && npm test && npm run build
```

## Documentation
- **[Authoritative Technical & Evaluation Report](REPORT.md)**
- [Master Technical Audit](docs/MASTER_TECHNICAL_AUDIT.md) · [Architecture](docs/ARCHITECTURE.md) · [Evaluation Methodology](docs/EVALUATION_METHODOLOGY.md)
- [Production Readiness](docs/PRODUCTION_READINESS.md) · [Security Review](docs/SECURITY_REVIEW.md) · [Competitive Analysis](docs/HACKATHON_COMPETITIVE_ANALYSIS.md)
- [Judge Package & 7-Min Pitch](submission/JUDGE_PACKAGE.md) · [One-Pager](submission/ONE_PAGER.md) · [Eval Report](submission/EVAL_REPORT.md) · [Responsible AI](submission/RESPONSIBLE_AI.md)
