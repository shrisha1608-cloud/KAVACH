# Kavach — Local Ollama Model Benchmark (`docs/MODEL_BENCHMARK.md`)

- **Pulled Ollama models detected:** `nomic-embed-text:latest, all-minilm:latest, qwen3-embedding:0.6b, qwen3:4b, qwen2.5:3b`
- **Hardware:** Local CPU (`Intel Core i5-1334U`, `15.65 GB` RAM, no discrete GPU)

| Candidate Model | Config | Valid JSON | Action Acc | Verbatim Span Acc | Mean CPU Latency | LLM-Only Recall / Benign FPR | Combined Hybrid Recall / Benign FPR |
| --- | --- | :---: | :---: | :---: | :---: | :---: | :---: |
| `qwen2.5:3b` | Constrained JSON (`num_predict=640`, 10-case `heldout_v2`) | **`80.0%`** (`8/10`) | **`80.0%`** (`8/10`) | **`100.0%`** | `48,518.0 ms` | `83.3%` (`5/6`) / `0.0%` (`0/4`) | **`100.0%` (`6/6`) / `0.0%` (`0/4`)** |
| `qwen2.5:3b` | Constrained JSON (`num_predict=320`, 10-case `heldout_v2`) | `0.0%` (`0/10`, truncated) | `0.0%` | `0.0%` | `30,695.0 ms` | `0.0%` / `0.0%` | `83.3%` (`5/6`) / `0.0%` (`0/4`) |
| `qwen3:4b` | Constrained JSON (`num_predict=320`, 10-case `heldout_v2`) | `0.0%` (`0/10`, truncated) | `0.0%` | `0.0%` | `43,044.1 ms` | `0.0%` / `0.0%` | `83.3%` (`5/6`) / `0.0%` (`0/4`) |
| `qwen3:4b` | Constrained JSON (`num_predict=640`) | **not measured** | **not measured** | **not measured** | **not measured** | **not measured** | **not measured** |
| `gemma4:e4b` / `phi4-mini` | `not_pulled_locally` | **not measured** | **not measured** | **not measured** | **not measured** | **not measured** | **not measured** |
