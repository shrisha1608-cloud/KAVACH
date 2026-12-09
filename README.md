# Kavach

**Kavach — a WhatsApp-first pause button for household money decisions.**

Kavach helps senior citizens (55+) and first-time digital payers in India pause and verify doubtful payment requests (screenshots, links, QR codes, APK filenames, texts, and Tamil voice notes) before paying.

## v1 Scope
- **Domain:** Financial fraud only (fake investment/trading groups, digital-arrest threats, KYC/update phishing links, APKs, and UPI collect requests disguised as refunds).
- **Languages:** Tamil (`ta`, default — all strings marked `needs_native_review: true` pending native review) and English (`en`).
- **Core product:** **Check + Escalate** (deterministic verdict + consent-limited guardian alert on `STOP`). **Recover** is a thin emergency action pack (`1930` script, bank fraud line, NCRP draft, 15-minute checklist, and *"A freeze is not guaranteed."*).
- **Hard invariants:** Never outputs the word `"safe"` (`"பாதுகாப்பானது"`), rules always decide verdicts (LLM only explains evidence), default to `PAUSE` on unverified money/credential intent, zero scraping (`registry_access.yaml`), consent-first guardian privacy.

## Quick Start (Local)

```bash
cp .env.example .env
pip install -r apps/api/requirements-dev.txt
uvicorn kavach.main:app --app-dir apps/api --host 127.0.0.1 --port 8000 --reload
```

Frontend (Next.js):
```bash
cd apps/web
npm install
npm run dev
```

Full stack via Docker Compose:
```bash
docker compose up --build -d
```

## Lint, Typecheck, Tests & Eval

```bash
ruff check apps/api/kavach apps/api/tests eval
mypy apps/api/kavach
pytest --cov=kavach.verdict --cov=kavach.safety --cov-fail-under=100
python eval/run_eval.py --strict
```

## Documentation
- [Product Specification](docs/00-product.md)
- [Product & Architecture Decisions](docs/01-decisions.md)
- [Pilot Protocol](docs/02-pilot-protocol.md)
- [Registry Access Matrix](docs/03-registry-access.md)
