# Red-team audit: Files 01, 02, 03

Presets A and B reproduce exactly through the reference code: q, velocity, friction, zones, minutes, ₹1,26,800 / ₹1,00,400, ₹61,875 / ₹38,160, 7.63 A / 4.96 A, 15.26 A / 9.92 A. I re-derived the arithmetic by hand and did not run the code. The breakage is elsewhere. Preset C cannot run at all, and several pieces crash at import or first request. Patch IDs (P0/P1/P2) refer to §5.

## 1. Cross-file contract and schema mismatches

**C1. Preset C cannot reach Stage 6 (01 §7.3 vs 03 §1.8/§1.9/§1.11).** Five defects:
- The table omits `pipe_diameter_mm`, `pipe_material`, `distance_m` and `pump_hp`. `HydraulicsRequest` requires the first three, so the request returns 422.
- The table gives no `deficit_resolution`. G4 requires one, because Jalna is the deficit demo.
- The table gives no `docs_ready` and no `bis_marks_verified`. `SubsidyMatchRequest` defaults them to `False`, so G5 is blocked with `SUB_DOCS_INCOMPLETE` / `SUB_BIS_NOT_VERIFIED`.
- Copilot must invent the polygon degrees, and the golden is area-sensitive. Deficit ≈ 32% ±1 holds only for 0.789–0.811 ha.
- 01 §7.3 says the preset shows `HIGH_EC_FOR_CROP`. Tomato’s threshold is 2.0 (01 §8.1) and EC is 1.4, so the flag is never raised. → P0-6.

**C2. No input for first supply hour.** 01 §6.6.4 starts the schedule “at the first supply hour the farmer entered”. `HydraulicsRequest` (03 §1.8) has only `power_hours_per_day`. `schedule.py` has nothing to read. → P0-8.

**C3. Goldens assume `planned_area_ha = 1.50 / 3.20`, but the engine uses the geodesic value.** Nashik is about 1.499 ha and Karnal about 3.203 ha. Consequences:
- `total_demand_l_day` is about 94,44x (Nashik) and about 235,72x (Karnal), not 94,500 / 235,520.
- `normative_cap_inr` is about 119,9xx / 89,676, not ₹1,20,000 / ₹89,600.
- `budget_inr_per_ha` is about 66,7xx, not 66,667 (01 §6.3.3).
- `design_area_ha` happens to round correctly. → P0-5.

**C4. `STAGE_INPUT_PATHS` (02 §2.3.1) does not cover its own request models.**
- Stage 4 omits `hydraulics.planned_area_ha`, `planned_pump_type` and `design_et0_mm_day_seed`. Editing `planned_area_ha` changes the BOM but not the hash, so nothing downstream invalidates.
- Stage 2 omits `soil.shc_issue_date`, `soil.sample_status` and `kvk.kvk_selected_id`.
- Stage 1 omits `plot.state_code` and `plot.district_code`, which change soil baseline and weather fallback.
- → P0-4.

**C5. Data-shape glue is unspecified.**
- `bom.py` takes `inner_mm: dict[int, float]`, but `pipe_inner_mm` in 03 §2.3 has string keys (`"32"`) → `KeyError` at `inner_mm[d]`.
- `catalog: dict[str, dict]` is built from the `catalog_prices[]` list.
- Nothing in 02 or 03 says who converts either. → P0-3.

**C6. `reused_items` omits the pump, the starter and the gateway.**
- In `bom.py` only lines that enter `_Lines` can reach `reused_items`. The present pump, starter and spare phone never do.
- The Nashik golden (“Reused: 5 HP pump, DOL starter, mainline, gateway”) and the Mandi “do not sell” list therefore show only the mainline.
- The Co-Pilot FAQ “why is my pump not on the buy list” cannot be answered from `summary["reused"]`.
- `PumpAsset` has one `reuse_status`, but 01 §7 Stage 3 expects a separate starter status.
- → P1-1.

**C7. Single-phase current formula is wrong in 01 §6.6.5.** `hp×746/(230×0.75×0.75) = 5.766·hp`, but the text says “≈ hp × 1.728”. Copilot will pick one. 5.77 A/HP is the physically sensible value. → P0-7.

**C8. T-A2 cannot pass for southern plots (01 §6.1.5, §11; 02 §2.6).**
- `@turf/area` uses a sphere of radius `a = 6378137`. Ellipsoid area ≈ sphere area × `M·N/a²`.
- At 20°N that factor is 0.99486, so turf reads 0.516% high against `pyproj.Geod`. At 8°N it is about 0.65%. The 0.5% gate only holds north of roughly 22°N.
- Nashik (20.0°N) and Jalna (19.8°N) fail T-A2. → P0-10.

**C9. Stage 5 and Stage 6 can disagree on gross.**
- `plan.upsize_mainline` and `phase_zone_ids` are set at Stage 6, after G5.
- Stage 5 previews the BOM without them, so `subsidy.gross_inr ≠ plan.gross_inr` after upsizing or phasing.
- `summary.py` feeds the Co-Pilot both figures. → P1-3.

**C10. `reduce_area` is incoherent downstream.**
- `zones.split_equal_area` splits the whole plot polygon (02 §4.1), but `bom.py` uses `design_area_ha` from the reduced `planned_area_ha`.
- The map shows full-plot zones while the BOM buys less. → P1-4.

**C11. `accept_deficit_irrigation` contradicts 01 §6.6.4.** The schedule “never exceeds effective_run_hours”, but Jalna needs 604 min against a 408 min budget. → P1-5.

**C12. Error-code routing is inconsistent.**
- `PlotPolygon` `min_length=4` yields the generic `REQUEST_VALIDATION_FAILED`. 01 §6.1.5 and i18n expect `PLOT_POLYGON_TOO_FEW_POINTS`, which 01 treats as a 200 domain block (R10).
- `PLOT_POLYGON_NOT_CLOSED` is raised by a validator but is absent from R16 and from i18n.
- The `IndiaPin` bbox check is a 422, while 01 §6.1.5 calls `PLOT_OUTSIDE_INDIA` a Block.
- i18n lacks `code.` keys for: `AUDIT_NO_PUMP`, `AUDIT_EXISTING_SYSTEM_CONFLICT`, `KVK_NONE_IN_STATE_SHARD`, `KVK_PHONE_MISSING`, `KVK_COORD_APPROXIMATE`, `SOIL_EC_HIGH`, `SOIL_MODE_SWITCH_AFTER_PASS`, `SUB_LANDHOLDING_MISSING`, `SUB_QUOTE_BELOW_CAP`, `SUB_NEGATIVE_NET`, `GATE_EVIDENCE_INVALID`, `GATE_CHECKS_UNKNOWN`, `SESSION_FORBIDDEN`, `PRESET_NOT_FOUND`, `PLOT_POLYGON_NOT_CLOSED`, `COPILOT_OFFLINE_FAQ`.
- → P1-12.

**C13. KUSUM rules collide.** 01 §6.5.5 says `SUB_KUSUM_NOT_ELIGIBLE` applies to “Pump > 7.5 HP”, but the Karnal golden (10 HP) expects Component C with `eligible_hp_for_cfa = 7.5`. `KusumSection.eligible` has no defined value for that case. → P1-6.

**C14. Dataset coverage is 8 states, but `StateCode` accepts any two letters.** A plot in TN infers the nearest of 8 centroids, probably wrong. `kvk_directory["kvk"]["TN"]` then raises `KeyError`, and so does `_climatology` (B5). → P1-13.

**C15. Seed design ET0 is not what the data would produce.**
- Karnal wheat mid-season (Dec–Feb) peaks at 2.8 mm/day in `et0_climatology`, but the preset seed is 4.8. A real Karnal user is under-sized by about 40%.
- Jalna seed is 5.2 against a table peak of 5.9.
- The “mid-season months” computation is not specified anywhere (02 `crop.py`). → P1-7.

**C16. Two merge-overwrite traps.**
- `KvkSection.dump()` includes `kvk_selected_id: None`. The shallow merge then erases a selection just written by `session_patch`.
- The same pattern applies to every echoed optional field.
- → P1-8.

**C17. `i18n.json` will exceed 15 KB gzip.**
- About 195 en + 195 hi keys plus a bilingual FAQ comes to roughly 65–70 KB raw, and Devanagari is 3 bytes per character.
- Estimated gzip is about 20 KB, so `build_data.py --check` fails in Prompt 1 Verify. → P0-9.

**C18. Smaller drift.**
- 03 §1.14 names `engine.plan`, which does not exist. Plan compilation lives in `routers/plan.py` plus `zones`/`bom`/`schedule`/`cards`.
- The ESP32 CT and relay kit is added for diesel pumps, which have no electric motor (R8 only covers the demo profile).
- Diesel with `starter_type = none` is screened as replace (01 §6.3.2), but `bom.py` correctly adds nothing.

## 2. Runtime crashes and subtle bugs

**B1. `stage_factory.py` fails at import (02 §2.3.4).**
- The file has `from __future__ import annotations`, and the handler is declared `req: spec.request`, so the annotation is the string `"spec.request"`.
- FastAPI resolves string annotations against module globals. `spec` is a local of `_register`, so you get `NameError: name 'spec' is not defined`.
- The `# type: ignore[valid-type]` comment hides the problem. → P0-1.

**B2. CORS and `GateLockMiddleware` ordering (02 §2.1, §2.3.3).**
- Starlette’s last-added middleware is outermost. If `GateLockMiddleware` wraps CORS, the browser’s `OPTIONS` preflight never sends `X-Device-Id`, so the guard returns 400 `SESSION_HEADERS_MISSING`.
- Every cross-origin POST from the PWA then fails. Guard-generated 409s also lack CORS headers, so `sync.ts` sees an opaque network error and pauses forever.
- The guard also has no method filter. → P0-2.

**B3. `bom.py` crash paths (02 §2.4.3).**
- `inner_mm[d]` raises `KeyError` (C5).
- `catalog.setdefault(sku, ...)` for a missing pump mutates the shared “immutable” `DataBundle`. That leaks entries across requests and raises `TypeError` if the bundle uses `MappingProxyType`.
- `lines[sku]["reused_qty"]` raises `KeyError` when `phase_zone_ids` filters out every zone, or when the zone list is empty.
- `PMP-…-{hp:g}HP` is fine, but the generated SKU is not in `catalog_prices`, so `check_data.py` ignores it.
- → P0-3.

**B4. `deps.get_ctx` is unspecified in two ways.**
- Malformed `X-Session-Id` / `X-Device-Id` reach `asyncpg` as a uuid parameter and raise `DataError`, giving a 500. `asyncpg` accepts `str` for uuid, but not garbage.
- `copilot.ask` uses `ctx.cfg.llm_*`, but 02 §2.1 says `Ctx` provides only `store`, `data`, `clock`.
- → P0-14.

**B5. `weather.py` bugs (02 §3.4).**
- `_climatology(...)` is called inside the `except` block, so its `KeyError` (any state without a `STATE_xx` row) is not caught. It is a 500.
- The module-level `httpx.AsyncClient` plus a module-level `_cache` persist across tests. That means cross-test leakage, and “Event loop is closed” under `pytest-asyncio` loops.
- → P1-9.

**B6. `simulator.build_profile` crashes when the pump is absent.** `hyd["pump_hp"]` is `None` (only `planned_pump_hp` is set), so `None * 746` raises `TypeError`. → P1-10.

**B7. Co-Pilot route.** The `except` catches only `httpx.HTTPError` and `asyncio.TimeoutError`. A malformed provider payload raises `KeyError`/`IndexError`/`JSONDecodeError` from `r.json()["choices"][0]["message"]["content"]`, which is a 500, not the fallback. → P1-11.

**B8. Supabase/asyncpg.**
- `set_type_codec` in `init=` introspects with prepared statements. `statement_cache_size=0` is not enough on Supavisor transaction mode (port 6543). Use the 5432 session/direct URL.
- The Supavisor login for the `khet_api` role must be `khet_api.<project_ref>`. 02 §2.5 never says so.
- Supabase default grants give `anon` and `authenticated` full rights on new public tables. The PUBLIC policy then lets anyone with the anon key insert rows or read a guessed `device_id` via PostgREST. This contradicts R2.
- The migration uses `\gexec` and `-v`, so it is `psql`-only and will not run in the Supabase SQL editor.
- → P1-14.

**B9. Pydantic/contract traps.**
- `extra="forbid"` vs presets: the preset files carry `crop.sowing_date_offset_days` and `soil.shc_issue_date_offset_days`, and `plot` is nested while `PlotAnalyzeRequest` is flat. Forwarding a preset verbatim returns 422. No prompt owns the preset→request mapping (H9).
- `use_enum_values=True` leaves defaults as enum members (`Locale.EN`, `PlanConfidence.NORMAL`). This is harmless for `StrEnum`, but `getattr(req, "locale", "en")` passes the enum into `locked(...)`. It works only because `StrEnum` is a `str` subclass.
- `ValueError("CODE")` → regex extraction (`errors.py`) works, but any pydantic message containing an `UPPER_SNAKE` token (for example a future custom message) will be mis-coded.

**B10. Serwist/Next build and offline.**
- `/offline` is declared as the document fallback but is never precached. `additionalPrecacheEntries` lists only data and presets, so the fallback 404s.
- No App Router HTML or RSC caching exists. A reload offline on `/stage/6` shows the fallback, not Stage 6. T-OFF1 as written (“warm load, go offline, Stage 6 works”) only passes without a reload.
- The POST handler in `sw.ts` is redundant. Handling `TypeError` in `api.ts` is simpler.
- `@serwist/next` is webpack-only. An unpinned Next 16 builds with Turbopack by default and fails.
- Serwist needs `lib: ["webworker"]` and `types: ["@serwist/next/typings"]`, and `sw.ts` collides with the app `tsconfig`.
- Next 15 `params` is a `Promise`. `/demo?preset=` needs `useSearchParams` inside `<Suspense>` or `next build` errors.
- `dynamic(..., {ssr:false})` is illegal in Server Components; it needs a `"use client"` wrapper.
- Leaflet in `StrictMode` double-mounts (“Map container is already initialized”) unless cleanup calls `map.remove()`. Default marker icons 404 under webpack, so use `divIcon`.
- Tailwind v4 (the default install) has no `tailwind.config.ts`, which conflicts with the tree in 02 §1.1.
- → P0-12, P0-13.

**B11. `sync.ts` logic holes (02 §3.3).**
- Offline G2/G3 gate-submit ops carry an `input_hash`, but the client never computes hashes. On replay the stage call returns a new hash, so the queued submit has a stale one and gets `GATE_STALE_INPUT`. Offline passes can never be confirmed.
- `online` + `visibilitychange` + startup can fire concurrent drains, which replay duplicates.
- The blocked-op branch stores `last_error` but nothing surfaces it, so the session is stuck.
- `postRaw` and `ApiError` are unspecified (fields `status`, `code`, `details`).
- → P1-2.

**B12. Firewall false positives (02 §4.3.2).**
- Hindi दो (“two”, but also “give”) and similar number words block valid replies.
- `1,2,3` without spaces matches `_NUM` as `123`.
- It also admits wrong-context digits that happen to exist in the summary, for example “run 3 minutes” when 3 is `zone_count`.
- → P2-2.

**B13. Test harness.**
- `pytest backend/tests` from the repo root cannot import `app`. `pythonpath` is not configured.
- `pytest-asyncio` in strict mode silently skips `async def` tests. Set `asyncio_mode = "auto"`.
- `KHET_DATA_DIR=public/data` is cwd-relative.
- The CI backend job runs `gen_types.py` and has no lockfile or `requirements.txt` pins. `cache-dependency-path: frontend/package-lock.json` points at a file that does not exist at first commit.
- → P1-15.

**B14. The 120 KB initial-JS budget is not realistic.**
- A bare Next 15 App Router first-load shared bundle is about 100–105 KB gzip. That leaves about 15 KB for React app code, `idb`, `@serwist/window`, i18n loader and UI.
- `check-budget.mjs` reads `.next/build-manifest.json`, which for App Router does not hold page entries. In Next 15 the data is in `app-build-manifest.json`. Next 16 removed it.
- → P0-12.

## 3. Over-engineering and solo-dev time sinks

| # | Component | Cost | Surgical simplification (features kept) |
| --- | --- | --- | --- |
| O1 | Sync queue: per-stage LWW, `X-Client-Updated-At`, `assert_not_stale`, `SYNC_STALE_WRITE`, `dirty_stages`, `server_stage_updated_at`, 6-row reconciliation table (02 §3.3, 03 R2) | Largest single risk, and broken for offline gates (B11) | Keep one op per (session, stage), replacing any earlier op. Drain in order. Server always wins. Show cached last result offline. Drop the stale-write header and 409. Offline G2/G3 become “saved, will confirm when online”. Judges still see offline Stage 6 (cards, schedule, simulator). |
| O2 | Preset flow: ~12 sequential calls (analyze, kvk, soil, 5 submits, …) from the browser, on Render free cold start (~30–60 s) | The “judge reaches Stage 6 in ≤10 s” metric is impossible when cold | Add `POST /v1/presets/{id}/apply?stage=N`. The server replays the chain in one transaction, with `preset_attested`. Frontend sends one request. One new endpoint; 01 §10 table +1 row. |
| O3 | `.github/agents/*.agent.md` ×3, `prompts/`, PR template, ADRs ×3, copilot-instructions duplicated | Agents are single-session; the roles add nothing | Keep `copilot-instructions.md` plus backend/frontend instruction files. Delete the rest. |
| O4 | `gen_types.py` Pydantic → JSON Schema → TS | Undefined toolchain (needs Node, `json-schema-to-typescript` or similar) | Hand-write `frontend/src/types/khet.ts` for the fields the UI reads (~150 lines). Drop the `--check` CI step. |
| O5 | `build_data.py` sharding (R7), `check_data.py`, “parity with 01 §8” | No machine-readable spec of §8 | One `check_data.py`: load via the Pydantic data models in `loader.py` (loader doubles as validator), cross-check `sku_ids`, gzip size. No sharding. |
| O6 | Playwright suite (budgets, 48 px audit, offline, demo path) plus webServer/playwright install plumbing | Brittle in CI, long Prompt 6 loops | Keep one offline smoke test (`build`, `next start`, load, `setOffline`, assert cards render). Budgets: `check-budget.mjs` only. 48 px: a CSS rule plus a lint on shared `Button` classes. |
| O7 | RLS function, `copilot_calls` table, role with `statement_timeout`, `FORCE RLS` | The server is the only writer (R2); RLS adds nothing | `revoke all … from anon, authenticated; alter table … enable row level security;` with no policies. In-process dict for Co-Pilot rate limit (single Render instance). |
| O8 | Numeric firewall word lists (EN + HI) | Source of false positives (B12) | Digits only. The prompt already requires Latin digits and no number words. |
| O9 | `stage_factory` dataclass-registry + dynamic route registration | The direct cause of B1 | Six explicit route functions calling one `run_stage(spec, req, ctx)` helper. |
| O10 | Hand-rolled gate hash from dotted paths (02 §2.3.1) | Already drifted from the request models (C4) | Hash = canonical JSON of the stage’s own request dump. Stage 6 adds the five upstream hashes. No path tables. |

## 4. Where Copilot Agents will hallucinate or stall

**H1. Prompt 1 is overloaded.** It covers monorepo, 12 model files, 4 data files, 3 presets, 3 scripts, frontend shell, CI, ADRs. It also asks for `import app.main` to work while `main.py` imports routers that arrive in Prompt 2. Split it into 1a (backend skeleton, minimal `main.py`, data and checks) and 1b (frontend shell, CI, render).

**H2. Prompt 2 imports Prompt 3 modules.** `stage_factory.STAGE_SPECS` imports `audit`, `hydraulics` and `subsidy`, which do not exist yet, so `app.main` fails and Prompt 2’s own tests fail. Each prompt must append its own specs. → P0-11.

**H3. `gen_types.py`, `check_data.py`, `check-budget.mjs`.** None has an input spec. The agent will invent tooling, then loop on `--check` that fails on the first run because the generated file does not exist yet.

**H4. T-K1 “known city pair ±0.1 km”.** The agent will paste a published distance. Published values use other radii and differ by km. The reference must come from an independent implementation using R = 6371.0088, not an external table.

**H5. `electrics.py`, `schedule.py`, `cards.py`.**
- `electrics.profile_constants` has no return signature. `simulator.py` expects `rated_current_a`, `dry_run_threshold_a`, `overcurrent_threshold_a`, `dry_run_confirm_s`, `dry_run_sim_current_a`.
- The 7-day task text, wiring steps, Mandi docs list and disclaimers are bilingual prose with no source. Copilot will write its own Hindi.
- There is no start-time field (C2).
- Put the text in `i18n.json` → `plan_text` (P1-16).

**H6. `crop.py`.** Boundary-day inclusivity for stages, and “peak ET0 over mid-season months”, are unspecified (C15).

**H7. `kvk.py` zig-zag placement.** “Alternate left/right at 15% inset” has no geometry definition. It is untested (no T-id), so it will be implemented in several incompatible ways and may be sluggish on concave polygons.

**H8. Leaflet.** SSR/`ssr:false`/`StrictMode`/marker-icon traps (B10). Prescribe a raw-Leaflet `useEffect` with cleanup, `divIcon` markers, and a `"use client"` wrapper.

**H9. Preset replay mapping.** Nothing specifies `presetToRequests(preset, today)`: the flatten of `plot`, the `*_offset_days` fields, and which gates to submit with which checks. It becomes moot if O2 is adopted.

**H10. Prompt 5 is too large.** It covers all stage screens, map, bucket test, simulator, cards, Co-Pilot, sync and guided mode. Split into 5a (infra, API client, Stage 1–2), 5b (Stage 3–5), 5c (Stage 6 and simulator).

**H11. Binary and environment assets.**
- PWA PNG icons: an agent cannot create valid PNGs. Add `scripts/make_icons.py` using only stdlib `zlib`/`struct` (solid-colour 192/512).
- `package-lock.json` and `requirements.txt` do not exist, so the first `npm ci` fails. Pin versions (P0-12).

**H12. Prompt 1 Verify runs `gen_types.py --check` and `npm ci` before generated files and the lockfile exist.** Use `npm install` once, and generate before `--check`.

## 5. Actionable patch list (`04_AUDIT_AND_PATCHES.md`)

Apply P0 in Prompt 1a/1b, and the rest at the prompt noted.

### P0: blockers (apply before any prompt)

**P0-1. 02 §2.3.4 `stage_factory.py`: fix B1.**
- Old: `from __future__ import annotations` at the top, and `async def handler(req: spec.request, ctx: Ctx = Depends(get_ctx)): # type: ignore`.
- New (delete the `__future__` import, bind the model before the `def`):

```python
def _register(spec: StageSpec) -> None:
    req_model = spec.request
    async def handler(req: req_model, ctx: Ctx = Depends(get_ctx)):
        ...
```

Or replace the registry with six explicit routes (O9).

**P0-2. 02 §2.1 `main.py` + §2.3.3 `guard.py`: fix B2.**

```python
app.add_middleware(GateLockMiddleware)      # inner
app.add_middleware(CORSMiddleware,          # added LAST = outermost
    allow_origins=[cfg.allowed_origin], allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Device-Id", "X-Session-Id", "X-Client-Updated-At"])
```

In `GateLockMiddleware.dispatch`, add as the first line: `if request.method != "POST": return await call_next(request)`.

**P0-3. 02 §2.4.3 `bom.py` + 02 §1.2 `loader`.**
- `DataBundle` exposes `catalog: Mapping[str, dict]` (built from `catalog_prices[]`) and `pipe_inner_mm: Mapping[int, float] = {int(k): v for k, v in hc["pipe_inner_mm"].items()}`. Pass `data.pipe_inner_mm` as `inner_mm`.
- In `compile_delta_bom`, replace `catalog.setdefault(...)` with `catalog = {**catalog}` at function entry, then `catalog[sku] = {...}`. Never mutate the bundle.
- Guard `lines[sku]` with `if sku in lines`. If `zones` is empty, raise `KhetError(409, "PLAN_ZONE_COUNT_MISMATCH", ...)`.

**P0-4. 02 §2.3.1 `hashing.py` (C4, O10).**
- Old: `STAGE_INPUT_PATHS` dotted tables.
- New: `gate_hash(session, stage) = sha256_of(request_dump_for_stage)`, where each stage’s request dump is persisted by `session_patch` under the section. Stage 6 adds the five upstream hashes.
- If you keep paths, add:
  - stage 1: `plot.state_code`, `plot.district_code`, `plot.pin`;
  - stage 2: `soil.sample_status`, `soil.shc_issue_date`, `kvk.kvk_selected_id`;
  - stage 4: `hydraulics.planned_area_ha`, `hydraulics.planned_pump_type`, `hydraulics.design_et0_mm_day_seed`, `hydraulics.power_start_local`.
- Add test `test_hash_covers_all_request_fields`: for every request model, each key in `session_patch()` appears in the hashed set.

**P0-5. 01 §6.4.2 #6 (C3).**
- Old: `planned_area_ha` defaults to `plot.area_ha`.
- New: `planned_area_ha = half_up(request.planned_area_ha or plot.area_ha, 2)`. Same in 01 §6.3.2 #3 (`budget_inr_per_ha = budget_inr / half_up(area_ha, 2)`) and in 01 §6.5.2 (`subsidy_area_ha = min(planned_area_ha, 5)`).
- Add a test that Nashik gives `total_demand_l_day = 94500`, Karnal `235520`, caps `120000` / `89600`.

**P0-6. 01 §7.3 Preset C: replace with a full `public/presets/jalna_tomato_0_8ha.json`.**

```json
{
  "preset_id": "jalna_tomato_0_8ha",
  "label_en": "Jalna · 0.8 ha Tomato · Diesel Pump",
  "label_hi": "जालना · 0.8 हेक्टेयर टमाटर · डीज़ल पंप",
  "locale": "en",
  "plot": {
    "pin": {"lat": 19.840362, "lng": 75.880478, "accuracy_m": 15},
    "polygon": {"type": "Polygon", "coordinates": [[[75.880000, 19.840000], [75.880955, 19.840000], [75.880955, 19.840723], [75.880000, 19.840723], [75.880000, 19.840000]]]},
    "state_code": "MH", "district_code": "MH_JALNA", "bigha_state_code": "MH", "ha_per_bigha_override": null
  },
  "crop": {"crop_id": "tomato", "sowing_date_offset_days": -10},
  "soil": {"mode": "shc_card", "sample_status": "collected", "n_kg_ha": 230, "p_kg_ha": 12, "k_kg_ha": 150, "ph": 8.7, "ec_ds_m": 1.4, "oc_pct": 0.42},
  "resources": {
    "budget_inr": 70000, "smartphone_comfort": "high", "network_type": "4g",
    "has_spare_android": true, "spare_android": {"android_version": 12, "ram_gb": 4},
    "inventory": {
      "pump": {"present": true, "pump_type": "diesel", "hp": 5, "starter_type": "none", "age_years": 6},
      "mainline": {"present": true, "diameter_mm": 50, "length_m": 60, "material": "hdpe"},
      "filter": {"present": false}, "sump_tank_l": 0, "existing_drip_ha": 0, "existing_sprinkler_ha": 0
    }
  },
  "hydraulics": {
    "water_source": "open_well", "pump_hp": 5, "pipe_diameter_mm": 50, "pipe_material": "hdpe", "distance_m": 60,
    "power_source": "diesel", "power_hours_per_day": 8, "power_start_local": "06:00",
    "container_capacity_l": 40, "bucket_runs_l": [22, 22, 23], "irrigation_method": "drip",
    "deficit_resolution": "accept_deficit_irrigation", "design_et0_mm_day_seed": 5.2
  },
  "subsidy": {
    "total_landholding_ha": 0.8, "dealer_quote_inr": null, "subsidy_pursued": true,
    "docs_ready": {"land_record": true, "id_proof": true, "bank_passbook": true, "dealer_quote": true},
    "bis_marks_verified": true
  }
}
```

This polygon is about 100.0 × 80.0 m, about 0.80 ha, deficit about 32.5%, 4 zones. `network_type` is my pick; the spec gave none.
Edit 01 §7.3 “Expected”: drop `HIGH_EC_FOR_CROP`. EC 1.4 is below tomato’s 2.0. Expected flags: `alkaline`, `ec_class` marginal, `LOW_OC_MULCH_ADVISED`. Or change `crop_catalog.tomato.ec_threshold_ds_m` to 1.2.

**P0-7. 01 §6.6.5 + `engine/electrics.py` contract (C7, H5).**
- Old: `hp × 746 / (230 × 0.75 × 0.75) ≈ hp × 1.728`.
- New: `single-phase = hp × 746 / (230 × 0.75 × 0.75) ≈ hp × 5.766`. `Three-phase = hp × 746 / (1.732 × 415 × 0.80 × 0.85) ≈ hp × 1.526`.
- `profile_constants(hp: float, phase: Literal["single","three"]) -> dict` returns exactly the keys `rated_current_a`, `dry_run_threshold_a` (0.65×), `overcurrent_threshold_a` (1.25×), `dry_run_confirm_s` (5), `dry_run_sim_current_a` (0.35×), unrounded. Rounding to 2 dp happens only in `simulator.build_profile`.

**P0-8. 03 §1.8 `HydraulicsRequest` + 03 §1.8 `HydraulicsSection` + 01 §6.4.1 (C2).**
- Add `power_start_local: LocalClock = "06:00"` to both models and to the 01 §6.4.1 inputs table. Add it to the stage 4 hash. `schedule.py` starts the first zone at `power_start_local`.

**P0-9. 02 §1.2, 03 §2.4, 02 §3.1 (C17).**
- Replace `i18n.json` with `i18n.en.json` and `i18n.hi.json`, each carrying its own `copilot_faq` (a flat list) and `meta`. Total data files become 5.
- Update the Serwist precache list, `scripts/check_data.py`, and `.github/instructions/data.instructions.md` (“four” → “five”), and load only the active locale.
- Budget: 15 KB gzip for API JSON; 25 KB for static data files.

**P0-10. 01 §6.1.5 `OFFLINE_AREA_PREVIEW`, 01 §11 T-A2, 02 §2.6 (C8).**
- Old: “agree within 0.5%”. New: “within 0.8% (sphere-vs-ellipsoid gap is 0.5–0.65% south of 22°N)”. Keep “Python wins”.

**P0-11. 03 §4 prompt order (H1, H2, H10, H12).**
- Prompt 1a: backend skeleton, models, data, `check_data.py`, `build_data.py --check`. `main.py` is minimal (no routers).
- Prompt 1b: frontend shell, CI, `render.yaml`, icons script.
- `STAGE_SPECS` in `stage_factory.py` is built per prompt. Prompt 2 registers 1–2, Prompt 3 appends 3–5, Prompt 4 adds the plan routes.
- Split Prompt 5 into 5a/5b/5c. First Verify uses `npm install` and generates before `--check`.
- Add to `backend/pyproject.toml`: `[tool.pytest.ini_options] pythonpath=["."] asyncio_mode="auto" testpaths=["tests"]`, and derive `KHET_DATA_DIR` default from `Path(__file__)`.

**P0-12. 03 §3.3, 02 §1.1, 02 §5.2 (B10, B14).**
- Pin `next@15`, `react@19`, `tailwindcss@3.4`, `@serwist/next` and `serwist` at matching versions. Build with `next build --webpack`. Provide `requirements.txt` pins.
- `tsconfig.json`: add `"lib": ["dom","dom.iterable","esnext","webworker"]`, `"types": ["@serwist/next/typings"]`.
- `check-budget.mjs`: sum gzip of the files listed in `.next/build-manifest.json` → `rootMainFiles + polyfillFiles` plus the `app/page` entry from `.next/app-build-manifest.json`. Limit 170 KB gz, not 120. Drop the “no leaflet outside lazy chunks” rule. Or register the SW with 5 inline lines instead of `@serwist/window`.
- Route pages: `params` is a `Promise` in Next 15, `useSearchParams` needs `<Suspense>`, and `dynamic ssr:false` lives in a `"use client"` wrapper.

**P0-13. 02 §3.1 `sw.ts` rewrite.**
- Import `defaultCache` from `@serwist/next/worker` and spread it first in `runtimeCaching`. That gives `NetworkFirst` on documents and RSC, and caches `_next/static`.
- Add `{url: "/offline", revision}` to `additionalPrecacheEntries`.
- Delete the POST handler. In `api.ts`, catch `TypeError` and return a synthetic `OFFLINE_NO_RECOMPUTE` `ApiError(503)`.
- Rewrite T-OFF1: warm-load, then reload while offline, and assert Stage 6 renders.

**P0-14. 02 §2.1 `deps.py`.** `Ctx(device_id, session_id, client_updated_at, store, data, clock, cfg)`. In `get_ctx`, validate both ids with `uuid.UUID(...)`. Failure → `KhetError(400, "SESSION_HEADERS_MISSING", ...)`. Note in 03 that `ctx.cfg` carries `llm_base_url`, `llm_api_key`, `llm_model`, `allowed_origin`.

### P1: correctness, apply at the noted prompt

**P1-1. 02 §2.4.3 `bom.py` / 03 §1.7 `PumpAsset` (C6) — Prompt 3.**
- Append to `reused_items` for: a present pump (`reuse_status` from audit), a present starter (`starter_reuse_status`, new field on `PumpAsset`), and `GW-ANDROID-KIT` when `gateway_qualified`.
- `qty = 1`, `sku_id =` synthetic `EXIST-PUMP` / `EXIST-STARTER` / `EXIST-GATEWAY`. Use bilingual names from i18n (not from `catalog_prices`).

**P1-2. 02 §3.3 `sync.ts` (B11, O1) — Prompt 5a.**
- Queue one op per `(session, stage)`, replacing any earlier op.
- Gate-submit ops store `input_hash: "$LAST"`. The drain substitutes `res.gates["G"+stage].input_hash` from the stage call just replayed for the same session.
- Add a module-level `draining` flag around `drainQueue`.
- `last_error` is shown in a per-session banner.
- Specify `postRaw(path, body, {deviceId, sessionId})` → `{data, gates, stage_updated_at}` and `class ApiError {status, code, details}`.

**P1-3. 03 §1.9/§1.10, 02 §2.4.1 (C9) — Prompt 3.**
- Move `upsize_mainline` and `phase_zone_ids` from `PlanCompileRequest` into `SubsidyMatchRequest`. They are then part of the G5 hash. Stage 5 and Stage 6 share one `compile_delta_bom`, so gross can no longer diverge. `PlanCompileRequest` becomes `{}`.

**P1-4. 02 §4.1, 01 §6.4.2 #9 (C10) — Prompt 2/3.**
- When `planned_area_ha < plot.area_ha`, `split_equal_area` first clips the plot to the first `planned_area_ha / area_ha` fraction along the long axis. Then it splits that clip into `zone_count` strips. State this explicitly.

**P1-5. 01 §6.6.4 (C11) — Prompt 4.**
- If `schedule_fits = false` and the resolution is `accept_deficit_irrigation`, `schedule.py` scales every `run_minutes` by `effective_run_hours×60 / total_run_minutes`, sets `plan.flags += ["DEFICIT_IRRIGATION"]`, and labels the schedule accordingly.

**P1-6. 01 §6.5.2 #6 / §6.5.5 (C13) — Prompt 3.**
- Pump > 7.5 HP still matches Component C with `eligible_hp_for_cfa = 7.5`. Add `reason: "SUB_KUSUM_NOT_ELIGIBLE"` only when no pump data. Define `KusumSection.eligible = (component is not None)`.

**P1-7. 01 §6.4.2 #6, 02 `crop.py` (C15) — Prompt 2.**
- Specify: mid-season months = calendar months touched by `sowing_date + [dev_end, mid_end]`. `design_et0 = max(max(daily et0), max(climatology[m] for m in those months))`. With a preset seed, use the seed (R13).
- Stage boundaries: DAS `0..ini−1` = initial, then development, mid, late. A day belongs to the earlier stage until its length is exhausted.
- Add a note that Karnal’s seed (4.8) is above its climatology peak (2.8), so it is demo-only.

**P1-8. 02 §2.3.4 merge / 03 §1.14 (C16) — Prompt 2.**
- `SessionTx.merge` skips `None` values for keys already set, or engines dump with `exclude_none=True` when the field is a pure echo. Specifically `engine.kvk` copies `kvk_selected_id` from the session.

**P1-9. 02 §3.4 `weather.py` (B5) — Prompt 2.**
- Wrap `_climatology` call in the same `try`. On `KeyError`, raise `KhetError(422, "PLOT_STATE_UNSUPPORTED", ...)`.
- Create the `AsyncClient` in app lifespan. Expose `reset_cache()` for tests.

**P1-10. 02 §4.2 `simulator.py` (B6) — Prompt 4.**
- `hp = hyd["pump_hp"] or hyd["planned_pump_hp"]`. Assert it is non-null (`HYD_PUMP_ABSENT_NO_PLAN` already blocks G4).

**P1-11. 02 §4.3.3 Co-Pilot route (B7) — Prompt 4.**
- Wrap `ask_llm(...)` in `except Exception` (log it). Return the fallback with `error: "COPILOT_TIMEOUT"` for `httpx.HTTPError` / `asyncio.TimeoutError`, else `COPILOT_NUMERIC_LEAK_BLOCKED`. (`ask_llm` raises `ValueError` on a bad payload.)

**P1-12. 03 §2.4 + R16 (C12) — Prompt 1a.**
- Add the missing `code.*` keys (C12 list) in `en` and `hi`.
- Add `PLOT_POLYGON_NOT_CLOSED` and `PLOT_STATE_UNSUPPORTED` to R16.
- `PlotPolygon`: raise `ValueError("PLOT_POLYGON_TOO_FEW_POINTS")` in a validator instead of `min_length=4`. Add `FIELD_CODES["coordinates"] = "PLOT_POLYGON_TOO_FEW_POINTS"` as fallback.
- Decide once: bad pin/polygon bounds are 422 (fix 01 §6.1.5 wording), not Block.

**P1-13. 03 §1.5 `PlotAnalyzeRequest`, `kvk_directory.json` (C14) — Prompt 2.**
- `state_code` is validated against the 8 supported states. Otherwise the engine returns domain block `PLOT_STATE_UNSUPPORTED` (200, gate rejected). Add i18n key. Update 01 §1.2 non-goal “states covered by seed data”.

**P1-14. 02 §2.5 migration + deployment (B8) — Prompt 1a.**
- Append: `revoke all on public.khet_sessions, public.copilot_calls from anon, authenticated;`.
- Document DSN: use port 5432, username `khet_api.<project_ref>`. Note that the migration is `psql`-only.
- With O7, drop the policies and the device-id function.

**P1-15. 02 §5.2 `ci.yml` (B13) — Prompt 1b.**
- Add `PYTHONPATH: backend`. Add `pip install pytest pytest-asyncio respx`. Commit `package-lock.json` (generated by `npm install` in Prompt 1b).
- `render.yaml`: `dockerfilePath: backend/Dockerfile`, `dockerContext: .`. The image copies `public/` and sets `KHET_DATA_DIR=/app/public/data`, `KHET_PRESET_DIR=/app/public/presets`.

**P1-16. New `plan_text` block in `i18n.en.json`/`i18n.hi.json` (H5) — Prompt 1a.**
- Human-written bilingual strings for: the 7 schedule days (title + tasks), the 6 wiring steps, the Mandi docs list, `bis_note`, `disclaimer`, `safety_line`.
- `cards.py` and `schedule.py` read them by key. No generated Hindi.

### P2: simplifications (apply while building)

**P2-1.** O1 sync simplification, O2 server-side preset apply, O3 delete agent files, O4 handwritten types, O5 single `check_data.py`, O6 one Playwright offline smoke test, O7 simpler RLS, O9 explicit routes, O10 request-dump hash.

**P2-2. `firewall.py`:** remove `_WORDS` and `_WORDS_HI` checks. Digits only. Add an exemption for sequences like `1,2,3` by requiring a space or end after the comma group. Document that the firewall bounds numbers, not their meaning.

**P2-3. `faq.ts`:** use `plan.display` (server-rounded display strings) for placeholders, not raw floats, so rounding is not client arithmetic. Add `plan.display = {zone_run_minutes, total_run_minutes, zone_area_ha, ...}` to `PlanCompiled`.

**P2-4. 01 §6.5.2 / 03:** state explicitly that `gross_inr` always uses catalog prices, and `dealer_quote_inr` affects only `eligible_actual_inr`. (Today `price_basis: dealer_quote` suggests otherwise.)

**P2-5. `scripts/make_icons.py`** (stdlib only) writes `icons/icon-192.png`, `icon-512.png` and `manifest.webmanifest`.

**P2-6. T-K1:** the reference distance in the fixture must come from an independent formula implementation using R = 6371.0088 km, computed by the test, not a published figure.

**P2-7. Leaflet component spec:** raw Leaflet in `useEffect`, `return () => map.remove()`, `L.divIcon` markers, wrapper `"use client"` + `next/dynamic({ssr:false})`, `crossOrigin: true` on the tile layer.

**P2-8. File naming:** rename `03_backend_contract (1).md` to `03_BACKEND_CONTRACT.md` in Project Knowledge. Copilot instructions and Prompt 1 cite `docs/03_BACKEND_CONTRACT.md`.
