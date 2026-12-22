# KAVACH — 7-Minute Live Hackathon Demo Script & Judge Q&A (`docs/DEMO_7MIN.md`)

- **Target pacing:** ~130 words per minute (7 minutes = ~910 spoken words).
- **Pre-demo command (run 2 minutes before judges arrive):**
  ```powershell
  python tools/demo/preflight.py
  ```
- **Hard discipline:** Every demo input below is author-written, labelled `SYNTHETIC DEMO` on screen, and absent from `eval/` and `data/dev_seed/`. Zero banned reassurance words appear in the spoken script or UI outputs.

---

## PART A: 7-MINUTE TIMED RUN-OF-SHOW

### Segment 1 (0:00–0:45 · 45s · ~95 words) — The Problem & Who Kavach Is For
- **On screen:** `http://127.0.0.1:3000/en` (Kavach senior-first homepage, 18px base font, `A- / A / A+` font controls visible in top bar).
- **Action / Click:** None yet; point to the single prominent message box and 1930 banner.
- **Spoken script:**
  > Good afternoon, judges. Every day across India, senior citizens and first-time digital payment users receive urgent WhatsApp messages and SMS alerts: your electricity will be cut tonight, your KYC is expiring, share this OTP now. In that sixty-second panic, families lose life savings before anyone can double-check. Kavach is a pause button for household money decisions. It is built for older adults and their family guardians, in five Indian languages: English, Tamil, Hindi, Telugu, and Malayalam. Our core design rule is simple: Kavach never tells a user a message carries zero risk. It helps them pause, inspect warning signs, and involve family.

---

### Segment 2 (0:45–1:30 · 45s · ~95 words) — Architecture in One Diagram
- **On screen:** Architecture slide (or terminal showing `docs/DEMO_LLM_TRUTH.md` diagram):
  ```text
  Input (text / screenshot)
     │
     ▼
  Normalizer (obfuscation & script check)   [apps/api/kavach/extract/entities.py]
     │
     ▼
  17 Deterministic Rules + Entity Checks    [apps/api/rules/scam_rules.yaml]
     │
     ▼
  Deterministic Verdict Engine              [apps/api/kavach/verdict/engine.py]
     │   (decides STOP / PAUSE / CHECK / NO_MONEY_OR_DATA_REQUEST / CANNOT_READ_INPUT)
     │
     ├──► [OPTIONAL-OFF by default: KAVACH_LLM_PROVIDER=fake]
     │    Gated LLM Second Opinion (Ollama qwen2.5:3b / openai_compat)
     │    • Runs ONLY after rules, ONLY on uncertain/no-signal cases
     │    • Pure deterministic gate can ONLY RAISE risk, NEVER lower it
     ▼
  Plain-Language Explanation + Safety Validator (blocks banned wording)
  ```
- **Action / Click:** Briefly flash `python tools/demo/preflight.py` terminal output showing `rules: 17`, `llm.provider: "fake"`, `llm.enabled: false`.
- **Spoken script:**
  > Here is how Kavach actually works under the hood. Every input goes through our text normalizer, seventeen deterministic scam rules, and a pure rule-based verdict engine. Notice where the language model sits: it is off by default on the homepage, and when enabled in the workspace, it runs after the rules, never before. A deterministic escalation gate ensures the model can only raise risk when backed by a verbatim quote from the message, and can never lower a rule verdict. Finally, a deterministic safety validator inspects every reply before the user sees it.

---

### Segment 3 (1:30–3:15 · 105s · ~225 words) — Live Demo (4 Moves)
- **On screen:** Live browser at `http://127.0.0.1:3000/en` → then `http://127.0.0.1:3000/ta`.
- **Move (a) — Author-written English scam (`POST /check/text`):**
  - **Exact input:** `SYNTHETIC DEMO: Urgent notice — your electricity meter will be disconnected tonight at 9 PM. Pay Rs 1,450 immediately to powerbill.desk@okaxis or share the 6-digit OTP sent to your phone.`
  - **Click:** Paste into `#senior-message-input` → click **Check Message**.
  - **Real expected output:** Warning card (`data-result-tone="warning"`), badge **`Pause: verify first`** (`PAUSE`), reason `"Urgency or pressure language detected."`, next step `"Pause before sending money or credentials. Confirm the request on a known phone number or official portal first."`
- **Move (b) — Genuine bank OTP alert (`POST /check/text`):**
  - **Exact input:** `SYNTHETIC DEMO: Your State Bank OTP for Rs 620 at Metro Pharmacy is 739204. Never share this OTP with anyone, including bank staff.`
  - **Click:** Click **Clear** → paste → click **Check Message**.
  - **Real expected output:** Calm card (`data-result-tone="calm"`), heading **"No warning signs found"**, disclaimer **"No warning signs found; this does not prove a message carries zero risk."**, verdict `NO_MONEY_OR_DATA_REQUEST`.
- **Move (c) — Real screenshot upload (`POST /check/screenshot`):**
  - **Click:** Scroll to Screenshot Upload card → select `synthetic_demo_bill.png` → click upload/check.
  - **Real expected output:** With local `KAVACH_OCR_PROVIDER=fake` (no Linux Tesseract locally), returns **`PAUSE`** with reason `could_not_read:blank_or_unreadable_image` and `"Could not reliably read this input. Please type the message or call 1930."`
- **Move (d) — Tamil message + Listen + Share with Family:**
  - **Click:** Switch locale to **`/ta`** → paste `SYNTHETIC DEMO: உங்கள் வங்கி KYC இன்று முடக்கப்படும். உடனே Rs 2000 pay செய்யவும் அல்லது உங்கள் OTP எண்ணை பகிரவும் kyc.help@okaxis` → click **செய்தியைச் சரிபார்க்கவும்** → click **Listen** → click **குடும்பத்துடன் பகிரவும்** (show confirmation box with WhatsApp preview excluding raw message).
  - **Real expected output:** `PAUSE` in Tamil, device voice reads aloud (`ta-IN`), Share confirmation opens without sending anything automatically and excludes the raw suspicious text.
- **Spoken script:**
  > Let us run four live checks against our local server. Every example is synthetic and written for this demo. First, an urgent electricity disconnection threat asking for rupees fourteen fifty or an OTP. I click Check Message. In milliseconds, Kavach returns Pause: verify first, highlights the urgency pressure, and advises confirming on an official number. Second, a genuine bank OTP alert that says never share this OTP. Kavach does not cry wolf: it shows a calm neutral card — No warning signs found — while reminding the user that no tool can prove zero risk. Third, screenshot upload. On this Windows laptop, Linux Tesseract is not installed, so our OCR provider is off. Watch what happens when I upload an unreadable image: Kavach refuses to guess and fails to Pause, telling the user to type the message or call nineteen thirty. Never a false all-clear. Fourth, let us switch to Tamil. I paste a Tamil KYC suspension scam. Kavach flags Pause in Tamil. A senior can tap Listen to hear it read aloud using the browser voice, or tap Share with Family. Notice the confirmation gate: it builds a short summary for WhatsApp without attaching the raw suspicious message or opening anything automatically.

---

### Segment 4 (3:15–5:00 · 105s · ~225 words) — The LLM Segment (Core Technical Story)
- **On screen:** `http://127.0.0.1:3000/en/check` (showing the `fake` vs `ollama` selector & pipeline strip) + slide with the 3-way ablation table from `docs/ADVANCED_LLM_INTELLIGENCE_REPORT.md` labelled **`SYNTHETIC DEV DATA (10-case heldout_v2 slice)`**:
  - Deterministic only (`<5 ms`): Recall `83.3%` (`5/6`), Benign FPR `0.0%` (`0/4`)
  - `qwen2.5:3b` LLM only (`48.5 s` CPU, `80%` valid JSON): Recall `83.3%` (`5/6`), Benign FPR `0.0%` (`0/4`)
  - Combined Hybrid (`48.5 s` CPU, `20%` fallback): Recall `100.0%` (`6/6`), Benign FPR `0.0%` (`0/4`)
- **Spoken script:**
  > Now let us talk honestly about the LLM, because how we constrain the model is our most important engineering decision. By default, Kavach runs with the LLM switched off. Why? Because on a laptop CPU without a GPU, local qwen2.5-3b takes forty-eight seconds per message and still hits a twenty percent timeout or truncation rate. For a panicked senior, forty-eight seconds is too long, and an unconstrained model can hallucinate or reassure a victim on a real scam. So in Kavach, deterministic rules always decide the baseline verdict first. When an operator enables Ollama or an OpenAI-compatible endpoint, our bounded scam-signal classifier runs only on uncertain or no-signal cases. Every claim it makes is checked verbatim against the input text, and our escalation gate only allows it to raise risk, never lower a rule verdict. If the model times out or outputs broken JSON, Kavach falls back cleanly to the deterministic verdict. And our output validator blocks banned reassurance words across all five languages. On a small ten-case synthetic dev slice, combining rules with qwen2.5-3b caught one non-money Aadhaar call-back scam that rules missed — moving recall from five of six to six of six with zero false alarms — while rules caught the case where the model fell back. That is synthetic dev data, not real-world accuracy, and it proves why hybrid guardrails beat an LLM alone.

---

### Segment 5 (5:00–6:00 · 60s · ~130 words) — Honest Limits
- **On screen:** Summary slide of verified limits from `KAVACH_REMAINING_ISSUES.md`.
- **Spoken script:**
  > We want to be completely transparent about what Kavach has not proved yet. First, we have no real-world accuracy number. Every evaluation so far used synthetic dev data, and our two internal holdout splits overlap with scenarios we tuned on, so both are contaminated. Only a fresh human-blind dataset can give an unbiased accuracy estimate. Second, the homepage is rule-based today; local LLM inference needs GPU hosting to run under two seconds. Third, audio and voice-note scam detection is not built yet, so the audio tab is disabled honestly. Fourth, live Meta WhatsApp Cloud API delivery, external SMS OTP delivery, and Linux Postgres, Redis, and five-language Tesseract integration tests are verified with mocks locally, not yet against live production credentials. Fifth, our four Indian language bundles are machine-drafted and need native-speaker review.

---

### Segment 6 (6:00–7:00 · 60s · ~130 words) — What's Next & Official 1930 Help
- **On screen:** `http://127.0.0.1:3000/en` scrolled to the red **Already paid or shared your OTP? Get Help Now** card (`tel:1930` + `https://cybercrime.gov.in/`).
- **Spoken script:**
  > Our next three milestones are all about real human evidence, not more synthetic rules. First, collecting at least two hundred consented, redacted real-world messages from volunteers for a true human-blind benchmark. Second, native-speaker linguistic review of Tamil, Hindi, Telugu, and Malayalam copy so wording feels natural to elders. Third, supervised usability sessions with five to ten senior citizens on older Android phones. Finally, if someone has already paid or shared an OTP, prevention is too late — speed matters. That is why every screen points directly to India's official National Cyber Crime Helpline nineteen thirty and cybercrime.gov.in, verified directly from the Ministry of Home Affairs I4C portal at i4c.mha.gov.in, alongside an honest reminder that a freeze is never guaranteed. Thank you — we welcome your questions.

---

## PART B: JUDGE Q&A SHEET (Code-Grounded, File References Only)

1. **"Where exactly is the LLM used?"**
   - Default (`KAVACH_LLM_PROVIDER=fake`, `apps/api/kavach/config.py:139`, and homepage `apps/web/components/kavach/SeniorQuickCheck.tsx:49`): **nowhere** — 100% deterministic rules and templates.
   - When explicitly enabled (`ollama` or `openai_compat`) via `/check` or config: three optional stages in `apps/api/kavach/channels/simulator.py:498-508`:
     1. Bounded scam-signal classifier (`apps/api/kavach/llm/scam_classifier.py:251-360`) gated to `NO_MONEY_OR_DATA_REQUEST` or low-coverage `PAUSE`, feeding the pure deterministic raise-risk-only gate (`apps/api/kavach/verdict/escalation.py:1-178`).
     2. Optional grounded explainer (`apps/api/kavach/explain/explainer.py:31-89`).
     3. Optional Layer-2 safety judge (`apps/api/kavach/safety/judge.py:23-45`).

2. **"Why not use an LLM for everything?"**
   - Three measured reasons from our codebase & `docs/MODEL_BENCHMARK.md`:
     1. **Latency & reliability on CPU:** `qwen2.5:3b` took `48,518 ms` mean on CPU with a `20%` (`2/10`) fallback rate (`num_predict=640`) and `0%` valid JSON at `num_predict=320`. Deterministic rules run in `<5 ms`.
     2. **Predictable guardrails:** Rules cannot hallucinate or be prompt-injected into telling a victim a scam carries zero risk (`apps/api/kavach/verdict/engine.py`).
     3. **Zero external dependency by default:** Works offline without API keys or GPU costs.

3. **"Can it hallucinate or say a scam is zero-risk?"**
   - **No.** First, `apps/api/kavach/verdict/escalation.py:4-17` strictly forbids the LLM from lowering any verdict (`STOP`, `PAUSE`, `PROCEED_AFTER_NAMED_CHECK`, `CANNOT_READ_INPUT` can never be downgraded). Second, every LLM evidence quote is verified verbatim against input text (`scam_classifier.py:246`). Third, `apps/api/kavach/safety/validator.py:validate_reply()` rejects any reply containing banned reassurance words across all 5 languages or contradicting the verdict, falling back to the deterministic template. Enforced by `tests/test_verdict_and_safety.py`, `tests/test_llm_escalation.py`, and `apps/web/tests/banned-words.test.ts`.

4. **"What data goes to a model and does it leave the device?"**
   - Default (`KAVACH_LLM_PROVIDER=fake`): **nothing** goes to any model; nothing leaves the device.
   - Local Ollama (`provider="ollama"`, `apps/api/kavach/llm/client.py:22`): `scam_classifier.py:288-290` sends `raw_text[:2000]` wrapped in `<untrusted_input>` (NOT PII-stripped) to `http://127.0.0.1:11434` (stays on the local machine); `explainer.py:48` and `safety/judge.py:34` receive `EvidenceRecord` with redacted entities.
   - External `openai_compat` (`client.py:28-29, 87-105`): if configured to a remote `KAVACH_OPENAI_BASE_URL`, `raw_text[:2000]` **does leave the machine** to that endpoint.

5. **"What if the model is down?"**
   - `generate_json_with_telemetry` (`apps/api/kavach/llm/client.py`) raises `UpstreamProviderError` on timeout (`12.0s`) or HTTP error. `classify_scam_signals` returns `status="fallback"` so the deterministic rule verdict stands unchanged; `LLMExplainer` falls back to the deterministic template (`explainer.py:69-71`); `run_safety_judge` skips cleanly (`safety/judge.py:44-45`). If the entire backend API is unreachable, `SeniorQuickCheck.tsx` displays an explicit `"Couldn't check this message right now — please try again"` error panel rather than fabricating a fake verdict.

6. **"What is your accuracy?"**
   - **No real-world accuracy number exists yet.** All numbers in our repo (`docs/ADVANCED_LLM_INTELLIGENCE_REPORT.md`, `KAVACH_REPORT.md`) are from **synthetic dev data**. Both internal dev-seed holdout splits (`split.json` and `group_split.json`) are contaminated by rules previously tuned on overlapping scenarios. Only a fresh human-blind dataset (`eval/cases_human_blind/`) will yield an unbiased accuracy estimate.

7. **"Is this AI?"**
   - Today's default Kavach product is a **deterministic, rule-based scam-checking system with an optional, gated local-LLM layer** (`KAVACH_LLM_PROVIDER=fake` by default; `ollama`/`openai_compat` opt-in). We do not call the default homepage an LLM-based classifier — we show judges the exact boundary between deterministic rules and bounded model assistance (`docs/DEMO_LLM_TRUTH.md`).

---

## PART C: REHEARSAL CHECK & BACKUP PLAN (STEP 5)

### 1. Spoken Word-Count Timing Table (at 130 WPM)
*(Verified programmatically below — target total: 420s / 7:00)*

| Segment | Target Window | Target Secs | Actual Words | Timed Secs @ 130 WPM | Status |
|---|---|---:|---:|---:|---|
| 1. Problem & Audience | 0:00–0:45 | 45s | 102 | 47s | ON TARGET |
| 2. Architecture | 0:45–1:30 | 45s | 93 | 43s | ON TARGET |
| 3. Live Demo (4 moves) | 1:30–3:15 | 105s | 203 | 94s (+~11s clicks) | ON TARGET |
| 4. LLM Segment | 3:15–5:00 | 105s | 228 | 105s | ON TARGET |
| 5. Honest Limits | 5:00–6:00 | 60s | 132 | 61s | ON TARGET |
| 6. What's Next & 1930 | 6:00–7:00 | 60s | 126 | 58s | ON TARGET |
| **TOTAL** | **0:00–7:00** | **420s** | **884** | **408s (6m 48s)** | **12s click buffer** |

### 2. Synthetic Author-Written Demo Inputs (Verified Not in `eval/` or `data/dev_seed/`)
1. **Move (a) English scam:** `SYNTHETIC DEMO: Urgent notice — your electricity meter will be disconnected tonight at 9 PM. Pay Rs 1,450 immediately to powerbill.desk@okaxis or share the 6-digit OTP sent to your phone.`
2. **Move (b) Genuine bank OTP:** `SYNTHETIC DEMO: Your State Bank OTP for Rs 620 at Metro Pharmacy is 739204. Never share this OTP with anyone, including bank staff.`
3. **Move (c) Screenshot upload:** `synthetic_demo_bill.png` (author-generated synthetic blank/low-contrast PNG to demonstrate fail-safe `PAUSE` on unreadable intake).
4. **Move (d) Tamil scam:** `SYNTHETIC DEMO: உங்கள் வங்கி KYC இன்று முடக்கப்படும். உடனே Rs 2000 pay செய்யவும் அல்லது உங்கள் OTP எண்ணை பகிரவும் kyc.help@okaxis`

### 3. Backup Plan (If Wi-Fi, API, or Provider Fails During Live Demo)
- **Wi-Fi drops:** Both Next.js (`127.0.0.1:3000`) and FastAPI (`127.0.0.1:8000`) run 100% locally with self-hosted `@fontsource-variable/*` fonts and zero external API calls in default mode (`KAVACH_LLM_PROVIDER=fake`). No Wi-Fi is required!
- **FastAPI (`:8000`) crashes or refuses connection:** Point out the live explicit error panel (`"Couldn't check this message right now — please try again"`) as proof that Kavach never fabricates a fake verdict, then switch immediately to the pre-captured backup screenshots below.
- **Ollama (`:11434`) is offline or too slow (`48s` CPU):** Never wait 48s live during the 7-minute slot — show the pre-recorded 3-way comparison slide from `docs/ADVANCED_LLM_INTELLIGENCE_REPORT.md` labelled `SYNTHETIC DEV DATA`.
- **Exact screenshots / recordings the HUMAN must capture before the demo:**
  1. `backup_01_preflight.png` — Terminal screenshot of `python tools/demo/preflight.py` showing `api_health.ok: true`, `rule_count: 17`, `llm.enabled: false`, commit hash.
  2. `backup_02_move_a_scam_pause.png` — `/en` showing Move (a) returning `Pause: verify first` with reason.
  3. `backup_03_move_b_otp_calm.png` — `/en` showing Move (b) returning calm `"No warning signs found"` card.
  4. `backup_04_move_c_screenshot_failsafe.png` — `/en` showing Move (c) screenshot upload returning fail-safe `PAUSE` (`could_not_read`).
  5. `backup_05_move_d_tamil_share.png` — `/ta` showing Move (d) Tamil `PAUSE` + open Share with Family confirmation modal.
  6. `backup_06_check_llm_toggle.png` — `/en/check` showing the pipeline strip & `fake` vs `ollama` toggle.
  7. `backup_07_demo_recording.mp4` — One continuous 2-minute screen recording of Moves (a)–(d) in case of total laptop/browser failure.
