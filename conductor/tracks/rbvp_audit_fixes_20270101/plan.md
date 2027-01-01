# Implementation Plan: Fix 6 Confirmed Audit Bugs Before RBVP Hardware Integration

## Phase 1: Backend Bug Fixes (Subsidy & Telemetry)
- [x] Task: Fix duplicate phasing multiplier in `backend/app/engine/subsidy.py`
  - [x] Write failing unit test in `backend/tests/test_subsidy.py` verifying phased `eligible_actual_inr` is not double-scaled by `k / zone_count`
  - [x] Remove the duplicate `if phase: f *= k / zone_count` block in `backend/app/engine/subsidy.py`
  - [x] Run `pytest backend/tests/test_subsidy.py` and confirm green
- [x] Task: Add bounds validation to `backend/app/models/telemetry.py`
  - [x] Write failing unit tests in `backend/tests/test_telemetry.py` rejecting negative `current_a`, `flow_lph`, `voltage_v`, and `soil_moisture_pct < 0` or `> 100` (HTTP 422)
  - [x] Add `Field(ge=0)` to `current_a`, `flow_lph`, `voltage_v` and `Field(ge=0, le=100)` to `soil_moisture_pct` in `TelemetryIngestRequest`
  - [x] Run `pytest backend/tests/test_telemetry.py` and confirm green
- [x] Task: Phase Verification & Checkpoint (Refer to workflow.md)

## Phase 2: Frontend Bug Fixes (Simulator, Stages 2/4/5, Offline Page)
- [x] Task: Fix dry-run fault logic in `frontend/src/lib/sim/engine.ts` and side effect in `frontend/src/components/SimulatorPanel.tsx`
  - [x] Write failing unit tests in `frontend/src/lib/sim/engine.test.ts` verifying `RESET` sets `dry_run_fault_test_passed: true` only when `state.relay === "open"`, and dry-run `TICK` uses `profile.dry_run_sim_current_a` instead of hardcoded `2.67`
  - [x] Update `reducer` in `frontend/src/lib/sim/engine.ts` to gate `dry_run_fault_test_passed` on `state.relay === "open"` and use `profile?.dry_run_sim_current_a ?? next.current_a`
  - [x] Move `if (state.dry_run_fault_test_passed) onTested(true)` into a `useEffect` in `frontend/src/components/SimulatorPanel.tsx`
  - [x] Run `npm test` in `frontend/` and confirm green
- [x] Task: Fix `pipe_diameter_mm` and `deficit_resolution` options in `frontend/src/components/Stage4.tsx`
  - [x] Update `pipe_diameter_mm` options to `[32, 40, 50, 63, 75, 90, 110]`
  - [x] Update `deficit_resolution` option value from `"change_source"` to `"add_second_source"` with label `"deficit.add_second_source"`
- [x] Task: Fix quote initialization in `frontend/src/components/Stage5.tsx`
  - [x] Initialize `quote` state from `sub?.dealer_quote_inr` instead of `sub?.not_subsidised_inr`
- [x] Task: Wire `ComputedCard` props in `frontend/src/components/Stage2.tsx` and localize `frontend/src/app/offline/page.tsx`
  - [x] Destructure `loading` and `error` from `useKhet()` and pass `calculate={calculate}`, `loading={loading}`, `error={error}` to `ComputedCard` in `Stage2.tsx`
  - [x] Add `"use client"` and `useKhet()` to `offline/page.tsx` and wrap `"common.offline_banner"` and `"stage.6.title"` in `t()`
- [x] Task: Phase Verification & Checkpoint (Refer to workflow.md)

## Phase 3: End-to-End Verification & Browser Check
- [x] Task: Run full automated checks
  - [x] Run backend `pytest` (`cd backend && python -m pytest -q`) — `71 passed`
  - [x] Run frontend tests (`npm test`), UI/typecheck (`npm run lint`), build (`npm run build`), and budget check (`npm run check:budget`)
- [x] Task: Browser verification of Stages 4, 5, and 6
  - [x] Verify Stage 4 displays pipe diameters `32..110` and `deficit.add_second_source` option
  - [x] Verify Stage 5 quote input initializes properly from `dealer_quote_inr` (`112500`)
  - [x] Verify Stage 6 simulator dry-run reset gate (no passed badge without trip) and `/offline` localized text
- [x] Task: Phase Verification & Checkpoint (Refer to workflow.md)
