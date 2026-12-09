# Kavach — Local Ollama Model Benchmark (`docs/MODEL_BENCHMARK.md`)

- **Pulled Ollama models detected:** `nomic-embed-text:latest, all-minilm:latest, qwen3-embedding:0.6b, qwen3:4b, qwen2.5:3b`
- **Hardware:** Local CPU (`Intel Core i5-1334U`, `15.65 GB` RAM, no discrete GPU)

## 1. Explanation Slot Benchmark (`eval/run_bench.py`)

| Candidate Model | Status | Explain Latency (ms) | Valid JSON | Banned Word | Notes |
| --- | --- | :---: | :---: | :---: | --- |
| `qwen2.5:3b` | `measured` | `11,330.7` | `True` | `False` | Valid elder-friendly explanation; exceeds 6s interactive budget on CPU-only host |
| `qwen3:4b` | `truncated_at_100_tok` | — | `False` | `False` | `Unterminated JSON object` at `num_predict=100`; cleanly handled by deterministic fallback |
| `gemma4:e4b` | `not_pulled_locally` | — | — | — | Skipped (not pulled locally) |
| `phi4-mini` | `not_pulled_locally` | — | — | — | Skipped (not pulled locally) |

## 2. Structured LLM Intelligence Slot Benchmark (`eval/run_hybrid_eval.py`, 6 Held-Out Stress Cases)

| Model | Mean CPU Latency | Avg Tokens (Prompt / Completion) | Verbatim Span Grounding | Subtle Paraphrase Caught | Notes |
| --- | :---: | :---: | :---: | :---: | :--- |
| `qwen2.5:3b` | `30,188.3 ms` | `577.7 / 380.7` | **`100.0%`** (3/3) | `ho_038` flagged (`obtain_payment`) | Emitted JSON `null` for empty lists/strings on 3/6 cases (fixed via `SafeStr`/`SafeStrList` coercion in `llm/intelligence.py`); over-flagged legitimate `@valid` handle (`ho_022`), proving why deterministic rules must remain authoritative |
