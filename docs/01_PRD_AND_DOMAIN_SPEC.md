# 01_PRD_AND_DOMAIN_SPEC.md

| Field | Value |
| :--- | :--- |
| Product | Khet-OS, a retrofit-first irrigation planning OS for Indian smallholders |
| Document | 01 -- Product Requirements & Domain Specification |
| Version / Date | 1.0.0 / 2026-12-02 |
| Status | Baseline. All later spec files MUST conform to the field names in this file. |
| Build model | 7-day buildathon, Spec-Driven Development, executed by GitHub Copilot Agents |
| Audience | Copilot Agents, reviewers, and judges |

## How to Use This Document

Normative language. MUST, MUST NOT, SHOULD and MAY are used in their RFC 2119 sense.

Naming conventions (binding on every file in the repo):

| Thing | Convention | Example |
| :--- | :--- | :--- |
| JSON and Pydantic fields | `snake_case` | `area_ha`, `friction_loss_m` |
| Enum values | `snake_case` strings | `open_well`, `district_baseline` |
| IDs | `UPPER` or `snake` prefixes | `G1...G6`, `Z1...Zn`, `kvk_id` |
| Units in field names | Always suffixed | `_ha`, `_m`, `_mm`, `_lph`, `_inr`, `_hp`, `_a`, `_v`, `_km`, `_pct` |
| Percentages | 0--100 numbers named `*_pct` | `subsidy_rate_pct: 55` |
| Dates | ISO-8601 `YYYY-MM-DD`; timestamps in UTC `...Z`; display in `Asia/Kolkata` | `2026-11-15` |
| Coordinates | GeoJSON order `[lng, lat]` inside polygons; objects use `{lat, lng}` | |
| Currency | Integer INR (no paise) | `112500` |

Rounding. The backend stores full precision, with 6 decimals for coordinates and 4 for hydraulics. The UI displays hectares and acres to 2 decimals, LPH as an integer, metres to 1 decimal, and INR as an integer with Indian digit grouping (`1,12,500`).

Authoritative engine rule. Any number a farmer could act on is produced by deterministic Python (FastAPI). Browser code may preview (for example `@turf/area` while offline), but the Python result always overrides it and the UI MUST label unsynced previews `preview`.

## Problem Statement

India has about 146 million operational holdings, and roughly 86% are small and marginal (≤ 2 ha). Most of these farmers already own part of an irrigation system: a pump, a starter, some PVC pipe. Three failures keep repeating when they try to modernise:

- Greenfield quoting. Dealers and apps quote a complete drip or sprinkler system from zero. The farmer pays for a pump, pipe and starter they already own, which inflates the gross cost and kills the subsidy economics.
- Paper-perfect plans that fail in the field. Plans are built on guessed discharge, assumed pipe sizes, assumed power hours and unverified soil data. The pump then cannot feed the zones, friction eats the pressure, or the sowing date makes the demand estimate wrong.
- Opaque subsidy and trust gaps. PMKSY-PDMC and PM-KUSUM rules are hard to read. Farmers sign for things they cannot verify, and "AI advice" they cannot audit adds risk.

Khet-OS turns a 20-minute guided session on a ₹6,000 Android phone into a verified, subsidy-matched, zone-by-zone irrigation execution plan. The farmer only buys what is missing (the Delta BOM). Every stage must be confirmed against physical reality before the next one unlocks (the HITL gates).

### 1.1 Goals

| ID | Goal |
| :--- | :--- |
| PG1 | Produce a deterministic, auditable irrigation plan (zones, Delta BOM, schedule) from ≤ 25 farmer inputs. |
| PG2 | Reduce the farmer's payable amount by reusing existing assets and matching PMKSY-PDMC / PM-KUSUM correctly. |
| PG3 | Make every planning assumption physically verifiable through six gates. |
| PG4 | Run end-to-end on low-end Android over 3G, and fully offline after first load (see §9). |
| PG5 | Let a judge reach any stage in one tap with a realistic preset (see §7). |

### 1.2 Non-Goals (MVP)

- No payments, no subsidy application filing, no dealer marketplace.
- No satellite crop-health analytics, no drone workflows, no user accounts or phone-number login.
- No LLM-computed values of any kind (see the Zero-LLM-Math rule, §4.2).
- No Google Maps, Mapbox, Places or any billed API (see §4.1).
- No crops beyond the five in the Crop Catalog (§8.1).
- No orchard or perennial crops (those need a different soil-depth protocol).

### 1.3 Personas

| Persona | Description | Design implication |
| :--- | :--- | :--- |
| Ramesh (primary) | 1.5 ha onion farmer, Nashik, 8th-pass, uses WhatsApp and YouTube, ₹6,000 phone | Hindi-first option, large targets, minimal typing, voice-friendly Co-Pilot |
| Gurdeep (secondary) | 3.2 ha wheat farmer, Karnal, owns a 10 HP star-delta pump, low smartphone comfort | Low-comfort mode: fewer fields per screen and Hindi-first |
| Mandi dealer | Reads the Handover Card in Hindi or English and quotes only the missing items | Printable one-page card with SKUs, quantities and BIS flags |
| Electrician | Installs the controller and relay, reads the wiring card | Safety-first checklist with starter and current-sensor details |
| Judge | Has 3 minutes | One-click presets and jump-to-stage bar |

### 1.4 Success Metrics

| Metric | Target |
| :--- | :--- |
| Time to complete a fresh session (Stages 1--6) | ≤ 25 min median in usability test |
| Time for a judge to reach Stage 6 via a preset | ≤ 10 s |
| Deterministic parity: Python results vs golden tests (§11) | 100% within stated tolerances |
| LLM numeric-leak rate (numbers in Co-Pilot output not in the verified summary) | 0 (enforced by validator, §6.6.7) |
| Initial JS (gzip) / any API JSON | < 120 KB / < 15 KB |

## Differentiators

### 2.1 Differentiator A: Retrofit-First Delta BOM

Definition. The plan MUST first inventory what the farmer already has (Stage 3), then compute the Required BOM for the verified design, then subtract only compatible, verified-present items to produce the Delta BOM. Only the Delta is priced, subsidised and handed to the mandi.

```text
delta_qty(sku) = max(0, required_qty(sku) − reused_qty(sku))
reused_qty(sku) = qty of existing asset that passes compat_rules AND is physically confirmed at Gate G3
gross_inr = Σ delta_qty × unit_price_inr
```

Rules.

- A reuse decision MUST carry a `reuse_status`: `reuse_as_is`, `reuse_with_adapter`, `replace` or `absent`.
- Shared assets (pump, mainline, filter, controller node) are counted once across all zones. Per-zone assets (submain, valve, laterals) are counted per zone and then merged by `sku_id`.
- Items that are required but cannot be verified as present at G3 default to `absent` (the farmer buys them).
- Pack-size rounding (for example lateral coils, boxes of fittings) is applied after de-duplication.
- A spare Android phone that meets the gateway rule (`android_version` ≥ 8 and `ram_gb` ≥ 1) removes the gateway line from the Delta BOM.

### 2.2 Differentiator B: 6-Stage HITL Physical Verification Gates

Definition. Each stage ends with a Human-In-The-Loop gate (G1--G6). A gate does not ask "do you agree?" It asks the farmer (or the electrician at G6) to confirm a physical observation or action, such as standing at the plot, reading a printed card, timing a bucket, or seeing a BIS mark. A gate passes only when its deterministic validation and its human checks are both satisfied.

Gate object (canonical):

```json
{
  "gate_id": "G4",
  "stage": 4,
  "status": "passed",
  "verification_mode": "on_site",
  "checks": { "bucket_test_physically_done": true, "pipe_measurements_confirmed": true, "power_hours_confirmed": true },
  "evidence": { "bucket_runs_l": [48, 49, 48] },
  "input_hash": "sha256:…",
  "verified_at": "2026-12-02T15:10:00Z",
  "rejected_reason": null
}
```

| Field | Type | Allowed values / rule |
| :--- | :--- | :--- |
| `gate_id` | enum | `G1...G6` |
| `stage` | int | 1--6 (equals the digit in `gate_id`) |
| `status` | enum | `locked`, `active`, `awaiting_hitl`, `passed`, `rejected`, `invalidated` |
| `verification_mode` | enum | `on_site`, `remote_attested`, `preset_attested`, `electrician_signed` |
| `checks` | object | Stage-specific boolean keys (defined per stage) |
| `evidence` | object | Stage-specific, small (≤ 1 KB), never contains photos (photos stay on-device in IndexedDB) |
| `input_hash` | string | SHA-256 of the canonical JSON of that stage's inputs; used for invalidation |
| `verified_at` | string or null | UTC timestamp |
| `rejected_reason` | string or null | Error code from the stage's failure table |

State machine:

```text
locked ──(previous gate passed)──▶ active ──(inputs valid)──▶ awaiting_hitl ──(all checks true)──▶ passed
                                     ▲                              │
                                     └──────(validation fails)──────┴──▶ rejected ──(edit)──▶ active
passed ──(upstream input_hash changed)──▶ invalidated ──(one-tap "still correct" or re-run)──▶ awaiting_hitl
```

Cascade invalidation. Changing an input upstream invalidates dependent gates. Data is retained and the farmer re-confirms with one tap.

| Changed input group | Invalidates |
| :--- | :--- |
| G1: polygon, crop, sowing date | G4, G5, G6 (plus G2 if centroid moves > 5 km) |
| G2: soil data | G6 |
| G3: inventory, budget | G4, G5, G6 |
| G4: hydraulics inputs | G5, G6 |
| G5: scheme and quote inputs | G6 |

## System Responsibilities (Summary of Locked Architecture)

### 3.1 Locked Stack

| Layer | Technology |
| :--- | :--- |
| Frontend | Next.js App Router, TypeScript, Tailwind CSS, Serwist (PWA) |
| Map | Leaflet + ESRI World Imagery tiles + `@turf/area` (preview only) |
| Backend | Python 3.11+, FastAPI, Pydantic v2 (with `pyproj`, `shapely`) |
| Data | Supabase Postgres (JSONB) for sync; IndexedDB on device |
| Weather | Open-Meteo (free, no key) |
| Datasets | Static JSON (see §8) |
| LLM | Free-tier LLM, strictly isolated from math (see §6.6.7) |

### 3.2 Zero Cloud Billing (§4.1 rule restated)

Never use Google Maps/Places, Mapbox, or any paid API. Directions use `geo:` and `tel:` URIs only. ESRI World Imagery attribution MUST be displayed on every map.

### 3.3 Zero-LLM-Math (§4.2 rule restated)

The following MUST run in deterministic Python and are never produced, adjusted or "sanity-fixed" by an LLM:

geodesic area, unit conversion, crop-coefficient interpolation, ETc and effective rainfall, KVK Haversine, soil classification, bucket-fill LPH, Hazen-Williams friction, velocity, zone splitting, run times, retrofit Delta BOM, PMKSY-PDMC and PM-KUSUM calculations, rated-current and dry-run thresholds, and the 7-day schedule.

The Co-Pilot only receives a verified JSON summary and translates and explains it (§6.6.7).

### 3.4 Where Computation Lives

| Computation | Engine | Offline fallback |
| :--- | :--- | :--- |
| Area | Python `pyproj.Geod` (WGS84) | `@turf/area` labelled `area_source: "turf_offline_preview"` |
| Weather | Python fetches Open-Meteo | IndexedDB cache, then `et0_climatology.json` |
| KVK distances | Python Haversine | Same formula runs from cached static shard, results labelled `preview` |
| Hydraulics, BOM, subsidy | Python only | None (last verified result is shown, new computation requires connectivity) |
| Simulator playback | Browser replays a Python-generated profile | Fully offline |

### 3.5 Supported-Language and Device Rules (§4.4 restated, with enforcement)

Locale: `en` and `hi`, runtime toggle, persisted in `khet_session.locale`. No web fonts (system Devanagari fallback), no WebGL, no Framer Motion. Map chunk lazy-loaded; initial JS < 120 KB gzip; every JSON payload < 15 KB. All interactive targets ≥ 48×48 CSS px.

## Canonical Session Object

All stages read and write one object, `khet_session`. This is the single source of truth for field names.

```json
{
  "schema_version": "1.0.0",
  "session_id": "uuid",
  "device_id": "uuid",
  "locale": "en",
  "preset_id": null,
  "created_at": "2026-12-02T15:00:00Z",
  "updated_at": "2026-12-02T15:00:00Z",
  "plot": {},
  "crop": {},
  "weather": {},
  "soil": {},
  "kvk": {},
  "resources": {},
  "hydraulics": {},
  "subsidy": {},
  "plan": {},
  "gates": { "G1": {}, "G2": {}, "G3": {}, "G4": {}, "G5": {}, "G6": {} }
}
```

Section schemas are specified within each stage (§6). The server never stores personal identifiers (no name, phone number, Aadhaar or land-record number). Location is stored at the precision the farmer entered.

Error envelope (all endpoints):

```json
{ "error": { "code": "PLOT_POLYGON_SELF_INTERSECT", "message_en": "…", "message_hi": "…", "field": "plot.polygon", "retryable": false } }
```

## Master User Flow

```text
[Landing + language + preset bar]
        │
        ▼
S1 Geo-Plot & Crop Anchor ──G1──▶ S2 KVK Soil Protocol ──G2──▶ S3 Resource & Retrofit Audit ──G3──▶
S4 Water & Hydraulic Check ──G4──▶ S5 Subsidy & Scheme Matcher ──G5──▶ S6 Unified Execution OS ──G6──▶ Commissioned
```

Each stage screen has: a progress rail (1--6), the inputs, a Computed result card, a Gate card, and a Back button. A stage unlocks only when the previous gate is passed. A single persistent "Language: हिन्दी / English" toggle and a Help button that opens the Co-Pilot (read-only until Stage 6 produces a verified summary). Presets (§7) can jump to any stage and mark earlier gates passed with `verification_mode: "preset_attested"`.

## Stage Specifications

### 6.1 Stage 1: Geo-Plot & Crop Anchor

Purpose. Establish the geometry, crop and growth timing that every downstream calculation depends on.

Endpoint. `POST /v1/plot/analyze`

#### 6.1.1 Inputs

| Field | Type | Rule |
| :--- | :--- | :--- |
| `plot.pin.lat`, `plot.pin.lng` | float | Within India bbox: lat 6.5--37.5, lng 68.0--97.5 |
| `plot.pin.accuracy_m` | float or null | From the Geolocation API; null if the pin was placed manually |
| `plot.polygon` | GeoJSON Polygon | Closed ring, 3--50 distinct vertices, `[lng, lat]` order |
| `plot.state_code` | enum | ISO 3166-2:IN two-letter code. Inferred from the nearest entry in `state_centroids.json` (Haversine) and shown as an editable dropdown. |
| `plot.bigha_state_code` | enum | Defaults to `state_code`; used only for bigha conversion |
| `plot.ha_per_bigha_override` | float or null | Optional farmer override, 0.01--1.0 |
| `crop.crop_id` | enum | `onion`, `wheat`, `tomato`, `chilli`, `maize` |
| `crop.sowing_date` | date | Between `today − total_cycle_days + 1` and `today + 90 days` (transplanting date for onion, tomato and chilli) |
| `session.locale` | enum | `en`, `hi` |

Map UX.

Leaflet with ESRI World Imagery. Tap to drop the pin, then tap vertices to draw the polygon, with Undo and Clear. Minimum 48 px buttons. Imagery tiles are cached by the service worker (LRU, ≤ 60 tiles) for offline revisit. A "Use my location" button calls the Geolocation API (no billed service).

#### 6.1.2 Deterministic Transformations

- Polygon validation (`shapely.is_valid`, closed ring, vertex count, no self-intersection).
- Geodesic area: `pyproj.Geod(ellps="WGS84").geometry_area_perimeter(polygon)`, absolute value, giving `area_m2`.
- Unit conversion (full precision stored, 2 decimals displayed):
  - `area_ha = area_m2 / 10000`
  - `area_acres = area_ha × 2.471054`
  - `area_bigha = area_ha / ha_per_bigha` (factor from `bigha_conversion.json`, else the override; `bigha_basis` records which was used)
- Centroid. `plot.centroid = {lat, lng}` via shapely centroid of the polygon.
- Crop calendar (from `crop_catalog.json`):
  - `days_after_sowing (DAS) = today − sowing_date`
  - `growth_stage` ∈ `initial`, `development`, `mid`, `late`, by cumulative stage lengths
  - `kc_today`: Kc is constant in `initial` (`kc_ini`) and `mid` (`kc_mid`), and linearly interpolated from `kc_ini` to `kc_mid` across `development` and from `kc_mid` to `kc_end` across `late`
  - `total_cycle_days` = sum of the four stage lengths
- Open-Meteo fetch (server-side, 3 s timeout, cached 3 h per `round(lat,1)`, `round(lng,1)`): `https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lng}&daily=precipitation_sum,et0_fao_evapotranspiration&forecast_days=7&timezone=Asia%2FKolkata`
- Weather aggregation:
  - `rain_7d_mm = Σ precip_mm`
  - `effective_rain_7d_mm = Σ (0.8 × precip_mm if precip_mm ≥ 5 else 0)`
  - `et0_7d_mm = Σ et0_mm`
  - `net_irrigation_need_7d_mm = max(0, Σ(et0_mm_i × kc_today) − effective_rain_7d_mm)`

#### 6.1.3 Outputs (plot, crop, weather)

```json
{
  "plot": { "area_m2": 15012.4, "area_ha": 1.50, "area_acres": 3.71, "area_bigha": 5.93, "bigha_basis": "fallback_standard", "area_source": "pyproj_geod", "centroid": {"lat": 20.011452, "lng": 73.790717}, "state_code": "MH", "validation_flags": [] },
  "crop": { "crop_id": "onion", "sowing_date": "2026-11-12", "days_after_sowing": 20, "growth_stage": "development", "kc_today": 0.61, "total_cycle_days": 150, "recommended_method": "drip" },
  "weather": { "source": "open_meteo", "fetched_at": "2026-12-02T15:01:00Z", "daily": [ {"date": "2026-12-02", "precip_mm": 0.0, "et0_mm": 3.1} ], "rain_7d_mm": 0.0, "effective_rain_7d_mm": 0.0, "et0_7d_mm": 22.4, "net_irrigation_need_7d_mm": 13.7 }
}
```

`weather.source` ∈ `open_meteo`, `cache`, `climatology_fallback`. (`daily` shows one of seven entries here for brevity; the API always returns seven.)

#### 6.1.4 HITL Gate G1: Acceptance Criteria

All of the following MUST hold:

| # | Criterion | Type |
| :--- | :--- | :--- |
| 1 | Polygon valid; 0.05 ≤ `area_ha` ≤ 10.0; pin inside polygon | Deterministic |
| 2 | `crop_id` selected; `sowing_date` within the allowed window | Deterministic |
| 3 | `checks.boundary_matches_field = true`: "I looked at the satellite outline and it matches my field bunds (मेड़)" | Human |
| 4 | `checks.crop_and_sowing_confirmed = true` | Human |
| 5 | `checks.area_reasonable_confirmed = true` (shown in ha, acres and bigha side by side) | Human |
| 6 | `verification_mode = on_site` when the device GPS is within 150 m of the centroid with `accuracy_m` ≤ 50; otherwise the farmer picks `remote_attested` and the plan is flagged `confidence: reduced` | Deterministic + Human |

#### 6.1.5 Failure and Edge Cases

| Code | Condition | Behaviour |
| :--- | :--- | :--- |
| `PLOT_POLYGON_SELF_INTERSECT` | Bow-tie polygon | Block, highlight the crossing, offer Undo |
| `PLOT_POLYGON_TOO_FEW_POINTS` | < 3 vertices | Block |
| `PLOT_AREA_TOO_SMALL` | `area_ha < 0.05` | Block with message "Draw the full field" |
| `PLOT_AREA_TOO_LARGE` | `area_ha > 10` | Block: MVP supports ≤ 10 ha |
| `PLOT_PIN_OUTSIDE_POLYGON` | Pin outside the polygon | Offer "Move pin to centre" |
| `PLOT_OUTSIDE_INDIA` | Centroid outside the India bbox | Block |
| `CROP_CYCLE_COMPLETED` | `today > sowing_date + total_cycle_days` | Block, ask the farmer to correct the date |
| `CROP_SOWING_TOO_FAR_FUTURE` | `sowing_date > today + 90 d` | Block |
| `WEATHER_FETCH_FAILED` | Open-Meteo timeout or HTTP error | Use cache, else `et0_climatology.json`; badge "Estimated weather" and the gate still passes |
| `GPS_LOW_ACCURACY` | `accuracy_m > 50` | Warn, `remote_attested` allowed |
| `OFFLINE_AREA_PREVIEW` | No connectivity | Show turf area marked `preview`; G1 can be saved as `awaiting_hitl` but not passed until Python confirms. Turf and Python must agree within 0.5%, otherwise Python wins. |
| `BORDER_STATE_AMBIGUOUS` | Nearest-centroid state differs from the two next-nearest within 20 km | Show the state dropdown prominently |

### 6.2 Stage 2: KVK Soil Protocol

Purpose. Connect the farmer to the nearest soil-testing source and capture soil health data, or explicitly accept a provisional baseline.

Endpoints. `POST /v1/kvk/nearest`, `POST /v1/soil/classify`

#### 6.2.1 Inputs

| Field | Type | Rule |
| :--- | :--- | :--- |
| `plot.centroid` | `{lat,lng}` | From Stage 1 |
| `soil.mode` | enum | `shc_card` or `district_baseline` (toggle) |
| `soil.sample_status` | enum | `not_collected`, `collected`, `submitted_to_kvk` |
| `soil.n_kg_ha` | float | 50--1000 (SHC mode) |
| `soil.p_kg_ha` | float | 1--200 |
| `soil.k_kg_ha` | float | 20--1200 |
| `soil.ph` | float | 3.5--10.0 |
| `soil.ec_ds_m` | float | 0.0--10.0 |
| `soil.oc_pct` | float | 0.0--3.0 |
| `soil.shc_issue_date` | date | Optional but recommended; not in the future |
| `kvk.kvk_selected_id` | string | One of the three returned `kvk_ids` |

#### 6.2.2 Deterministic Transformations

- KVK shard load. Load `kvk_{state_code}.json` (each shard < 15 KB gzip). If fewer than 3 candidates, or the centroid is within 150 km of a state border, also load neighbouring shards.
- Haversine with Earth radius `R = 6371.0088 km`:
  - `a = sin²(Δφ/2) + cos φ1 · cos φ2 · sin²(Δλ/2)`
  - `distance_km = 2 · R · asin(√a)`
  - Rank by `distance_km` ascending, with ties broken by `kvk_id`. Return the top 3 with `distance_km` rounded to 1 decimal.
  - Fields returned: `kvk_id`, `name`, `host_institution`, `district`, `distance_km`, `phone`, `soil_testing_lab`, `coord_precision`, `tel_uri`, `geo_uri`.
- Zig-zag sampling guide (deterministic, from the plot polygon):
  - `composite_samples = ceil(area_ha / 2.5)`
  - `points_per_composite = 8 if area_ha ≤ 1.0 else 10`
  - The polygon is split into `composite_samples` equal-area strips along its longest axis (the same splitter as Stage 6). In each strip, points alternate left and right of the strip centreline at 15% inset, spaced evenly along the strip. Output: GeoJSON FeatureCollection of Points with `composite_id` and `sequence`.
  - Static bilingual protocol text: sample depth 0--15 cm, V-shaped cut, avoid bunds, manure heaps, trees and wet patches, mix on clean plastic, quarter down to about 500 g, label with name, plot and date.
- Soil Health Card classification (SHC mode), using `soil_rating_thresholds.json`:

| Parameter | Low | Medium | High |
| :--- | :--- | :--- | :--- |
| N (kg/ha) | < 280 | 280--560 | > 560 |
| P (kg/ha) | < 10 | 10--25 | > 25 |
| K (kg/ha) | < 108 | 108--280 | > 280 |
| OC (%) | < 0.50 | 0.50--0.75 | > 0.75 |

| Parameter | Bands |
| :--- | :--- |
| pH | acidic < 6.0; acceptable 6.0--8.5; alkaline > 8.5 |
| EC (dS/m) | normal ≤ 1.0; marginal > 1.0--2.0; high > 2.0 |

- Provisional District Baseline (baseline mode). Load `district_soil_baseline.json[district_code]`, a seed record of the same six fields plus `confidence: "provisional"`. Example seed (Karnal): N 250, P 20, K 190, pH 8.1, EC 0.6, OC 0.55.
- Advisory flags (`soil.advisory_flags[]`):
  - `HIGH_EC_FOR_CROP` if `ec_ds_m > crop.ec_threshold_ds_m` (from `crop_catalog.json`; onion 1.2, others 2.0)
  - `ALKALINE_FLUSHING_ADVISED` if pH > 8.5
  - `STALE_SHC` if `shc_issue_date` is older than 3 years
  - `LOW_OC_MULCH_ADVISED` if OC < 0.50

#### 6.2.3 Outputs (kvk, soil)

```json
{
  "kvk": { "nearest": [ { "kvk_id": "MH-NSK-01", "name": "KVK Nashik", "distance_km": 14.2, "phone": "…", "soil_testing_lab": true, "tel_uri": "tel:…", "geo_uri": "geo:20.0,73.8" } ], "kvk_selected_id": "MH-NSK-01" },
  "soil": { "mode": "shc_card", "confidence": "verified", "sample_status": "collected", "n_kg_ha": 245, "p_kg_ha": 18, "k_kg_ha": 310, "ph": 7.6, "ec_ds_m": 0.45, "oc_pct": 0.58, "n_class": "low", "p_class": "medium", "k_class": "high", "ph_class": "acceptable", "ec_class": "normal", "oc_class": "medium", "advisory_flags": [], "sampling_plan": { "composite_samples": 1, "points_per_composite": 10, "depth_cm": 15 } }
}
```

`soil.confidence` ∈ `verified` (SHC mode), `provisional` (baseline mode).

#### 6.2.4 HITL Gate G2: Acceptance Criteria

| # | Criterion | Type |
| :--- | :--- | :--- |
| 1 | Exactly 3 KVKs returned (or all available if fewer) and one selected | Deterministic |
| 2 | SHC mode: all six values present and within the §6.2.1 ranges; baseline mode: district record found | Deterministic |
| 3 | `checks.kvk_reviewed = true`: farmer has seen the three KVKs with phone and distance | Human |
| 4 | `checks.sampling_guide_understood = true`: farmer confirms having read the zig-zag guide | Human |
| 5 | SHC mode: `checks.soil_values_copied_from_card = true` ("the numbers match my printed Soil Health Card") | Human |
| 6 | Baseline mode: `checks.provisional_acknowledged = true` ("I understand this is a district average, not my soil"). The plan then carries `soil_confidence: "provisional"`. | Human |

#### 6.2.5 Failure and Edge Cases

| Code | Condition | Behaviour |
| :--- | :--- | :--- |
| `KVK_NONE_IN_STATE_SHARD` | Fewer than 3 KVKs after loading neighbouring shards | Return what exists, warn |
| `KVK_ALL_FAR` | Nearest KVK > 100 km | Warn, suggest district soil lab or Krishi office |
| `KVK_PHONE_MISSING` | No phone in dataset | Show "Phone not listed", hide call button |
| `KVK_COORD_APPROXIMATE` | `coord_precision = "district_hq"` | Show "approximate location" badge |
| `SOIL_VALUE_OUT_OF_RANGE` | Any field outside its range | Reject with field-level message (likely a unit error) |
| `SOIL_SHC_INCOMPLETE` | Any of the six missing in SHC mode | Reject; offer the baseline toggle |
| `SOIL_BASELINE_NOT_FOUND` | No record for `district_code` | Fall back to the state-level baseline; if absent, block and require SHC values |
| `SOIL_SHC_FUTURE_DATE` | `shc_issue_date` in the future | Reject |
| `SOIL_EC_HIGH` | `ec_class = high` | Not a block; adds `HIGH_EC_FOR_CROP` and a drip-flushing note |
| `SOIL_MODE_SWITCH_AFTER_PASS` | Toggle after G2 passed | G2 becomes invalidated and G6 is invalidated |

### 6.3 Stage 3: Resource & Retrofit Audit

Purpose. Capture the farmer's budget, comfort level and every existing irrigation asset, so Stage 6 can compute a true Delta BOM.

Endpoint. `POST /v1/audit/retrofit`

#### 6.3.1 Inputs

| Field | Type | Rule |
| :--- | :--- | :--- |
| `resources.budget_inr` | int | 1,000--50,00,000 |
| `resources.smartphone_comfort` | enum | `low`, `medium`, `high` |
| `resources.network_type` | enum | `none`, `2g`, `3g`, `4g` |
| `resources.has_spare_android` | bool | |
| `resources.spare_android.android_version` | int | 4--15 (required if spare phone present) |
| `resources.spare_android.ram_gb` | float | 0.5--16 |
| `resources.inventory.pump.present` | bool | |
| `...pump.pump_type` | enum | `electric_3phase`, `electric_1phase`, `diesel`, `solar`, `none` |
| `...pump.hp` | float | 0.5--15 in steps of 0.5 |
| `...pump.starter_type` | enum | `dol`, `star_delta`, `vfd`, `none`, `unknown` |
| `...pump.age_years` | int | 0--40 |
| `resources.inventory.mainline.present` | bool | |
| `...mainline.diameter_mm` | enum | 32, 40, 50, 63, 75, 90, 110 |
| `...mainline.length_m` | float | 1--2000 |
| `...mainline.material` | enum | `pvc`, `hdpe`, `gi`, `unknown` |
| `resources.inventory.filter.present` | bool | |
| `resources.inventory.sump_tank_l` | int | 0--500000 |
| `resources.inventory.existing_drip_ha` | float | 0--10 |
| `resources.inventory.existing_sprinkler_ha` | float | 0--10 |

Pump hp and starter fields are required if `pump.present` is true. Pipe fields are required if `mainline.present` is true.

UX rules.

The inventory is a checklist with large toggles and an optional camera nameplate photo, stored only in IndexedDB and never uploaded. `smartphone_comfort = low` switches to Hindi-first, one field per screen, and a "read aloud" button using the browser's `speechSynthesis` API.

#### 6.3.2 Deterministic Transformations

- Gateway qualification. `gateway_qualified = has_spare_android AND android_version ≥ 8 AND ram_gb ≥ 1`.
- Reuse screening (preliminary; final in Stage 6). For each present asset, compute `reuse_status` via `reuse_rules.json`:
  - `starter_type` ∈ `{dol, star_delta, vfd}` → `reuse_as_is` (a smart relay and current sensor are added as new items)
  - `starter_type` ∈ `{none, unknown}` → `replace` (adds a starter/contactor line)
  - `pump_type = diesel` → pump `reuse_as_is` but the plan flags KUSUM Component B at Stage 5
  - `mainline.material = gi` → `reuse_with_adapter`
  - `pump.age_years > 15` → flag `PUMP_AGE_HIGH` (advisory; efficiency risk)
- Budget banding. `budget_inr_per_ha = budget_inr / plot.area_ha`: `constrained` if < 40,000; `standard` if 40,000--1,00,000; `comfortable` if > 1,00,000
- Interface mode. `ui_mode = guided` if `smartphone_comfort = low`, else `standard`.

#### 6.3.3 Outputs (resources)

```json
{
  "resources": {
    "budget_inr": 100000, "budget_inr_per_ha": 66667, "budget_band": "standard",
    "smartphone_comfort": "medium", "ui_mode": "standard", "network_type": "3g",
    "has_spare_android": true, "gateway_qualified": true,
    "inventory": {
      "pump": { "present": true, "pump_type": "electric_3phase", "hp": 5, "starter_type": "dol", "age_years": 4, "reuse_status": "reuse_as_is" },
      "mainline": { "present": true, "diameter_mm": 63, "length_m": 120, "material": "pvc", "reuse_status": "reuse_as_is" },
      "filter": { "present": false, "reuse_status": "absent" },
      "sump_tank_l": 0, "existing_drip_ha": 0, "existing_sprinkler_ha": 0
    },
    "retrofit_flags": []
  }
}
```

#### 6.3.4 HITL Gate G3: Acceptance Criteria

| # | Criterion | Type |
| :--- | :--- | :--- |
| 1 | All required fields present for each asset marked present | Deterministic |
| 2 | Budget within range; comfort level selected | Deterministic |
| 3 | `checks.inventory_physically_seen = true`: "I walked to each item and checked it myself" | Human |
| 4 | If pump present: `checks.pump_nameplate_read = true` (HP read from the nameplate, not recalled) | Human |
| 5 | If mainline present: `checks.pipe_measured = true` (diameter from the printed marking, length by pacing or tape) | Human |
| 6 | If `has_spare_android`: `checks.spare_phone_tested = true` (phone powers on and opens the browser) | Human |

#### 6.3.5 Failure and Edge Cases

| Code | Condition | Behaviour |
| :--- | :--- | :--- |
| `AUDIT_PUMP_HP_INVALID` | HP outside 0.5--15 or not a 0.5 step | Reject |
| `AUDIT_PIPE_DIAMETER_NONSTANDARD` | Not in the standard list | Offer nearest standard size |
| `AUDIT_PUMP_TYPE_NONE_WITH_PRESENT` | `present = true` but `pump_type = none` | Reject |
| `AUDIT_STARTER_UNKNOWN` | Farmer does not know the starter | Allowed; treated as `replace` with an electrician-check flag |
| `AUDIT_BUDGET_ZERO` | Budget missing or < 1,000 | Reject |
| `AUDIT_BUDGET_VERY_LOW` | `budget_band = constrained` | Warn: "Phased installation likely"; Stage 6 offers zone-by-zone phasing |
| `AUDIT_SPARE_PHONE_TOO_OLD` | Android < 8 or RAM < 1 GB | `gateway_qualified = false`; the node still works standalone (§6.6.6) |
| `AUDIT_EXISTING_SYSTEM_CONFLICT` | `existing_drip_ha > plot.area_ha` | Warn and cap at plot area |
| `AUDIT_NO_PUMP` | `pump.present = false` | Allowed; Stage 4 requires `planned_pump_hp` and Stage 6 adds a pump line |

### 6.4 Stage 4: Water & Hydraulic Check

Purpose. Measure what the water source can really deliver and check that the pipe and power schedule can support the crop at peak demand. This produces the zone count used by the plan.

Endpoint. `POST /v1/hydraulics/check`

#### 6.4.1 Inputs

| Field | Type | Rule |
| :--- | :--- | :--- |
| `hydraulics.water_source` | enum | `borewell`, `open_well`, `canal`, `farm_pond`, `river_stream` |
| `hydraulics.pump_hp` | float | Prefilled from Stage 3; if absent, `planned_pump_hp` (0.5--15) |
| `hydraulics.pipe_diameter_mm` | enum | 32, 40, 50, 63, 75, 90, 110 |
| `hydraulics.pipe_material` | enum | `pvc`, `hdpe`, `gi`, `unknown` |
| `hydraulics.distance_m` | float | Source to field head, 1--2000 |
| `hydraulics.power_source` | enum | `three_phase`, `single_phase`, `diesel`, `solar_standalone` |
| `hydraulics.power_hours_per_day` | float | Hours of supply (3-phase hours for grid pumps; run hours for diesel or solar), 0.5--24 |
| `hydraulics.container_capacity_l` | enum | 10, 15, 20, 30, 40, 60, 100, 200 |
| `hydraulics.bucket_runs_l[]` | float[] | 2--3 readings, each = litres collected in exactly 15 s, `0.5 ≤ x < container capacity` |
| `hydraulics.irrigation_method` | enum | `drip`, `sprinkler` (defaults to `crop.recommended_method`) |

Interactive 15-Second Bucket Fill Test (UI).

The farmer chooses the container size and places it under the delivery pipe outlet. Tap Start: a large countdown shows 15 → 0 with a beep and vibration at the end (the farmer opens and closes the flow with the pump on). The farmer reads the litres collected (from the bucket's marked levels) with a stepper control and taps Save run. Repeat for at least 2 runs, up to 3. Median is used.

#### 6.4.2 Deterministic Transformations

Constants come from `hydraulic_constants.json` (seed values for the MVP).

- Discharge. `q_lph = median(bucket_runs_l) × 240` (litres in 15 s × 4 × 60).
- Repeatability. `run_spread_pct = (max − min) / median × 100`; must be ≤ 15%.
- Pipe geometry. `inner_diameter_mm` from the pipe table:

| Nominal mm | 32 | 40 | 50 | 63 | 75 | 90 | 110 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Inner mm (6 kgf/cm² class, seed) | 29.0 | 36.6 | 46.0 | 58.0 | 69.0 | 83.0 | 101.4 |

- Velocity. `velocity_m_s = (q_lph / 1000 / 3600) / (π × (inner_diameter_mm/1000)² / 4)`. `velocity_class`: `ok` ≤ 1.5; `high` > 1.5--2.0; `excessive` > 2.0.
- Hazen-Williams friction. With C = 150 for PVC and HDPE, 120 for GI and unknown, `L_eq_m = distance_m × 1.10` (10% fittings allowance), Q in m³/s and D in m:
  - `friction_loss_m = 10.67 × L_eq_m × Q^1.852 / (C^1.852 × D^4.87)`
  - `hf_per_100m = friction_loss_m / L_eq_m × 100`
  - `friction_class`: `ok` ≤ 3.0; `marginal` > 3.0--6.0; `high` > 6.0 (metres of head per 100 m). `recommended_pipe_diameter_mm`: the smallest standard diameter with `hf_per_100m` ≤ 3.0 and `velocity_class` ≠ `excessive`; equals the current size when already ok.
- Peak crop water demand (ETc).
  - `design_et0_mm_day = max(max(weather.daily.et0_mm), et0_climatology[district][crop mid-season months peak])`, so design uses peak season rather than today
  - `etc_peak_mm_day = design_et0_mm_day × kc_mid`
  - Irrigation efficiency: drip 0.90, sprinkler 0.75
  - `gross_demand_l_ha_day = etc_peak_mm_day × 10000 / efficiency` (1 mm over 1 ha = 10,000 L)
  - `total_demand_l_day = gross_demand_l_ha_day × planned_area_ha` (`planned_area_ha` defaults to `plot.area_ha`)
- Supply side.
  - `effective_run_hours = power_hours_per_day × 0.85` (availability factor for outages and faults)
  - `daily_deliverable_l = q_lph × effective_run_hours`
  - `irrigable_area_ha_per_day = daily_deliverable_l / gross_demand_l_ha_day`
  - `water_sufficiency = "sufficient"` if `irrigable_area_ha_per_day ≥ planned_area_ha`, else `"deficit"`; `deficit_pct = max(0, 1 − daily_deliverable_l / total_demand_l_day) × 100`
- Required irrigation zone splits. From `system_flow_lph_per_ha` (drip 20,000; sprinkler 14,000; seed constants):
  - `max_zone_area_ha = q_lph / system_flow_lph_per_ha`
  - `zone_count = ceil(planned_area_ha / max_zone_area_ha)`
  - `zone_area_ha = planned_area_ha / zone_count`
  - `zone_run_minutes = zone_area_ha × gross_demand_l_ha_day / q_lph × 60`
  - `total_run_minutes = zone_count × zone_run_minutes`
  - `schedule_fits = total_run_minutes ≤ effective_run_hours × 60`
- Deficit resolutions. If `water_sufficiency = deficit` or `schedule_fits = false`, the farmer must pick `deficit_resolution`:
  - `reduce_area` (sets `planned_area_ha = irrigable_area_ha_per_day` rounded down to 0.05 ha and recomputes)
  - `add_storage` (adds a storage tank line and a sump requirement of `ceil(total_demand_l_day − daily_deliverable_l)` litres)
  - `add_second_source`
  - `accept_deficit_irrigation` (the plan labels the schedule "deficit irrigation")

#### 6.4.3 Outputs (hydraulics)

```json
{
  "hydraulics": {
    "q_lph": 11520, "run_spread_pct": 2.1,
    "inner_diameter_mm": 58.0, "velocity_m_s": 1.21, "velocity_class": "ok",
    "friction_loss_m": 3.3, "hf_per_100m": 2.51, "friction_class": "ok", "recommended_pipe_diameter_mm": 63,
    "design_et0_mm_day": 5.4, "etc_peak_mm_day": 5.67,
    "gross_demand_l_ha_day": 63000, "total_demand_l_day": 94500,
    "effective_run_hours": 8.5, "daily_deliverable_l": 97920,
    "irrigable_area_ha_per_day": 1.55, "water_sufficiency": "sufficient", "deficit_pct": 0,
    "zone_count": 3, "zone_area_ha": 0.5, "zone_run_minutes": 164, "total_run_minutes": 492, "schedule_fits": true,
    "planned_area_ha": 1.5, "deficit_resolution": null
  }
}
```

#### 6.4.4 HITL Gate G4: Acceptance Criteria

| # | Criterion | Type |
| :--- | :--- | :--- |
| 1 | ≥ 2 bucket runs; each run < container capacity; `run_spread_pct` ≤ 15 | Deterministic |
| 2 | `q_lph` ≥ 500 | Deterministic |
| 3 | If `water_sufficiency = deficit` or `schedule_fits = false`: a `deficit_resolution` is selected | Deterministic |
| 4 | `checks.bucket_test_physically_done = true`: the in-app timer was used with the pump running | Human |
| 5 | `checks.pipe_measurements_confirmed = true` (distance walked or measured, diameter from the pipe marking) | Human |
| 6 | `checks.power_hours_confirmed = true` (hours match the actual supply schedule at the farm) | Human |

#### 6.4.5 Failure and Edge Cases

| Code | Condition | Behaviour |
| :--- | :--- | :--- |
| `HYD_BUCKET_OVERFLOW_SUSPECTED` | A reading ≥ container capacity | Reject; ask to use a bigger container |
| `HYD_BUCKET_INCONSISTENT` | `run_spread_pct > 15` | Reject; ask to repeat |
| `HYD_BUCKET_TOO_FEW_RUNS` | < 2 runs | Block |
| `HYD_FLOW_TOO_LOW` | `q_lph < 500` | Block with "Check pump priming, foot valve, and suction lift" |
| `HYD_VELOCITY_EXCESSIVE` | `velocity_m_s > 2.0` | Not a block; forces `recommended_pipe_diameter_mm` as an advisory with cost shown |
| `HYD_FRICTION_HIGH` | `hf_per_100m > 6.0` | Pipe upsizing becomes a required BOM line |
| `HYD_FRICTION_MARGINAL` | `3.0 < hf_per_100m ≤ 6.0` | Advisory only; the farmer can choose the upsizing line in Stage 6 |
| `HYD_WATER_DEFICIT` | `water_sufficiency = deficit` | Requires `deficit_resolution` |
| `HYD_ZONES_EXCESSIVE` | `zone_count > 6` | Warn: "Plot too large for this pump; consider a second source" |
| `HYD_POWER_HOURS_INVALID` | Outside 0.5--24 | Reject |
| `HYD_DIESEL_HOURS_MISSING` | Diesel or solar with hours blank | Default to 8 h and highlight for confirmation |
| `HYD_PUMP_ABSENT_NO_PLAN` | No pump and no `planned_pump_hp` | Block |
| `HYD_OFFLINE_NO_RECOMPUTE` | Offline and inputs changed | Show last verified result; keep the gate `awaiting_hitl` |

### 6.5 Stage 5: Subsidy & Scheme Matcher

Purpose. Compute the Gross cost of the Delta BOM, the matched subsidy and the net amount payable, and confirm the farmer's readiness to claim.

Endpoint. `POST /v1/subsidy/match`

#### 6.5.1 Inputs

| Field | Type | Rule |
| :--- | :--- | :--- |
| `subsidy.total_landholding_ha` | float | Declared total holding; defaults to `plot.area_ha`; 0.05--50 |
| `subsidy.dealer_quote_inr` | int or null | Quote for the PMKSY-eligible items; if null, catalog prices are used and `price_basis = "catalog_estimate"` |
| `subsidy.subsidy_pursued` | bool | If false, calculations are informational |
| `subsidy.docs_ready.land_record` | bool | e.g. 7/12 extract or Jamabandi |
| `subsidy.docs_ready.id_proof` | bool | |
| `subsidy.docs_ready.bank_passbook` | bool | |
| `subsidy.docs_ready.dealer_quote` | bool | |
| `subsidy.bis_marks_verified` | bool | Farmer has seen the BIS/ISI mark on dealer samples |

#### 6.5.2 Deterministic Transformations

Rates and caps come from `pmksy_rates.json`, `pmksy_normative_costs.json` and `kusum_rules.json` (seed values; the MVP treats these as indicative).

- Preliminary Gross. `gross_inr = Σ line_total_inr` over the Delta BOM compiled for the verified design (the same function that Stage 6 uses; Stage 5 calls it in "preview" mode). Lines are tagged `pmksy_eligible` or not.
- PMKSY-PDMC rate. `subsidy_rate_pct = 55` if `total_landholding_ha ≤ 2.0` (small and marginal), else 45
- Area cap: `subsidy_area_ha = min(planned_area_ha, 5.0)`
- Normative cost cap (BIS-certified components). `normative_cap_inr = normative_cost_inr_per_ha[method] × subsidy_area_ha`
  - Seed values: `drip_row_crop` 80,000 per ha; `sprinkler_portable` 28,000 per ha
  - `eligible_actual_inr = Σ line_total_inr where pmksy_eligible` (or `dealer_quote_inr` when supplied), prorated by `subsidy_area_ha / planned_area_ha`
  - `eligible_cost_inr = min(eligible_actual_inr, normative_cap_inr)`
- Subsidy. `pmksy_subsidy_inr = round(eligible_cost_inr × subsidy_rate_pct / 100)`.
- Net payable. `net_payable_inr = gross_inr − pmksy_subsidy_inr`. `affordable = net_payable_inr ≤ budget_inr`.
- PM-KUSUM matching (indicative, reported separately from `gross_inr`):
  - Component C (solarisation of an existing grid-connected pump): matched if `pump_type` ∈ `{electric_3phase, electric_1phase}` and the pump is present.
  - Component B (standalone solar pump): matched if `pump_type = diesel`, or the pump is absent or the farm has no grid supply (`power_source = diesel` or `solar_standalone`).
  - `eligible_hp_for_cfa = min(pump_hp, 7.5)` (CFA is limited to a 7.5 HP capacity; larger pumps get the cap)
  - `indicative_cfa_inr = benchmark_inr_per_hp × eligible_hp_for_cfa × 0.30` (central financial assistance 30%; seed benchmark ₹90,000 per HP)
  - `kusum_note`: "State share and farmer share vary by state; check your state nodal agency and its open windows."
- Retrofit match note. For Component C the Delta BOM contains no new pump, which is the retrofit advantage shown on screen: "You keep your pump; only the solar array and controller are new."

#### 6.5.3 Outputs (subsidy)

```json
{
  "subsidy": {
    "price_basis": "dealer_quote",
    "subsidy_rate_pct": 55, "subsidy_area_ha": 1.5,
    "normative_cap_inr": 120000, "eligible_actual_inr": 112500, "eligible_cost_inr": 112500,
    "gross_inr": 126800, "pmksy_subsidy_inr": 61875, "net_payable_inr": 64925, "affordable": true,
    "kusum": { "component": "C", "eligible_hp_for_cfa": 5, "indicative_cfa_inr": 135000, "note": "…" },
    "subsidy_pursued": true
  }
}
```

#### 6.5.4 HITL Gate G5: Acceptance Criteria

| # | Criterion | Type |
| :--- | :--- | :--- |
| 1 | Gross, subsidy and net computed without error; `net_payable_inr ≥ 0` | Deterministic |
| 2 | If `subsidy_pursued`: all four `docs_ready` flags true | Deterministic + Human |
| 3 | `checks.dealer_quote_obtained = true` (a real quote was seen, or the farmer accepts `catalog_estimate`) | Human |
| 4 | `checks.bis_marks_verified = true`: "I saw the ISI/BIS mark on the pipes and emitters" | Human |
| 5 | `checks.net_payable_accepted = true`: the farmer has seen Gross, Subsidy and Net side by side | Human |
| 6 | If `subsidy_pursued = false`: gate passes in informational scheme mode, with `scheme_mode: "informational"` in evidence | Deterministic |

#### 6.5.5 Failure and Edge Cases

| Code | Condition | Behaviour |
| :--- | :--- | :--- |
| `SUB_AREA_OVER_CAP` | `planned_area_ha > 5` | Subsidy applies to the first 5 ha only; shown with a notice |
| `SUB_LANDHOLDING_MISSING` | `total_landholding_ha` blank | Default to plot area with a notice |
| `SUB_QUOTE_ABOVE_CAP` | `eligible_actual_inr > normative_cap_inr` | The cap is applied; the difference is shown as "not subsidised" |
| `SUB_QUOTE_BELOW_CAP` | Quote under the cap | Subsidy computed on the actual quote |
| `SUB_BIS_NOT_VERIFIED` | `bis_marks_verified = false` | Block G5 when `subsidy_pursued`; PMKSY needs BIS-certified components |
| `SUB_DOCS_INCOMPLETE` | Any doc missing | Block G5 when `subsidy_pursued`; show the missing list |
| `SUB_NOT_AFFORDABLE` | `net_payable_inr > budget_inr` | Warn; offer zone-by-zone phasing in Stage 6 |
| `SUB_KUSUM_NOT_ELIGIBLE` | Pump > 7.5 HP, or no pump data | Show cap and reason; never block |
| `SUB_KUSUM_STATE_CLOSED` | Dataset flags the state window as unknown | Show "Check state portal"; never block |
| `SUB_NEGATIVE_NET` | Rare cap error | Clamp to 0 and log |

### 6.6 Stage 6: Unified Execution OS + Virtual Hardware Simulator

Purpose. Convert everything verified in G1--G5 into an actionable execution package: a zone-by-zone map, a deduplicated Delta BOM, a bilingual handover card, a 7-day schedule, a hardware simulator and an isolated Co-Pilot.

Endpoints. `POST /v1/plan/compile`, `POST /v1/simulator/profile`, `POST /v1/copilot/ask`

Unlock rule. G1--G5 must all be passed. If any is invalidated, the Stage 6 screen is read-only until re-verified.

#### 6.6.1 Zone-by-Zone Map Splitter (deterministic)

The polygon is projected to a local metric plane, and cut by `zone_count − 1` parallel lines perpendicular to the longest axis. Each cut position is found by binary search so all zones have equal area (tolerance 0.5%). Output: `plan.zones[]` with `zone_id` (Z1...), `area_ha`, `polygon` (GeoJSON), `valve_id` (V1...), `run_minutes`, `start_time_local`.

Display. Leaflet over ESRI imagery with zone polygons coloured by the CSS palette (no WebGL), labels, and a tappable list (48 px rows). Payload ≤ 15 KB (coordinates rounded to 6 decimals).

#### 6.6.2 Deduplicated Delta BOM

Compiled by `POST /v1/plan/compile` from `required_bom_rules.json` and the Stage 3 inventory:

- Build the Required BOM from the verified design: shared items (pump if absent, mainline, filter, controller node, gateway) once; per-zone items (submain, valve, laterals or sprinkler set) per zone.
- Apply the compat rules, producing for each line `reused_qty` and `reuse_status`.
- Merge by `sku_id`; apply pack-size rounding after merging.
- Price from `catalog_prices.json` (or the dealer quote, if supplied).
- Compute `delta_qty`, `line_total_inr`, and the `pmksy_eligible` flag.

Line schema:

| Field | Type |
| :--- | :--- |
| `sku_id` | string |
| `name_en`, `name_hi` | string |
| `unit` | `m`, `pcs`, `set`, `lot` |
| `required_qty`, `reused_qty`, `delta_qty` | number |
| `reuse_status` | `reuse_as_is`, `reuse_with_adapter`, `replace`, `absent` |
| `unit_price_inr`, `line_total_inr` | int |
| `pmksy_eligible`, `bis_required` | bool |
| `bis_standard_ref` | string (from the catalog) |
| `zone_ids` | `string[]` (empty = shared) |

Nashik preset Delta BOM (golden example, matches Stage 5):

| `sku_id` | Item | Qty | Unit | ₹ | Total ₹ | PMKSY |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `DRP-LAT-16-1P6` | Inline drip lateral 16 mm, 1.6 LPH @ 0.30 m | 18,750 | m | 4.00 | 75,000 | Yes |
| `FLT-DISC-2` | Disc filter 2", 120 mesh | 1 | | 6,500 | 6,500 | Yes |
| `PVC-SUB-50` | PVC submain 50 mm | 150 | m | 95 | 14,250 | Yes |
| `FIT-DRIP-LOT` | Take-offs, grommets, tees, end caps | 1 | lot | 16,750 | 16,750 | Yes |
| `CTL-ESP32-KIT` | ESP32 node, CT current sensor, relay | 1 | | 4,800 | 4,800 | No |
| `VLV-SOL-2` | Solenoid valve 2" | 3 | | 2,100 | 6,300 | No |
| `ENC-CABLE-LOT` | Weatherproof enclosure and cabling | 1 | lot | 3,200 | 3,200 | No |
| **Total** | | | | | **1,26,800** | |

Reused (not in the Delta): 5 HP pump, DOL starter, 63 mm PVC mainline (120 m), spare Android gateway.

#### 6.6.3 Bilingual Handover Cards

Two A5-printable cards, `window.print()` plus a plain-text WhatsApp share (Web Share API). Language order follows `locale`; both languages always present.

Mandi Card (dealer). Farmer-facing header (crop, area, zones), the Delta BOM table with SKUs and quantities, BIS requirement flags, "Reused items: do not sell" list, subsidy documents list, and a disclaimer that quantities are computed from verified inputs and dated.

Electrician Card.

Starter type and rated current (`rated_current_a`), cut-off threshold (`dry_run_threshold_a`). Wiring steps: isolate the supply and lock out; clamp the CT on one phase after the starter; wire the relay in series with the contactor coil control circuit; install the ESP32 enclosure above flood level; verify earthing; test the dry-run cutoff. Safety line in Hindi and English: "Only a licensed electrician should work on the pump panel (केवल लाइसेंसधारी इलेक्ट्रीशियन ही पैनल पर काम करे)."

Sample Mandi card header (Nashik):

```text
KHET-OS मंडी कार्ड / MANDI CARD        Date: 2026-12-02
किसान फसल: प्याज (Onion)   क्षेत्र: 1.50 हे. (3.71 एकड़)   ज़ोन: 3 × 0.50 हे.
खरीदें (DELTA): 7 लाइन | अनुमानित कुल ₹1,26,800
पहले से मौजूद (न बेचें): 5 HP पंप, DOL स्टार्टर, 63 mm PVC मेनलाइन
सभी पाइप/एमिटर पर ISI/BIS मार्क अनिवार्य
```

#### 6.6.4 7-Day Schedule

`plan.schedule_7d[]` has seven items (`day`, `date`, `owner`, `title_en`, `title_hi`, `tasks[]`), starting the day after compile:

| Day | Owner | Focus |
| :--- | :--- | :--- |
| 1 | farmer | Review plan, visit the mandi with the card, confirm quote |
| 2 | mandi + farmer | Receive goods, inspect for BIS mark, count against the card |
| 3 | farmer | Mainline flush, filter and submain layout |
| 4 | electrician | Install node, CT sensor, relay, solenoid valves, earthing |
| 5 | farmer + electrician | Leak and pressure test, simulate and test dry-run cutoff |
| 6 | farmer | First irrigation, zone by zone, following `zone_run_minutes` |
| 7 | farmer | Review telemetry or notes, fix leaks, sign off G6 |

`plan.irrigation_schedule[]` lists, per zone, `zone_id`, `start_time_local` and `run_minutes`; zones run sequentially, starting at the first supply hour the farmer entered, and the total never exceeds `effective_run_hours`.

#### 6.6.5 Interactive ESP32 JSON Telemetry Simulator

A client-side playback of a server-computed profile (`POST /v1/simulator/profile`), so no new engineering math happens in the browser.

Profile (deterministic).

- 3-phase: `rated_current_a = hp × 746 / (1.732 × 415 × 0.80 × 0.85) ≈ hp × 1.526`
- 1-phase: `rated_current_a = hp × 746 / (230 × 0.75 × 0.75) ≈ hp × 1.728`... computed exactly in code
- `dry_run_threshold_a = 0.65 × rated_current_a`
- `overcurrent_threshold_a = 1.25 × rated_current_a`
- `dry_run_confirm_s = 5`, `dry_run_sim_current_a = 0.35 × rated_current_a`
- `expected_flow_lph = q_lph`
- Seeded jitter ±3% for realism (fixed seed so demos are reproducible)

Telemetry message (≤ 1 KB, 1 Hz):

```json
{ "device_id": "KHET-ESP32-SIM-01", "ts": "2026-12-02T15:30:01Z", "zone_id": "Z1", "valve_id": "V1",
  "pump_state": "on", "current_a": 7.58, "voltage_v": 412, "flow_lph": 11480,
  "soil_moisture_pct": 31.2, "relay": "closed", "fault": null }
```

Controls.

Start, Stop, Next zone, speed (1×/5×). One-click Dry-Run Pump Fault: at tap, `current_a` falls to `dry_run_sim_current_a` and `flow_lph` drops to ~0. If current stays below `dry_run_threshold_a` and flow < 5% of expected for `dry_run_confirm_s` seconds, the simulated ESP32 opens the relay (`relay: "open"`, `pump_state: "off"`, `fault: "DRY_RUN"`), logs an event line, and shows a red banner in both languages. A Reset button clears the lockout after a simulated cooldown of 10 s. Simulator completion sets `evidence.dry_run_fault_test_passed = true` for G6.

Standalone behaviour. The cut-off logic lives on the ESP32 relay itself and needs no phone or network. A qualified spare phone (`gateway_qualified`) adds always-on alerts; otherwise the farmer's own phone syncs when it connects.

#### 6.6.6 Isolated Bilingual Field Co-Pilot

Role. Explain and translate the plan (why three zones, what the dry-run cutoff is, what to tell the dealer) in English or Hindi. It never computes.

Isolation design:

- Input. Python builds `verified_summary.json` (≤ 4 KB) from the compiled plan: area, crop, `q_lph`, zone count and run minutes, friction class, Delta BOM lines (names and quantities), subsidy figures, gate statuses, simulator profile, plus `summary_hash` (SHA-256).
- Prompt. System prompt states: use only the supplied JSON, never compute or estimate numbers, say "I don't have that in your plan" otherwise, use Latin digits, ≤ 120 words, reply in the requested locale. No tools, no memory, temperature ≤ 0.3, free-tier model, 8 s timeout.
- Numeric validator (server-side, mandatory). Every number in the reply must appear in the `allowed_numbers` set extracted from the summary (formatting variants such as `1,26,800` and `126800` are normalised). If any other number appears, the reply is discarded and a templated, bilingual fallback built from the summary is returned instead.
- Offline. A static FAQ (`copilot_faq.json`, Hindi and English) answers common questions with numbers inserted from the cached plan by deterministic string templates.
- Abuse limits. 10 questions per session per hour; no personal data accepted (input is scrubbed of 10-digit sequences).

Failure codes: `COPILOT_TIMEOUT`, `COPILOT_NUMERIC_LEAK_BLOCKED`, `COPILOT_RATE_LIMITED`, `COPILOT_OFFLINE_FAQ`.

#### 6.6.7 HITL Gate G6: Acceptance Criteria (Commissioning)

| # | Criterion | Type |
| :--- | :--- | :--- |
| 1 | Plan compiled; Delta BOM has no zero-quantity lines; all zones have `run_minutes > 0` | Deterministic |
| 2 | Simulator dry-run test completed (`dry_run_fault_test_passed = true`) | Deterministic |
| 3 | `checks.handover_cards_shared`: printed or shared both cards | Human |
| 4 | `checks.earthing_verified`: electrician confirms earthing | Human (electrician) |
| 5 | `checks.ct_sensor_and_relay_installed`: sensor clamped and relay wired as per the card | Human (electrician) |
| 6 | `checks.live_cutoff_test_done`: the real controller opens the relay in a safe, supervised dry-run or current-drop test | Human (electrician) |
| 7 | `verification_mode = electrician_signed` (or `preset_attested` in demo) | Human |

On pass, `plan.status = "commissioned"`.

#### 6.6.8 Failure and Edge Cases

| Code | Condition | Behaviour |
| :--- | :--- | :--- |
| `PLAN_UPSTREAM_INVALIDATED` | Any of G1--G5 not passed | Read-only; one-tap re-verify |
| `PLAN_SPLITTER_UNEVEN` | Zone areas differ > 0.5% | Retry with finer search; fail with a log if still uneven |
| `PLAN_ZONE_COUNT_MISMATCH` | Splitter count ≠ `hydraulics.zone_count` | Hard error (unit test must prevent it) |
| `PLAN_BOM_EMPTY` | Delta BOM empty | "Nothing to buy" success screen; still allows G6 |
| `PLAN_BUDGET_EXCEEDED` | Net payable > budget | Offer phasing: install zones Z1...Zk now where Σ cost ≤ budget |
| `PLAN_PHASE_ONE_ONLY` | Phased plan chosen | BOM, schedule and cards are generated for the chosen zones only |
| `SIM_PROFILE_UNAVAILABLE` | No backend and no cached profile | Disable the simulator and explain |
| `CARD_PRINT_UNSUPPORTED` | Browser can't print | Fall back to share-as-text |
| `PAYLOAD_TOO_LARGE` | Compiled plan > 15 KB | Server drops polygon precision to 5 decimals, then paginates BOM lines |

## One-Click Demo Presets

Mechanics. A preset bar on the landing page and in every stage header shows Preset A, Preset B, Preset C and Stage 1--6 jump buttons (48 px). Choosing a preset and a stage:

- Loads `/presets/{preset_id}.json` (≤ 15 KB, cached by the service worker).
- Sets `sowing_date = today + sowing_date_offset_days`.
- Marks gates before the target stage passed with `verification_mode = "preset_attested"`.
- Calls the normal Python endpoints, so results are real, not canned.
- Shows a persistent DEMO PRESET banner and a Reset button.

Deep link: `/demo?preset=nashik_onion_1_5ha&stage=4`.

### 7.1 Preset A: Nashik 1.5 ha Onion, Small Farmer (nashik_onion_1_5ha)

```json
{
  "preset_id": "nashik_onion_1_5ha",
  "label_en": "Nashik · 1.5 ha Onion · Small Farmer",
  "label_hi": "नाशिक · 1.5 हेक्टेयर प्याज · छोटा किसान",
  "locale": "en",
  "plot": {
    "pin": { "lat": 20.011452, "lng": 73.790717, "accuracy_m": 12 },
    "polygon": { "type": "Polygon", "coordinates": [[[73.790000, 20.011000], [73.791433, 20.011000], [73.791433, 20.011903], [73.790000, 20.011903], [73.790000, 20.011000]]] },
    "state_code": "MH", "district_code": "MH_NASHIK", "bigha_state_code": "MH", "ha_per_bigha_override": null
  },
  "crop": { "crop_id": "onion", "sowing_date_offset_days": -20 },
  "soil": { "mode": "shc_card", "sample_status": "collected", "n_kg_ha": 245, "p_kg_ha": 18, "k_kg_ha": 310, "ph": 7.6, "ec_ds_m": 0.45, "oc_pct": 0.58, "shc_issue_date_offset_days": -400 },
  "resources": {
    "budget_inr": 100000, "smartphone_comfort": "medium", "network_type": "3g",
    "has_spare_android": true, "spare_android": { "android_version": 11, "ram_gb": 3 },
    "inventory": {
      "pump": { "present": true, "pump_type": "electric_3phase", "hp": 5, "starter_type": "dol", "age_years": 4 },
      "mainline": { "present": true, "diameter_mm": 63, "length_m": 120, "material": "pvc" },
      "filter": { "present": false }, "sump_tank_l": 0, "existing_drip_ha": 0, "existing_sprinkler_ha": 0
    }
  },
  "hydraulics": {
    "water_source": "open_well", "pump_hp": 5, "pipe_diameter_mm": 63, "pipe_material": "pvc", "distance_m": 120,
    "power_source": "three_phase", "power_hours_per_day": 10,
    "container_capacity_l": 60, "bucket_runs_l": [48, 49, 48], "irrigation_method": "drip", "design_et0_mm_day_seed": 5.4
  },
  "subsidy": {
    "total_landholding_ha": 1.5, "dealer_quote_inr": 112500, "subsidy_pursued": true,
    "docs_ready": { "land_record": true, "id_proof": true, "bank_passbook": true, "dealer_quote": true }, "bis_marks_verified": true
  }
}
```

Golden expectations (tolerance in §11):

| Stage | Expected |
| :--- | :--- |
| 1 | Area ≈ 1.50 ha (1.45--1.55), 3.71 acres, 5.93 bigha (fallback factor 0.2529), DAS 20, stage development, `kc_today` 0.61 |
| 2 | Nearest KVK from the Maharashtra shard; N low, P medium, K high, pH acceptable, EC normal, OC medium; `STALE_SHC` not raised (issued ~13 months ago) |
| 3 | Pump `reuse_as_is`, starter DOL `reuse_as_is`, mainline `reuse_as_is`, filter `absent`, `gateway_qualified = true`, band `standard` |
| 4 | `q_lph` 11,520; velocity 1.21 m/s; friction ≈ 3.3 m (2.51 m/100 m, ok); ETc 5.67 mm/day; demand 63,000 L/ha/day, 94,500 L/day; deliverable 97,920 L/day; sufficient; 3 zones × 0.50 ha; 164 min each, 492 min total (fits 510) |
| 5 | Rate 55%; cap ₹1,20,000; eligible ₹1,12,500; subsidy ₹61,875; gross ₹1,26,800; net ₹64,925; affordable; KUSUM Component C, 5 HP eligible |
| 6 | 3 zones, 7 BOM lines (table in §6.6.2), rated current 7.63 A, dry-run threshold 4.96 A |

### 7.2 Preset B: Karnal 3.2 ha Wheat, Semi-Medium Farmer (karnal_wheat_3_2ha)

```json
{
  "preset_id": "karnal_wheat_3_2ha",
  "label_en": "Karnal · 3.2 ha Wheat · Semi-Medium Farmer",
  "label_hi": "करनाल · 3.2 हेक्टेयर गेहूँ · अर्ध-मध्यम किसान",
  "locale": "hi",
  "plot": {
    "pin": { "lat": 29.700722, "lng": 76.981035, "accuracy_m": 18 },
    "polygon": { "type": "Polygon", "coordinates": [[[76.980000, 29.700000], [76.982069, 29.700000], [76.982069, 29.701443], [76.980000, 29.701443], [76.980000, 29.700000]]] },
    "state_code": "HR", "district_code": "HR_KARNAL", "bigha_state_code": "HR", "ha_per_bigha_override": null
  },
  "crop": { "crop_id": "wheat", "sowing_date_offset_days": -17 },
  "soil": { "mode": "district_baseline", "sample_status": "not_collected" },
  "resources": {
    "budget_inr": 120000, "smartphone_comfort": "low", "network_type": "3g",
    "has_spare_android": false,
    "inventory": {
      "pump": { "present": true, "pump_type": "electric_3phase", "hp": 10, "starter_type": "star_delta", "age_years": 7 },
      "mainline": { "present": true, "diameter_mm": 90, "length_m": 200, "material": "pvc" },
      "filter": { "present": false }, "sump_tank_l": 0, "existing_drip_ha": 0, "existing_sprinkler_ha": 0
    }
  },
  "hydraulics": {
    "water_source": "borewell", "pump_hp": 10, "pipe_diameter_mm": 90, "pipe_material": "pvc", "distance_m": 200,
    "power_source": "three_phase", "power_hours_per_day": 8,
    "container_capacity_l": 200, "bucket_runs_l": [149, 150, 151], "irrigation_method": "sprinkler", "design_et0_mm_day_seed": 4.8
  },
  "subsidy": {
    "total_landholding_ha": 3.2, "dealer_quote_inr": 84800, "subsidy_pursued": true,
    "docs_ready": { "land_record": true, "id_proof": true, "bank_passbook": true, "dealer_quote": true }, "bis_marks_verified": true
  }
}
```

Golden expectations:

| Stage | Expected |
| :--- | :--- |
| 1 | Area ≈ 3.20 ha (3.10--3.30), 7.91 acres, ≈ 31.6 bigha (Haryana factor 0.1012), DAS 17, stage initial, `kc_today` 0.30 |
| 2 | Baseline mode: `soil.confidence = provisional`, banner shown; G2 passes with `provisional_acknowledged`; composite samples = 2 |
| 3 | Pump `reuse_as_is` (10 HP, star-delta), mainline reuse, `gateway_qualified = false`, `ui_mode = guided` (Hindi-first, one field per screen) |
| 4 | `q_lph` 36,000; velocity 1.85 m/s (high); friction ≈ 7.9 m (3.61 m/100 m, marginal); recommended pipe 110 mm (≈ 3.0 m, 1.36 m/100 m); ETc 5.52 mm/day; demand 73,600 L/ha/day, 2,35,520 L/day; deliverable 2,44,800 L/day; sufficient; 2 zones × 1.60 ha; ≈ 196 min each, ≈ 393 min total (fits 408) |
| 5 | Rate 45% (> 2 ha); cap ₹89,600; eligible ₹84,800; subsidy ₹38,160; gross ₹1,00,400 (eligible 84,800 + 2 valves 7,600 + node kit 4,800 + enclosure 3,200); net ₹62,240; KUSUM Component C with `eligible_hp_for_cfa = 7.5` |
| 6 | 2 zones, pipe upsizing offered as optional (`HYD_FRICTION_MARGINAL`), rated current 15.26 A, dry-run threshold 9.92 A |

### 7.3 Preset C (Edge-Case Demo): Jalna 0.8 ha Tomato, Diesel Pump (jalna_tomato_0_8ha)

Shows the water-deficit path and PM-KUSUM Component B. Stored in the same schema.

| Field | Value |
| :--- | :--- |
| Plot | Polygon corner `(19.840000, 75.880000)`, ≈ 80 m × 100 m (≈ 0.80 ha); `state_code` MH; `district_code` `MH_JALNA` |
| Crop | `tomato`, `sowing_date_offset_days = -10` |
| Soil | `shc_card`: N 230, P 12, K 150, pH 8.7, EC 1.4, OC 0.42 (shows alkaline, marginal EC, `HIGH_EC_FOR_CROP`, `LOW_OC_MULCH_ADVISED`) |
| Resources | Budget ₹70,000; comfort `high`; spare Android v12, 4 GB; pump `diesel` 5 HP, starter `none`; mainline HDPE 50 mm, 60 m |
| Hydraulics | `open_well`, `diesel`, `power_hours_per_day = 8`; container 40 L, runs `[22, 22, 23]`; `drip`; `design_et0_mm_day_seed = 5.2` |
| Subsidy | Landholding 0.8 ha, `dealer_quote_inr = null` (catalog estimate) |

Expected: `q_lph` 5,280; demand 66,444 L/ha/day, 53,156 L/day; deliverable 35,904 L/day; deficit ≈ 32%; 4 zones × 0.20 ha; schedule does not fit; the farmer must pick a `deficit_resolution`. Subsidy rate 55%; PM-KUSUM Component B (diesel replacement).

## Static Datasets (names and key fields)

All files are under `/public/data/`. Each served payload is < 15 KB gzip (sharded where needed).

| File | Key fields |
| :--- | :--- |
| `crop_catalog.json` | `crop_id`, `name_en`, `name_hi`, `stage_days[ini,dev,mid,late]`, `kc_ini`, `kc_mid`, `kc_end`, `recommended_method`, `ec_threshold_ds_m` |
| `kvk_{state_code}.json` | `kvk_id`, `name`, `host_institution`, `state_code`, `district`, `lat`, `lng`, `phone`, `soil_testing_lab`, `coord_precision` |
| `state_centroids.json` | `state_code`, `name_en`, `name_hi`, `lat`, `lng` |
| `bigha_conversion.json` | `state_code`, `ha_per_bigha`, `basis`; includes HR and PB 0.1012, RJ 0.2529, GJ 0.1618, and DEFAULT 0.2529 (fallback standard) |
| `district_soil_baseline.json` | `district_code`, `n_kg_ha`, `p_kg_ha`, `k_kg_ha`, `ph`, `ec_ds_m`, `oc_pct`, `confidence` |
| `soil_rating_thresholds.json` | Parameter bands from §6.2.2 |
| `et0_climatology.json` | `district_code`, `monthly_et0_mm_day[12]` |
| `hydraulic_constants.json` | `hw_c_by_material`, `pipe_inner_mm`, `efficiency_by_method`, `system_flow_lph_per_ha`, `availability_factor`, `fittings_allowance` |
| `reuse_rules.json` | Reuse and compat rules from §6.3.2 |
| `required_bom_rules.json` | SKU templates per method and zone |
| `catalog_prices.json` | `sku_id`, `name_en`, `name_hi`, `unit`, `unit_price_inr`, `pmksy_eligible`, `bis_required`, `bis_standard_ref` |
| `pmksy_rates.json` | `small_marginal_max_ha: 2`, rates 55/45, `area_cap_ha: 5` |
| `pmksy_normative_costs.json` | `method`, `normative_cost_inr_per_ha`, `source_note` |
| `kusum_rules.json` | Component B/C rules, `cfa_hp_cap: 7.5`, `cfa_central_pct: 30`, `benchmark_inr_per_hp` |
| `copilot_faq.json` | Bilingual FAQ with numeric templates |
| `i18n/en.json`, `i18n/hi.json` | UI strings |

Seed-data note. Prices, normative costs, KUSUM benchmarks and ET0 climatology in the MVP are seed values for demonstration. Each file carries a `source_note` and an `as_of` date, and the UI shows "indicative; confirm with your state agriculture or horticulture department and dealer".

### 8.1 Crop Catalog (MVP)

| `crop_id` | Stage days (ini/dev/mid/late) | Cycle days | `kc_ini` | `kc_mid` | `kc_end` | Method | EC threshold (dS/m) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `onion` | 15 / 25 / 70 / 40 | 150 | 0.50 | 1.05 | 0.75 | `drip` | 1.2 |
| `wheat` | 20 / 25 / 60 / 30 | 135 | 0.30 | 1.15 | 0.30 | `sprinkler` | 2.0 |
| `tomato` | 30 / 40 / 40 / 25 | 135 | 0.60 | 1.15 | 0.80 | `drip` | 2.0 |
| `chilli` | 30 / 40 / 110 / 30 | 210 | 0.60 | 1.05 | 0.90 | `drip` | 2.0 |
| `maize` | 20 / 35 / 40 / 30 | 125 | 0.30 | 1.20 | 0.60 | `sprinkler` | 2.0 |

## Non-Functional Requirements

### 9.1 Low-End Android First

| Requirement | Target |
| :--- | :--- |
| Device profile | ₹6,000 Android, 2 GB RAM, 3G (≈ 1.6 Mbps down, 300 ms RTT) |
| Initial JS | < 120 KB gzip (landing plus stage shell); Leaflet and `@turf/area` are route-level lazy chunks loaded only for map screens |
| JSON payloads | Every API and static response < 15 KB gzip |
| Rendering | No WebGL, no Framer Motion; CSS transitions only; respects `prefers-reduced-motion` |
| Touch | All targets ≥ 48×48 CSS px with ≥ 8 px spacing |
| Fonts | System fonts only; Devanagari via platform font |
| Memory | No in-memory state above 5 MB; map tile cache ≤ 60 tiles |
| Time budgets | LCP ≤ 3 s on the profile; stage result ≤ 2 s on 3G after request |

### 9.2 Offline-First

- Service Worker (Serwist): precache the app shell, i18n and static datasets for the farmer's state shard; runtime-cache ESRI tiles (LRU); network-first for APIs with cached fallback.
- IndexedDB: `khet_sessions` (current session and last 5), `sync_queue`, `photos` (never uploaded).
- Sync: the queue replays to Supabase on reconnect; conflict policy is last-write-wins per stage using `updated_at` and `input_hash`.
- Offline matrix:

| Stage | Offline behaviour |
| :--- | :--- |
| 1 | Draw and save; turf preview area; G1 cannot pass until Python confirms |
| 2 | KVK ranking from cached shard (preview); soil entry works; G2 can pass |
| 3 | Fully offline; G3 can pass |
| 4 | Bucket test works offline; derived values appear only after the server computes them |
| 5 | Shows the last verified result |
| 6 | Cached plan, cards, schedule and simulator profile work offline; Co-Pilot uses the FAQ |

### 9.3 Privacy and Security

- No personal identifiers stored; photos stay on-device.
- Anonymous `device_id`; Supabase row-level security by device token.
- Co-Pilot input scrubbed; no data used for model training beyond provider terms.
- CORS locked to the app origin; rate limiting on `/v1/copilot/ask`.

### 9.4 Accessibility and Language

- Hindi and English with a one-tap toggle; Latin digits everywhere.
- Colour is never the only signal (icons and text accompany status colours); contrast ≥ 4.5:1.
- Text scales to 200% without horizontal scroll.

## API Surface Summary

| Method and path | Stage | Purpose |
| :--- | :--- | :--- |
| `GET /v1/health` | all | Wake-up and status ping (free-tier cold start) |
| `GET /v1/presets/{preset_id}` | demo | Preset JSON |
| `POST /v1/plot/analyze` | 1 | Area, conversions, crop calendar, weather |
| `POST /v1/kvk/nearest` | 2 | Haversine top 3 and sampling guide |
| `POST /v1/soil/classify` | 2 | Classification, baseline lookup, advisories |
| `POST /v1/audit/retrofit` | 3 | Gateway check, reuse screening, budget band |
| `POST /v1/hydraulics/check` | 4 | LPH, friction, ETc, zones |
| `POST /v1/subsidy/match` | 5 | PMKSY-PDMC and PM-KUSUM matching |
| `POST /v1/plan/compile` | 6 | Zones, Delta BOM, cards, schedule |
| `POST /v1/simulator/profile` | 6 | Rated current, thresholds, telemetry profile |
| `POST /v1/copilot/ask` | 6 | Validated bilingual explanation |
| `POST /v1/gates/{gate_id}/submit` | 1--6 | Submit gate checks and evidence |

Request and response models are Pydantic v2 classes whose field names exactly match §4 and §6. Detailed schemas are in the Backend Contract file, which MUST NOT rename any field in this document.

## Acceptance Test Matrix (Golden Tests)

| Test ID | Scenario | Assertion (tolerance) |
| :--- | :--- | :--- |
| `T-A1` | Nashik polygon area | `area_ha` 1.45--1.55; `acres = ha × 2.471054` (±0.01) |
| `T-A2` | Turf vs Python | Difference ≤ 0.5% |
| `T-K1` | Haversine | Known city pair within ±0.1 km of reference |
| `T-K2` | Top-3 ordering | Strictly ascending distance, deterministic tie-break |
| `T-S1` | SHC classification | Boundary values 280, 560, 10, 25, 108, 280, 0.50, 0.75 follow the bands |
| `T-H1` | Bucket test | `q_lph = median × 240` exactly |
| `T-H2` | Nashik hydraulics | `q_lph` 11,520; velocity 1.21 ±0.02; friction 3.3 ±0.1 m |
| `T-H3` | Karnal hydraulics | velocity 1.85 ±0.03; friction 7.9 ±0.2 m; `friction_class = marginal`; recommended 110 mm |
| `T-H4` | Zone splits | Nashik 3 zones and 164 ±1 min; Karnal 2 zones and 196 ±1 min; Jalna 4 zones and deficit ≈ 32% (±1) |
| `T-B1` | Delta BOM | Nashik gross exactly ₹1,26,800; no reused item appears in the Delta; no duplicate `sku_id` |
| `T-P1` | PMKSY | Nashik subsidy ₹61,875, Karnal ₹38,160 (exact) |
| `T-P2` | Area cap | 6 ha plot subsidises 5 ha only |
| `T-P3` | KUSUM | Karnal `eligible_hp_for_cfa = 7.5`; Jalna Component B |
| `T-G1` | Gate cascade | Editing area invalidates G4, G5, G6 |
| `T-C1` | Co-Pilot validator | Injecting a number not in the summary triggers fallback |
| `T-SIM1` | Dry-run | Current below threshold and flow < 5% for 5 s opens the relay and sets `fault: "DRY_RUN"` |
| `T-NFR1` | Budgets | Initial JS < 120 KB gzip; payloads < 15 KB; targets ≥ 48 px |
| `T-OFF1` | Offline | Stage 6 cards, schedule and simulator load with the network disabled |

## Assumptions and Known Limitations

- Hydraulic design uses simplified, conservative engineering (single pipe segment, a 10% fittings allowance, constant efficiencies). It is a planning aid, not a replacement for a site engineer's detailed design.
- Zone splitting assumes a relatively uniform field; a strip partition by area is used and does not account for slope.
- Bigha factors vary by village and state; the UI always shows the factor used and lets the farmer override it.
- Scheme rates, caps, normative costs and KUSUM benchmarks are indicative seed values; states top up or vary them. The UI says so.
- KVK coordinates may be approximate (district headquarters) for some entries.
- Open-Meteo forecast ET0 is a grid estimate; design ET0 uses the higher of forecast and climatology to protect against under-sizing.
- ESRI World Imagery usage is subject to Esri terms; attribution is mandatory, and the tile cache is capped to stay modest.
- The Dry-Run simulator demonstrates control logic. The live cut-off in the field MUST be verified by a licensed electrician (G6).

## Glossary

| Term | Meaning |
| :--- | :--- |
| BOM / Delta BOM | Bill of materials / the portion the farmer still needs to buy |
| BIS | Bureau of Indian Standards (ISI mark) |
| CFA | Central Financial Assistance (PM-KUSUM) |
| DAS | Days after sowing |
| DOL | Direct-on-line motor starter |
| EC / OC | Electrical conductivity / organic carbon |
| ET0 / ETc | Reference / crop evapotranspiration |
| HITL | Human-in-the-loop |
| KVK | Krishi Vigyan Kendra (ICAR farm science centre) |
| LPH | Litres per hour |
| PMKSY-PDMC | Pradhan Mantri Krishi Sinchayee Yojana, Per Drop More Crop |
| PM-KUSUM | Pradhan Mantri Kisan Urja Suraksha evam Utthaan Mahabhiyan |
| SHC | Soil Health Card |
| Zone | A sequentially irrigated sub-area sized to the measured pump discharge |

End of 01_PRD_AND_DOMAIN_SPEC.md
