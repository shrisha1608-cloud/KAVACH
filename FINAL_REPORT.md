# Kavach — Final Build Report (`FINAL_REPORT.md`)

**Owner:** Shri Hari Varshaa Kumar  
**Repository:** `D:\kavach` (separate Git repo; never pushed to remote; `D:\PRAGYAF\work` remained strictly read-only)

---

## 1. Completion Against Scope (~82% Complete — Core 80% Delivered)

| Feature Area | Status | Notes |
| --- | :---: | --- |
| Deterministic backend pipeline (`intake` → `extract` → 6 `checks` → `verdict` → 5-lang `explain` → `safety_validator` → `events`) | **Done** | 100% coverage on `verdict/engine.py` & `safety/validator.py` |
| Open-source LLM client (`Ollama` + `openai_compat` + `fake`), `<think>` JSON parser, Layer-2 safety judge, `<untrusted_input>` prompts | **Done** | Benchmarked locally against Ollama (`qwen2.5:3b` & `qwen3:4b`) |
| WhatsApp commands (`HELP`, `LANG`, `GUARDIAN ADD/REMOVE`, `ALERTS`, `SHARE`, `PAID`, `DELETE MY DATA`, `STOP`) & Cloud API webhook (HMAC + idempotency) | **Done** | Tested offline with mocked payloads |
| Guardian consent & privacy (`content_shared` gate, cross-household `403`, 24h media TTL purge, `DELETE MY DATA` + `audit_log`) | **Done** | Proven by integration & red-team tests |
| Thin Recover Pack (`1930` script, NCRP draft, 15-min checklist, *"A freeze is not guaranteed"*) | **Done** | Available via `PAID` command and `/[locale]/help/paid` |
| 5-Language Next.js Frontend (`ta`, `en`, `hi`, `te`, `ml`): Landing, `/demo` simulator + Under-the-Hood panel, `/guardian`, `/operator`, `/admin` charts, `/help/paid`, `/consent`, `/privacy`, `/design-system` | **Done** | Self-hosted `next/font`, light/dark WCAG AA `>= 4.5:1`, 0 banned words |
| 172-case 5-language synthetic eval harness (`eval/run_eval.py`) & Red-Team suite (`test_redteam.py`) | **Done** | `100%` accuracy, `100%` STOP recall, `0` banned words |
| Submission pack (`ONE_PAGER`, `LLM_USAGE`, `RESPONSIBLE_AI`, `EVAL_REPORT`, `DEMO_SCRIPT`, `JUDGE_QA`, `DECISIONS`, `BACKLOG`, `MODEL_BENCHMARK`) | **Done** | Every number traceable to real runs |
| Meta WhatsApp number verification, GPU cloud deployment, native-speaker review, 30-family pilot, live IndicF5 TTS | **Not Started (Remaining 20%)** | Tracked explicitly in `docs/BACKLOG.md` |

---

## 2. Real Measured Metrics (`VERIFIED-RUN`)

- **Backend `pytest`:** `24 passed, 0 failed` (`100.00%` coverage on `verdict/engine.py` [56/56] and `safety/validator.py` [55/55])
- **Static checks:** `ruff` = `0` errors · `mypy` = `0` errors across `49` source files
- **Frontend `vitest`:** `37 passed, 0 failed` (light & dark WCAG AA `>= 4.5:1`, 5-locale key completeness, `0` banned words)
- **Offline Eval (`eval/run_eval.py --strict`):**
  - `172` synthetic/public-advisory cases (`en: 52`, `ta: 30`, `hi: 30`, `te: 30`, `ml: 30`)
  - Verdict accuracy: **`100.00%`** · STOP precision: **`100.00%`** · STOP recall: **`100.00%`**
  - Decided by rules alone: **`100.00%`** · Banned-word violations: **`0`**
  - Latency p50 / p95 (deterministic): **`0.0 ms`** / **`1.0 ms`**
- **Local CPU Ollama Benchmark (`docs/MODEL_BENCHMARK.md`, `Intel Core i5-1334U`):**
  - `qwen2.5:3b`: **`11,330.7 ms`**, valid JSON = `True`, banned words = `False`
  - `qwen3:4b`: truncated at `num_predict=100` (proving template fallback resilience)
  - `gemma4:e4b`, `phi4-mini`: `not_pulled_locally`

---

## 3. Exact Commands for the Judge Demo

```powershell
# Terminal 1 — FastAPI Backend (http://127.0.0.1:8000)
Set-Location D:\kavach
python -m uvicorn kavach.main:app --app-dir apps/api --host 127.0.0.1 --port 8000

# Terminal 2 — Next.js Frontend (http://127.0.0.1:3000/ta/demo)
Set-Location D:\kavach\apps\web
npm run start -- -H 127.0.0.1 -p 3000
```
