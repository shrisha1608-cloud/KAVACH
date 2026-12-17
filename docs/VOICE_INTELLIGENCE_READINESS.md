# KAVACH 3.0 — Voice Intelligence Readiness Plan

**Current Status:** `PLANNED` (not operational; voice notes are NEVER misrepresented as supported)

## 1. Current Implementation Audit (`VERIFIED`)
- **Protocol & Adapter (`apps/api/kavach/intake/ocr.py`):** `Transcriber` protocol and `_run_faster_whisper_asr()` (`WhisperModel` with `device="cpu"`, `compute_type="int8"`, language hint, and `language_probability < 0.45` confidence gate) are implemented and unit-tested with mocks.
- **Default Fail-Safe Behaviour:** `KAVACH_ASR_PROVIDER` defaults to `"planned"`. Incoming audio bytes in the pipeline return `low_confidence=True` (`reason="could_not_read:voice_notes_planned"`) → **`PAUSE`** (`"type the message or call 1930"`), never `NO_MONEY_OR_DATA_REQUEST`. Incoming WhatsApp `audio` messages receive an explicit 5-language reply asking the user to forward text or a screenshot instead.

## 2. Technical Roadmap to Operational Voice Support
1. **Upload & Validation:** Add `POST /check/voice` enforcing `MAX_UPLOAD_BYTES`, `.ogg`/`.mp3`/`.wav`/`.m4a` allowlist, magic-byte validation (`OggS`, `ID3`, `RIFF`), and 24-hour TTL temp storage.
2. **Multilingual Speech-to-Text (`ta`, `hi`, `te`, `ml`, `en`):**
   - Benchmark `faster-whisper` (`small`/`medium` INT8 on CPU vs GPU) and `AI4Bharat IndicConformer` on 5-language voice notes (measuring WER, p95 latency, and RAM).
   - Pass user's household `LANG` preference as `lang_hint`.
3. **Confidence Gate & Pipeline Integration:**
   - Reject transcripts with mean token log-prob / `language_probability < 0.45` or empty text → fail-safe **`PAUSE` (`could_not_read`)**.
   - Feed high-confidence transcripts into the exact same deterministic extractor + verdict engine + safety validator.
4. **Acceptance Gate:** Only remove the `"planned"` label once real audio files in `en`, `ta`, `hi`, `te`, and `ml` pass end-to-end transcription + scam detection tests within acceptable latency.
