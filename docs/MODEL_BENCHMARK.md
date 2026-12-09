# Kavach — Local Ollama Model Benchmark (`docs/MODEL_BENCHMARK.md`)

- **Pulled Ollama models detected:** `nomic-embed-text:latest, all-minilm:latest, qwen3-embedding:0.6b, qwen3:4b, qwen2.5:3b`
- **Hardware:** Local CPU (`Intel Core i5-1334U`, `15.65 GB` RAM, no discrete GPU)

| Candidate Model | Status | Explain Latency (ms) | Valid JSON | Banned Word | Notes |
| --- | --- | :---: | :---: | :---: | --- |
| `qwen3:4b` | `error:Unterminated JSON object in LLM response.` | — | — | — | Skipped (not pulled) |
| `qwen2.5:3b` | `measured` | 11330.7 | True | False | The verdict was reached because the investment promises 3% daily returns, which is too good to be true and claims SEBI registration without  |
| `gemma4:e4b` | `not_pulled_locally` | — | — | — | Skipped (not pulled) |
| `phi4-mini` | `not_pulled_locally` | — | — | — | Skipped (not pulled) |
