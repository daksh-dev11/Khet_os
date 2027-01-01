# Technology Stack: Khet-OS

## Backend
- **Runtime:** Python `>=3.11`
- **Web Framework:** FastAPI `0.115.6`, Uvicorn `0.34.0`
- **Validation & Contracts:** Pydantic `2.10.4`
- **Geospatial & Geometry:** `pyproj 3.7.0`, `shapely 2.0.6`
- **HTTP Client:** `httpx 0.28.1`
- **Testing:** `pytest 8.3.4`, `pytest-asyncio 0.25.0`, `respx 0.22.0`
- **Storage / Persistence:** `MemoryStore` (default) + optional PostgreSQL adapter via `psycopg[binary] 3.2.3` (`backend/sql/001_khet_sessions.sql`, controlled by `DATABASE_URL`)
- **Co-Pilot (Optional LLM Explanation):** OpenAI-compatible HTTP endpoint via `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` with deterministic fallback and numeric firewall (`backend/app/copilot/firewall.py`)

## Frontend
- **Framework:** Next.js `^15.5.31` (App Router)
- **UI Library:** React `19.0.0`, `react-dom 19.0.0`
- **Language:** TypeScript `5.7.2`
- **Styling:** Tailwind CSS `3.4.17` (pinned), PostCSS `8.4.49`, Autoprefixer `10.4.20`
- **Offline / PWA:** Serwist (`@serwist/next 9.0.11`, `serwist 9.0.11`) + `localStorage`
- **Mapping:** Leaflet `1.9.4` (raw, loaded in `"use client"` component via `next/dynamic({ ssr: false })`), ESRI tiles with visible attribution
- **Client-Side Preview:** `@turf/area 7.2.0` (strictly for offline `preview` area estimation)
- **Testing & Quality Gates:** Vitest `2.1.8`, `tsc --noEmit`, `frontend/scripts/check-ui.mjs`, `frontend/scripts/check-budget.mjs`

## Hardware & Simulation
- **Firmware Simulation:** ESP32 Wokwi (`firmware/wokwi/sketch.ino`, `diagram.json`)
- **Mock Device Script:** `scripts/mock_esp32.py`

## Static Data & Assets
- **Catalog & Localization:** `public/data/` (5 JSON files: `catalog_and_rules.json`, `crops.json`, `i18n.en.json`, `i18n.hi.json`, `kvk_directory.json`)
- **Demo Presets:** `public/presets/` (3 JSON files: `nashik_onion_1_5ha.json`, `karnal_wheat_3_2ha.json`, `jalna_tomato_0_8ha.json`)
- **Validation & Sync:** `scripts/check_data.py`, `frontend/scripts/sync-public.mjs`

## Deployment & CI/CD
- **Containerization:** Docker (`backend/Dockerfile`)
- **Hosting:** Render (`render.yaml`, health check at `/v1/health`)
- **CI Pipeline:** GitHub Actions (`.github/workflows/ci.yml`) running `check_data.py`, `pytest`, `vitest run`, `npm run lint`, and `npm run build`

## Architectural Invariants
- **Zero-LLM-Math:** All actionable numbers are computed deterministically in `backend/app/engine/*`.
- **Single Writer & Gate Locking:** Only the server writes session state. Gate state transitions occur solely via `backend/app/gates/cascade.py` and `backend/app/gates/submit.py`. `GateLockMiddleware` handles `POST` only; `CORSMiddleware` is added last (outermost).
- **Zero Cloud Billing:** No Google Maps/Places, Mapbox, or paid third-party APIs.
- **Performance Budgets:** API JSON `< 15 KB` gzip, static data `< 25 KB` gzip, no WebGL, no Framer Motion, system fonts only.
