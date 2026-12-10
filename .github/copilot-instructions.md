# Khet-OS v1: repository rules for Copilot
1. Precedence: docs/COPILOT_PROMPTS.md > docs/04_AUDIT_AND_PATCHES.md > docs/03 > docs/02 > docs/01. For visuals, docs/UI.md ("Daylight Field-Manual & Hardware Ledger") wins. Never edit docs/.
2. Field names, enum values, endpoint paths, error codes and i18n keys are binding. Never rename one.
3. Zero-LLM-Math: every number a farmer can act on comes from deterministic Python in backend/app/engine/*. Browser math is limited to Indian digit formatting and labelled `preview` turf area. The Co-Pilot only explains a verified JSON summary.
4. Zero cloud billing: no Google Maps/Places, no Mapbox, no paid API. Use geo: and tel: URIs. ESRI attribution always visible.
5. Low-end Android: no WebGL, no Framer Motion, system fonts only, targets >= 48 px, every API JSON < 15 KB gzip, static data < 25 KB gzip.
6. v1 cuts: MemoryStore on the backend, localStorage on the frontend. No Supabase, asyncpg, SQL, RLS, sync queue, stale-write headers, gen_types codegen or data sharding.
7. Explicit FastAPI route functions only (no dynamic route registration, no registry dataclasses). No lazy imports to dodge cycles. CORSMiddleware is added LAST (outermost); GateLockMiddleware handles POST only.
8. The server is the only writer of session state. Gate state changes only via gates/cascade.py and gates/submit.py. The client never computes input_hash; it echoes the server value.
9. Static data lives only in public/data (5 files) and public/presets (3 files). DataBundle is never mutated at runtime. Never invent phone numbers or institutions.
10. Frontend: Next 15 App Router, Tailwind 3.4, raw Leaflet in a "use client" component loaded with next/dynamic({ ssr: false }), map.remove() cleanup, L.divIcon pins. Obey the UI.md ban list and recipes exactly.
11. Errors: raise KhetError with message_en and message_hi. Domain blocks return HTTP 200 with the gate set to rejected; malformed input is a Pydantic 422.
12. Hindi text comes only from the i18n files. Never machine-write Hindi in code.
13. Output complete files: no TODO, no ellipsis, no placeholder values, no commented-out code.
14. Never loosen a golden tolerance or edit a golden fixture to make a test pass.
15. Before finishing a task run the Verify command given in the prompt and report its output.
