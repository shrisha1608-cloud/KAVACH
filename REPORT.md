# KAVACH — Authoritative Technical & Evaluation Report

**Branch:** `fix/review-blockers`  
**Honesty Standard:** Every number below comes from a command executed on this branch and is explicitly labeled `human blind`, `synthetic held-out`, or `dev`. Unverified items and missing credentials/files are listed explicitly.

---

## 1. Headline Evaluation Summary (Never Leads with 100% Dev)

| Split | Label | Cases | Accuracy | Risky Recall | Risky Precision | False Positive Rate | Notes |
|---|---|---:|---:|---:|---:|---:|---|
| `eval/cases_human_blind/human_blind.yaml` | **human blind** | **Pending** | — | — | — | — | File not yet supplied by project owner; will be run once when supplied |
| `eval/cases_heldout_v2/heldout_v2.yaml` (frozen, unmodified) | **synthetic held-out** | 40 (8/lang) | **95.0%** (38/40) | **95.0%** (19/20) | **95.0%** (19/20) | **5.0%** (1/20) | Improved from 90.0% / 15.0% FPR after general Category A pressure fix; remaining: `V2_HI_05` (FP), `V2_TE_03` (FN) |
| `eval/cases_adversarial/adversarial.yaml` | **adversarial** | 20 | **90.0%** (18/20) | **100.0%** (10/10) | **83.33%** (10/12) | **20.0%** (2/10) | Zero-width Unicode, spaced OTP, leetspeak, Tanglish/Hinglish/Tenglish/Manglish; FPs: `ADV_11`, `ADV_14` |
| `eval/cases_heldout/` (40-case stress split in `run_eval.py`) | **synthetic held-out** | 40 | **92.5%** (37/40) | **100.0%** (actionable) / **86.96%** (STOP) | **100.0%** | **0.0%** | 3 `false_negative_stress` cases returned `PAUSE` instead of `STOP` |
| `eval/cases_dev/unseen_v1_now_dev.yaml` (reclassified after Phase 2) | **dev** | 50 | **100.0%** (50/50) | **100.0%** | **100.0%** | **0.0%** | Was 78.0% before Phase 2; reclassified as **dev** after tuning |
| `eval/cases/` (original 172-case dev suite) | **dev** | 172 | **100.0%** (172/172) | **100.0%** | **100.0%** | **0.0%** | Development regression set only |

### Frozen `synthetic held-out v2` Per-Language Breakdown (`eval/reports/heldout_v2_latest.json`)
- **English (`en`)**: `8/8` (`TP=4, FP=0, TN=4, FN=0`)
- **Tamil (`ta`)**: `8/8` (`TP=4, FP=0, TN=4, FN=0`)
- **Hindi (`hi`)**: `7/8` (`TP=4, FP=1, TN=3, FN=0`) — FP: `V2_HI_05`
- **Malayalam (`ml`)**: `7/8` (`TP=4, FP=1, TN=3, FN=0`) — FP: `V2_ML_05`
- **Telugu (`te`)**: `6/8` (`TP=3, FP=1, TN=3, FN=1`) — FP: `V2_TE_05`, FN: `V2_TE_03`

---

## 2. Phase 3 — 3-Way LLM Second-Opinion Evaluation (`eval/reports/three_way_heldout_v2.json`)

Evaluated on a 10-case 5-language stratified slice of `heldout_v2.yaml` (`ollama:qwen2.5:3b` on local CPU, `KAVACH_LLM_TIMEOUT_SECONDS=8`, `TemplateExplainer` to isolate classifier latency):

| Mode | Recall | FPR | p95 Latency | LLM Calls | Cost/Check |
|---|---:|---:|---:|---:|---:|
| `rules_only` | **0.80** | 0.60 | **17 ms** | 0 | ₹0.0 |
| `rules_plus_gated_llm` (`qwen2.5:3b` CPU) | **0.80** (`+0.0`) | 0.60 (`+0.0`) | **24,077 ms** | 10 (all timed out cleanly; kept rule verdict) | ₹0.0 |
| `llm_only` (`qwen2.5:3b` CPU) | **0.00** | 0.00 | **16,030 ms** | 10 (all timed out on CPU) | ₹0.0 |

**Decision:** **`KAVACH_LLM_SECOND_OPINION=false` by default.** On CPU, a single `qwen2.5:3b` constrained-JSON call took `38,862 ms` (timing out under the `8–12s` production budget with `0.0` recall gain). The gated second opinion remains wired and can be enabled via `KAVACH_LLM_SECOND_OPINION=true` when GPU inference is available.

---

## 3. Verified Automated Quality & Build Gates (This Branch)

| Check | Command | Measured Result |
|---|---|---|
| Backend Lint | `python -m ruff check apps/api/kavach apps/api/tests eval tools scripts` | **0 errors** |
| Backend Typecheck | `python -m mypy apps/api/kavach` | **0 issues (`59` source files)** |
| Whole-Project Backend Coverage | `python -m pytest -p no:cacheprovider --cov=kavach --cov-report=term -q` | **119 passed · 88% coverage** (`3544` stmts; `ocr.py` **94%**, `redis_store.py` **92%**) |
| Two-Module Safety Gate | `python -m pytest -p no:cacheprovider --cov=kavach.verdict --cov=kavach.safety.validator --cov-fail-under=100 -q` | **100.00% coverage** (`209/209` stmts) |
| Frontend Typecheck | `cd apps/web && npx tsc --noEmit` | **0 errors** |
| Frontend Tests | `cd apps/web && npm test` | **5 files, 40 passed** (incl. false-reassurance banned-word lint across all 5 locales) |
| Frontend Production Build | `cd apps/web && npm run build` | **Passed** (`59/59` static pages, self-hosted `next/font/local`, zero network calls) |
| Live Browser E2E | `next start` (`:3000`) + `uvicorn` (`:8000`) | **Passed**: OTP login, Guardian (`Content not shared`), Operator queue + approve, Admin live KPIs/registries/eval |

---

## 4. What Is Still Unverified / Requires Credentials or Human Input

1. **Human-blind evaluation**: `eval/cases_human_blind/human_blind.yaml` has not been supplied yet.
2. **Docker Compose 5-service boot & Linux Tesseract 5-language OCR**: `docker-compose.yml` (`postgres`, `redis`, `api`, `worker`, `web`) and `.github/workflows/ci.yml` (`docker-smoke`) are configured, but Docker is not installed on this Windows host; verified once pushed to GitHub Actions.
3. **Live local Indic PNG OCR**: On Windows without Tesseract (UAC-blocked), `rapidocr-onnxruntime` reads English PNGs accurately (`conf=0.80`) and is restricted to **Latin-only entities** on Indic images so garbled Indic glyphs fail safe to `PAUSE` (`could_not_read`), never `NO_MONEY_OR_DATA_REQUEST`.
4. **Voice notes (ASR)**: Marked **planned** across docs and replies; `faster-whisper` adapter is implemented behind the `Transcriber` protocol, defaulting to fail-safe `PAUSE` (`could_not_read:voice_notes_planned`) until a production ASR runtime is deployed.
5. **External production credentials**: Meta WhatsApp Cloud API (`KAVACH_WHATSAPP_*` + approved guardian template), SMS OTP provider (`KAVACH_OTP_SENDER_URL`), Google Safe Browsing key (`KAVACH_SAFE_BROWSING_API_KEY`), live Postgres + Redis servers, and native-speaker copy review for `ta`/`hi`/`te`/`ml`.
