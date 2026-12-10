# KAVACH — LLM Intelligence & Hybrid Architecture Report (`docs/LLM_INTELLIGENCE_REPORT.md`)

**Branch:** `ui-llm-visibility`  
**Hardware:** Intel Core i5-1334U (10C/12T), 15.65 GB RAM, CPU-only Ollama (`qwen2.5:3b` pulled locally)

---

## 1. What the LLM Does vs What Deterministic Rules Do

| Stage | Owner | Behaviour |
| :--- | :--- | :--- |
| Extract & Checks | `extract/entities.py`, `checks/*` | Deterministic regex/Unicode extraction, 10 modular scam rules, 3-hop URL unshortener, UPI/SEBI `@valid` check |
| Verdict Engine | `verdict/engine.py` | **Rules only, no LLM** (`100%` test coverage) |
| Structured LLM Intelligence | `llm/intelligence.py` | Context summary, claim extraction with verbatim `evidence_span` verification, scam hypotheses, sender intent, uncertainty |
| Model-Assisted Escalation Gate | `verdict/escalation.py` | Pure deterministic gate (`100%` test coverage). May only raise risk (`PAUSE → STOP` or `NO_MONEY_OR_DATA_REQUEST → PAUSE`) when grounded verbatim in input and not vetoed by a passing deterministic check |
| LLM Explanation | `explain/explainer.py` | Evidence-only 5-language explanation, gated by `safety/validator.py` (`100%` test coverage) with deterministic template fallback |
| Layer-2 Safety Judge | `safety/judge.py` | Optional `4.0s` LLM check; skips gracefully on timeout |

---

## 2. Live `qwen2.5:3b` Measurements Run in This Session

### Single-Case End-to-End SSE & Escalation Run (`ho_038`, `KAVACH_LLM_TIMEOUT_SECONDS=45`)
Input: *"Our senior mentor doubled everyone's capital in three days in our private signal room, wire ₹25000 to mentor@okicici."*

- **SSE Stage 1 (`deterministic_ready`):** arrived at **`+21.4 ms`** → `verdict = PAUSE`
- **SSE Stage 2 (`final_ready`):** arrived at **`+56,736.7 ms`** → `from = PAUSE`, `final = STOP`, **`escalated = True`** (`pattern 'payment_link_manipulation'`, `confidence 0.80`, grounded verbatim in message text)
- **LLM Explanation & Safety Validator:** `llm_status = executed`, `llm_reply_present = True`, `safety_accepted = True`, `safety_rejections = []`
- **Layer-2 Judge:** `checked = False` (`judge_skipped: LLM request timed out after 4.0s` on CPU)

### Raw Counts on Held-Out Set (This Session)
- **Live single-case escalation verification (`ho_038`):** `1` run, `1` escalated (`PAUSE → STOP`), `1` correct (`expected = STOP`), `0` rejected by `safety/validator.py`.
- **Full 40-case `heldout_synthetic` live Ollama escalation sweep:** **not measured** (CPU-only host takes ~57s per full 3-call pipeline run; multi-case 4-case run hit the 300s timeout and was canceled).
- **Full 3-way benchmark (Deterministic-only vs LLM-only vs Combined across `qwen2.5:3b` and `qwen3:4b`):** **not measured** in this session (canceled on CPU).
- **`gemma4:e4b`, `phi4-mini`, `Sarvam-30B`:** **not measured** (not pulled locally / no discrete GPU).
