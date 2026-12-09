# Kavach — Product & Architecture Decisions (`docs/01-decisions.md`)

> Binding design invariants for Kavach v1 (`D:\kavach`). Every invariant below is enforced in code and automated tests.

---

## 1. Non-Negotiable Safety Invariants

1. **Never say "safe":** The words `"safe"`, `"பாதுகாப்பானது"`, `"genuine"`, `"legit"`, and `"100%"` must **never** appear in any verdict label, template, UI string, or LLM output. Enforced by `safety/validator.py` and CI tests.
2. **Rules decide, the LLM explains:** `verdict/engine.py` is a pure deterministic function with **100% unit test coverage**. No model ever sets or changes a verdict.
3. **Default to Pause:** Any artefact with `money_credential_intent = True` that is not fully verified receives **`PAUSE`** (unless a hard fraud indicator escalates it to **`STOP`**).
4. **No scraping:** Every external source is declared in `apps/api/rules/registry_access.yaml` as `api | official_list | deep_link_only | none`. If a source is `deep_link_only`, the verdict cannot be better than `PAUSE` (or `PROCEED_AFTER_NAMED_CHECK` only when all automated checks pass with zero risk flags), and the reply must include that official link.
5. **Consent first:** Guardians are alerted **only on `STOP`** and **only when `alerts_enabled = True`**. Default alerts omit message/media content; content is shared per incident only when `content_shared = True`. No activity feed, contacts, location, or message history.
6. **Recovery is never promised:** Every recovery screen and message includes *"A freeze is not guaranteed, but fast reporting improves the chance."* (TA: `பணம் திரும்பக் கிடைக்கும் என்று உறுதி இல்லை; ஆனால் விரைவாகப் புகார் செய்தால் வாய்ப்பு அதிகம்.`).
7. **DPDP privacy:** Phone numbers and UPI IDs are stored as salted SHA-256 hashes with redacted display forms; raw media auto-expires after 24 h; `DELETE MY DATA` removes user rows within 24 h and writes an `audit_log` entry.
8. **Model-independent providers:** All OCR, ASR, TTS, and LLM calls sit behind `providers/base.py` `Protocol` interfaces with config-selected adapters and `FakeProvider` defaults.

---

## 2. Verdict Taxonomy

| Code | EN Label | TA Label (`needs_native_review: true`) |
| --- | --- | --- |
| `STOP` | Stop: do not pay | நிறுத்துங்கள்: பணம் அனுப்ப வேண்டாம் |
| `PAUSE` | Pause: verify first | காத்திருங்கள்: முதலில் சரிபார்க்கவும் |
| `PROCEED_AFTER_NAMED_CHECK` | Proceed only after this check | இந்த சரிபார்ப்புக்குப் பிறகு மட்டும் தொடரவும் |
| `NO_MONEY_OR_DATA_REQUEST` | No payment or personal data requested | பணமோ தனிப்பட்ட தகவலோ கேட்கப்படவில்லை |
| `CANNOT_READ_INPUT` | Please send a clearer copy | தெளிவான நகலை அனுப்பவும் |

---

## 3. Milestone Build Plan

- **M0 ⛔:** Product, decisions, structure map *(approved)*
- **M1:** Monorepo skeleton (`apps/api`, `apps/web`, `eval`, `docs`), Docker Compose, CI, `/health`, Next.js `ta`/`en` shell, dev OTP auth
- **M2 ⛔:** Deterministic core (`intake`, `extract`, 6 `checks` + `rules/*.yaml`, `verdict/engine.py` 100% cov, EN/TA templates, `safety/validator.py` 100% cov, WhatsApp simulator, `events/log.py`, 20+ eval cases)
- **M3:** WhatsApp Cloud API adapter + guardian linking, consent, STOP alerts, `/guardian` panel, per-incident share
- **M4 ⛔:** OCR/ASR/TTS/LLM provider adapters, latency budget, benchmark script + table
- **M5:** `/operator` Wizard-of-Oz console + `recover` pack + `PAID` command
- **M6:** `/admin` dashboard + `150+` eval suite in CI
- **M7 ⛔:** Security/DPDP deletion tests, Amma/Priya demo seed, deploy runbook
