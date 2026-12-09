# Kavach — Remaining 20% Backlog (`docs/BACKLOG.md`)

Deliberately out of scope for the 24-hour Unleash LLM build:

1. **Meta WhatsApp Business Cloud API Verification:** Registering a live production WhatsApp Business number, verifying business display name, and configuring HTTPS webhook on a public domain.
2. **GPU Cloud Deployment:** Provisioning a dedicated GPU VM (T4/L4) for `gemma4:e4b`, `qwen3:4b`, `Sarvam-30B`, `IndicConformer`, and `IndicF5` behind vLLM/Ollama + HTTPS domain + managed Postgres daily backups + 24h S3 lifecycle rule.
3. **Native-Speaker Linguistic Review:** Sign-off on all `needs_native_review: true` strings in Tamil (`ta`), Hindi (`hi`), Telugu (`te`), and Malayalam (`ml`) across templates and `apps/web/messages/*.json`.
4. **Live Family Pilot (30 Households):** Running Wizard-of-Oz → Assisted → Automated rollout with real comprehension checks (`Reply 1/2/3`) and consent logging per `docs/02-pilot-protocol.md`.
5. **SEBI Check Programmatic Access Verification:** Confirming with SEBI whether an official API exists; currently treated strictly as `deep_link_only` (`https://siportal.sebi.gov.in/intermediary/sebi-check`).
6. **Live Audio TTS (`IndicF5`) & ASR (`faster-whisper` / `IndicConformer`) Wiring:** Replacing fake adapters in `intake/ocr.py` and `providers/base.py` once GPU host is provisioned.
7. **Model Licence Verification:** Confirming commercial licence text directly from model cards for `Sarvam-30B`, `EmbeddingGemma`, and `Gemma 4` before production deployment.
