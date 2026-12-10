# Kavach

<!-- COMPLETION_BADGE_START -->
![Completion](https://img.shields.io/badge/completion-81.5%25-blue)
<!-- COMPLETION_BADGE_END -->


**Kavach — a WhatsApp-first pause button for household money decisions in India.**  
*Forward it before you pay.*

Kavach helps Indian senior citizens (55+) and first-time digital payers verify doubtful payment requests (screenshots, links, QR codes, APK names, texts, and voice notes) in **5 languages** (`ta` default, `en`, `hi`, `te`, `ml`), with consent-limited family guardian alerts on `STOP` and a thin `1930` / NCRP recovery pack on `PAID`.

## Architecture

```mermaid
flowchart LR
    WA["WhatsApp Cloud API / Web Simulator (/demo)"] --> IN["Intake & 5-Lang Detector\n(TA/EN/HI/TE/ML + OCR/ASR + 24h TTL)"]
    IN --> EX["Entity & Intent Extractor\n(UPI, Homoglyphs, URLs, APKs, Amounts)"]
    EX --> CHK["Parallel Deterministic Checks\n(SEBI @valid, Scam Rules, URLs, RDAP, Web Risk)"]
    CHK --> VE["Pure Verdict Engine (100% Tested)\nSTOP | PAUSE | CHECK | NONE | UNREADABLE"]
    VE --> EXP["Explainer (5-Lang Template / Open-Source LLM)"]
    EXP --> SV["Two-Layer Safety Validator\n(5-Lang Banned Words + Grounding + Judge)"]
    SV --> OUT["Structured WhatsApp Reply"]
    VE -->|STOP + Consent| GD["Guardian Panel (/guardian)\nContent Hidden Until SHARE"]
    WA -->|PAID| REC["Thin 1930 / NCRP Recover Pack (/help/paid)"]
```

## Quick Start (Judge Demo)

```bash
# 1. Backend API (port 8000)
pip install -r apps/api/requirements-dev.txt
python -m uvicorn kavach.main:app --app-dir apps/api --host 127.0.0.1 --port 8000

# 2. Frontend (port 3000, separate terminal)
cd apps/web
npm install
npm run build && npm run start -- -H 127.0.0.1 -p 3000
```

Open:
- **Landing (5 languages):** `http://127.0.0.1:3000/ta` (or `/en`, `/hi`, `/te`, `/ml`)
- **Primary Judge Demo Simulator + Under-the-Hood Panel:** `http://127.0.0.1:3000/ta/demo`
- **Guardian Panel:** `http://127.0.0.1:3000/ta/guardian`
- **Operator Console:** `http://127.0.0.1:3000/en/operator`
- **Admin Dashboard:** `http://127.0.0.1:3000/en/admin`
- **1930 Emergency Pack:** `http://127.0.0.1:3000/ta/help/paid`

## Verify Tests, Coverage & 172-Case Eval

```bash
python -m ruff check apps/api/kavach apps/api/tests eval
python -m mypy apps/api/kavach
python -m pytest --cov=kavach.verdict --cov=kavach.safety.validator --cov-fail-under=100
python eval/run_eval.py --strict
cd apps/web && npm test && npm run build
```

## Submission Pack & Docs
- [One-Pager](submission/ONE_PAGER.md) · [LLM Usage](submission/LLM_USAGE.md) · [Responsible AI](submission/RESPONSIBLE_AI.md)
- [Eval Report](submission/EVAL_REPORT.md) · [Demo Script](submission/DEMO_SCRIPT.md) · [Judge Q&A](submission/JUDGE_QA.md)
- [Final Report](FINAL_REPORT.md) · [Decisions](docs/DECISIONS.md) · [Backlog (Remaining 20%)](docs/BACKLOG.md) · [Model Benchmark](docs/MODEL_BENCHMARK.md)
