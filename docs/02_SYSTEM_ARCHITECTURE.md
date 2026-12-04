# 02_SYSTEM_ARCHITECTURE.md

| Field | Value |
|---|---|
| Product | Khet-OS, a retrofit-first irrigation planning OS for Indian smallholders |
| Document | 02, System Architecture |
| Version / Date | 1.0.0 / 2026-12-03 |
| Depends on | `01_PRD_AND_DOMAIN_SPEC.md` v1.0.0. Its field names are binding. This file cites it only by section ID (§). |
| Audience | One solo developer plus GitHub Copilot Agents |
| Status | Baseline. File 03 (Backend Contract) MUST NOT rename anything defined here or in File 01. |

---

## 0. Orientation

### 0.1 Architecture at a glance

```text
 Android PWA (Next.js, Serwist, Leaflet, IndexedDB)
   │  HTTPS, headers: X-Device-Id, X-Session-Id, X-Client-Updated-At
   ▼
 FastAPI (Python 3.11, Pydantic v2)  ── single writer ──▶ Supabase Postgres (khet_sessions JSONB, RLS)
   │  GateLockMiddleware → stage route → engine/* (deterministic) → gate engine → envelope
   ├── Open-Meteo (3 s) ─▶ 3 h cache ─▶ climatology in crops.json
   └── Free-tier LLM (isolated; only verified_summary.json in, numeric firewall out)
 Static data: 4 JSON files in /public/data (source of truth for backend and PWA)
```

### 0.2 Reconciliations with File 01 (binding for Files 03+)

File 01 leaves these points open or in tension. This file resolves them. Every resolution is additive and renames no File 01 field.

| ID | Resolution |
|---|---|
| R1 | **Gateway line.** §2.1 says a qualified spare phone removes the gateway line, but the Karnal golden gross (§7.2) has no gateway line while `gateway_qualified = false`. The gateway line `GW-ANDROID-KIT` is therefore an **optional line**. It is listed in `plan.optional_lines[]` when `gateway_qualified = false` and is never counted in `gross_inr`. |
| R2 | **Single writer.** §9.2 says the sync queue "replays to Supabase". The browser never talks to Supabase. The queue replays idempotent stage calls to FastAPI, which is the only writer of `khet_sessions`. Server-side gate enforcement (HTTP 409) needs this. RLS stays on as defence in depth (§9.3). |
| R3 | **District resolution.** Entries in `kvk_directory.json` gain `district_code`. A plot's `district_code` is the nearest KVK entry in its state, or `STATE_<state_code>` when none exists. Presets pass it explicitly. |
| R4 | **BOM geometry.** §6.6.2 omits lateral, submain, head and fitting sizing. §2.4 defines it. `crop_catalog` gains `row_spacing_m` and `sprinkler_grid_m`. The BOM uses `design_area_ha = round(planned_area_ha, 2)`. |
| R5 | **Response envelope.** Every stage response is `{data, gates, stage_updated_at, server_time}`. The error envelope gains an optional `details` object. Both are additive to §4. |
| R6 | **KVK shard rule.** With one consolidated directory, the §6.2.2 shard logic becomes "candidate pool = state KVKs ∪ neighbour-state KVKs". Neighbour states come from the `neighbours` table. The top 3 are never worse than the §6.2.2 result. |
| R7 | **Data delivery.** Four source files are maintained by hand. If one exceeds 15 KB gzip, `scripts/build_data.py` emits shards for that file only and the source stays single. |
| R8 | **Non-electric pumps in the simulator.** Diesel and solar pumps use the 3-phase profile with `profile_basis: "equivalent_electric_demo"`. |
| R9 | **Gate `verification_mode`** is `null` until the first successful submit. |
| R10 | **Error classes.** Malformed or out-of-range fields return HTTP 422 and nothing is persisted. Domain blocks (codes marked Block or Reject in §6.x.5) return HTTP 200 with the gate set to `rejected`, and the result is persisted. |
| R11 | **ESRI tiles** are requested with `crossOrigin: true`, so cached tiles are not opaque. Opaque entries are padded to megabytes by Chrome's quota accounting. |

---

## 1. Monorepo

### 1.1 Directory layout

```text
khet-os/
├── .github/
│   ├── copilot-instructions.md              # repo-wide rules (§5.1)
│   ├── instructions/
│   │   ├── backend.instructions.md          # applyTo: backend/**
│   │   ├── frontend.instructions.md         # applyTo: frontend/**
│   │   └── data.instructions.md             # applyTo: public/**
│   ├── agents/
│   │   ├── engine.agent.md                  # backend deterministic engines + tests
│   │   ├── pwa.agent.md                     # frontend, Serwist, IndexedDB, sync
│   │   └── qa-golden.agent.md               # §11 golden tests and budgets
│   ├── prompts/new-stage.prompt.md
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── workflows/ci.yml                     # §5.2
├── backend/
│   ├── pyproject.toml  requirements.txt  Dockerfile  .env.example
│   ├── migrations/0001_init.sql             # §2.5
│   ├── app/
│   │   ├── main.py                          # app factory, middleware, router mount
│   │   ├── config.py  clock.py  errors.py  deps.py  db.py
│   │   ├── data/loader.py                   # loads the 4 JSON files once, exposes DataBundle
│   │   ├── models/                          # Pydantic v2, field names identical to §4 and §6
│   │   │   ├── common.py  session.py  envelope.py
│   │   │   └── stage1.py … stage6.py  gates.py  copilot.py
│   │   ├── gates/
│   │   │   ├── hashing.py                   # input_hash (§2.3)
│   │   │   ├── cascade.py                   # §2.2 invalidation
│   │   │   ├── guard.py                     # GateLockMiddleware (409)
│   │   │   └── submit.py                    # gate submit + required checks
│   │   ├── engine/                          # deterministic only, no I/O except weather.py
│   │   │   ├── geo.py  crop.py  weather.py  kvk.py  soil.py  audit.py
│   │   │   ├── hydraulics.py  subsidy.py  electrics.py
│   │   │   ├── zones.py  bom.py  schedule.py  cards.py
│   │   │   └── simulator.py
│   │   ├── copilot/
│   │   │   ├── summary.py  firewall.py  llm.py  fallback.py
│   │   └── routers/
│   │       ├── stage_factory.py             # registers the five compute routes
│   │       └── health.py  presets.py  plan.py  simulator.py  copilot.py  gates.py
│   └── tests/
│       ├── conftest.py                      # MemoryStore, frozen clock, respx Open-Meteo stub
│       ├── golden/                          # fixtures shared with the frontend tests
│       └── test_*.py                        # §2.6
├── frontend/
│   ├── package.json  next.config.ts  tailwind.config.ts  tsconfig.json
│   ├── vitest.config.ts  playwright.config.ts
│   ├── scripts/sync-public.mjs              # copies ../public/{data,presets} → frontend/public (gitignored)
│   ├── scripts/check-budget.mjs             # §5.2
│   ├── public/                              # manifest.webmanifest, icons/ (data/ and presets/ are generated)
│   └── src/
│       ├── app/                             # layout.tsx page.tsx demo/ stage/[n]/ offline/ sw.ts
│       ├── components/                      # ProgressRail GateCard ComputedCard PresetBar LangToggle
│       │                                    # MapPlot* ZoneMap* BucketTest SimulatorPanel HandoverCards CopilotDrawer
│       ├── lib/
│       │   ├── api.ts  db.ts  sync.ts  session.ts  i18n.ts  faq.ts  weather-fallback.ts
│       │   ├── preview/turf.ts  preview/haversine.ts
│       │   └── sim/engine.ts  sim/useSimulator.ts  sim/__tests__/engine.test.ts
│       └── types/khet.generated.ts          # generated from Pydantic (scripts/gen_types.py)
├── public/                                  # single source of truth for static data
│   ├── data/
│   │   ├── crops.json  kvk_directory.json  catalog_and_rules.json  i18n.json
│   └── presets/
│       ├── nashik_onion_1_5ha.json  karnal_wheat_3_2ha.json  jalna_tomato_0_8ha.json
├── scripts/
│   ├── build_data.py                        # validates the 4 files, enforces the 15 KB gzip budget, shards if needed (R7)
│   ├── check_data.py                        # key/field parity with File 01 §8
│   └── gen_types.py                         # Pydantic → JSON Schema → TS types
├── docs/
│   ├── 01_PRD_AND_DOMAIN_SPEC.md  02_SYSTEM_ARCHITECTURE.md  03_BACKEND_CONTRACT.md
│   └── adr/0001-single-writer.md  0002-consolidated-data.md  0003-numeric-firewall.md
├── render.yaml                              # backend free-tier web service, build context = repo root
└── README.md
```

Rules for the layout:

- `public/` at the repo root is the only place static data and presets are edited.
- The backend reads it through `KHET_DATA_DIR` and `KHET_PRESET_DIR`. The frontend receives a build-time copy from `sync-public.mjs`, which runs as `predev` and `prebuild`.
- Python imports nothing from `frontend/`. The frontend imports no Python. The only bridge is `khet.generated.ts`, produced from the Pydantic models. CI fails if it is stale.
- Environment variables:

| Scope | Variables |
|---|---|
| Backend | `SUPABASE_DB_URL`, `KHET_DATA_DIR`, `KHET_PRESET_DIR`, `ALLOWED_ORIGIN`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `KHET_TODAY` (tests and demos only, ISO date) |
| Frontend | `NEXT_PUBLIC_API_BASE` |

### 1.2 Consolidating the 16 §8 tables into 4 files

| New file | §8 tables it contains | Top-level keys |
|---|---|---|
| `crops.json` | `crop_catalog`, `et0_climatology`, `district_soil_baseline`, `soil_rating_thresholds` | `meta`, `crop_catalog[]`, `et0_climatology{districts, states}`, `district_soil_baseline{districts, states}`, `soil_rating_thresholds` |
| `kvk_directory.json` | `kvk_{state_code}` (all states in one object), `state_centroids`, `bigha_conversion` | `meta`, `kvk{<state_code>: [...]}`, `neighbours{<state_code>: [...]}`, `state_centroids[]`, `bigha_conversion{}` |
| `catalog_and_rules.json` | `hydraulic_constants`, `reuse_rules`, `required_bom_rules`, `catalog_prices`, `pmksy_rates`, `pmksy_normative_costs`, `kusum_rules` | `meta`, `hydraulic_constants`, `reuse_rules`, `required_bom_rules`, `catalog_prices[]`, `pmksy_rates`, `pmksy_normative_costs`, `kusum_rules` |
| `i18n.json` | `i18n/en.json`, `i18n/hi.json`, `copilot_faq` | `en{}`, `hi{}`, `copilot_faq{en[], hi[]}` |

Together these hold all 16 rows of §8.

Data rules:

- Every file carries `meta.as_of` (ISO date) and `meta.source_note`, as §8 requires.
- Lookups inside `et0_climatology`, `district_soil_baseline` and `kvk` are keyed by `district_code` or `state_code`. Each has a `STATE_<state_code>` fallback entry, which satisfies `SOIL_BASELINE_NOT_FOUND` and R3.
- `crop_catalog[]` rows keep every §8.1 field and add two seed fields (R4):

| crop_id | row_spacing_m | sprinkler_grid_m |
|---|---|---|
| onion | 0.8 | 12 |
| wheat | 0.6 | 12 |
| tomato | 1.2 | 12 |
| chilli | 1.0 | 12 |
| maize | 0.75 | 12 |

- `catalog_prices[]` rows are `sku_id, name_en, name_hi, unit, unit_price_inr, pack_size, pmksy_eligible, bis_required, bis_standard_ref` (§8 fields plus `pack_size`).
- The backend loads the four files once into an immutable `DataBundle` that also exposes `data_version`, the SHA-256 of the four files. `GET /v1/health` returns it.
- The PWA precaches the same four files (§3.1).

---

## 2. Backend

### 2.1 Module responsibilities

| Module | Responsibility |
|---|---|
| `main.py` | App factory. Wires `GateLockMiddleware`, CORS (locked to `ALLOWED_ORIGIN`), error handlers, routers, startup (`DataBundle`, `PgStore.connect`). |
| `errors.py` | `KhetError(status, code, message_en, message_hi, field=None, retryable=False, details=None)` and `error_response()`. Output is the §4 error envelope. |
| `deps.py` | `Ctx` dependency. It reads `X-Device-Id`, `X-Session-Id` and `X-Client-Updated-At`, and provides `store`, `data` and `clock`. |
| `clock.py` | `Clock.now()` in UTC and `today_ist()`. `KHET_TODAY` freezes the date so the §7 golden values (DAS 20, 17 and so on) stay reproducible. |
| `engine/*` | Pure functions that implement §6.x.2 and §6.6.1 to §6.6.5. Signature `(request, session, data, clock) -> EngineResult`. Only `weather.py` performs I/O. |
| `gates/*` | `input_hash`, cascade, lock middleware and gate submit (§2.3). |
| `copilot/*` | Summary builder, numeric firewall, LLM client, templated fallback (§4.3). |

### 2.2 The 12 endpoints (§10)

| # | Endpoint | Router and engine entry | Lock (gates that must be `passed`) | Session write and gate effect |
|---|---|---|---|---|
| 1 | `GET /v1/health` | `health.py` | none | none. Returns `data_version`. |
| 2 | `GET /v1/presets/{preset_id}` | `presets.py` reads `KHET_PRESET_DIR`. Unknown id returns 404 `PRESET_NOT_FOUND`. | none | none |
| 3 | `POST /v1/plot/analyze` | `stage_factory` → `engine.geo`, `engine.crop`, `engine.weather` | none (creates the session) | writes `plot`, `crop`, `weather`. G1 becomes `awaiting_hitl` or `rejected`. |
| 4 | `POST /v1/kvk/nearest` | `stage_factory` → `engine.kvk` | G1 | writes `kvk` and `soil.sampling_plan` |
| 5 | `POST /v1/soil/classify` | `stage_factory` → `engine.soil` | G1 | writes `soil`. G2 becomes `awaiting_hitl` or `rejected`. |
| 6 | `POST /v1/audit/retrofit` | `stage_factory` → `engine.audit` | G1–G2 | writes `resources`. G3 effect. |
| 7 | `POST /v1/hydraulics/check` | `stage_factory` → `engine.hydraulics` | G1–G3 | writes `hydraulics`. G4 effect. |
| 8 | `POST /v1/subsidy/match` | `stage_factory` → `engine.subsidy` (calls `bom.compile_delta_bom`, the same function as Stage 6) | G1–G4 | writes `subsidy`. G5 effect. |
| 9 | `POST /v1/plan/compile` | `plan.py` → `engine.zones`, `engine.bom`, `engine.schedule`, `engine.cards` | G1–G5 | writes `plan`. G6 effect. |
| 10 | `POST /v1/simulator/profile` | `simulator.py` → `engine.simulator` | G1–G5 | writes `plan.simulator_profile` |
| 11 | `POST /v1/copilot/ask` | `copilot.py` | none. Returns 409 `COPILOT_NO_VERIFIED_SUMMARY` until a plan is compiled. | none. Rate-limited. |
| 12 | `POST /v1/gates/{gate_id}/submit` | `gates.py` → `gates.submit` | G(n−1) | sets the gate to `passed` or leaves it unchanged |

All endpoints use the §4 error envelope. Stage responses use the R5 envelope. The `stage_updated_at` and `gates` keys let the client reconcile without an extra GET (§3.3).

### 2.3 Gate engine: `input_hash`, cascade, 409 locks

#### 2.3.1 `gates/hashing.py`

The hash input groups implement the §2.2 table. G6 hashes the five upstream hashes plus the phasing and option choices.

```python
from __future__ import annotations

import hashlib
import json
from typing import Any

COORD_DP = 6   # §0 rounding: coordinates
FLOAT_DP = 4   # §0 rounding: hydraulics and everything else

STAGE_INPUT_PATHS: dict[int, tuple[str, ...]] = {
    1: ("plot.polygon", "crop.crop_id", "crop.sowing_date"),
    2: ("soil.mode", "soil.n_kg_ha", "soil.p_kg_ha", "soil.k_kg_ha",
        "soil.ph", "soil.ec_ds_m", "soil.oc_pct", "soil.district_code"),
    3: ("resources.budget_inr", "resources.has_spare_android",
        "resources.spare_android", "resources.inventory"),
    4: ("hydraulics.water_source", "hydraulics.pump_hp", "hydraulics.planned_pump_hp",
        "hydraulics.pipe_diameter_mm", "hydraulics.pipe_material", "hydraulics.distance_m",
        "hydraulics.power_source", "hydraulics.power_hours_per_day",
        "hydraulics.container_capacity_l", "hydraulics.bucket_runs_l",
        "hydraulics.irrigation_method", "hydraulics.deficit_resolution"),
    5: ("subsidy.total_landholding_ha", "subsidy.dealer_quote_inr", "subsidy.subsidy_pursued",
        "subsidy.docs_ready", "subsidy.bis_marks_verified"),
    6: ("plan.phase_zone_ids", "plan.upsize_mainline"),
}


def _dig(obj: dict, dotted: str) -> Any:
    cur: Any = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _norm(v: Any, in_coords: bool = False) -> Any:
    if v is None or isinstance(v, (bool, str)):
        return v
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        r = round(v, COORD_DP if in_coords else FLOAT_DP)
        if r == 0:
            return 0
        return int(r) if r.is_integer() else r
    if isinstance(v, (list, tuple)):
        return [_norm(i, in_coords) for i in v]
    if isinstance(v, dict):
        return {str(k): _norm(x, in_coords or k == "coordinates") for k, x in sorted(v.items())}
    raise TypeError(f"unhashable type {type(v).__name__}")


def canonical_json(obj: Any) -> str:
    return json.dumps(_norm(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_of(obj: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def gate_hash(session: dict, stage: int) -> str:
    """Server-side input_hash for gate G<stage> (§2.2 groups). Pure and deterministic."""
    group = {p: _dig(session, p) for p in STAGE_INPUT_PATHS[stage]}
    if stage == 6:
        group["upstream"] = [session["gates"][f"G{k}"].get("input_hash") for k in range(1, 6)]
    return sha256_of(group)
```

Rules:

- The client never computes `input_hash`. It echoes the value returned by the server.
- Floats that are whole numbers hash as integers, so `63.0` and `63` give the same hash.
- Hashes are stable under key order and float noise below the documented precision.

#### 2.3.2 `gates/cascade.py`

```python
from __future__ import annotations

CASCADE: dict[int, tuple[int, ...]] = {   # §2.2 table, verbatim as data
    1: (4, 5, 6),
    2: (6,),
    3: (4, 5, 6),
    4: (5, 6),
    5: (6,),
    6: (),
}
CENTROID_MOVE_KM = 5.0   # §2.2: G1 also invalidates G2 if the centroid moves more than 5 km


def downstream(stage: int, centroid_moved_km: float = 0.0) -> list[int]:
    out = set(CASCADE[stage])
    if stage == 1 and centroid_moved_km > CENTROID_MOVE_KM:
        out.add(2)
    return sorted(out)


def normalize_locks(gates: dict[str, dict]) -> None:
    """locked <-> active follows the previous gate; data is never dropped."""
    upstream_ok = True
    for k in range(1, 7):
        g = gates[f"G{k}"]
        if not upstream_ok and g["status"] in ("active", "awaiting_hitl"):
            g["status"] = "locked"
        elif upstream_ok and g["status"] == "locked":
            g["status"] = "active"
        upstream_ok = upstream_ok and g["status"] == "passed"


def apply_stage_result(
    gates: dict[str, dict],
    stage: int,
    new_hash: str,
    ok: bool,
    reject_code: str | None = None,
    centroid_moved_km: float = 0.0,
) -> None:
    own = gates[f"G{stage}"]
    changed = own.get("input_hash") != new_hash
    was = own["status"]
    own["input_hash"] = new_hash
    if not ok:
        own.update(status="rejected", rejected_reason=reject_code, verified_at=None)
    elif changed:
        own.update(status="awaiting_hitl", rejected_reason=None, verified_at=None, checks={}, evidence={})
    elif was in ("active", "rejected", "invalidated"):
        # unchanged inputs: invalidated keeps its checks, so "still correct" is one tap (§2.2)
        own.update(status="awaiting_hitl", rejected_reason=None, verified_at=None)
    if changed or not ok:
        for k in downstream(stage, centroid_moved_km):
            g = gates[f"G{k}"]
            if g["status"] == "passed":
                g["status"] = "invalidated"
    normalize_locks(gates)
```

#### 2.3.3 `gates/guard.py`: the 409 lock middleware

A lock is enforced twice:

1. Cheaply here, before any body parsing.
2. Again inside the row-locked transaction (`SessionTx.assert_unlocked`), which closes the race with a concurrent cascade.

```python
from __future__ import annotations

import re

from starlette.middleware.base import BaseHTTPMiddleware

from app.errors import error_response

PATH_STAGE = {
    "/v1/kvk/nearest": 2, "/v1/soil/classify": 2, "/v1/audit/retrofit": 3,
    "/v1/hydraulics/check": 4, "/v1/subsidy/match": 5,
    "/v1/plan/compile": 6, "/v1/simulator/profile": 6,
}
GATE_SUBMIT = re.compile(r"^/v1/gates/G([1-6])/submit$")


class GateLockMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        path = request.url.path
        stage = PATH_STAGE.get(path)
        if stage is None and (m := GATE_SUBMIT.match(path)):
            stage = int(m.group(1))
        if stage is None or stage == 1:
            return await call_next(request)

        device_id = request.headers.get("x-device-id")
        session_id = request.headers.get("x-session-id")
        if not device_id or not session_id:
            return error_response(
                400, "SESSION_HEADERS_MISSING",
                "X-Device-Id and X-Session-Id headers are required.",
                "X-Device-Id और X-Session-Id हेडर ज़रूरी हैं।",
                field="headers",
            )
        gates = await request.app.state.store.read_gate_statuses(device_id, session_id) or {}
        for k in range(1, stage):
            if gates.get(f"G{k}", "locked") != "passed":
                code = "PLAN_UPSTREAM_INVALIDATED" if stage == 6 else "GATE_UPSTREAM_LOCKED"
                return error_response(
                    409, code,
                    f"Gate G{k} must be passed before this step.",
                    f"इस चरण से पहले G{k} की पुष्टि ज़रूरी है।",
                    field=f"gates.G{k}",
                )
        return await call_next(request)
```

#### 2.3.4 Stage route factory (`routers/stage_factory.py`)

One factory builds routes 3 to 8. Each engine returns an `EngineResult`.

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Awaitable, Callable

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.deps import Ctx, get_ctx
from app.engine import audit, geo, hydraulics, kvk, soil, subsidy
from app.gates.cascade import apply_stage_result
from app.gates.hashing import gate_hash
from app.models.envelope import build_envelope
from app.models import stage1, stage2, stage3, stage4, stage5


@dataclass
class EngineResult:
    sections: dict[str, dict]            # e.g. {"plot": {...}, "crop": {...}, "weather": {...}}
    validation_ok: bool = True           # False = domain block, persisted as gate "rejected" (R10)
    reject_code: str | None = None
    centroid_moved_km: float = 0.0


@dataclass(frozen=True)
class StageSpec:
    path: str
    stage: int
    request: type[BaseModel]             # exposes .session_patch() -> {section: partial_dict}
    engine: Callable[..., Awaitable[EngineResult]]
    creates_session: bool = False
    gated: bool = True                   # False for kvk/nearest, which does not move G2


STAGE_SPECS = [
    StageSpec("/plot/analyze",       1, stage1.PlotAnalyzeRequest,     geo.analyze_plot,         creates_session=True),
    StageSpec("/kvk/nearest",        2, stage2.KvkNearestRequest,      kvk.nearest,              gated=False),
    StageSpec("/soil/classify",      2, stage2.SoilClassifyRequest,    soil.classify),
    StageSpec("/audit/retrofit",     3, stage3.AuditRetrofitRequest,   audit.retrofit),
    StageSpec("/hydraulics/check",   4, stage4.HydraulicsRequest,      hydraulics.check),
    StageSpec("/subsidy/match",      5, stage5.SubsidyMatchRequest,    subsidy.match),
]

router = APIRouter(prefix="/v1")


def _register(spec: StageSpec) -> None:
    async def handler(req: spec.request, ctx: Ctx = Depends(get_ctx)):  # type: ignore[valid-type]
        async with ctx.store.locked(
            ctx.device_id, ctx.session_id,
            create=spec.creates_session,
            locale=getattr(req, "locale", "en"),
            preset_id=getattr(req, "preset_id", None),
        ) as tx:
            tx.assert_unlocked(spec.stage)
            tx.assert_not_stale(spec.stage, ctx.client_updated_at)
            tx.merge(req.session_patch())
            result = await spec.engine(req, tx.session, ctx.data, ctx.clock)
            tx.merge(result.sections)
            if spec.gated:
                apply_stage_result(
                    tx.session["gates"], spec.stage, gate_hash(tx.session, spec.stage),
                    result.validation_ok, result.reject_code, result.centroid_moved_km,
                )
            tx.touch(spec.stage, ctx.clock.now_iso())
        return build_envelope(tx, result.sections)

    router.add_api_route(spec.path, handler, methods=["POST"], name=spec.path.strip("/").replace("/", "_"))


for _spec in STAGE_SPECS:
    _register(_spec)
```

Behaviour of the transaction helper (`SessionTx`, in `db.py`):

```python
STAGE_SECTIONS = {1: ("plot", "crop", "weather"), 2: ("kvk", "soil"), 3: ("resources",),
                  4: ("hydraulics",), 5: ("subsidy",), 6: ("plan",)}


@dataclass
class SessionTx:
    session: dict
    stage_updated_at: dict[str, str]

    def assert_unlocked(self, stage: int) -> None:
        for k in range(1, stage):
            if self.session["gates"][f"G{k}"]["status"] != "passed":
                raise KhetError(
                    409, "PLAN_UPSTREAM_INVALIDATED" if stage == 6 else "GATE_UPSTREAM_LOCKED",
                    f"Gate G{k} must be passed first.", f"पहले G{k} की पुष्टि करें।", field=f"gates.G{k}")

    def assert_not_stale(self, stage: int, client_updated_at: str | None) -> None:
        server = self.stage_updated_at.get(str(stage))
        if client_updated_at and server and client_updated_at < server:   # ISO-UTC strings sort lexically
            raise KhetError(
                409, "SYNC_STALE_WRITE", "A newer version of this stage exists on the server.",
                "इस चरण का नया संस्करण सर्वर पर मौजूद है।",
                details={"server_updated_at": server,
                         "sections": {n: self.session.get(n, {}) for n in STAGE_SECTIONS[stage]}})

    def merge(self, patch: dict[str, dict]) -> None:
        for name, part in patch.items():
            self.session.setdefault(name, {}).update(part)

    def touch(self, stage: int, now_iso: str) -> None:
        self.stage_updated_at[str(stage)] = now_iso
        self.session["updated_at"] = now_iso
```

Stage 6 (`plan.py`) follows the same lifecycle with `engine.zones`, `engine.bom`, `engine.schedule` and `engine.cards`. It sets `plan.status = "compiled"` and G6 to `awaiting_hitl`.

Stage endpoints are idempotent by construction. Replaying the same inputs produces the same outputs and the same `input_hash`. No idempotency-key table is needed.

#### 2.3.5 Gate submit (`gates/submit.py`)

Submit algorithm for `POST /v1/gates/{gate_id}/submit`, with body `{input_hash, checks, evidence, verification_mode, reconfirm}`:

1. The middleware has already enforced G(n−1) = `passed`.
2. Under row lock, require status ∈ {`awaiting_hitl`, `invalidated`}. Otherwise return 409 `GATE_NOT_AWAITING`.
3. Require `body.input_hash == gate_hash(session, n)`. Otherwise return 409 `GATE_STALE_INPUT`.
4. If `reconfirm` and the status is `invalidated`, re-run the stage engine from the stored inputs and call `apply_stage_result`. The previous `checks` are reused (the "one-tap still correct" path).
5. Every key from `required_checks(n, session)` must be `true`. Otherwise return 422 `GATE_CHECKS_INCOMPLETE` and list the missing keys.
6. Re-run the deterministic criteria for that stage (§6.x.4). A failure sets the gate to `rejected` with the stage's code.
7. Resolve `verification_mode`: `preset_attested` is accepted only if `session.preset_id` is set and is a known preset. G1 is `on_site` only if `evidence.device_fix` is within 150 m of the centroid with `accuracy_m ≤ 50`; otherwise `remote_attested`, and `plan.confidence = "reduced"` is set. G6 requires `electrician_signed`.
8. Evidence must be ≤ 1 KB and contain no photo or base64 keys.
9. Set `passed` and `verified_at`, call `normalize_locks`, and on G6 set `plan.status = "commissioned"`.

```python
def required_checks(n: int, s: dict) -> list[str]:
    inv = (s.get("resources") or {}).get("inventory") or {}
    res = s.get("resources") or {}
    sub = s.get("subsidy") or {}
    if n == 1:
        return ["boundary_matches_field", "crop_and_sowing_confirmed", "area_reasonable_confirmed"]
    if n == 2:
        base = ["kvk_reviewed", "sampling_guide_understood"]
        return base + (["soil_values_copied_from_card"] if s["soil"]["mode"] == "shc_card"
                       else ["provisional_acknowledged"])
    if n == 3:
        out = ["inventory_physically_seen"]
        if (inv.get("pump") or {}).get("present"):
            out.append("pump_nameplate_read")
        if (inv.get("mainline") or {}).get("present"):
            out.append("pipe_measured")
        if res.get("has_spare_android"):
            out.append("spare_phone_tested")
        return out
    if n == 4:
        return ["bucket_test_physically_done", "pipe_measurements_confirmed", "power_hours_confirmed"]
    if n == 5:
        if not sub.get("subsidy_pursued"):
            return []        # informational mode; evidence carries scheme_mode (§6.5.4 #6)
        return ["dealer_quote_obtained", "bis_marks_verified", "net_payable_accepted"]
    return ["handover_cards_shared", "earthing_verified",
            "ct_sensor_and_relay_installed", "live_cutoff_test_done"]
```

For G6, `evidence.dry_run_fault_test_passed` must also be `true`. It comes from the simulator (§4.2) and the server re-checks it.

### 2.4 Delta BOM geometry (the math missing from §6.6.2)

#### 2.4.1 Definitions

Notation: `design_area_ha = round(planned_area_ha, 2)` (half-up). Zone `z` has nominal area `A_z = design_area_ha × 10000 / zone_count`, in m².

| Quantity | Rule |
|---|---|
| Drip lateral, per zone | `lateral_length_m_z = A_z / row_spacing_m` |
| Sprinkler lateral, per zone | `lateral_length_m_z = A_z / sprinkler_grid_m` |
| Sprinkler heads, per zone | `ceil(A_z / sprinkler_grid_m²)` |
| Submain length, per zone | `submain_length_m_z = max(5, 5 × floor(axis_extent_m_z / 5 + 0.5))`. `axis_extent_m_z` is the zone's width along the plot's longest axis, from the splitter (§4.1). |
| Submain diameter | Smallest catalog diameter whose velocity at `q_lph / 2` is ≤ 1.5 m/s, using `pipe_inner_mm` from `hydraulic_constants`. The submain is centre-fed, so each half carries half the flow. |
| Valve, per zone | One valve. The SKU comes from `valve_by_flow` using `q_lph` (≤ 20,000 → `VLV-SOL-2`, otherwise `VLV-SOL-3`). |
| Filter (drip only) | One filter. The SKU comes from `filter_by_flow` using the same breakpoints. |
| Fittings lot | `ceil(design_area_ha / coverage_ha)` lots. Drip coverage is 1.5 ha and sprinkler coverage is 5.0 ha (seed). |
| Mainline | One segment of `hydraulics.distance_m` at the required diameter. The required diameter is `recommended_pipe_diameter_mm` when `friction_class = high` or `plan.upsize_mainline = true` (the HYD_FRICTION_MARGINAL opt-in), else `pipe_diameter_mm`. |
| Merge and delta | Merge per-zone lines by `sku_id`, subtract `reused_qty`, then apply pack rounding to the delta: `delta_qty = ceil_to_pack(max(0, required_qty − reused_qty), pack_size)`. Lines with `delta_qty = 0` leave the Delta BOM and are listed in `reused_items`. |

Worked example, Preset A (1.50 ha, 0.8 m rows):

```text
design_area_ha = 1.50 → 15,000 m²; zone_count = 3 → A_z = 5,000 m²
lateral = 3 × (5,000 / 0.8) = 3 × 6,250 = 18,750 m  → pack 50 → 18,750 m   (§6.6.2 golden)
```

#### 2.4.2 Required-BOM rules data (`catalog_and_rules.json → required_bom_rules`)

```json
{
  "version": "1.0.0",
  "design_area_decimals": 2,
  "submain_step_m": 5,
  "submain_velocity_limit_m_s": 1.5,
  "submain_family": "PVC-SUB",
  "mainline_family": "PVC-MAIN",
  "valve_by_flow":  [{"max_q_lph": 20000, "sku_id": "VLV-SOL-2"},  {"max_q_lph": null, "sku_id": "VLV-SOL-3"}],
  "filter_by_flow": [{"max_q_lph": 20000, "sku_id": "FLT-DISC-2"}, {"max_q_lph": null, "sku_id": "FLT-DISC-3"}],
  "methods": {
    "drip": {
      "lateral": {"sku_id": "DRP-LAT-16-1P6", "spacing_field": "row_spacing_m"},
      "head": null,
      "filter": true,
      "fittings": {"sku_id": "FIT-DRIP-LOT", "coverage_ha": 1.5}
    },
    "sprinkler": {
      "lateral": {"sku_id": "SPR-LAT-HDPE-40", "spacing_field": "sprinkler_grid_m"},
      "head": {"sku_id": "SPR-HEAD-12", "spacing_field": "sprinkler_grid_m"},
      "filter": false,
      "fittings": {"sku_id": "FIT-SPR-LOT", "coverage_ha": 5.0}
    }
  },
  "shared": ["CTL-ESP32-KIT", "ENC-CABLE-LOT"],
  "optional": [{"sku_id": "GW-ANDROID-KIT", "when": "not_gateway_qualified"}],
  "adapter_sku_gi": "ADP-GI-ADAPTER",
  "starter_sku_by_pump_type": {"electric_3phase": "STR-DOL-3PH", "electric_1phase": "STR-1PH"},
  "pump_price_inr_per_hp": {"electric_3phase": 9000, "electric_1phase": 8000, "diesel": 12000, "solar": 25000},
  "storage_sku": "TNK-STOR-1000L"
}
```

The seed catalog rows needed to reproduce the §7 golden totals are below. Other sizes follow the same pattern.

| sku_id | unit | unit_price_inr | pack_size | pmksy_eligible |
|---|---|---|---|---|
| DRP-LAT-16-1P6 | m | 4 | 50 | yes |
| SPR-LAT-HDPE-40 | m | 8 | 10 | yes |
| SPR-HEAD-12 | pcs | 100 | 1 | yes |
| PVC-SUB-32 / 40 / 50 / 63 / 75 / 90 / 110 | m | 55 / 70 / 95 / 120 / 140 / 185 / 260 | 6 | yes |
| PVC-MAIN-{32…110} | m | same prices as PVC-SUB | 6 | yes |
| FLT-DISC-2 / FLT-DISC-3 | pcs | 6,500 / 9,800 | 1 | yes |
| FIT-DRIP-LOT | lot | 16,750 | 1 | yes |
| FIT-SPR-LOT | lot | 12,480 | 1 | yes |
| VLV-SOL-2 / VLV-SOL-3 | pcs | 2,100 / 3,800 | 1 | no |
| CTL-ESP32-KIT | pcs | 4,800 | 1 | no |
| ENC-CABLE-LOT | lot | 3,200 | 1 | no |
| GW-ANDROID-KIT | pcs | 2,500 | 1 | no (optional, R1) |
| ADP-GI-ADAPTER | pcs | 450 | 1 | no |
| STR-DOL-3PH / STR-1PH | pcs | 3,200 / 2,800 | 1 | no |
| TNK-STOR-1000L | L | 9 | 1000 | no |

Check against File 01:

- Preset A: `75,000 + 6,500 + 14,250 + 16,750 + 4,800 + 6,300 + 3,200 = 1,26,800` (§6.6.2).
- Preset B, eligible lines: `22,400 + 28,560 + 21,360 + 12,480 = 84,800`. Gross is `84,800 + 7,600 + 4,800 + 3,200 = 1,00,400` (§7.2).

#### 2.4.3 `engine/bom.py`

```python
from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP


@dataclass(frozen=True)
class ZoneGeom:
    zone_id: str
    area_m2: float          # nominal: design_area_ha * 10000 / zone_count
    axis_extent_m: float    # from engine.zones.Strip.axis_extent_m


def design_area_ha(planned_area_ha: float) -> float:
    return float(Decimal(repr(planned_area_ha)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def ceil_to_pack(qty: float, pack: float) -> float:
    q = Decimal(repr(round(qty, 4)))
    p = Decimal(repr(float(pack)))
    return float((q / p).to_integral_value(rounding=ROUND_CEILING) * p)


def lateral_length_m(zone_area_m2: float, spacing_m: float) -> float:
    return float(round(Decimal(repr(zone_area_m2)) / Decimal(repr(spacing_m)), 4))


def sprinkler_count(zone_area_m2: float, grid_m: float) -> int:
    return math.ceil(round(zone_area_m2 / (grid_m * grid_m), 4))


def submain_length_m(axis_extent_m: float) -> int:
    return max(5, 5 * int(axis_extent_m / 5 + 0.5))


def submain_diameter_mm(q_lph: float, inner_mm: dict[int, float], sizes: list[int], limit_m_s: float) -> int:
    half_m3_s = q_lph / 2 / 1000 / 3600
    for d in sorted(sizes):
        area = math.pi * (inner_mm[d] / 1000) ** 2 / 4
        if half_m3_s / area <= limit_m_s:
            return d
    return max(sizes)


def _pick(table: list[dict], q_lph: float) -> str:
    for row in table:
        if row["max_q_lph"] is None or q_lph <= row["max_q_lph"]:
            return row["sku_id"]
    return table[-1]["sku_id"]


class _Lines(dict):
    def add(self, sku: str, qty: float, *, zone_id: str | None = None,
            reused: float = 0.0, status: str = "absent") -> None:
        ln = self.setdefault(sku, {"sku_id": sku, "required_qty": 0.0, "reused_qty": 0.0,
                                   "reuse_status": "absent", "zone_ids": []})
        ln["required_qty"] = round(ln["required_qty"] + qty, 4)
        ln["reused_qty"] = round(ln["reused_qty"] + reused, 4)
        if status != "absent":
            ln["reuse_status"] = status
        if zone_id and zone_id not in ln["zone_ids"]:
            ln["zone_ids"].append(zone_id)


def _num(x: float) -> float | int:
    return int(x) if float(x).is_integer() else x


def compile_delta_bom(session: dict, strips: list, crop_row: dict, rules: dict,
                      catalog: dict[str, dict], inner_mm: dict[int, float]) -> dict:
    hyd, res, plan = session["hydraulics"], session["resources"], session.get("plan") or {}
    inv = res["inventory"]
    method = hyd["irrigation_method"]
    mrule = rules["methods"][method]
    q = hyd["q_lph"]
    design_ha = design_area_ha(hyd["planned_area_ha"])
    zone_count = hyd["zone_count"]
    phase = set(plan.get("phase_zone_ids") or [])
    zones = [ZoneGeom(f"Z{s.zone_index}", design_ha * 10000 / zone_count, s.axis_extent_m)
             for s in strips if not phase or f"Z{s.zone_index}" in phase]

    sub_sizes = sorted(int(k.rsplit("-", 1)[1]) for k in catalog if k.startswith(rules["submain_family"] + "-"))
    sub_d = submain_diameter_mm(q, inner_mm, sub_sizes, rules["submain_velocity_limit_m_s"])
    valve_sku = _pick(rules["valve_by_flow"], q)
    spacing = crop_row[mrule["lateral"]["spacing_field"]]
    lines = _Lines()

    for z in zones:
        lines.add(mrule["lateral"]["sku_id"], lateral_length_m(z.area_m2, spacing), zone_id=z.zone_id)
        if mrule["head"]:
            lines.add(mrule["head"]["sku_id"], sprinkler_count(z.area_m2, crop_row[mrule["head"]["spacing_field"]]),
                      zone_id=z.zone_id)
        lines.add(f"{rules['submain_family']}-{sub_d}", submain_length_m(z.axis_extent_m), zone_id=z.zone_id)
        lines.add(valve_sku, 1, zone_id=z.zone_id)

    # Reuse of existing drip laterals (compat: same method, hectares declared in Stage 3)
    if method == "drip" and inv.get("existing_drip_ha", 0) > 0:
        sku = mrule["lateral"]["sku_id"]
        lines[sku]["reused_qty"] = min(lines[sku]["required_qty"], inv["existing_drip_ha"] * 10000 / spacing)
        lines[sku]["reuse_status"] = "reuse_as_is"

    # Shared items, each counted once
    if mrule["filter"]:
        f_present = bool((inv.get("filter") or {}).get("present"))
        lines.add(_pick(rules["filter_by_flow"], q), 1, reused=1 if f_present else 0,
                  status="reuse_as_is" if f_present else "absent")
    fit = mrule["fittings"]
    lines.add(fit["sku_id"], math.ceil(round(design_ha / fit["coverage_ha"], 4)))
    for sku in rules["shared"]:
        lines.add(sku, 1)

    # Mainline: reused only if present and not narrower than required
    friction_high = hyd.get("friction_class") == "high"
    req_d = hyd["recommended_pipe_diameter_mm"] if (friction_high or plan.get("upsize_mainline")) else hyd["pipe_diameter_mm"]
    main = inv.get("mainline") or {}
    main_sku = f"{rules['mainline_family']}-{req_d}"
    if main.get("present") and main["diameter_mm"] >= req_d:
        gi = main.get("material") == "gi"
        lines.add(main_sku, hyd["distance_m"], reused=min(hyd["distance_m"], main["length_m"]),
                  status="reuse_with_adapter" if gi else "reuse_as_is")
        if gi:
            lines.add(rules["adapter_sku_gi"], 2)
    else:
        lines.add(main_sku, hyd["distance_m"], status="replace" if main.get("present") else "absent")

    # Pump and starter
    pump = inv.get("pump") or {}
    if not pump.get("present"):
        hp = hyd.get("planned_pump_hp") or hyd["pump_hp"]
        ptype = hyd.get("planned_pump_type") or "electric_3phase"
        sku = f"PMP-{ptype}-{hp:g}HP"
        catalog.setdefault(sku, {"sku_id": sku, "name_en": f"Pump {hp:g} HP ({ptype})", "name_hi": f"पंप {hp:g} HP",
                                 "unit": "pcs", "unit_price_inr": int(rules["pump_price_inr_per_hp"][ptype] * hp),
                                 "pack_size": 1, "pmksy_eligible": False, "bis_required": False,
                                 "bis_standard_ref": None})
        lines.add(sku, 1)
    elif pump.get("pump_type") in rules["starter_sku_by_pump_type"] and pump.get("starter_type") in ("none", "unknown"):
        lines.add(rules["starter_sku_by_pump_type"][pump["pump_type"]], 1, status="replace")

    # Deficit resolution: storage (§6.4.2)
    if hyd.get("deficit_resolution") == "add_storage":
        lines.add(rules["storage_sku"], math.ceil(hyd["total_demand_l_day"] - hyd["daily_deliverable_l"]))

    delta, reused_items = [], []
    for sku, ln in lines.items():
        cat = catalog[sku]
        d = ceil_to_pack(max(0.0, ln["required_qty"] - ln["reused_qty"]), cat["pack_size"])
        if ln["reused_qty"] > 0:
            reused_items.append({"sku_id": sku, "name_en": cat["name_en"], "name_hi": cat["name_hi"],
                                 "reused_qty": _num(ln["reused_qty"]), "reuse_status": ln["reuse_status"]})
        if d <= 0:
            continue
        delta.append({
            "sku_id": sku, "name_en": cat["name_en"], "name_hi": cat["name_hi"], "unit": cat["unit"],
            "required_qty": _num(ln["required_qty"]), "reused_qty": _num(ln["reused_qty"]), "delta_qty": _num(d),
            "reuse_status": ln["reuse_status"], "unit_price_inr": cat["unit_price_inr"],
            "line_total_inr": int(round(d * cat["unit_price_inr"])),
            "pmksy_eligible": cat["pmksy_eligible"], "bis_required": cat["bis_required"],
            "bis_standard_ref": cat["bis_standard_ref"], "zone_ids": ln["zone_ids"],
        })

    optional = []
    if not res.get("gateway_qualified"):
        for o in rules["optional"]:
            c = catalog[o["sku_id"]]
            optional.append({"sku_id": o["sku_id"], "name_en": c["name_en"], "name_hi": c["name_hi"],
                             "unit_price_inr": c["unit_price_inr"], "counted_in_gross": False})
    return {"lines": delta, "reused_items": reused_items, "optional_lines": optional,
            "gross_inr": sum(l["line_total_inr"] for l in delta)}
```

#### 2.4.4 How it scales across the three presets

All three come from the same rules. Quantities are derived from §7 geometry.

| Quantity | A: Nashik (drip) | B: Karnal (sprinkler) | C: Jalna (drip) |
|---|---|---|---|
| `design_area_ha`, zones | 1.50, 3 × 5,000 m² | 3.20, 2 × 16,000 m² | 0.80, 4 × 2,000 m² |
| Longest axis, zone extent | 150 m, 49.97 m each | 200 m, 100.05 m each | 100 m, 25 m each |
| Lateral | 3 × 6,250 = **18,750 m** (spacing 0.8) | 2 × 1,333.33 = 2,666.67 → **2,670 m** (grid 12) | 4 × 1,666.67 = 6,666.67 → **6,700 m** (spacing 1.2) |
| Sprinkler heads | none | 2 × 112 = **224** | none |
| Submain (size, length) | PVC-SUB-50, 3 × 50 = **150 m** | PVC-SUB-75, 2 × 100 = 200 → **204 m** | PVC-SUB-32, 4 × 25 = 100 → **102 m** |
| Valves | 3 × VLV-SOL-2 | 2 × VLV-SOL-3 | 4 × VLV-SOL-2 |
| Filter | 1 × FLT-DISC-2 | none (sprinkler) | 1 × FLT-DISC-2 |
| Fittings lot | 1 × FIT-DRIP-LOT | 1 × FIT-SPR-LOT | 1 × FIT-DRIP-LOT |
| Gateway | reused (spare phone qualifies) | optional line (R1) | reused (spare phone qualifies) |
| Gross | **₹1,26,800** | **₹1,00,400** | no golden; computed from catalog seeds, shown with `price_basis = "catalog_estimate"` |

Submain diameter checks, using the `pipe_inner_mm` values in §6.4.2:

- A: 40 mm gives 1.52 m/s, which is over the limit, so 50 mm is chosen.
- B: 63 mm gives 1.89 m/s, so 75 mm is chosen.
- C: 32 mm gives 1.11 m/s, so 32 mm is chosen.

Preset C's fittings lot is a whole 1.5 ha lot because lots are sold whole. Pack and lot rounding is intentional and conservative.

### 2.5 Persistence: Supabase Postgres

#### 2.5.1 `backend/migrations/0001_init.sql`

Run with: `psql "$SUPABASE_ADMIN_DSN" -v khet_api_password="$KHET_API_PASSWORD" -f 0001_init.sql`

```sql
create table if not exists public.khet_sessions (
  session_id       uuid primary key,
  device_id        uuid not null,
  schema_version   text not null default '1.0.0',
  locale           text not null default 'en' check (locale in ('en', 'hi')),
  preset_id        text,
  session          jsonb not null check (pg_column_size(session) < 65536),
  stage_updated_at jsonb not null default '{}'::jsonb,
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now()
);
create index if not exists khet_sessions_device_updated_idx
  on public.khet_sessions (device_id, updated_at desc);

create table if not exists public.copilot_calls (
  id         bigserial primary key,
  session_id uuid not null,
  device_id  uuid not null,
  called_at  timestamptz not null default now()
);
create index if not exists copilot_calls_session_time_idx
  on public.copilot_calls (session_id, called_at desc);

-- Device token: the API sets app.device_id per transaction; direct PostgREST calls
-- supply the X-Device-Id request header, which Supabase exposes as request.headers.
create or replace function public.khet_request_device_id() returns text
language sql stable as $$
  select coalesce(
    nullif(current_setting('app.device_id', true), ''),
    (nullif(current_setting('request.headers', true), '')::json ->> 'x-device-id')
  )
$$;

alter table public.khet_sessions enable row level security;
alter table public.khet_sessions force  row level security;
alter table public.copilot_calls enable row level security;
alter table public.copilot_calls force  row level security;

drop policy if exists khet_sessions_owner on public.khet_sessions;
create policy khet_sessions_owner on public.khet_sessions for all
  using      (device_id::text = public.khet_request_device_id())
  with check (device_id::text = public.khet_request_device_id());

drop policy if exists copilot_calls_owner on public.copilot_calls;
create policy copilot_calls_owner on public.copilot_calls for all
  using      (device_id::text = public.khet_request_device_id())
  with check (device_id::text = public.khet_request_device_id());

-- Application role: not a superuser, no BYPASSRLS, so the policies above always apply.
select format('create role khet_api login password %L', :'khet_api_password')
where not exists (select 1 from pg_roles where rolname = 'khet_api') \gexec
alter role khet_api set statement_timeout = '5s';
grant usage on schema public to khet_api;
grant select, insert, update, delete on public.khet_sessions, public.copilot_calls to khet_api;
grant usage, select on sequence public.copilot_calls_id_seq to khet_api;
grant execute on function public.khet_request_device_id() to khet_api;
```

`SUPABASE_DB_URL` for the API uses role `khet_api` through the Supabase transaction pooler.

#### 2.5.2 `app/db.py`: async connection and stores

```python
from __future__ import annotations

import copy
import json
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import AsyncIterator, Protocol

import asyncpg

from app.errors import KhetError
from app.models.session import new_session


async def _init_conn(conn: asyncpg.Connection) -> None:
    await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")


class SessionStore(Protocol):
    async def read_gate_statuses(self, device_id: str, session_id: str) -> dict[str, str] | None: ...
    def locked(self, device_id: str, session_id: str, *, create: bool,
               locale: str = "en", preset_id: str | None = None): ...
    async def read_session(self, device_id: str, session_id: str) -> dict | None: ...
    async def copilot_hit(self, device_id: str, session_id: str, limit: int = 10) -> bool: ...


class PgStore:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self.pool = pool

    @classmethod
    async def connect(cls, dsn: str) -> "PgStore":
        # statement_cache_size=0: required by the Supabase transaction pooler (no prepared statements)
        pool = await asyncpg.create_pool(dsn=dsn, min_size=1, max_size=5, statement_cache_size=0,
                                         command_timeout=5.0, init=_init_conn)
        return cls(pool)

    async def _scoped(self, conn: asyncpg.Connection, device_id: str) -> None:
        await conn.execute("select set_config('app.device_id', $1, true)", device_id)

    async def read_gate_statuses(self, device_id, session_id):
        async with self.pool.acquire() as conn, conn.transaction():
            await self._scoped(conn, device_id)
            row = await conn.fetchrow("select session->'gates' as gates from khet_sessions where session_id = $1", session_id)
        return None if row is None else {k: v["status"] for k, v in row["gates"].items()}

    async def read_session(self, device_id, session_id):
        async with self.pool.acquire() as conn, conn.transaction():
            await self._scoped(conn, device_id)
            row = await conn.fetchrow("select session from khet_sessions where session_id = $1", session_id)
        return None if row is None else row["session"]

    @asynccontextmanager
    async def locked(self, device_id, session_id, *, create, locale="en", preset_id=None):
        from app.models.session import SessionTx
        async with self.pool.acquire() as conn:
            async with conn.transaction():       # an exception inside the with-block rolls everything back
                await self._scoped(conn, device_id)
                row = await conn.fetchrow(
                    "select session, stage_updated_at from khet_sessions where session_id = $1 for update", session_id)
                if row is None:
                    if not create:
                        raise KhetError(409, "GATE_UPSTREAM_LOCKED", "Start with Stage 1.", "पहले चरण 1 से शुरू करें।",
                                        field="gates.G1")
                    tx = SessionTx(new_session(device_id, session_id, locale, preset_id), {})
                else:
                    tx = SessionTx(row["session"], row["stage_updated_at"])
                yield tx
                await conn.execute(
                    """insert into khet_sessions (session_id, device_id, locale, preset_id, session, stage_updated_at)
                       values ($1, $2, $3, $4, $5, $6)
                       on conflict (session_id) do update
                         set session = excluded.session, stage_updated_at = excluded.stage_updated_at,
                             locale = excluded.locale, updated_at = now()""",
                    session_id, device_id, tx.session["locale"], tx.session.get("preset_id"),
                    tx.session, tx.stage_updated_at)

    async def copilot_hit(self, device_id, session_id, limit=10):
        async with self.pool.acquire() as conn, conn.transaction():
            await self._scoped(conn, device_id)
            n = await conn.fetchval(
                "select count(*) from copilot_calls where session_id = $1 and called_at > now() - interval '1 hour'",
                session_id)
            if n >= limit:
                return False
            await conn.execute("insert into copilot_calls (session_id, device_id) values ($1, $2)", session_id, device_id)
            return True


class MemoryStore:
    """Used by pytest and by local dev without Supabase. Same semantics, including rollback on error."""
    def __init__(self) -> None:
        self.rows: dict[str, tuple[str, dict, dict]] = {}
        self.calls: dict[str, list[float]] = {}

    async def read_gate_statuses(self, device_id, session_id):
        r = self.rows.get(session_id)
        return None if r is None or r[0] != device_id else {k: v["status"] for k, v in r[1]["gates"].items()}

    async def read_session(self, device_id, session_id):
        r = self.rows.get(session_id)
        return None if r is None or r[0] != device_id else copy.deepcopy(r[1])

    @asynccontextmanager
    async def locked(self, device_id, session_id, *, create, locale="en", preset_id=None):
        from app.models.session import SessionTx
        r = self.rows.get(session_id)
        if r is not None and r[0] != device_id:
            raise KhetError(403, "SESSION_FORBIDDEN", "Session belongs to another device.", "यह सत्र किसी और डिवाइस का है।")
        if r is None:
            if not create:
                raise KhetError(409, "GATE_UPSTREAM_LOCKED", "Start with Stage 1.", "पहले चरण 1 से शुरू करें।", field="gates.G1")
            tx = SessionTx(new_session(device_id, session_id, locale, preset_id), {})
        else:
            tx = SessionTx(copy.deepcopy(r[1]), dict(r[2]))
        yield tx
        self.rows[session_id] = (device_id, tx.session, tx.stage_updated_at)

    async def copilot_hit(self, device_id, session_id, limit=10):
        import time
        now = time.time()
        hits = [t for t in self.calls.get(session_id, []) if now - t < 3600]
        if len(hits) >= limit:
            return False
        self.calls[session_id] = hits + [now]
        return True
```

`new_session()` in `models/session.py` builds the §4 skeleton:

- Empty sections.
- `gates.G1.status = "active"`, `G2` to `G6` = `"locked"`.
- Each gate is `{gate_id, stage, status, verification_mode: null, checks: {}, evidence: {}, input_hash: null, verified_at: null, rejected_reason: null}` (R9).

### 2.6 The 18 golden tests (§11)

All tests live under `backend/tests/` unless the Runner column says otherwise. They share fixtures in `backend/tests/golden/`. The frontend reads the same JSON fixtures. Tolerances are exactly those in §11 and §7.

| Test | Runner and file | Fixture and method |
|---|---|---|
| T-A1 | pytest `test_geo.py` | Preset A polygon through `engine.geo.analyze_plot` |
| T-A2 | vitest `lib/preview/turf.test.ts` | Python-generated `area_nashik.json` compared with `@turf/area` |
| T-K1 | pytest `test_kvk.py` | A known city pair against a reference value stored in the fixture |
| T-K2 | pytest `test_kvk.py` | Preset A and B centroids; checks strict ascending order and the `kvk_id` tie-break on a crafted duplicate-distance fixture |
| T-S1 | pytest `test_soil.py` | Parametrised over every boundary value in §6.2.2 |
| T-H1 | pytest `test_hydraulics.py` | Bucket runs from the three presets |
| T-H2 | pytest `test_hydraulics.py` | Preset A through `POST /v1/hydraulics/check` |
| T-H3 | pytest `test_hydraulics.py` | Preset B, including the 110 mm recommendation |
| T-H4 | pytest `test_hydraulics.py` | Zone counts and minutes for A, B and C (deficit ≈ 32% for C) |
| T-B1 | pytest `test_bom.py` | Preset A through `compile_delta_bom`. Asserts exactly ₹1,26,800, no reused item in the Delta, and no duplicate `sku_id`. Also asserts parity with the Stage 5 preview gross, and Preset B at ₹1,00,400 (§2.4.4). |
| T-P1 | pytest `test_subsidy.py` | Preset A ₹61,875 and Preset B ₹38,160 (exact) |
| T-P2 | pytest `test_subsidy.py` | `golden/plot_6ha.json` gives `subsidy_area_ha = 5` |
| T-P3 | pytest `test_subsidy.py` | Preset B `eligible_hp_for_cfa = 7.5`; Preset C Component B |
| T-G1 | pytest `test_gate_cascade.py` | `MemoryStore` plus `TestClient`. Edits the polygon area through `/v1/plot/analyze` after all gates pass and asserts G4, G5 and G6 are `invalidated` while G2 and G3 stay `passed`. Also asserts a 409 `GATE_UPSTREAM_LOCKED` on `/v1/hydraulics/check` while G1 is not `passed`. |
| T-C1 | pytest `test_copilot_firewall.py` | A reply with an injected number returns the templated fallback (§4.3) |
| T-SIM1 | vitest `lib/sim/__tests__/engine.test.ts` and pytest `test_simulator.py` | The Python oracle writes `golden/sim_dry_run.json` and the TS reducer must trip at the same tick (§4.2) |
| T-NFR1 | Playwright `budgets.spec.ts` and `scripts/check-budget.mjs` | Initial JS gzip, payload sizes, 48 px targets |
| T-OFF1 | Playwright `offline.spec.ts` | Warm load, `context.setOffline(true)`, then check Stage 6 cards, schedule and simulator |

---

## 3. Offline-first on a ₹6,000 phone (2 GB RAM, 3G)

### 3.1 Serwist service worker

Caching policy:

| Resource | Strategy |
|---|---|
| App shell (Next build manifest), `/offline`, `/presets/*.json`, `/data/crops.json`, `/data/kvk_directory.json`, `/data/catalog_and_rules.json`, `/data/i18n.json` | **Precache** with per-file revision hashes |
| ESRI World Imagery tiles | **CacheFirst**, LRU `maxEntries: 60`, 30-day expiry, `purgeOnQuotaError` |
| `GET /v1/health`, `GET /v1/presets/*` | **NetworkFirst**, 3 s network timeout, cached fallback |
| `POST /v1/*` | **Network only**. On network failure the worker returns a synthetic 503 `OFFLINE_NO_RECOMPUTE` envelope, and the client falls back to the last session result and queues the call (§3.3). Cache API cannot store POST. |
| Navigations | Precached `/offline` as the document fallback |

`frontend/next.config.ts`:

```ts
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import withSerwistInit from "@serwist/next";

const dataFiles = ["crops", "kvk_directory", "catalog_and_rules", "i18n"].map((n) => `/data/${n}.json`);
const presetFiles = ["nashik_onion_1_5ha", "karnal_wheat_3_2ha", "jalna_tomato_0_8ha"].map((n) => `/presets/${n}.json`);
const rev = (p: string) => createHash("md5").update(readFileSync(`public${p}`)).digest("hex");

const withSerwist = withSerwistInit({
  swSrc: "src/app/sw.ts",
  swDest: "public/sw.js",
  disable: process.env.NODE_ENV === "development",
  additionalPrecacheEntries: [...dataFiles, ...presetFiles].map((url) => ({ url, revision: rev(url) })),
});

export default withSerwist({ reactStrictMode: true, poweredByHeader: false });
```

`frontend/src/app/sw.ts`:

```ts
import { CacheableResponsePlugin, CacheFirst, ExpirationPlugin, NetworkFirst, Serwist } from "serwist";
import type { PrecacheEntry, SerwistGlobalConfig } from "serwist";

declare global {
  interface WorkerGlobalScope extends SerwistGlobalConfig {
    __SW_MANIFEST: (PrecacheEntry | string)[] | undefined;
  }
}
declare const self: ServiceWorkerGlobalScope;

const ESRI_TILES = "server.arcgisonline.com";

async function apiPostHandler({ request }: { request: Request }): Promise<Response> {
  try {
    return await fetch(request.clone());
  } catch {
    const body = {
      error: {
        code: "OFFLINE_NO_RECOMPUTE",
        message_en: "You are offline. Showing your last verified result.",
        message_hi: "आप ऑफ़लाइन हैं। आखिरी सत्यापित नतीजा दिखाया जा रहा है।",
        field: null,
        retryable: true,
      },
    };
    return new Response(JSON.stringify(body), { status: 503, headers: { "Content-Type": "application/json" } });
  }
}

const serwist = new Serwist({
  precacheEntries: self.__SW_MANIFEST,
  skipWaiting: true,
  clientsClaim: true,
  navigationPreload: false,
  runtimeCaching: [
    {
      matcher: ({ url }) => url.hostname === ESRI_TILES && url.pathname.includes("/World_Imagery/"),
      handler: new CacheFirst({
        cacheName: "esri-tiles-v1",
        plugins: [
          new CacheableResponsePlugin({ statuses: [200] }),       // CORS requests (R11), never opaque
          new ExpirationPlugin({ maxEntries: 60, maxAgeSeconds: 30 * 24 * 3600, purgeOnQuotaError: true }),
        ],
      }),
    },
    {
      matcher: ({ url, request }) => request.method === "GET" && /\/v1\/(health|presets\/)/.test(url.pathname),
      handler: new NetworkFirst({ cacheName: "api-get-v1", networkTimeoutSeconds: 3 }),
    },
    {
      matcher: ({ url, request }) => request.method === "POST" && url.pathname.startsWith("/v1/"),
      method: "POST",
      handler: apiPostHandler,
    },
  ],
  fallbacks: {
    entries: [{ url: "/offline", matcher: ({ request }) => request.destination === "document" }],
  },
});

serwist.addEventListeners();
```

Leaflet requirement (R11), in `MapPlot`:

```ts
L.tileLayer(
  "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
  {
    crossOrigin: true, maxZoom: 19, keepBuffer: 1,
    attribution: "Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community",
  },
);
```

Map and turf are route-level lazy chunks (`next/dynamic`, `ssr: false`). The attribution control is always on (§3.2).

### 3.2 IndexedDB schema (`lib/db.ts`)

```ts
import { openDB, type DBSchema, type IDBPDatabase } from "idb";
import type { KhetSession } from "@/types/khet.generated";

export type StageKey = "1" | "2" | "3" | "4" | "5" | "6";

export interface LocalSessionRecord {
  session_id: string;                                   // keyPath
  session: KhetSession;                                 // canonical object, File 01 §4
  stage_updated_at: Partial<Record<StageKey, string>>;  // ISO-UTC, last local edit per stage
  server_stage_updated_at: Partial<Record<StageKey, string>>;  // last value returned by the server
  dirty_stages: StageKey[];                             // stages with unsynced edits or provisional offline passes
  updated_at: string;                                   // indexed
}

export interface SyncOp {
  op_id: string;                                        // keyPath, UUID
  session_id: string;
  stage: StageKey;
  endpoint: string;                                     // e.g. "/v1/hydraulics/check"
  body: unknown;                                        // the exact request JSON
  client_updated_at: string;                            // sent as X-Client-Updated-At
  attempts: number;
  last_error: string | null;
  created_at: string;                                   // indexed, FIFO order
}

export interface LocalPhoto {
  photo_id: string;                                     // keyPath
  session_id: string;                                   // indexed
  kind: "pump_nameplate" | "pipe_marking" | "spare_phone" | "bis_mark" | "other";
  blob: Blob;                                           // JPEG ≤ 1024 px, quality 0.7; never uploaded
  bytes: number;
  created_at: string;
}

interface KhetDB extends DBSchema {
  khet_sessions: { key: string; value: LocalSessionRecord; indexes: { by_updated_at: string } };
  sync_queue:    { key: string; value: SyncOp; indexes: { by_session: string; by_created_at: string } };
  local_photos:  { key: string; value: LocalPhoto; indexes: { by_session: string } };
}

export const KEEP_SESSIONS = 5;           // §9.2
export const MAX_PHOTOS_PER_SESSION = 12; // keeps the footprint well under the 5 MB in-memory rule (§9.1)

export function openKhetDb(): Promise<IDBPDatabase<KhetDB>> {
  return openDB<KhetDB>("khet_os", 1, {
    upgrade(db) {
      db.createObjectStore("khet_sessions", { keyPath: "session_id" }).createIndex("by_updated_at", "updated_at");
      const q = db.createObjectStore("sync_queue", { keyPath: "op_id" });
      q.createIndex("by_session", "session_id");
      q.createIndex("by_created_at", "created_at");
      db.createObjectStore("local_photos", { keyPath: "photo_id" }).createIndex("by_session", "session_id");
    },
  });
}

export async function pruneSessions(db: IDBPDatabase<KhetDB>): Promise<void> {
  const all = await db.getAllFromIndex("khet_sessions", "by_updated_at");
  for (const old of all.slice(0, Math.max(0, all.length - KEEP_SESSIONS))) {
    const tx = db.transaction(["khet_sessions", "sync_queue", "local_photos"], "readwrite");
    await tx.objectStore("khet_sessions").delete(old.session_id);
    for (const k of await tx.objectStore("sync_queue").index("by_session").getAllKeys(old.session_id))
      await tx.objectStore("sync_queue").delete(k);
    for (const k of await tx.objectStore("local_photos").index("by_session").getAllKeys(old.session_id))
      await tx.objectStore("local_photos").delete(k);
    await tx.done;
  }
}
```

### 3.3 Sync reconciliation (`updated_at` + `input_hash`)

Principles (R2):

- The server is authoritative and the only writer of `khet_sessions`.
- The browser is a cache with a write-ahead queue.
- A gate passed offline (G2, G3) is **provisional** locally. It sits in `dirty_stages` and is never trusted by the server. Replay re-runs the endpoints and the gate submit, and the server decides.

Per-stage rules, applied from each replay response (`gates`, `stage_updated_at`, `data`):

| Situation | Action |
|---|---|
| The server's `gates.Gn.input_hash` equals the hash echoed by the previous response for the same inputs | In sync. Drop the op. |
| Hashes differ and `client_updated_at` ≥ `server_stage_updated_at[n]` | **Client wins.** The server applies the op (last-write-wins). Store the returned gates and `stage_updated_at`. |
| Hashes differ and `client_updated_at` < `server_stage_updated_at[n]` | Server answers 409 `SYNC_STALE_WRITE` with its current sections in `details.sections`. **Server wins.** Overwrite the local sections, drop the op, and drop later queued ops for stage ≥ n whose inputs depended on it. |
| 409 `GATE_UPSTREAM_LOCKED` or `PLAN_UPSTREAM_INVALIDATED` during replay | Stop draining that session. Mark the local gate `invalidated`. Show a one-tap re-verify. |
| 422 or other 4xx | Keep the op with `last_error` and surface it. Never drop silently. |
| Network error or 5xx | Stop draining and retry on the next `online` event, with backoff of 2 s doubling to 60 s. |

```ts
// lib/sync.ts
import type { IDBPDatabase } from "idb";
import type { StageKey, SyncOp } from "./db";
import { postRaw, ApiError } from "./api";

export async function drainQueue(db: IDBPDatabase<any>, deviceId: string): Promise<"drained" | "paused"> {
  const ops: SyncOp[] = await db.getAllFromIndex("sync_queue", "by_created_at");
  const blocked = new Set<string>();
  for (const op of ops) {
    if (blocked.has(op.session_id)) continue;
    try {
      const res = await postRaw(op.endpoint, op.body, {
        deviceId, sessionId: op.session_id, clientUpdatedAt: op.client_updated_at,
      });
      await applyServerState(db, op, res.gates, res.stage_updated_at);
      await db.delete("sync_queue", op.op_id);
    } catch (e) {
      if (!(e instanceof ApiError)) return "paused";                       // network: stop, retry later
      if (e.code === "SYNC_STALE_WRITE") {
        await overwriteSections(db, op.session_id, e.details.sections);     // server wins
        await db.delete("sync_queue", op.op_id);
      } else if (e.code === "GATE_UPSTREAM_LOCKED" || e.code === "PLAN_UPSTREAM_INVALIDATED") {
        await markInvalidated(db, op.session_id, op.stage);
        blocked.add(op.session_id);
      } else if (e.status >= 500) {
        return "paused";
      } else {
        await db.put("sync_queue", { ...op, attempts: op.attempts + 1, last_error: e.code });
        blocked.add(op.session_id);
      }
    }
  }
  return "drained";
}

async function applyServerState(db: IDBPDatabase<any>, op: SyncOp, gates: any, stageUpdated: Record<string, string>) {
  const rec = await db.get("khet_sessions", op.session_id);
  if (!rec) return;
  rec.session.gates = mergeGateStatuses(rec.session.gates, gates);          // server statuses and hashes win
  rec.server_stage_updated_at = { ...rec.server_stage_updated_at, ...stageUpdated };
  rec.dirty_stages = rec.dirty_stages.filter((s: StageKey) => s !== op.stage);
  await db.put("khet_sessions", rec);
}

function mergeGateStatuses(local: any, server: any) {
  const out = { ...local };
  for (const k of Object.keys(server)) out[k] = { ...local[k], ...server[k] };
  return out;
}

async function overwriteSections(db: IDBPDatabase<any>, sessionId: string, sections: Record<string, unknown>) {
  const rec = await db.get("khet_sessions", sessionId);
  if (!rec) return;
  Object.assign(rec.session, sections);
  await db.put("khet_sessions", rec);
}

async function markInvalidated(db: IDBPDatabase<any>, sessionId: string, stage: StageKey) {
  const rec = await db.get("khet_sessions", sessionId);
  if (!rec) return;
  rec.session.gates[`G${stage}`].status = "invalidated";
  await db.put("khet_sessions", rec);
}
```

Triggers: the `online` event, `visibilitychange` to visible, and app start. The queue is FIFO per session, which preserves stage order.

### 3.4 Open-Meteo three-tier weather pipeline

| Tier | Where | Behaviour | `weather.source` |
|---|---|---|---|
| 0 | Server, in-process dict | A fresh (< 3 h) entry for `(round(lat,1), round(lng,1))` is returned immediately. | `cache` |
| 1 | Server → Open-Meteo | Live fetch with a hard 3 s timeout, using the URL in §6.1.2. The response must contain 7 non-null days of both variables. | `open_meteo` |
| 2 | Server, `crops.json → et0_climatology` | District monthly mean ET0 for the date, with 0 mm rain. If there is no district entry, use `STATE_<state_code>`. The UI shows the "Estimated weather" badge and the gate can still pass (`WEATHER_FETCH_FAILED`). | `climatology_fallback` |

Client mirror when the API itself is unreachable: reuse the last stored `weather` section, flagged `stale_on_device` in the UI. If none exists, compute a preview from `crops.json` through `lib/weather-fallback.ts`, labelled `preview` (§0).

```python
# engine/weather.py
from __future__ import annotations

import asyncio
import time
from datetime import date, timedelta

import httpx

CACHE_TTL_S = 3 * 3600
TIMEOUT_S = 3.0
_URL = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lng}"
        "&daily=precipitation_sum,et0_fao_evapotranspiration&forecast_days=7&timezone=Asia%2FKolkata")
_cache: dict[tuple[float, float], tuple[float, list[dict]]] = {}
_client = httpx.AsyncClient(timeout=httpx.Timeout(TIMEOUT_S), limits=httpx.Limits(max_connections=10))


def _key(lat: float, lng: float) -> tuple[float, float]:
    return (round(lat, 1), round(lng, 1))


async def _live(lat: float, lng: float) -> list[dict]:
    r = await asyncio.wait_for(_client.get(_URL.format(lat=lat, lng=lng)), TIMEOUT_S)   # hard 3 s ceiling
    r.raise_for_status()
    d = r.json()["daily"]
    rows = [{"date": t, "precip_mm": p, "et0_mm": e}
            for t, p, e in zip(d["time"], d["precipitation_sum"], d["et0_fao_evapotranspiration"])]
    if len(rows) != 7 or any(x["precip_mm"] is None or x["et0_mm"] is None for x in rows):
        raise ValueError("incomplete Open-Meteo payload")
    return rows


def _climatology(today: date, district_code: str | None, state_code: str, crops: dict) -> list[dict]:
    clim = crops["et0_climatology"]
    monthly = (clim["districts"].get(district_code or "") or clim["states"][f"STATE_{state_code}"])["monthly_et0_mm_day"]
    rows = []
    for i in range(7):
        d = today + timedelta(days=i)
        rows.append({"date": d.isoformat(), "precip_mm": 0.0, "et0_mm": monthly[d.month - 1]})
    return rows


async def get_daily_weather(lat: float, lng: float, today: date, district_code: str | None,
                            state_code: str, crops: dict, now_s: float | None = None) -> tuple[str, list[dict]]:
    now = now_s if now_s is not None else time.time()
    hit = _cache.get(_key(lat, lng))
    if hit and now - hit[0] < CACHE_TTL_S:
        return "cache", hit[1]
    try:
        rows = await _live(lat, lng)
        _cache[_key(lat, lng)] = (now, rows)
        return "open_meteo", rows
    except (httpx.HTTPError, asyncio.TimeoutError, KeyError, ValueError):
        return "climatology_fallback", _climatology(today, district_code, state_code, crops)
```

Aggregation (`rain_7d_mm`, `effective_rain_7d_mm`, `et0_7d_mm`, `net_irrigation_need_7d_mm`) stays in `engine/crop.py` per §6.1.2. This module only supplies `daily[]` and `source`. The free-tier cold start is hidden by `GET /v1/health` pings on landing (§10).

---

## 4. Stage 6 subsystems

### 4.1 Zone splitter (`engine/zones.py`)

Strategy:

- Project to a local metric plane with `pyproj` (azimuthal equidistant centred on the centroid).
- Rotate so the longest axis is the x-axis.
- Cut with `shapely.ops.split`. The only search left is a one-dimensional bisection on the cut position `x`, with all geometry delegated to Shapely.
- The same function drives the Stage 2 sampling strips (§6.2.2), so there is one splitter in the codebase.

```python
from __future__ import annotations

import math
from dataclasses import dataclass

from pyproj import Transformer
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import split, transform, unary_union

AREA_TOL = 0.005      # §6.6.1 and PLAN_SPLITTER_UNEVEN
BISECT_ITERS = (48, 96)


class SplitterError(Exception):
    """Surfaces as PLAN_SPLITTER_UNEVEN."""


@dataclass(frozen=True)
class Strip:
    zone_index: int            # 1-based; Z1 is the strip nearest the pin
    geom_lnglat: object        # shapely Polygon or MultiPolygon, WGS84, [lng, lat]
    area_m2: float             # projected area scaled to the geodesic total
    axis_extent_m: float       # width along the longest axis (used by bom.submain_length_m)


def _long_axis_deg(poly: Polygon) -> float:
    xs, ys = poly.minimum_rotated_rectangle.exterior.coords.xy
    edges = [(xs[i + 1] - xs[i], ys[i + 1] - ys[i]) for i in range(2)]
    dx, dy = max(edges, key=lambda e: math.hypot(*e))
    return math.degrees(math.atan2(dy, dx))


def _split_at(poly, x: float):
    minx, miny, maxx, maxy = poly.bounds
    if x <= minx:
        return None, poly
    if x >= maxx:
        return poly, None
    parts = list(split(poly, LineString([(x, miny - 1.0), (x, maxy + 1.0)])).geoms)
    left = [p for p in parts if p.representative_point().x < x]
    right = [p for p in parts if p.representative_point().x >= x]
    return (unary_union(left) if left else None), (unary_union(right) if right else None)


def _find_cut(poly, target_m2: float, iters: int) -> float:
    lo, hi = poly.bounds[0], poly.bounds[2]
    for _ in range(iters):
        mid = (lo + hi) / 2
        left, _ = _split_at(poly, mid)
        if (left.area if left is not None else 0.0) < target_m2:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def split_equal_area(polygon_geojson: dict, n: int, geodesic_area_m2: float,
                     pin_lnglat: tuple[float, float] | None = None) -> list[Strip]:
    poly_ll: Polygon = shape(polygon_geojson)
    c = poly_ll.centroid
    crs = f"+proj=aeqd +lat_0={c.y} +lon_0={c.x} +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"
    fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    inv = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)

    metric = transform(fwd.transform, poly_ll)
    angle = _long_axis_deg(metric)
    flat = affinity.rotate(metric, -angle, origin=(0, 0))
    total = flat.area
    if n == 1:
        pieces = [flat]
    else:
        pieces = None
        for iters in BISECT_ITERS:
            remaining, out = flat, []
            for _ in range(n - 1):
                left, right = _split_at(remaining, _find_cut(remaining, total / n, iters))
                out.append(left)
                remaining = right
            out.append(remaining)
            if all(p is not None for p in out) and max(abs(p.area - total / n) / (total / n) for p in out) <= AREA_TOL:
                pieces = out
                break
        if pieces is None:
            raise SplitterError("PLAN_SPLITTER_UNEVEN")

    pieces.sort(key=lambda p: p.centroid.x)
    if pin_lnglat is not None:                      # Z1 = strip nearest the water source side
        px = affinity.rotate(Point(*fwd.transform(*pin_lnglat)), -angle, origin=(0, 0)).x
        if abs(px - pieces[-1].centroid.x) < abs(px - pieces[0].centroid.x):
            pieces.reverse()

    scale = geodesic_area_m2 / total
    strips = []
    for i, p in enumerate(pieces, start=1):
        minx, _, maxx, _ = p.bounds
        back = transform(inv.transform, affinity.rotate(p, angle, origin=(0, 0)))
        strips.append(Strip(i, back, p.area * scale, maxx - minx))
    return strips


def _round_coords(c, dp: int):
    return round(c, dp) if isinstance(c, float) else [_round_coords(x, dp) for x in c]


def to_geojson(strip: Strip, dp: int = 6) -> dict:
    g = mapping(strip.geom_lnglat)
    return {"type": g["type"], "coordinates": _round_coords(g["coordinates"], dp)}   # dp 5 when PAYLOAD_TOO_LARGE
```

Contract:

- `plan.zones[i]` = `{zone_id: "Z<i>", area_ha: strip.area_m2/10000, polygon: to_geojson(strip), valve_id: "V<i>", run_minutes, start_time_local}`. `run_minutes` and `start_time_local` come from `engine/schedule.py` using §6.4.2 and §6.6.4.
- A concave plot may yield a `MultiPolygon` zone. The `polygon` field then has GeoJSON type `MultiPolygon`.
- `compile` asserts `len(strips) == hydraulics.zone_count` and raises `PLAN_ZONE_COUNT_MISMATCH` on a mismatch (§6.6.8).
- For the Stage 2 sampling guide, `split_equal_area(polygon, composite_samples, area_m2)` supplies the strips and the point placement is done in `engine/kvk.py`.

### 4.2 ESP32 virtual hardware simulator (1 Hz loop and dry-run cutoff)

Split of responsibility (§6.6.5):

- Python computes **everything numeric**. The profile includes pre-jittered series, so the browser does no engineering arithmetic. It only plays values back and compares them to thresholds shipped in the profile.
- The browser runs a pure reducer plus a 1 Hz timer.

`engine/simulator.py` builds the profile for `POST /v1/simulator/profile`. `engine.electrics` implements the §6.6.5 formulas and constants.

```python
from __future__ import annotations

import random

from app.engine import electrics

SEED = 0x4B484554          # fixed seed: demos are reproducible (§6.6.5)
SERIES_LEN = 60
COOLDOWN_S = 10            # §6.6.5 reset cooldown


def _j(rng: random.Random) -> float:
    return 1.0 + rng.uniform(-0.03, 0.03)      # ±3 %


def build_profile(session: dict) -> dict:
    hyd, zones = session["hydraulics"], session["plan"]["zones"]
    single = hyd["power_source"] == "single_phase"
    basis = "electric" if hyd["power_source"] in ("three_phase", "single_phase") else "equivalent_electric_demo"  # R8
    k = electrics.profile_constants(hyd["pump_hp"], "single" if single else "three")   # §6.6.5
    expected = hyd["q_lph"]
    volts = 230.0 if single else 415.0
    rng = random.Random(SEED)
    cur   = [round(k["rated_current_a"] * _j(rng), 2) for _ in range(SERIES_LEN)]
    flow  = [round(expected * _j(rng)) for _ in range(SERIES_LEN)]
    volt  = [round(volts * _j(rng)) for _ in range(SERIES_LEN)]
    moist = [round(31.2 + 0.05 * i + rng.uniform(-0.1, 0.1), 1) for i in range(SERIES_LEN)]
    dcur  = [round(k["dry_run_sim_current_a"] * _j(rng), 2) for _ in range(SERIES_LEN)]
    dflow = [round(0.01 * expected * _j(rng)) for _ in range(SERIES_LEN)]
    return {
        "profile_basis": basis,
        "rated_current_a": round(k["rated_current_a"], 2),
        "dry_run_threshold_a": round(k["dry_run_threshold_a"], 2),
        "overcurrent_threshold_a": round(k["overcurrent_threshold_a"], 2),
        "dry_run_confirm_s": k["dry_run_confirm_s"],
        "dry_run_sim_current_a": round(k["dry_run_sim_current_a"], 2),
        "expected_flow_lph": expected,
        "dry_flow_threshold_lph": round(0.05 * expected, 1),        # "flow < 5 % of expected" (§6.6.5)
        "cooldown_s": COOLDOWN_S,
        "series_len": SERIES_LEN,
        "current_a_series": cur, "flow_lph_series": flow, "voltage_v_series": volt, "soil_moisture_pct_series": moist,
        "dry_current_a_series": dcur, "dry_flow_lph_series": dflow,
        "zones": [{"zone_id": z["zone_id"], "valve_id": z["valve_id"], "run_minutes": z["run_minutes"]} for z in zones],
    }


def dry_run_oracle(profile: dict) -> dict:
    """Reference implementation of the cutoff rule. Writes golden/sim_dry_run.json for T-SIM1."""
    ticks = 0
    for t in range(1, 61):
        i = (t - 1) % profile["series_len"]
        low = (profile["dry_current_a_series"][i] < profile["dry_run_threshold_a"]
               and profile["dry_flow_lph_series"][i] < profile["dry_flow_threshold_lph"])
        ticks = ticks + 1 if low else 0
        if ticks >= profile["dry_run_confirm_s"]:
            return {"trip_tick": t, "relay": "open", "pump_state": "off", "fault": "DRY_RUN"}
    return {"trip_tick": None}
```

Payload check: six 60-value series plus scalars is about 3 KB, well under 15 KB.

`frontend/src/lib/sim/engine.ts` is a pure reducer with no timers and no DOM:

```ts
export interface SimProfile {
  profile_basis: "electric" | "equivalent_electric_demo";
  rated_current_a: number; dry_run_threshold_a: number; overcurrent_threshold_a: number;
  dry_run_confirm_s: number; dry_run_sim_current_a: number;
  expected_flow_lph: number; dry_flow_threshold_lph: number; cooldown_s: number; series_len: number;
  current_a_series: number[]; flow_lph_series: number[]; voltage_v_series: number[]; soil_moisture_pct_series: number[];
  dry_current_a_series: number[]; dry_flow_lph_series: number[];
  zones: { zone_id: string; valve_id: string; run_minutes: number }[];
}

export interface Telemetry {
  device_id: string; ts: string; zone_id: string; valve_id: string;
  pump_state: "on" | "off"; current_a: number; voltage_v: number; flow_lph: number;
  soil_moisture_pct: number; relay: "closed" | "open"; fault: "DRY_RUN" | null;
}

export interface SimState {
  phase: "idle" | "running" | "tripped";
  t: number;                          // simulated seconds since start
  t0_ms: number;                      // simulated clock origin
  zone_idx: number;
  relay: "closed" | "open";
  pump_state: "on" | "off";
  fault: "DRY_RUN" | null;
  dry_injected: boolean;
  dry_ticks: number;
  cooldown_left_s: number;
  banner: boolean;
  tripped_once: boolean;
  dry_run_fault_test_passed: boolean; // set on Reset after a trip (feeds G6 evidence)
  last: Telemetry | null;
  log: string[];
}

export type SimAction =
  | { type: "start" } | { type: "stop" } | { type: "next_zone" }
  | { type: "inject_dry_run" } | { type: "reset" } | { type: "tick" };

export const DEVICE_ID = "KHET-ESP32-SIM-01";

export function initialState(t0_ms: number): SimState {
  return { phase: "idle", t: 0, t0_ms, zone_idx: 0, relay: "closed", pump_state: "off", fault: null,
           dry_injected: false, dry_ticks: 0, cooldown_left_s: 0, banner: false, tripped_once: false,
           dry_run_fault_test_passed: false, last: null, log: [] };
}

const stamp = (s: SimState, t: number) => new Date(s.t0_ms + t * 1000).toISOString().replace(".000Z", "Z");
const ev = (s: SimState, t: number, text: string) => `${stamp(s, t)} ${text}`;

function message(s: SimState, p: SimProfile, t: number, v: { c: number; f: number; pump: "on" | "off";
                 relay: "closed" | "open"; fault: "DRY_RUN" | null }): Telemetry {
  const i = (t - 1) % p.series_len;
  const z = p.zones[s.zone_idx];
  return { device_id: DEVICE_ID, ts: stamp(s, t), zone_id: z.zone_id, valve_id: z.valve_id,
           pump_state: v.pump, current_a: v.c, voltage_v: p.voltage_v_series[i], flow_lph: v.f,
           soil_moisture_pct: p.soil_moisture_pct_series[i], relay: v.relay, fault: v.fault };
}

function tick(s: SimState, p: SimProfile): SimState {
  if (s.phase === "idle") return s;
  const t = s.t + 1;
  const i = (t - 1) % p.series_len;

  if (s.phase === "tripped") {                              // relay open: lockout until cooldown ends
    return { ...s, t, cooldown_left_s: Math.max(0, s.cooldown_left_s - 1),
             last: message(s, p, t, { c: 0, f: 0, pump: "off", relay: "open", fault: "DRY_RUN" }) };
  }

  const c = s.dry_injected ? p.dry_current_a_series[i] : p.current_a_series[i];
  const f = s.dry_injected ? p.dry_flow_lph_series[i] : p.flow_lph_series[i];
  const low = c < p.dry_run_threshold_a && f < p.dry_flow_threshold_lph;
  const dry_ticks = low ? s.dry_ticks + 1 : 0;

  if (dry_ticks >= p.dry_run_confirm_s) {                   // auto cut-off: relay opens, fault latched
    return { ...s, t, dry_ticks, phase: "tripped", relay: "open", pump_state: "off", fault: "DRY_RUN",
             cooldown_left_s: p.cooldown_s, banner: true, tripped_once: true,
             log: [...s.log, ev(s, t, "DRY_RUN detected: relay OPEN, pump OFF")],
             last: message(s, p, t, { c: 0, f: 0, pump: "off", relay: "open", fault: "DRY_RUN" }) };
  }
  return { ...s, t, dry_ticks, last: message(s, p, t, { c, f, pump: "on", relay: "closed", fault: null }) };
}

export function reduce(s: SimState, a: SimAction, p: SimProfile): SimState {
  switch (a.type) {
    case "start":
      return s.phase === "tripped" ? s : { ...s, phase: "running", pump_state: "on", relay: "closed" };
    case "stop":
      return { ...s, phase: s.phase === "tripped" ? "tripped" : "idle", pump_state: "off" };
    case "next_zone":
      return { ...s, zone_idx: (s.zone_idx + 1) % p.zones.length,
               log: [...s.log, ev(s, s.t, `Valve ${p.zones[(s.zone_idx + 1) % p.zones.length].valve_id} selected`)] };
    case "inject_dry_run":
      return s.phase === "running" ? { ...s, dry_injected: true, dry_ticks: 0,
               log: [...s.log, ev(s, s.t, "Dry-run fault injected")] } : s;
    case "reset":
      if (s.phase !== "tripped" || s.cooldown_left_s > 0) return s;
      return { ...s, phase: "idle", relay: "closed", pump_state: "off", fault: null, dry_injected: false,
               dry_ticks: 0, banner: false, dry_run_fault_test_passed: s.tripped_once,
               log: [...s.log, ev(s, s.t, "Lockout cleared after cooldown")] };
    case "tick":
      return tick(s, p);
  }
}
```

`useSimulator.ts` provides the 1 Hz timer. Speed 5× means a tick every 200 ms. The reducer always advances one simulated second per tick, so the confirm window stays 5 simulated seconds at any speed:

```ts
import { useEffect, useReducer, useState } from "react";
import { initialState, reduce, type SimProfile } from "./engine";

export function useSimulator(profile: SimProfile) {
  const [speed, setSpeed] = useState<1 | 5>(1);
  const [state, dispatch] = useReducer((s: ReturnType<typeof initialState>, a: Parameters<typeof reduce>[1]) =>
    reduce(s, a, profile), Date.now(), initialState);
  useEffect(() => {
    if (state.phase === "idle") return;
    const id = window.setInterval(() => dispatch({ type: "tick" }), 1000 / speed);
    return () => window.clearInterval(id);
  }, [state.phase, speed]);
  return { state, dispatch, speed, setSpeed };
}
```

Behaviour that is binding:

- The UI shows the red bilingual banner when `state.banner` is true. The strings are i18n keys `sim.dry_run_banner`.
- Controls are Start, Stop, Next zone, speed 1×/5×, Dry-Run Pump Fault and Reset.
- Reset is disabled while `cooldown_left_s > 0`.
- When `dry_run_fault_test_passed` becomes true, the client submits G6 with `evidence.dry_run_fault_test_passed = true`.
- The simulator works fully offline from the cached profile (`SIM_PROFILE_UNAVAILABLE` applies only when no profile was ever fetched).
- The telemetry message is about 250 bytes, under the 1 KB limit.
- T-SIM1: `dry_run_oracle` must trip at tick 5. The vitest reads `golden/sim_dry_run.json` and asserts the reducer trips at that tick with `relay: "open"`, `pump_state: "off"`, `fault: "DRY_RUN"`.

### 4.3 Isolated Co-Pilot pipeline

```text
session (server)
   └─▶ summary.build_verified_summary()      ≤ 4 KB, + summary_hash, + allowed_numbers
          └─▶ llm.call (system prompt + JSON + scrubbed question, 8 s, temperature ≤ 0.3, no tools, no memory)
                 └─▶ firewall.find_leaks(reply, allowed_numbers)
                        ├─ no leaks → {answer, source: "llm"}
                        └─ leaks, timeout or error → fallback.fallback_reply(summary, locale) {source: "fallback"}
```

#### 4.3.1 `copilot/summary.py`

```python
from __future__ import annotations

import json

from app.copilot.firewall import canonical
from app.errors import KhetError

MAX_SUMMARY_BYTES = 4096


def _size(d: dict) -> int:
    return len(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def build_verified_summary(session: dict, locale: str) -> dict:
    p, c, h, sub, plan = session["plot"], session["crop"], session["hydraulics"], session["subsidy"], session["plan"]
    sim = plan["simulator_profile"]
    name_key = "name_hi" if locale == "hi" else "name_en"
    s = {
        "locale": locale,
        "plot": {"area_ha": round(p["area_ha"], 2), "area_acres": round(p["area_acres"], 2), "state_code": p["state_code"]},
        "crop": {"crop_id": c["crop_id"], "growth_stage": c["growth_stage"]},
        "hydraulics": {
            "q_lph": round(h["q_lph"]), "zone_count": h["zone_count"], "zone_area_ha": round(h["zone_area_ha"], 2),
            "zone_run_minutes": round(h["zone_run_minutes"]), "total_run_minutes": round(h["total_run_minutes"]),
            "friction_class": h["friction_class"], "velocity_class": h["velocity_class"],
            "water_sufficiency": h["water_sufficiency"],
        },
        "bom": [{"sku_id": l["sku_id"], "name": l[name_key], "delta_qty": l["delta_qty"], "unit": l["unit"]}
                for l in plan["delta_bom"]],
        "reused": [r[name_key] for r in plan["reused_items"]],
        "subsidy": {k: sub[k] for k in ("gross_inr", "pmksy_subsidy_inr", "net_payable_inr", "subsidy_rate_pct", "affordable")},
        "gates": {gid: g["status"] for gid, g in session["gates"].items()},
        "simulator": {k: sim[k] for k in ("rated_current_a", "dry_run_threshold_a", "dry_run_confirm_s")},
        "schedule_days": 7,
    }
    for shrink in (_drop_sku_ids, _drop_reused, _shorten_names):
        if _size(s) <= MAX_SUMMARY_BYTES:
            break
        shrink(s)
    if _size(s) > MAX_SUMMARY_BYTES:
        raise KhetError(500, "COPILOT_SUMMARY_TOO_LARGE", "Summary exceeds 4 KB.", "सारांश 4 KB से बड़ा है।")
    s["summary_hash"] = "sha256:" + canonical(s)
    return s


def _drop_sku_ids(s: dict) -> None:
    for l in s["bom"]:
        l.pop("sku_id", None)


def _drop_reused(s: dict) -> None:
    s["reused"] = []


def _shorten_names(s: dict) -> None:
    for l in s["bom"]:
        l["name"] = l["name"][:40]
```

#### 4.3.2 `copilot/firewall.py` (server-side numeric regex firewall)

Rules:

- Every number token in the reply must equal, after normalisation, a number found anywhere in the summary. That covers values, keys and the digits inside names and `sku_id`s.
- `summary_hash` is excluded, because its hex digits would admit random numbers.
- Digits embedded in identifiers (`G6`, `Z2`, `V1`, `ESP32`) are matched too. They pass only because the same digits appear in summary keys or values. A model that invents "Zone 5" in a 3-zone plan fails.
- Formatting variants are normalised: `1,26,800` ≡ `126800`, `1.50` ≡ `1.5`, and a trailing `%` is ignored.
- Non-Latin digits are an immediate leak (the prompt requires Latin digits, §6.6.6).
- Number words are checked as whole tokens. "one" and "एक" are exempt because they are ordinary pronouns.

```python
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from decimal import Decimal, InvalidOperation

_NUM = re.compile(r"\d+(?:,\d+)*(?:\.\d+)?")
_TOKEN = re.compile(r"[^\s.,;:!?()\[\]{}\"'।]+")

_WORDS_EN = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
             "eleven": 11, "twelve": 12, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100,
             "thousand": 1000, "lakh": 100000, "crore": 10000000}
_WORDS_HI = {"दो": 2, "तीन": 3, "चार": 4, "पाँच": 5, "पांच": 5, "छह": 6, "छः": 6, "सात": 7, "आठ": 8, "नौ": 9,
             "दस": 10, "बीस": 20, "तीस": 30, "चालीस": 40, "पचास": 50, "सौ": 100, "हज़ार": 1000, "हजार": 1000,
             "लाख": 100000, "करोड़": 10000000}
_WORDS = {**_WORDS_EN, **_WORDS_HI}


def canonical(obj: dict) -> str:
    body = {k: v for k, v in obj.items() if k != "summary_hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _dec(tok: str) -> Decimal:
    return Decimal(tok.replace(",", "")).normalize()


def numbers_in(text: str) -> set[Decimal]:
    out: set[Decimal] = set()
    for tok in _NUM.findall(text):
        try:
            out.add(_dec(tok))
        except InvalidOperation:
            pass
    return out


def allowed_numbers(summary: dict) -> set[Decimal]:
    out: set[Decimal] = set()

    def walk(x) -> None:
        if x is None or isinstance(x, bool):
            return
        if isinstance(x, (int, float)):
            out.add(Decimal(repr(x)).normalize())
        elif isinstance(x, str):
            out.update(numbers_in(x))
        elif isinstance(x, dict):
            for k, v in x.items():
                if k == "summary_hash":
                    continue
                out.update(numbers_in(str(k)))
                walk(v)
        elif isinstance(x, (list, tuple)):
            for i in x:
                walk(i)

    walk(summary)
    return out


def find_leaks(reply: str, allowed: set[Decimal]) -> list[str]:
    if any(unicodedata.category(ch) == "Nd" and not ch.isascii() for ch in reply):
        return ["non_latin_digit"]
    leaks: list[str] = []
    for tok in _NUM.findall(reply):
        try:
            if _dec(tok) not in allowed:
                leaks.append(tok)
        except InvalidOperation:
            leaks.append(tok)
    for tok in _TOKEN.findall(reply):
        w = _WORDS.get(tok.lower())
        if w is not None and Decimal(w) not in allowed:
            leaks.append(tok)
    return leaks
```

T-C1: a reply containing "7 zones" or "₹1,30,000" against the Preset A summary yields leaks, and the route returns the templated fallback.

#### 4.3.3 `copilot/llm.py`, `copilot/fallback.py` and the route

```python
# copilot/llm.py
from __future__ import annotations

import asyncio
import re

import httpx

SYSTEM_PROMPT = (
    "You are the Khet-OS Co-Pilot. You explain and translate a farmer's irrigation plan. "
    "Use ONLY the JSON supplied by the user message. Never calculate, estimate, round, convert or invent any number. "
    "If the answer is not in the JSON, reply exactly: \"I don't have that in your plan.\" (in Hindi when locale is hi). "
    "Use Latin digits only. Do not write numbers as words. Do not use numbered lists. "
    "Reply in the requested locale in at most 120 words. Do not give legal, financial or electrical-safety advice beyond the JSON."
)
_PHONE_LIKE = re.compile(r"(?:\d[\s\-.]?){10,}")     # §6.6.6: scrub 10-digit sequences


def scrub(question: str) -> str:
    return _PHONE_LIKE.sub("[removed]", question)[:400]


async def ask_llm(base_url: str, api_key: str, model: str, summary_json: str, question: str, locale: str) -> str:
    payload = {
        "model": model, "temperature": 0.2, "max_tokens": 260,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"locale={locale}\nPLAN_JSON={summary_json}\nQUESTION={scrub(question)}"},
        ],
    }
    async with httpx.AsyncClient(timeout=8.0) as c:
        r = await asyncio.wait_for(
            c.post(f"{base_url}/chat/completions", json=payload, headers={"Authorization": f"Bearer {api_key}"}), 8.0)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()
```

```python
# copilot/fallback.py
from __future__ import annotations


def inr(n: int) -> str:
    s = str(abs(int(n)))
    if len(s) > 3:
        head, tail, parts = s[:-3], s[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("-" if n < 0 else "") + s


def fallback_reply(summary: dict, locale: str) -> str:
    h, s = summary["hydraulics"], summary["subsidy"]
    if locale == "hi":
        return (f"आपकी योजना में {h['zone_count']} ज़ोन हैं और हर ज़ोन लगभग {h['zone_run_minutes']} मिनट चलेगा। "
                f"कुल लागत ₹{inr(s['gross_inr'])}, सब्सिडी ₹{inr(s['pmksy_subsidy_inr'])}, आपका भुगतान ₹{inr(s['net_payable_inr'])}। "
                "डीलर से केवल मंडी कार्ड में लिखी चीज़ें ही खरीदें।")
    return (f"Your plan has {h['zone_count']} zones, each running about {h['zone_run_minutes']} minutes. "
            f"Gross cost is ₹{inr(s['gross_inr'])}, subsidy ₹{inr(s['pmksy_subsidy_inr'])}, and you pay ₹{inr(s['net_payable_inr'])}. "
            "Buy only the items listed on the Mandi card.")
```

Route `POST /v1/copilot/ask`, with body `{question, locale}`:

```python
@router.post("/copilot/ask")
async def ask(body: CopilotAsk, ctx: Ctx = Depends(get_ctx)) -> dict:
    session = await ctx.store.read_session(ctx.device_id, ctx.session_id)
    if session is None or (session.get("plan") or {}).get("status") not in ("compiled", "commissioned"):
        raise KhetError(409, "COPILOT_NO_VERIFIED_SUMMARY", "Compile your plan first.", "पहले अपनी योजना तैयार करें।")
    if not await ctx.store.copilot_hit(ctx.device_id, ctx.session_id, limit=10):
        raise KhetError(429, "COPILOT_RATE_LIMITED", "10 questions per hour reached.", "प्रति घंटा 10 प्रश्न की सीमा पूरी हुई।", retryable=True)
    summary = build_verified_summary(session, body.locale)
    summary_json = json.dumps(summary, ensure_ascii=False, separators=(",", ":"))
    try:
        reply = await ask_llm(ctx.cfg.llm_base_url, ctx.cfg.llm_api_key, ctx.cfg.llm_model, summary_json, body.question, body.locale)
    except (httpx.HTTPError, asyncio.TimeoutError):
        return {"answer": fallback_reply(summary, body.locale), "source": "fallback", "error": "COPILOT_TIMEOUT",
                "summary_hash": summary["summary_hash"]}
    if find_leaks(reply, allowed_numbers(summary)):
        return {"answer": fallback_reply(summary, body.locale), "source": "fallback",
                "error": "COPILOT_NUMERIC_LEAK_BLOCKED", "summary_hash": summary["summary_hash"]}
    return {"answer": reply, "source": "llm", "error": None, "summary_hash": summary["summary_hash"]}
```

Offline path (`COPILOT_OFFLINE_FAQ`):

- `lib/faq.ts` selects a question from `i18n.json → copilot_faq` by keyword and fills `{placeholders}` from the cached plan with plain string substitution. No arithmetic.
- The Co-Pilot drawer is read-only before Stage 6 (§5).

Isolation checklist, enforced in review:

- No `engine/*` module imports `copilot/*`.
- `copilot/*` never receives `session` outside `build_verified_summary`.
- The LLM client has no tool parameters.
- Only `summary_json` and the scrubbed question leave the server.

---

## 5. Solo-developer workflow with Copilot Agents

### 5.1 `.github/copilot-instructions.md`

```markdown
# Khet-OS: repository rules for Copilot

1. Read docs/01_PRD_AND_DOMAIN_SPEC.md and docs/02_SYSTEM_ARCHITECTURE.md before changing code. Field names are binding. Never rename a field.
2. Zero-LLM-Math: every number a farmer can act on is produced in backend/app/engine/*. No arithmetic in frontend/ beyond layout and labelled previews.
3. Zero cloud billing: no Google Maps/Places, no Mapbox, no paid API. Use geo: and tel: URIs.
4. Low-end Android: initial JS < 120 KB gzip, every JSON payload < 15 KB, targets >= 48 px, no WebGL, no Framer Motion, system fonts only.
5. The server is the only writer of khet_sessions. Gate state changes only through gates/cascade.py and gates/submit.py.
6. Static data lives only in public/data (4 files). Do not add new data files without an ADR.
7. Every change ships with its golden test (§2.6 of 02). Do not loosen a tolerance.
8. Output complete files. No TODO, no ellipsis, no placeholder values.
```

Agent file roles (the `.agent.md` files hold the same rules plus a scope):

- `engine.agent.md`: edits `backend/app/engine/**` and its tests only.
- `pwa.agent.md`: edits `frontend/**` only.
- `qa-golden.agent.md`: edits tests, fixtures and budget scripts only.

### 5.2 `.github/workflows/ci.yml`

```yaml
name: ci
on:
  push: { branches: [main] }
  pull_request:
jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11", cache: pip, cache-dependency-path: backend/requirements.txt }
      - run: pip install -r backend/requirements.txt
      - run: python scripts/check_data.py && python scripts/build_data.py --check
      - run: python scripts/gen_types.py --check
      - run: pytest backend/tests -q
        env: { KHET_TODAY: "2026-12-02", KHET_DATA_DIR: public/data, KHET_PRESET_DIR: public/presets }
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: npm, cache-dependency-path: frontend/package-lock.json }
      - run: npm ci --prefix frontend
      - run: npm run lint --prefix frontend && npm test --prefix frontend
      - run: npm run build --prefix frontend
      - run: node frontend/scripts/check-budget.mjs
```

`check-budget.mjs` fails the build if any of these hold:

- Initial JS (the root main files and the landing page chunks from `.next/build-manifest.json`) exceeds 120 KB gzip.
- Any `public/data/*.json` or preset exceeds 15 KB gzip.
- A route chunk imports `leaflet` or `@turf/area` outside the lazy map chunks.

Playwright then covers the 48 px target audit (T-NFR1) and the offline run (T-OFF1) against the built app.

---

End of 02_SYSTEM_ARCHITECTURE.md
