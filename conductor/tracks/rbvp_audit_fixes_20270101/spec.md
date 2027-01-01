# Specification: Fix 6 Confirmed Audit Bugs Before RBVP Hardware Integration

## Overview
Resolve six confirmed defects identified in the Khet-OS code audit prior to RBVP hardware integration. Changes are strictly scoped to the listed frontend and backend files, preserving all existing i18n keys, backend contracts, golden fixtures, and UI/bundle budgets.

## Functional Requirements

### FR1 — Stage 4 Hydraulics Options (`frontend/src/components/Stage4.tsx`)
- Change `pipe_diameter_mm` `PillGroup` options from `[10, 15, 20, 30, 40, 63, 75, 90, 110]` to `[32, 40, 50, 63, 75, 90, 110]`.
- Change the `deficit_resolution` option value from `"change_source"` to `"add_second_source"`, using the existing i18n key `"deficit.add_second_source"`.

### FR2 — Stage 5 Dealer Quote State Initialization (`frontend/src/components/Stage5.tsx`)
- Initialize `quote` state from `sub?.dealer_quote_inr` instead of `sub?.not_subsidised_inr` (falling back to `""` when null/undefined).

### FR3 — Subsidy Phasing Calculation (`backend/app/engine/subsidy.py`)
- Remove the duplicate `if phase: f *= k / zone_count` multiplication in `match()`. When `bom["lines"]` is already phased by `compile_delta_bom()`, `f` must equal `subsidy_area / effective_area` so eligible costs are not double-scaled by `k / zone_count`.

### FR4 — Simulator Dry-Run Fault Logic & Side Effect (`frontend/src/lib/sim/engine.ts`, `frontend/src/components/SimulatorPanel.tsx`)
- In `engine.ts` (`reducer`):
  - On `RESET`, set `dry_run_fault_test_passed: true` **only** if `state.relay === "open"` (an actual dry-run trip occurred); otherwise preserve `state.dry_run_fault_test_passed`.
  - During `TICK` when `next.fault === "DRY_RUN"`, replace the hardcoded `2.67` current value with `profile?.dry_run_sim_current_a ?? next.current_a`.
- In `SimulatorPanel.tsx`:
  - Move `if (state.dry_run_fault_test_passed) onTested(true)` out of the render body into a `useEffect` depending on `[state.dry_run_fault_test_passed, onTested]`.

### FR5 — Stage 2 ComputedCard Wiring & Offline Page Localization (`frontend/src/components/Stage2.tsx`, `frontend/src/app/offline/page.tsx`)
- In `Stage2.tsx`:
  - Destructure `loading` and `error` from `useKhet()`.
  - Pass `calculate={calculate}`, `loading={loading}`, and `error={error}` to `ComputedCard`.
- In `offline/page.tsx`:
  - Add `"use client"` and import `t` from `@/lib/i18n`.
  - Render `t("common.offline_banner")` and `t("stage.6.title")` instead of raw key strings.

### FR6 — Telemetry Input Bounds Validation (`backend/app/models/telemetry.py`)
- Update `TelemetryIngestRequest` with Pydantic `Field` constraints:
  - `current_a: float = Field(ge=0)`
  - `flow_lph: float = Field(ge=0)`
  - `voltage_v: float = Field(ge=0)`
  - `soil_moisture_pct: float = Field(ge=0, le=100)`
- Malformed/out-of-bounds payloads automatically return HTTP 422 via FastAPI/Pydantic validation.

## Non-Functional Requirements
- Preserve all existing i18n keys in `public/data/i18n.en.json` and `public/data/i18n.hi.json`.
- Preserve all backend API contracts, error codes, and golden fixtures.
- Comply with `frontend/scripts/check-ui.mjs` and `frontend/scripts/check-budget.mjs`.
- Keep changes minimal and avoid refactoring unrelated files.

## Acceptance Criteria
1. Stage 4 renders pipe diameters `[32, 40, 50, 63, 75, 90, 110]` and submits `"add_second_source"` with label `t("deficit.add_second_source")`.
2. Stage 5 initializes the dealer quote input from `sub?.dealer_quote_inr` (empty string when absent).
3. `subsidy.match()` no longer double-multiplies `f` by `k / zone_count` when phasing is active; unit tests verify phased subsidy math.
4. Simulator `RESET` sets `dry_run_fault_test_passed` to `true` only when `relay === "open"`, uses `profile.dry_run_sim_current_a` during dry-run ticks, and `SimulatorPanel` triggers `onTested(true)` inside `useEffect` with no render-phase state update warning.
5. Stage 2 `ComputedCard` displays loading/error states and triggers `calculate`; `/offline` displays translated banner and Stage 6 link text via `t()`.
6. `TelemetryIngestRequest` rejects negative `current_a`, `flow_lph`, `voltage_v`, and `soil_moisture_pct < 0` or `> 100` with validation errors (HTTP 422).
7. Backend `pytest`, frontend `vitest`, `node scripts/check-ui.mjs`, `node scripts/check-budget.mjs`, and browser checks of Stages 4, 5, and 6 all pass.

## Out of Scope
- Editing any file under `docs/`.
- Editing golden fixtures (`backend/tests/golden/`).
- Modifying `public/data/` or `public/presets/`.
- Refactoring unrelated components, routers, or engines.
