# Kavach — Registry & External Source Access (`docs/03-registry-access.md`)

> **Hard rule:** Kavach performs **zero scraping**. Every external source is declared in `apps/api/rules/registry_access.yaml`. If a required source is `deep_link_only`, the verdict cannot be better than `PAUSE` (or `PROCEED_AFTER_NAMED_CHECK` only when all other automated checks pass with zero risk flags), and the reply must include the official link.

| Source | Domain / Purpose | Access Type | Programmatic Status | Official URL |
| --- | --- | :---: | :---: | --- |
| **SEBI Check** | Verify SEBI-registered intermediaries & UPI `@valid` registration | `deep_link_only` | **UNKNOWN** *(treated as `deep_link_only` until verified)* | https://siportal.sebi.gov.in/intermediary/sebi-check |
| **SEBI `@valid` UPI Handle Rule** | Deterministic format check for SEBI intermediary UPI handles | `official_list` | **VERIFIED** *(deterministic local rule)* | https://www.sebi.gov.in/ |
| **Google Safe Browsing** | Phishing / malware URL reputation lookup | `api` | **CONFIG-DEPENDENT** *(mocked in tests; `unavailable` when API key unset)* | https://safebrowsing.googleapis.com/ |
| **WHOIS / RDAP Domain Age** | Detect newly registered domains (`< 90` days) | `api` | **ADAPTER** *(mocked in tests; `unavailable` when offline)* | https://rdap.org/ |
| **URL Unshortener (HEAD)** | Resolve shortened URLs with strict redirect cap | `api` | **ADAPTER** *(mocked in tests; no scraping)* | — |
| **DoT Chakshu** | Citizen reporting of suspected fraud calls/SMS/WhatsApp | `deep_link_only` | **VERIFIED (deep link)** | https://sancharsaathi.gov.in/sfc/ |
| **NCRP (National Cyber Crime Reporting Portal)** | Official financial fraud reporting + helpline `1930` | `deep_link_only` | **VERIFIED (deep link)** | https://cybercrime.gov.in/ |
