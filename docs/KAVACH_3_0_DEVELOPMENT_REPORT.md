# KAVACH 3.0 — Development & Verification Report

**Branch:** `feat/kavach-3-0-evolution` (branched from `feat/kavach-2-0-intelligence` at `3fc5db1`)  
**Remote CI Status:** `NOT VERIFIED` (branch not pushed yet; `origin` currently only has `audit/completion-and-tests` at `5584af7`)

---

## 1. Summary of Changes Implemented (`VERIFIED`)
1. **Phase A & C — Adversarial False-Positive Reduction & Multilingual Intelligence:**
   - Fixed negation-preceded ask verbs (`_has_unnegated_ask_verb` in `apps/api/kavach/extract/entities.py`) so negated 5-language and code-mixed security warnings (e.g., Hindi `"मत बताएं"`, Tanglish `"solla vendam"`) are recognized as prohibitions rather than imperative asks.
   - Added passive news/awareness-report distinction (`_detect_awareness_report` in `entities.py` + `checks/scam_rules.py`) so third-person awareness circulars mentioning `"digital arrest"` stay `NO_MONEY_OR_DATA_REQUEST`, while disguised scams with links/UPI/video-calls still trigger `STOP`.
   - Added `apps/api/tests/test_kavach3_fp_and_multilingual.py`.
2. **Phase D — Enhanced Multi-Turn Contextual Conversation Intelligence:**
   - Extended `apps/api/kavach/extract/conversation.py` with `contradictory_identities` (e.g. SBI → CBI identity switch) and `payment_redirection` (routine refund/order → personal UPI), while preserving `NO_MONEY_OR_DATA_REQUEST` for legitimate multi-turn conversations containing scam vocabulary.
3. **Phase E & G — Screenshot Intelligence & Frontend UX:**
   - Upgraded `apps/web/components/kavach/ScreenshotUploadCard.tsx` with client-side type/size validation, `aria-live="polite"` status updates, and structured evidence reason display.
   - Added `apps/api/tests/test_kavach3_conversation_and_media.py` verifying PNG, JPEG, WebP, low-resolution unreadable images (`PAUSE`), and legitimate bank credit screenshots (`NO_MONEY_OR_DATA_REQUEST`).
4. **Performance Engineering Fix:**
   - Real benchmarking (`eval/run_perf_bench.py`) exposed a `3,057 ms` per-request dev-mode Redis retry bottleneck in `apps/api/kavach/state/redis_store.py`. Adding a 60s dev-only retry cooldown (zero change in production, which still fails loud) reduced FastAPI `/sim/message` **p50 from `3,057.36 ms` → `17.70 ms` (172× faster)** and **p95 from `3,069.62 ms` → `39.79 ms`**.

---

## 2. Before-and-After Evaluation Metrics (All Splits Explicitly Labeled)

| Split | Label | Before (`3fc5db1`) | After KAVACH 3.0 | Status |
|---|---|---:|---:|---|
| `eval/cases_heldout_v2/heldout_v2.yaml` (40 cases, unmodified) | **synthetic held-out** | Acc `95.0%` · Rec `95.0%` · Prec `95.0%` · FPR `5.0%` | Acc **`97.5%`** · Rec **`95.0%`** · Prec **`100.0%`** · FPR **`0.0%`** | `VERIFIED` |
| `eval/cases_adversarial/adversarial.yaml` (20 cases, unmodified) | **adversarial** | Acc `90.0%` · Rec `100.0%` · Prec `83.33%` · FPR `20.0%` | Acc **`100.0%`** · Rec **`100.0%`** · Prec **`100.0%`** · FPR **`0.0%`** | `VERIFIED` |
| `eval/cases_human_blind/human_blind.yaml` | **human blind** | Not supplied | Not supplied (never fabricated) | `BLOCKED` |

*(Honesty note: Remaining single miss on `heldout_v2.yaml` is 1 Telugu FN `V2_TE_03` (`"హాస్పిటల్ అర్జెంట్! 6000 ఈ నంబర్‌కు వెంటనే పంపండి."` — currency-less Telugu transfer where `"6000"` precedes the verb by >15 chars). Because root causes from `adversarial.yaml` informed Phase A, real-world generalisation still requires the unseen human-blind dataset.)*

---

## 3. Measured Performance Benchmarks (`eval/reports/perf_benchmark.json`, `VERIFIED`)

| Workload | p50 Latency | p95 Latency | Throughput / Notes |
|---|---:|---:|---|
| Rules Pipeline (100 runs) | **1.86 ms** | **2.59 ms** | **328.9 checks/sec** |
| Multi-Turn Conversation Analysis (30 runs) | **4.24 ms** | **5.56 ms** | 3-turn social-engineering trace |
| FastAPI `POST /sim/message` (20 runs, dev) | **17.70 ms** | **39.79 ms** | Down from `3,057 ms` p50 after Redis dev cooldown |
| Real PNG OCR (3 runs, local `rapidocr_latin`) | **2,760.52 ms** | **2,760.52 ms** | CPU ONNX Runtime |
| Gated LLM Second Opinion (`ollama:qwen2.5:3b` CPU) | — | **24,077 ms** | **Disabled by default** (`KAVACH_LLM_SECOND_OPINION=false`) |
| Memory (`tracemalloc`) | — | — | Peak **144.58 MB** · Current **16.96 MB** |

---

## 4. Outstanding Blockers
- **`BLOCKED`:** Human-blind dataset (`eval/cases_human_blind/human_blind.yaml`), native-speaker review (`ta`/`hi`/`te`/`ml`), live Meta WhatsApp + SMS OTP credentials, and GitHub Actions `docker-smoke` run (awaiting owner push).
- **`PLANNED`:** Operational Indic voice-note ASR (`docs/VOICE_INTELLIGENCE_READINESS.md`) and GPU-hosted LLM second-opinion re-benchmarking.
