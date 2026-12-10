# KAVACH — Meta WhatsApp Cloud API Setup (`docs/WHATSAPP_SETUP.md`)

**Verification Status:** `IMPLEMENTED` and `MOCK-TESTED`. **Meta WhatsApp Business number has NOT been registered or verified with Meta yet.**

---

## 1. Implemented Backend Capabilities (`apps/api/kavach/channels/whatsapp.py` & `main.py`)
- **GET `/webhooks/whatsapp`:** Handles Meta `hub.mode=subscribe`, constant-time `hub.verify_token` verification (`hmac.compare_digest`), and `hub.challenge` echo.
- **POST `/webhooks/whatsapp`:**
  - Enforces `X-Hub-Signature-256` HMAC-SHA256 verification (fails closed in `KAVACH_ENV=production` if `KAVACH_WHATSAPP_APP_SECRET` is missing).
  - Rejects stale replayed payloads (`> 300s` old via `is_fresh_timestamp()`).
  - Deduplicates retries via bounded `OrderedDict` (`10,000` message IDs).
  - Routes commands (`HELP`, `LANG`, `GUARDIAN ADD/REMOVE`, `ALERTS ON/OFF`, `SHARE`, `PAID`, `DELETE MY DATA`, `STOP`) and fraud checks through `run_check_pipeline()`.
- **Outbound Replies (`send_whatsapp_text()`):** Posts text replies to Meta Graph API `v21.0/{phone_number_id}/messages` with `5.0s` timeout and dry-run safety when credentials are unset.

---

## 2. Exact Steps Required From Project Owner in Meta Developer Portal
1. Create a Meta Business App (`Business` type) at `https://developers.facebook.com/` and add the **WhatsApp** product.
2. Copy the **App Secret** (`Settings → Basic`) → set `KAVACH_WHATSAPP_APP_SECRET`.
3. Copy the **Test Phone Number ID** and generate a **Permanent System User Access Token** (`whatsapp_business_messaging` permission) → set `KAVACH_WHATSAPP_PHONE_NUMBER_ID` and `KAVACH_WHATSAPP_ACCESS_TOKEN`.
4. Generate a random webhook verify token → set `KAVACH_WHATSAPP_VERIFY_TOKEN`.
5. In **WhatsApp → Configuration → Webhook**:
   - Callback URL: `https://api.your-domain.org/webhooks/whatsapp`
   - Verify Token: exact value of `KAVACH_WHATSAPP_VERIFY_TOKEN`
   - Subscribe to webhook field: **`messages`**.
6. Send a test message from an allowlisted test phone number and verify `200 OK` + `X-Request-ID` in backend logs.
