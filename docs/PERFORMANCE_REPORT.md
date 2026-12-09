# Kavach — Performance & Load Test Report (`docs/PERFORMANCE_REPORT.md`)

**Test Date:** 2026-12-09  
**Host Hardware:** Intel Core i5-1334U (10C/12T), 15.65 GB RAM, Intel Iris Xe integrated GPU (no discrete NVIDIA GPU), Python 3.13.15  
**Script:** `python tools/load_test.py`

---

## 1. Concurrent Deterministic Pipeline Load Test (`KAVACH_LLM_PROVIDER=fake`)

| Metric | Measured Value |
| :--- | :---: |
| **Total Requests** | `200` (5-language mixed workload: `en`, `ta`, `hi`, `te`, `ml`) |
| **Concurrency** | `8` worker threads |
| **Wall Time** | `0.996 s` |
| **Throughput** | **`200.9 req/s`** |
| **Error Rate** | **`0.0%`** (`0 / 200`) |
| **p50 Latency** | **`28.43 ms`** |
| **p95 Latency** | **`38.50 ms`** |
| **p99 Latency** | **`124.58 ms`** |
| **Max Latency** | `181.59 ms` |
| **Verdict Distribution** | `150 STOP`, `25 PAUSE`, `25 NO_MONEY_OR_DATA_REQUEST` |
| **Unavailable External / Deep-Link Checks** | `75` (honestly reported via `verification_failures`) |
| **Estimated External Cost** | `0 paise` |

---

## 2. Local CPU LLM Inference Baseline (from `docs/MODEL_BENCHMARK.md`)

| Model (Ollama CPU) | Single-Call Latency | Valid JSON | Banned Words | Production Note |
| :--- | :---: | :---: | :---: | :--- |
| `qwen2.5:3b` | `11,330.7 ms` | Yes | `0` | Exceeds `6.0 s` live timeout on CPU-only host; requires GPU (T4/L4) for interactive LLM phrasing |
| `qwen3:4b` (`num_predict=100`) | Truncated | No | `0` | Needs higher token budget + GPU acceleration |

---

## 3. Architectural Takeaway & Bottleneck Analysis
1. **Deterministic Core Is Sub-40ms at p95 Under 8x Concurrency:** Rules, entity extraction, parallel check runner, verdict engine, and Layer-1 safety validation easily sustain `>200 req/s` on a single laptop CPU.
2. **ThreadPoolExecutor Overhead Under Concurrency:** Each `run_all_checks()` currently spawns a 5-thread pool; under 8 concurrent requests (`40` short-lived threads), p99 rises to `124.58 ms`. Switching to a shared bounded thread pool or async I/O when live network checks are enabled is a clean future optimization.
3. **LLM Path Requires GPU for Sub-2s Interactive Explanations:** On CPU-only hardware, `LLMExplainer` with a `6.0 s` timeout budget cleanly falls back to deterministic 5-language templates without blocking or degrading verdict accuracy.
4. **Operational Telemetry Exposed:** `kavach/observability/metrics.py` (`DEFAULT_METRICS`) is now live on `GET /admin/metrics` under `operational_telemetry` (`request_volume`, `p50/p95/p99`, `model_failures`, `fallback_rate`, `verification_failures`, `processing_errors`, `storage_expiry_count`, `estimated_cost_paise`).
