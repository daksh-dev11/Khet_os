# Product Definition: Khet-OS

## Vision & Overview
Khet-OS is a retrofit-first, offline-capable irrigation planning operating system for Indian smallholders. Through a guided six-stage session (Stages 1–6) on low-end Android phones, it turns ≤ 25 farmer inputs into a verified, subsidy-matched, zone-by-zone irrigation execution plan. Instead of quoting greenfield systems from scratch, Khet-OS reuses existing pumps, starters, and pipes and produces a **Delta BOM** (only the missing items). Every stage is gated by physical verification (**HITL Gates G1–G6**).

## Target Personas
- **Ramesh (Primary):** Smallholder onion farmer (1.5 ha, Nashik), uses WhatsApp/YouTube on a budget Android phone. Needs Hindi-first UI, large touch targets, minimal typing, and clear guidance.
- **Gurdeep (Secondary):** Wheat farmer (3.2 ha, Karnal) with an existing 10 HP star-delta pump and lower smartphone comfort. Needs simplified screens and clear verification prompts.
- **Mandi Dealer:** Reads the printable one-page Handover Card (Hindi/English) with SKUs, quantities, and BIS flags to quote only missing items.
- **Electrician:** Reads the safety-first wiring Handover Card with starter and current-sensor details.
- **Reviewer / Judge:** Needs one-tap access to realistic presets (`nashik_onion_1_5ha`, `karnal_wheat_3_2ha`, `jalna_tomato_0_8ha`) and a jump-to-stage bar.

## Core Goals
1. **Deterministic & Auditable Planning:** Produce zones, Delta BOM, and 7-day irrigation schedules strictly via deterministic Python engines (`backend/app/engine/*`). Zero-LLM-Math: the Co-Pilot only explains verified JSON summaries.
2. **Retrofit Economics & Subsidy Matching:** Maximize reuse of existing farm assets and accurately match PMKSY-PDMC / PM-KUSUM rules.
3. **Physical Verification (HITL Gates):** Require physical confirmation through Gates G1–G6, with automatic cascade invalidation when upstream inputs change.
4. **Offline-First Low-End Android UX:** Run reliably over 3G and fully offline after first load (Serwist PWA, cached Stage 6 handover cards, schedule, and simulator).
5. **Zero Cloud Billing:** No Google Maps/Places, Mapbox, or paid APIs. Use `geo:` and `tel:` URIs and attributed ESRI tiles.

## Core Non-Goals (v1)
- No payments, subsidy application filing, or dealer marketplace.
- No satellite crop-health analytics, drone workflows, user accounts, or phone-number login.
- No LLM-computed numeric values.
- No crops beyond the curated catalog in `public/data/crops.json`.
- No orchard or perennial crops.

## Key Success Metrics
- Fresh session completion (Stages 1–6): ≤ 25 min median.
- Judge preset-to-Stage-6 time: ≤ 10 s.
- 100% deterministic parity against golden test fixtures (`backend/tests/golden/`).
- 0 LLM numeric-leak rate (enforced by `backend/app/copilot/firewall.py`).
- Static data payload < 25 KB gzip; API JSON responses < 15 KB gzip.
