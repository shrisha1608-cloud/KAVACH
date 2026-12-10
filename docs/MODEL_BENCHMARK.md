# Kavach — Local Ollama Model Benchmark (`docs/MODEL_BENCHMARK.md`)

- **Pulled Ollama models detected:** `nomic-embed-text:latest, all-minilm:latest, qwen3-embedding:0.6b, qwen3:4b, qwen2.5:3b`
- **Hardware:** Local CPU (`Intel Core i5-1334U`, `15.65 GB` RAM, no discrete GPU)

| Candidate Model | Full Pipeline Latency (this session) | Escalation (`ho_038`) | Safety Validator | Layer-2 Judge (`4s` cap) | Multi-Case Held-Out Sweep |
| --- | :---: | :---: | :---: | :---: | :---: |
| `qwen2.5:3b` | `56,736.7 ms` (SSE deterministic verdict arrived at `+21.4 ms`) | `1/1` escalated (`PAUSE → STOP`, correct) | `0/1` rejected (`safety_accepted=True`, `llm_reply_present=True`) | Timed out at `4.0s` (`checked=False`) | **not measured** (4-case CPU run exceeded 300s and was canceled) |
| `qwen3:4b` | **not measured** | **not measured** | **not measured** | **not measured** | **not measured** |
| `gemma4:e4b` | **not measured** (`not_pulled_locally`) | **not measured** | **not measured** | **not measured** | **not measured** |
| `phi4-mini` | **not measured** (`not_pulled_locally`) | **not measured** | **not measured** | **not measured** | **not measured** |
