# Final Go / No-Go Release Decision

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## Decision: **CONDITIONAL GO** — Ready for Jury Demonstration (Local & Authenticated Shared Staging)

All P0 and P1 defects discovered during the audit have been resolved and verified:

- **Core Engineering & Proof Pipeline**: **VERIFIED** (`45/45` pytest passing; Schedule vs GAD `30 m` vs `25 m` discrepancy, BOQ arithmetic + Indian `1,25,000` numbers, revision revalidation, historical trace preservation, and missing-evidence abstention verified via API and live browser).
- **Shared Security & Multi-Tenancy**: **VERIFIED** (Two real Supabase Auth accounts tested across FastAPI, PostgREST RLS, `marg-private` Storage, and role-scoped RBAC; `401`/`403`/`404` isolation confirmed; zero exposed secrets; zero `npm audit` vulnerabilities).
- **Scale & Operations**: **VERIFIED** (`1,614`-page NH999 DPR extracted in `173.4 s` / validated in `0.99 s`; live worker job queue and expired-lease reclaim verified).
- **Frontend, Animation & Mobile**: **VERIFIED** (120-frame scroll animation, all 15 workspace modules, mobile `390×844` header fix with `25.34 px` gap, and `390×844` field capture -> officer verification passed in headless Chromium with 0 console/network errors).

## Conditions / Disclosed Limitations for Public Production Hosting

1. **Physical Mobile Handset & Public HTTPS URL**: Deploy `frontend/out` to Cloudflare Pages (HTTPS, setting `NEXT_PUBLIC_API_URL`) and `render.yaml` services, then execute `test/officer_browser_acceptance.py` and a physical smartphone GPS/camera/offline-replay smoke check on the public HTTPS origin.
2. **Domain Corpus & OCR Scope**: Official IRC/MoRTH standards and multi-template scanned DPR corpora must be imported by authorized domain experts; image-only scans currently route safely to the officer verification queue (`0%` automated recall on unlabelled image-only scans, `0` unflagged misses).
3. **Operational Safeguards**: Ollama semantic embeddings require a reachable private Ollama host (FTS fallback remains active when unavailable), and free-tier Render services remain subject to cold-start latency.
