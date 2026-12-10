# Kavach — 90-Second Demo Script (`submission/DEMO_SCRIPT.md`)

1. **0:00–0:15 (Landing `/ta` → `/en`):** Show the Tamil default landing page and one-row header with the **Judges** menu; switch to English (`Pause. Verify. Protect.`).
2. **0:15–0:35 (Deterministic STOP in `/ta/demo`):** Click **`TA: SEBI 3% daily`**. Show the full-width red `VerdictHero`, underlined entities in `AnnotatedMessage` (hovering shows check name + source), and the 6-stage `PipelineStrip` with **Verdict Engine** marked `rules only, no LLM`.
3. **0:35–0:55 (Live LLM Streaming & Escalation in `/ta/check` or `/ta/demo`):** Toggle **Live Ollama LLM (`qwen2.5:3b`)** and run **`Signal Room (PAUSE → STOP via LLM)`**. Point out the SSE timestamps (deterministic verdict arrives first; LLM finishes after) and the provenance banner (`LLM wrote this` / `Validator rejected LLM, template used` / `LLM escalated PAUSE to STOP`).
4. **0:55–1:10 (Template vs LLM Toggle):** Switch between **1. Rule-Based Template**, **2. LLM Explanation**, and **3. Evidence-Grounded** for the same verdict, showing `models_used`, `judge {checked, violation, reason}`, `fallback_used`, and `decided_by`.
5. **1:10–1:20 (Try to Break KAVACH):** Trigger **Prompt Injection** and **Homoglyph `@va1id`** in the 10-scenario live `AdversarialPlayground`; point out the **Caught by** layer badge on each result.
6. **1:20–1:30 (Family Privacy & 1930 Close):** Open `/ta/guardian` (shows `"Content not shared"` until `SHARE`) and `/ta/help/paid` (1930 script with `"A freeze is not guaranteed"`).
