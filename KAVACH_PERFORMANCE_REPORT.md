> **SUPERSEDED** by [`KAVACH_REPORT.md`](./KAVACH_REPORT.md) and [`KAVACH_TEST_RESULTS.md`](./KAVACH_TEST_RESULTS.md) (which contain 3× mobile Lighthouse medians across `/en`, `/ta`, `/te`, `/ml`, `/hi`, and `/en/check` with `label-content-name-mismatch` resolved). Kept for historical record only.

# KAVACH Performance & Device Compatibility Report (`KAVACH_PERFORMANCE_REPORT.md`)

- **Date:** 2026-12-18
- **Test Environment:** Windows 11 localhost (`http://127.0.0.1:3000/en`), Next.js 15.5.29 production build (`npm run start`), Headless Chrome Lighthouse.
- **Physical Older Android Device Testing:** **NOT TESTED** (no physical older Android handset was attached to this workstation).

## 1. Measured Lighthouse Scores (`http://127.0.0.1:3000/en`)

| Category | Target | Actual Score | Status |
|---|---:|---:|---|
| **Performance** | `85+` | **`95`** | **PASS** |
| **Accessibility** | `95+` | **`100`** | **PASS** *(historical advisory `label-content-name-mismatch` later resolved; see `KAVACH_REPORT.md`)* |
| **Best Practices** | `95+` | **`100`** | **PASS** |
| **SEO** | `90+` | **`91`** | **PASS** |

## 2. Core Web Vitals & Bundle Size (Measured)
- **First Contentful Paint (FCP):** `0.9 s`
- **Largest Contentful Paint (LCP):** `0.9 s`
- **Total Blocking Time (TBT):** `270 ms`
- **Cumulative Layout Shift (CLS):** `0`
- **Speed Index:** `1.2 s`
- **Next.js First Load JS (`/[locale]` homepage):** `127 kB` (shared runtime `103 kB` + `5.05 kB` page bundle; 0 external CDN font requests thanks to `next/font/local`).
- **Backend Warm API Latency (deterministic mode):** `23–31 ms` per check.
