# RED_TEAM_BUNDLE.md
Repository evidence dump - fact-only

## 1. Git & Repo Hygiene
### git status --short --branch
```text
## main...origin/main
 M frontend/src/app/demo/page.tsx
 M frontend/src/app/page.tsx
 M frontend/src/app/stage/[n]/StageClient.tsx
 M frontend/src/app/stage/[n]/page.tsx
 M frontend/src/components/BomTable.tsx
 M frontend/src/components/GateCard.tsx
 M frontend/src/components/HandoverCards.tsx
 M frontend/src/components/LeafletMap.tsx
 M frontend/src/components/PresetBar.tsx
 M frontend/src/components/Stage6.tsx
 M frontend/src/components/TopBar.tsx
 M frontend/src/lib/api.ts
 M frontend/src/lib/i18n.ts
 M frontend/src/lib/session.tsx
 M frontend/src/types/khet.ts
 M frontend/tsconfig.tsbuildinfo
 M public/data/i18n.en.json
 M public/data/i18n.hi.json
?? .playwright-mcp/
?? docs/.github/
?? frontend/public/favicon.ico
?? frontend/src/app/icon.svg
```
### git log -n 10 --oneline
```text
5b3578b pass-7: Stages 4 to 6, simulator, handover cards, Co-Pilot, and UI/budget audits
17d588e pass-6: frontend shell, landing, session plumbing, Stages 1 to 3
f342202 pass-5: isolated Field Co-Pilot and numeric firewall
e22391f pass-4: gate state machine, explicit routes, main.py, end-to-end flows
784b967 pass-3: add remaining golden tests and fixtures
778ff0b pass-3: engines for Stages 4 to 6 and golden tests
a0f76c0 pass-2: models, errors, MemoryStore, engines for Stages 1 to 3
470dd0b pass-1: scaffold, static data, loader, data check
4c224cc Scaffold Khet-OS data layer
9b0f5f8 docs: lock v1 specs, audit patches, UI system, and 7-pass playbook
```
### committed build-artifact/cache/lock/env matches
```text
frontend/package-lock.json
frontend/tsconfig.tsbuildinfo
```
## 2. Test & Verification Results (Live)
### backend: pytest
```text
C:\Users\Acer\AppData\Local\Programs\Python\Python312\Lib\site-packages\pytest_asyncio\plugin.py:207: PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
The event loop scope for asynchronous fixtures will default to the fixture caching scope. Future versions of pytest-asyncio will default the loop scope for asynchronous fixtures to function scope. Set the default fixture loop scope explicitly in order to avoid unexpected behavior in the future. Valid fixture loop scopes are: "function", "class", "module", "package", "session"

  warnings.warn(PytestDeprecationWarning(_DEFAULT_FIXTURE_LOOP_SCOPE_UNSET))
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-8.3.4, pluggy-1.7.0
rootdir: C:\Projects\khet_os\backend
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-0.25.0, respx-0.22.0
asyncio: mode=Mode.AUTO, asyncio_default_fixture_loop_scope=None
collected 60 items

tests\test_api_contract.py .                                             [  1%]
tests\test_audit.py .                                                    [  3%]
tests\test_bom.py .....                                                  [ 11%]
tests\test_copilot_firewall.py ......                                    [ 21%]
tests\test_copilot_route.py ........                                     [ 35%]
tests\test_crop.py ...                                                   [ 40%]
tests\test_data_files.py ......                                          [ 50%]
tests\test_e2e_presets.py .                                              [ 51%]
tests\test_electrics.py ...                                              [ 56%]
tests\test_gate_cascade.py .                                             [ 58%]
tests\test_gate_submit.py .                                              [ 60%]
tests\test_geo.py .                                                      [ 61%]
tests\test_golden_fixtures.py .                                          [ 63%]
tests\test_hydraulics.py ....                                            [ 70%]
tests\test_kvk.py .                                                      [ 71%]
tests\test_models_contract.py ....                                       [ 78%]
tests\test_plan.py .                                                     [ 80%]
tests\test_simulator.py ..                                               [ 83%]
tests\test_soil.py .                                                     [ 85%]
tests\test_store.py ..                                                   [ 88%]
tests\test_subsidy.py .....                                              [ 96%]
tests\test_weather.py .                                                  [ 98%]
tests\test_zones.py .                                                    [100%]

============================= 60 passed in 10.70s =============================
[exit code: 0]
```
### frontend: npm test
```text

> test
> vitest run

The CJS build of Vite's Node API is deprecated. See https://vite.dev/guide/troubleshooting.html#vite-cjs-node-api-deprecated for more details.

[1m[7m[36m RUN [39m[27m[22m [36mv2.1.8 [39m[90mC:/Projects/khet_os/frontend[39m

 [32m✓[39m src/lib/preview/turf.test.ts [2m([22m[2m1 test[22m[2m)[22m[90m 5[2mms[22m[39m
 [32m✓[39m src/lib/sim/engine.test.ts [2m([22m[2m1 test[22m[2m)[22m[90m 3[2mms[22m[39m

[2m Test Files [22m [1m[32m2 passed[39m[22m[90m (2)[39m
[2m      Tests [22m [1m[32m2 passed[39m[22m[90m (2)[39m
[2m   Start at [22m 15:10:37
[2m   Duration [22m 587ms[2m (transform 60ms, setup 0ms, collect 94ms, tests 9ms, environment 0ms, prepare 281ms)[22m
[exit code: 0]
```
### frontend: npm run build
```text

> prebuild
> node scripts/sync-public.mjs


> build
> next build

   ▲ Next.js 15.1.6
   - Environments: .env.local

   Creating an optimized production build ...
 ✓ (serwist) Bundling the service worker script with the URL '/sw.js' and the scope '/'...
 ✓ Compiled successfully
   Skipping linting
   Checking validity of types ...
Failed to compile.

./src/components/Stage6.tsx:80:6
Type error: Property 'delta' is missing in type '{ mandi: MandiCard; electrician: ElectricianCard; }' but required in type '{ mandi: MandiCard; electrician: ElectricianCard; delta: BomLine[]; }'.

  78 |     <BomTable delta={plan.delta_bom} reused={plan.reused_items} optional={plan.optional_lines}/>
  79 |     <section className="flex flex-col gap-2"><h3 className="text-sm font-bold uppercase text-muted border-b border-line pb-2">{t("plan.schedule")}</h3>{scheduleValid?schedule.map(day=><article key={day.day} className="min-h-[56px] border-b border-line py-2"><p className="text-sm font-bold tabular-nums">{day.day} · {day.date} · {t(`plan.owner.${day.owner}`)}</p><p className="text-base font-bold">{locale==="hi"?day.title_hi:day.title_en}</p>{day.tasks.map((task,index)=><p key={index} className="text-sm">{locale==="hi"?task.hi:task.en}</p>)}</article>):<Notice tone="error">{t("code.REQUEST_VALIDATION_FAILED")}</Notice>}</section>
> 80 |     <HandoverCards mandi={plan.mandi_card} electrician={plan.electrician_card}/>
     |      ^
  81 |     {!profileValue&&<Notice tone="warn">{t("code.SIM_PROFILE_UNAVAILABLE")}</Notice>}
  82 |     {profileValue&&<SimulatorPanel profile={profileValue} onTested={setTested}/>}
  83 |     <button className={btn.secondary} onClick={()=>void recompile()}>{t("plan.compile")}</button>
Static worker exited with code: 1 and signal: null
[exit code: 1]
```
### frontend: node scripts/check-budget.mjs
```text
Initial JS gzip: 159.6 KB
Warning: above 120 KB target
[exit code: 0]
```
### frontend: node scripts/check-ui.mjs
```text
check-ui: OK
[exit code: 0]
```
### frontend: npm run lint
```text

> lint
> node scripts/check-ui.mjs && tsc --noEmit

check-ui: OK
src/components/Stage6.tsx(80,6): error TS2741: Property 'delta' is missing in type '{ mandi: MandiCard; electrician: ElectricianCard; }' but required in type '{ mandi: MandiCard; electrician: ElectricianCard; delta: BomLine[]; }'.
[exit code: 1]
```
### frontend: npm run typecheck
```text

> typecheck
> tsc --noEmit

src/components/Stage6.tsx(80,6): error TS2741: Property 'delta' is missing in type '{ mandi: MandiCard; electrician: ElectricianCard; }' but required in type '{ mandi: MandiCard; electrician: ElectricianCard; delta: BomLine[]; }'.
[exit code: 1]
```
### frontend: node scripts/sync-public.mjs
```text

[exit code: 0]
```
### data: python scripts/check_data.py
```text
Data files and presets passed validation.
[exit code: 0]
```
## 3. Core Backend Code (Full Contents)
### render.yaml
```text
services:
  - type: web
    name: khet-os-api
    runtime: docker
    dockerfilePath: ./backend/Dockerfile
    dockerContext: .
    healthCheckPath: /v1/health
    plan: free
    envVars:
      - key: ALLOWED_ORIGIN
        sync: false
      - key: LLM_BASE_URL
        sync: false
      - key: LLM_API_KEY
        sync: false
      - key: LLM_MODEL
        sync: false

```
### backend/Dockerfile
```text
FROM python:3.11-slim
WORKDIR /srv
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY public ./public
ENV KHET_DATA_DIR=/srv/public/data KHET_PRESET_DIR=/srv/public/presets
CMD ["sh","-c","uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

```
### backend/.env.example
```text
# Comma-separated browser origins allowed to call the API.
ALLOWED_ORIGIN=http://localhost:3000
# Optional OpenAI-compatible LLM endpoint, API key, and model name.
LLM_BASE_URL=
LLM_API_KEY=
LLM_MODEL=
# Optional fixed date (YYYY-MM-DD) for deterministic runs and tests.
KHET_TODAY=

```
### backend/requirements.txt
```text
fastapi==0.115.6
uvicorn[standard]==0.34.0
pydantic==2.10.4
pyproj==3.7.0
shapely==2.0.6
httpx==0.28.1
pytest==8.3.4
pytest-asyncio==0.25.0
respx==0.22.0

```
### backend/app/main.py
```text
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.config import load_settings
from app.db import MemoryStore
from app.errors import KhetError, khet_error_handler, validation_error_handler
from app.gates.guard import GateLockMiddleware
from app.routers import copilot, gates, health, plan, presets, simulator, stages


def create_app(store=None, settings=None) -> FastAPI:
    settings = settings or load_settings()
    app = FastAPI(title="Khet-OS API", version="1.0.0")
    app.state.store = store or MemoryStore()
    app.state.settings = settings
    app.add_exception_handler(KhetError, khet_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_middleware(GateLockMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-Device-Id", "X-Session-Id"],
    )
    app.include_router(health.router)
    app.include_router(presets.router)
    app.include_router(stages.router)
    app.include_router(plan.router)
    app.include_router(simulator.router)
    app.include_router(gates.router)
    app.include_router(copilot.router)
    return app


app = create_app()

```
### backend/app/config.py
```text
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    khet_data_dir: Path
    khet_preset_dir: Path
    allowed_origins: list[str]
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    khet_today: str | None


def load_settings() -> Settings:
    public_dir = Path(__file__).resolve().parents[2] / "public"
    origins = os.getenv(
        "ALLOWED_ORIGIN",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    return Settings(
        khet_data_dir=Path(os.getenv("KHET_DATA_DIR", str(public_dir / "data"))),
        khet_preset_dir=Path(os.getenv("KHET_PRESET_DIR", str(public_dir / "presets"))),
        allowed_origins=[origin.strip() for origin in origins.split(",") if origin.strip()],
        llm_base_url=os.getenv("LLM_BASE_URL", ""),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", ""),
        khet_today=os.getenv("KHET_TODAY") or None,
    )

```
### backend/app/db.py
```text
from __future__ import annotations

import asyncio
import copy
import time
from contextlib import asynccontextmanager
from typing import AsyncIterator

from app.errors import KhetError
from app.models.session import SessionTx, new_session


class MemoryStore:
    def __init__(self) -> None:
        self._rows: dict[str, dict] = {}
        self._stage_updated: dict[str, dict[str, str]] = {}
        self._lock = asyncio.Lock()
        self._copilot_calls: dict[tuple[str, str], list[float]] = {}

    async def read_gate_statuses(self, device_id: str, session_id: str) -> dict[str, str] | None:
        async with self._lock:
            row = self._rows.get(session_id)
            if row is None:
                return None
            if row["device_id"] != device_id:
                raise KhetError(403, "SESSION_FORBIDDEN", "This session belongs to another device.", "यह सत्र किसी अन्य डिवाइस का है।")
            return {k: v["status"] for k, v in row["gates"].items()}

    async def read_session(self, device_id: str, session_id: str) -> dict | None:
        async with self._lock:
            row = self._rows.get(session_id)
            if row is None:
                return None
            if row["device_id"] != device_id:
                raise KhetError(403, "SESSION_FORBIDDEN", "This session belongs to another device.", "यह सत्र किसी अन्य डिवाइस का है।")
            return copy.deepcopy(row)

    @asynccontextmanager
    async def locked(
        self,
        device_id: str,
        session_id: str,
        *,
        create: bool,
        reset: bool = False,
        locale: str = "en",
        preset_id: str | None = None,
    ) -> AsyncIterator[SessionTx]:
        async with self._lock:
            existing = self._rows.get(session_id)
            if existing is not None and existing["device_id"] != device_id:
                raise KhetError(403, "SESSION_FORBIDDEN", "This session belongs to another device.", "यह सत्र किसी अन्य डिवाइस का है।")
            if existing is None and not create:
                raise KhetError(409, "GATE_UPSTREAM_LOCKED", "Start with Stage 1.", "पहले चरण 1 से शुरू करें।", field="gates.G1")

            if reset or existing is None:
                tx = SessionTx(new_session(device_id, session_id, locale, preset_id), {})
            else:
                tx = SessionTx(copy.deepcopy(existing), copy.deepcopy(self._stage_updated.get(session_id, {})))

            try:
                yield tx
            except BaseException:
                raise
            else:
                self._rows[session_id] = copy.deepcopy(tx.session)
                self._stage_updated[session_id] = copy.deepcopy(tx.stage_updated_at)

    async def copilot_hit(self, device_id: str, session_id: str, limit: int = 10) -> bool:
        async with self._lock:
            key = (device_id, session_id)
            now = time.time()
            calls = [called_at for called_at in self._copilot_calls.get(key, []) if now - called_at < 3600]
            if len(calls) >= limit:
                self._copilot_calls[key] = calls
                return False
            calls.append(now)
            self._copilot_calls[key] = calls
            return True

```
### backend/app/deps.py
```text
from __future__ import annotations

import uuid
from dataclasses import dataclass

from fastapi import Request

from app.clock import Clock
from app.data.loader import get_bundle
from app.errors import KhetError


@dataclass
class Ctx:
    device_id: str
    session_id: str
    store: object
    data: object
    clock: Clock
    settings: object


def get_ctx(request: Request) -> Ctx:
    try:
        device_id = str(uuid.UUID(request.headers["x-device-id"]))
        session_id = str(uuid.UUID(request.headers["x-session-id"]))
    except (KeyError, TypeError, ValueError, AttributeError):
        raise KhetError(
            400,
            "SESSION_HEADERS_MISSING",
            "Valid X-Device-Id and X-Session-Id headers are required.",
            "वैध X-Device-Id और X-Session-Id हेडर ज़रूरी हैं।",
            field="headers",
        )
    settings = request.app.state.settings
    return Ctx(
        device_id=device_id,
        session_id=session_id,
        store=request.app.state.store,
        data=get_bundle(),
        clock=Clock(settings.khet_today),
        settings=settings,
    )

```
### backend/app/errors.py
```text
from __future__ import annotations

import re
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

_CODE_IN_MSG = re.compile(r"\b((?:PLOT|CROP|SOIL|AUDIT|HYD|SUB|GATE|PLAN|COPILOT|REQUEST|KVK)_[A-Z0-9]+(?:_[A-Z0-9]+)*)\b")

FIELD_CODES: dict[str, str] = {
    "n_kg_ha": "SOIL_VALUE_OUT_OF_RANGE",
    "p_kg_ha": "SOIL_VALUE_OUT_OF_RANGE",
    "k_kg_ha": "SOIL_VALUE_OUT_OF_RANGE",
    "ph": "SOIL_VALUE_OUT_OF_RANGE",
    "ec_ds_m": "SOIL_VALUE_OUT_OF_RANGE",
    "oc_pct": "SOIL_VALUE_OUT_OF_RANGE",
    "budget_inr": "AUDIT_BUDGET_ZERO",
    "diameter_mm": "AUDIT_PIPE_DIAMETER_NONSTANDARD",
    "pipe_diameter_mm": "AUDIT_PIPE_DIAMETER_NONSTANDARD",
    "power_hours_per_day": "HYD_POWER_HOURS_INVALID",
    "coordinates": "PLOT_POLYGON_TOO_FEW_POINTS",
    "power_start_local": "REQUEST_VALIDATION_FAILED",
}


class KhetError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message_en: str,
        message_hi: str,
        field: str | None = None,
        retryable: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.message_en = message_en
        self.message_hi = message_hi
        self.field = field
        self.retryable = retryable
        self.details = details

    def body(self) -> dict[str, Any]:
        err: dict[str, Any] = {
            "code": self.code,
            "message_en": self.message_en,
            "message_hi": self.message_hi,
            "field": self.field,
            "retryable": self.retryable,
        }
        if self.details is not None:
            err["details"] = self.details
        return {"error": err}


def error_response(
    status: int,
    code: str,
    message_en: str,
    message_hi: str,
    field: str | None = None,
    retryable: bool = False,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=KhetError(status, code, message_en, message_hi, field, retryable, details).body(),
    )


async def khet_error_handler(_: Request, exc: KhetError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content=exc.body())


async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    errs = exc.errors()
    first = errs[0] if errs else {"loc": (), "msg": ""}
    loc = [str(p) for p in first["loc"] if p not in ("body", "query", "path", "header")]
    field = ".".join(loc) or None
    match = _CODE_IN_MSG.search(str(first.get("msg", "")))
    code = match.group(1) if match else FIELD_CODES.get(loc[-1] if loc else "", "REQUEST_VALIDATION_FAILED")
    return error_response(
        422,
        code,
        "One or more fields are invalid. Check the highlighted value.",
        "एक या अधिक जानकारी गलत है। चिह्नित मान जाँचें।",
        field=field,
        retryable=False,
        details={"error_count": len(errs)},
    )

```
### backend/app/gates/submit.py
```text
from __future__ import annotations

from app.engine.kvk import haversine_km
from app.config import load_settings
from app.errors import KhetError
from app.gates.cascade import normalize_locks
from app.gates.hashing import gate_hash
from app.models.gates import ALL_CHECK_KEYS, GateSubmitRequest, validate_gate_payload
from app.presets import load_preset


def required_checks(n: int, session: dict) -> list[str]:
    inv = (session.get("resources") or {}).get("inventory") or {}
    res = session.get("resources") or {}
    sub = session.get("subsidy") or {}
    if n == 1:
        return ["boundary_matches_field", "crop_and_sowing_confirmed", "area_reasonable_confirmed"]
    if n == 2:
        base = ["kvk_reviewed", "sampling_guide_understood"]
        return base + (
            ["soil_values_copied_from_card"]
            if session["soil"]["mode"] == "shc_card"
            else ["provisional_acknowledged"]
        )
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
            return []
        return ["dealer_quote_obtained", "bis_marks_verified", "net_payable_accepted"]
    return [
        "handover_cards_shared",
        "earthing_verified",
        "ct_sensor_and_relay_installed",
        "live_cutoff_test_done",
    ]


async def submit_gate(tx, gate_id: str, body: GateSubmitRequest, data, clock):
    n = int(gate_id[1:])
    gate = tx.session["gates"][gate_id]
    if gate["status"] not in ("awaiting_hitl", "invalidated"):
        raise KhetError(409, "GATE_NOT_AWAITING", "This gate is not awaiting confirmation.", "यह गेट पुष्टि के लिए तैयार नहीं है।")

    if body.reconfirm and gate["status"] == "invalidated":
        from app.routers.runner import rerun_stage

        await rerun_stage(tx, n, data, clock)
        gate = tx.session["gates"][gate_id]
        stored_checks = gate.get("checks") or {}
        body = body.model_copy(update={"checks": stored_checks})

    if body.input_hash != gate_hash(tx.session, n):
        raise KhetError(409, "GATE_STALE_INPUT", "The gate input has changed.", "गेट की जानकारी बदल गई है।")

    evidence = validate_gate_payload(gate_id, body)
    required = required_checks(n, tx.session)
    missing = [key for key in required if body.checks.get(key) is not True]

    if n == 6 and evidence.get("dry_run_fault_test_passed") is not True:
        missing.append("dry_run_fault_test_passed")
    if missing:
        missing = list(dict.fromkeys(missing))
        raise KhetError(
            422,
            "GATE_CHECKS_INCOMPLETE",
            "Required checks are incomplete.",
            "ज़रूरी जाँचें पूरी नहीं हैं।",
            field="checks",
            details={"missing": missing},
        )

    mode = body.verification_mode
    preset_mode = False
    if mode == "preset_attested":
        preset_id = tx.session.get("preset_id")
        if not preset_id:
            raise KhetError(422, "GATE_CHECKS_UNKNOWN", "preset_attested requires a preset session.", "प्रीसेट सत्र में ही preset_attested मान्य है।")
        try:
            load_preset(load_settings().khet_preset_dir, preset_id)
            preset_mode = True
        except KhetError:
            preset_mode = False
            raise

    if n == 6:
        if tx.session["plan"].get("status") != "compiled":
            raise KhetError(409, "GATE_NOT_AWAITING", "The plan is not compiled.", "योजना अभी तैयार नहीं है।")
        if mode != "electrician_signed" and not preset_mode:
            raise KhetError(
                422,
                "GATE_CHECKS_INCOMPLETE",
                "G6 requires electrician_signed or preset_attested.",
                "G6 में electrician_signed या preset_attested ज़रूरी है।",
                field="verification_mode",
            )
    elif n == 1:
        device_fix = evidence.get("device_fix")
        if mode == "on_site" and device_fix:
            plot = tx.session["plot"]
            distance_m = haversine_km(
                device_fix["lat"],
                device_fix["lng"],
                plot["centroid"]["lat"],
                plot["centroid"]["lng"],
            ) * 1000
            if distance_m <= 150 and device_fix["accuracy_m"] <= 50:
                mode = "on_site"
            else:
                mode = "remote_attested"
                tx.session.setdefault("plan", {})["confidence"] = "reduced"
        elif mode == "on_site":
            mode = "remote_attested"
            tx.session.setdefault("plan", {})["confidence"] = "reduced"
        elif mode == "remote_attested":
            tx.session.setdefault("plan", {})["confidence"] = "reduced"
        elif mode is None:
            mode = "remote_attested"
            tx.session.setdefault("plan", {})["confidence"] = "reduced"
        elif not preset_mode:
            mode = "remote_attested"
            tx.session.setdefault("plan", {})["confidence"] = "reduced"
    elif mode is None:
        mode = "on_site"

    if mode == "preset_attested" and not preset_mode:
        raise KhetError(422, "GATE_CHECKS_UNKNOWN", "preset_attested requires a preset session.", "प्रीसेट सत्र में ही preset_attested मान्य है।")

    gate.update(
        status="passed",
        checks={key: True for key in required},
        evidence=evidence,
        verification_mode=mode,
        verified_at=clock.now_iso(),
        rejected_reason=None,
    )
    normalize_locks(tx.session["gates"])
    if n == 6:
        tx.session["plan"]["status"] = "commissioned"
        tx.session["plan"]["confidence"] = tx.session["plan"].get("confidence", "normal")
    tx.touch(n, clock.now_iso())
    return gate



```
### backend/app/gates/cascade.py
```text
from __future__ import annotations

CASCADE: dict[int, tuple[int, ...]] = {
    1: (4, 5, 6),
    2: (6,),
    3: (4, 5, 6),
    4: (5, 6),
    5: (6,),
    6: (),
}
CENTROID_MOVE_KM = 5.0


def downstream(stage: int, centroid_moved_km: float = 0.0) -> list[int]:
    out = set(CASCADE[stage])
    if stage == 1 and centroid_moved_km > CENTROID_MOVE_KM:
        out.add(2)
    return sorted(out)


def normalize_locks(gates: dict[str, dict]) -> None:
    upstream_ok = True
    for k in range(1, 7):
        gate = gates[f"G{k}"]
        if not upstream_ok and gate["status"] in ("active", "awaiting_hitl"):
            gate["status"] = "locked"
        elif upstream_ok and gate["status"] == "locked":
            gate["status"] = "active"
        upstream_ok = upstream_ok and gate["status"] == "passed"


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
        own.update(status="awaiting_hitl", rejected_reason=None, verified_at=None)
    if changed or not ok:
        for k in downstream(stage, centroid_moved_km):
            gate = gates[f"G{k}"]
            if gate["status"] == "passed":
                gate["status"] = "invalidated"
    normalize_locks(gates)

```
### backend/app/gates/guard.py
```text
from __future__ import annotations

import re
import uuid

from starlette.middleware.base import BaseHTTPMiddleware

from app.errors import error_response

PATH_STAGE = {
    "/v1/kvk/nearest": 2,
    "/v1/soil/classify": 2,
    "/v1/audit/retrofit": 3,
    "/v1/hydraulics/check": 4,
    "/v1/subsidy/match": 5,
    "/v1/plan/compile": 6,
    "/v1/simulator/profile": 6,
}
GATE_SUBMIT = re.compile(r"^/v1/gates/G([1-6])/submit$")


class GateLockMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.method != "POST":
            return await call_next(request)
        path = request.url.path
        stage = PATH_STAGE.get(path)
        if stage is None:
            match = GATE_SUBMIT.match(path)
            if match:
                stage = int(match.group(1))
        if stage is None:
            return await call_next(request)

        try:
            device_id = str(uuid.UUID(request.headers["x-device-id"]))
            session_id = str(uuid.UUID(request.headers["x-session-id"]))
        except (KeyError, TypeError, ValueError, AttributeError):
            return error_response(
                400,
                "SESSION_HEADERS_MISSING",
                "Valid X-Device-Id and X-Session-Id headers are required.",
                "वैध X-Device-Id और X-Session-Id हेडर ज़रूरी हैं।",
                field="headers",
            )
        gates = await request.app.state.store.read_gate_statuses(device_id, session_id) or {}
        for k in range(1, stage):
            if gates.get(f"G{k}", "locked") != "passed":
                code = "PLAN_UPSTREAM_INVALIDATED" if stage == 6 else "GATE_UPSTREAM_LOCKED"
                return error_response(
                    409,
                    code,
                    f"Gate G{k} must be passed before this step.",
                    f"इस चरण से पहले G{k} की पुष्टि ज़रूरी हैं।",
                    field=f"gates.G{k}",
                )
        return await call_next(request)

```
### backend/app/gates/hashing.py
```text
from __future__ import annotations

import hashlib
import json
from typing import Any

FLOAT_DP = 4
COORD_DP = 6


def _norm(value: Any, in_coords: bool = False) -> Any:
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        rounded = round(value, COORD_DP if in_coords else FLOAT_DP)
        if rounded == 0:
            return 0
        return int(rounded) if rounded.is_integer() else rounded
    if isinstance(value, (list, tuple)):
        return [_norm(item, in_coords) for item in value]
    if isinstance(value, dict):
        return {str(key): _norm(item, in_coords or key == "coordinates") for key, item in sorted(value.items())}
    raise TypeError("unhashable type")


def canonical_json(obj: Any) -> str:
    return json.dumps(_norm(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_of(obj: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def request_hash(req: Any) -> str:
    dumped = req.model_dump(mode="json", exclude={"locale", "preset_id"})
    return sha256_of(dumped)


def gate_hash(session: dict, stage: int) -> str:
    if stage == 6:
        upstream = [session["gates"][f"G{k}"].get("input_hash") for k in range(1, 6)]
        return sha256_of(upstream)
    dumped = dict(session["_requests"][str(stage)])
    dumped.pop("locale", None)
    dumped.pop("preset_id", None)
    return sha256_of(dumped)

```
### backend/app/copilot/firewall.py
```text
"""The firewall bounds the set of numbers in a reply, not their meaning."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any

_NUMBER = re.compile(r"\d+(?:,\d{2,3})*(?:\.\d+)?")


def canonical(summary: dict[str, Any]) -> str:
    body = {key: value for key, value in summary.items() if key != "summary_hash"}
    encoded = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _normalise(token: str) -> Decimal:
    return Decimal(token.replace(",", "")).normalize()


def _numbers(text: str) -> set[Decimal]:
    result: set[Decimal] = set()
    for token in _NUMBER.findall(text):
        try:
            result.add(_normalise(token))
        except InvalidOperation:
            continue
    return result


def allowed_numbers(summary: dict[str, Any]) -> set[Decimal]:
    allowed: set[Decimal] = set()

    def visit(value: Any) -> None:
        if value is None or isinstance(value, bool):
            return
        if isinstance(value, (int, float, Decimal)):
            allowed.update(_numbers(str(value)))
        elif isinstance(value, str):
            allowed.update(_numbers(value))
        elif isinstance(value, dict):
            for key, child in value.items():
                allowed.update(_numbers(str(key)))
                if key not in ("summary_hash", "schedule_days"):
                    visit(child)
        elif isinstance(value, (list, tuple)):
            for child in value:
                visit(child)

    visit(summary)
    return allowed


def find_leaks(reply: str, allowed: set[Decimal]) -> list[str]:
    if any(
        unicodedata.category(character) == "Nd" and not character.isascii()
        for character in reply
    ):
        return ["non_latin_digit"]

    leaks = []
    for token in _NUMBER.findall(reply):
        try:
            if _normalise(token) not in allowed:
                leaks.append(token)
        except InvalidOperation:
            leaks.append(token)
    return leaks

```
### backend/app/copilot/llm.py
```text
from __future__ import annotations

import re
from typing import Any

import httpx

SYSTEM_PROMPT = (
    "You are the Khet-OS Co-Pilot. You explain and translate a farmer's irrigation plan. "
    "Use ONLY the JSON supplied by the user message. Never calculate, estimate, round, convert or invent any number. "
    "If the answer is not in the JSON, reply exactly: \"I don't have that in your plan.\" "
    "(in Hindi when locale is hi). Use Latin digits only. Do not write numbers as words. "
    "Do not use numbered lists. Reply in the requested locale in at most 120 words. "
    "Do not give legal, financial or electrical-safety advice beyond the JSON."
)
_PHONE_LIKE = re.compile(r"(?:\d[\s.\-]?){9,}\d")


def scrub(question: str) -> str:
    return _PHONE_LIKE.sub("[removed]", question)[:400]


async def ask_llm(
    base_url: str,
    api_key: str,
    model: str,
    summary_json: str,
    question: str,
    locale: str,
) -> str:
    payload: dict[str, Any] = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 260,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"locale={locale}\nPLAN_JSON={summary_json}\n"
                    f"QUESTION={scrub(question)}"
                ),
            },
        ],
    }
    async with httpx.AsyncClient(timeout=8.0) as client:
        response = await client.post(
            f"{base_url.rstrip('/')}/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {api_key}"},
        )
    response.raise_for_status()
    try:
        provider_payload = response.json()
        content = provider_payload["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ValueError("bad provider payload") from exc
    if not isinstance(content, str):
        raise ValueError("bad provider payload")
    return content.strip()

```
### backend/app/copilot/fallback.py
```text
from __future__ import annotations


def inr(n: int) -> str:
    value = str(abs(int(n)))
    if len(value) > 3:
        head, tail, groups = value[:-3], value[-3:], []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        value = ",".join(groups + [tail])
    return ("-" if n < 0 else "") + value


def fallback_reply(summary: dict, locale: str) -> str:
    hydraulics = summary["hydraulics"]
    subsidy = summary["subsidy"]
    if locale == "hi":
        return (
            f"आपकी योजना में {hydraulics['zone_count']} ज़ोन हैं और हर ज़ोन लगभग "
            f"{hydraulics['zone_run_minutes']} मिनट चलेगा। कुल लागत "
            f"₹{inr(subsidy['gross_inr'])}, सब्सिडी "
            f"₹{inr(subsidy['pmksy_subsidy_inr'])}, आपका भुगतान "
            f"₹{inr(subsidy['net_payable_inr'])}। डीलर से केवल मंडी कार्ड में "
            "लिखी चीज़ें ही खरीदें।"
        )
    return (
        f"Your plan has {hydraulics['zone_count']} zones, each running about "
        f"{hydraulics['zone_run_minutes']} minutes. Gross cost is "
        f"₹{inr(subsidy['gross_inr'])}, subsidy "
        f"₹{inr(subsidy['pmksy_subsidy_inr'])}, and you pay "
        f"₹{inr(subsidy['net_payable_inr'])}. Buy only the items listed on the "
        "Mandi card."
    )

```
### backend/app/routers/copilot.py
```text
from __future__ import annotations

import asyncio
import json
import logging

import httpx
from fastapi import APIRouter, Depends

from app.copilot.fallback import fallback_reply
from app.copilot.firewall import allowed_numbers, find_leaks
from app.copilot.llm import ask_llm
from app.copilot.summary import build_verified_summary
from app.deps import Ctx, get_ctx
from app.errors import KhetError
from app.models.copilot import CopilotAnswer, CopilotAsk

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1")


@router.post("/copilot/ask", response_model=CopilotAnswer)
async def ask(body: CopilotAsk, ctx: Ctx = Depends(get_ctx)) -> CopilotAnswer:
    session = await ctx.store.read_session(ctx.device_id, ctx.session_id)
    if session is None or (session.get("plan") or {}).get("status") not in (
        "compiled",
        "commissioned",
    ):
        raise KhetError(
            409,
            "COPILOT_NO_VERIFIED_SUMMARY",
            "Compile your plan first.",
            "पहले अपनी योजना तैयार करें।",
        )
    if not await ctx.store.copilot_hit(
        ctx.device_id, ctx.session_id, limit=10
    ):
        raise KhetError(
            429,
            "COPILOT_RATE_LIMITED",
            "10 questions per hour reached.",
            "प्रति घंटा 10 प्रश्न की सीमा पूरी हुई।",
            retryable=True,
        )

    summary = build_verified_summary(session, body.locale)
    summary_hash = summary["summary_hash"]

    def fallback(error: str) -> CopilotAnswer:
        return CopilotAnswer(
            answer=fallback_reply(summary, body.locale),
            source="fallback",
            error=error,
            summary_hash=summary_hash,
        )

    if not ctx.settings.llm_api_key:
        return fallback("COPILOT_OFFLINE_FAQ")

    summary_json = json.dumps(
        summary, ensure_ascii=False, separators=(",", ":")
    )
    try:
        reply = await ask_llm(
            ctx.settings.llm_base_url,
            ctx.settings.llm_api_key,
            ctx.settings.llm_model,
            summary_json,
            body.question,
            body.locale,
        )
    except Exception as exc:
        logger.exception("Co-Pilot provider request failed")
        error = (
            "COPILOT_TIMEOUT"
            if isinstance(exc, (httpx.HTTPError, asyncio.TimeoutError))
            else "COPILOT_NUMERIC_LEAK_BLOCKED"
        )
        return fallback(error)

    if find_leaks(reply, allowed_numbers(summary)):
        return fallback("COPILOT_NUMERIC_LEAK_BLOCKED")
    return CopilotAnswer(
        answer=reply,
        source="llm",
        error=None,
        summary_hash=summary_hash,
    )

```
### backend/app/routers/stages.py
```text
from fastapi import APIRouter, Depends

from app.deps import Ctx, get_ctx
from app.engine import audit, geo, hydraulics, kvk, soil, subsidy
from app.models.stage1 import PlotAnalyzeRequest
from app.models.stage2 import KvkNearestRequest, SoilClassifyRequest
from app.models.stage3 import AuditRetrofitRequest
from app.models.stage4 import HydraulicsRequest
from app.models.stage5 import SubsidyMatchRequest
from app.routers.runner import run_stage

router = APIRouter(prefix="/v1")


@router.post("/plot/analyze")
async def plot_analyze(req: PlotAnalyzeRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=1, req=req, engine=geo.analyze_plot, creates_session=True)


@router.post("/kvk/nearest")
async def kvk_nearest(req: KvkNearestRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=2, req=req, engine=kvk.nearest, gated=False)


@router.post("/soil/classify")
async def soil_classify(req: SoilClassifyRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=2, req=req, engine=soil.classify)


@router.post("/audit/retrofit")
async def audit_retrofit(req: AuditRetrofitRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=3, req=req, engine=audit.retrofit)


@router.post("/hydraulics/check")
async def hydraulics_check(req: HydraulicsRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=4, req=req, engine=hydraulics.check)


@router.post("/subsidy/match")
async def subsidy_match(req: SubsidyMatchRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=5, req=req, engine=subsidy.match)

```
### backend/app/routers/runner.py
```text
from __future__ import annotations

import inspect

from app.engine import audit, geo, hydraulics, kvk, plan, soil, subsidy
from app.engine.result import EngineResult
from app.gates.cascade import apply_stage_result
from app.gates.hashing import gate_hash, request_hash
from app.models.envelope import build_envelope
from app.models.stage1 import PlotAnalyzeRequest
from app.models.stage2 import SoilClassifyRequest
from app.models.stage3 import AuditRetrofitRequest
from app.models.stage4 import HydraulicsRequest
from app.models.stage5 import SubsidyMatchRequest
from app.models.stage6 import PlanCompileRequest


async def execute_stage(
    tx,
    *,
    stage: int,
    req,
    engine,
    data,
    clock,
    gated: bool = True,
    new_hash: str | None = None,
):
    tx.assert_unlocked(stage)
    tx.merge(req.session_patch(), keep_existing_on_none=False)
    if gated:
        tx.session["_requests"][str(stage)] = req.model_dump(mode="json")
    result = engine(req, tx.session, data, clock)
    if inspect.isawaitable(result):
        result = await result
    tx.merge(result.sections, keep_existing_on_none=True)
    if gated:
        hash_value = (
            new_hash
            if new_hash is not None
            else (request_hash(req) if stage < 6 else gate_hash(tx.session, 6))
        )
        apply_stage_result(
            tx.session["gates"],
            stage,
            hash_value,
            result.validation_ok,
            result.reject_code,
            result.centroid_moved_km,
        )
    tx.touch(stage, clock.now_iso())
    return result


async def run_stage(ctx, *, stage: int, req, engine, gated: bool = True, creates_session: bool = False) -> dict:
    async with ctx.store.locked(
        ctx.device_id,
        ctx.session_id,
        create=creates_session,
        locale=getattr(req, "locale", "en"),
        preset_id=getattr(req, "preset_id", None),
    ) as tx:
        result = await execute_stage(
            tx,
            stage=stage,
            req=req,
            engine=engine,
            data=ctx.data,
            clock=ctx.clock,
            gated=gated,
        )
    return build_envelope(tx, result.response_sections if result.response_sections is not None else result.sections)


async def rerun_stage(tx, stage: int, data, clock):
    if stage == 1:
        req = PlotAnalyzeRequest.model_validate(tx.session["_requests"]["1"])
        engine = geo.analyze_plot
    elif stage == 2:
        req = SoilClassifyRequest.model_validate(tx.session["_requests"]["2"])
        engine = soil.classify
    elif stage == 3:
        req = AuditRetrofitRequest.model_validate(tx.session["_requests"]["3"])
        engine = audit.retrofit
    elif stage == 4:
        req = HydraulicsRequest.model_validate(tx.session["_requests"]["4"])
        engine = hydraulics.check
    elif stage == 5:
        req = SubsidyMatchRequest.model_validate(tx.session["_requests"]["5"])
        engine = subsidy.match
    else:
        req = PlanCompileRequest()
        engine = compile_plan_engine
    return await execute_stage(
        tx,
        stage=stage,
        req=req,
        engine=engine,
        data=data,
        clock=clock,
        gated=True,
        new_hash=tx.session["gates"][f"G{stage}"]["input_hash"],
    )


async def compile_plan_engine(req, session, data, clock):
    try:
        section = plan.compile_plan(session, data, clock)
    except Exception as exc:
        from app.engine.zones import SplitterError
        if isinstance(exc, SplitterError):
            return EngineResult({}, False, "PLAN_SPLITTER_UNEVEN")
        from app.errors import KhetError
        if isinstance(exc, KhetError) and exc.code == "PLAN_SPLITTER_UNEVEN":
            return EngineResult({}, False, "PLAN_SPLITTER_UNEVEN")
        raise
    full = {"plan": section}
    return EngineResult(full, True, response_sections={"plan": plan.response_view(section)})

```
### backend/app/routers/presets.py
```text
from fastapi import APIRouter, Depends, Query, Request

from app.deps import Ctx, get_ctx
from app.engine import audit, geo, hydraulics, kvk, soil, subsidy
from app.engine.plan import response_view
from app.gates.submit import required_checks, submit_gate
from app.models.envelope import build_envelope
from app.models.gates import GateSubmitRequest
from app.models.stage2 import KvkNearestRequest
from app.models.stage6 import PlanCompileRequest
from app.presets import build_requests, load_preset
from app.routers.runner import execute_stage, compile_plan_engine

router = APIRouter(prefix="/v1")


@router.get("/presets/{preset_id}")
async def get_preset(preset_id: str, request: Request):
    return load_preset(request.app.state.settings.khet_preset_dir, preset_id)


@router.post("/presets/{preset_id}/apply")
async def apply_preset(
    preset_id: str,
    stage: int = Query(default=6, ge=1, le=6),
    ctx: Ctx = Depends(get_ctx),
):
    preset = load_preset(ctx.settings.khet_preset_dir, preset_id)
    reqs = build_requests(preset, ctx.clock.today_ist())

    async with ctx.store.locked(
        ctx.device_id,
        ctx.session_id,
        create=True,
        reset=True,
        locale=preset["locale"],
        preset_id=preset_id,
    ) as tx:
        stage_reached = 1

        r1 = await execute_stage(tx, stage=1, req=reqs.plot, engine=geo.analyze_plot, data=ctx.data, clock=ctx.clock)
        if not r1.validation_ok:
            stage_reached = 1
        else:
            if stage >= 2:
                gate = tx.session["gates"]["G1"]
                required = required_checks(1, tx.session)
                await submit_gate(
                    tx,
                    "G1",
                    GateSubmitRequest(
                        input_hash=gate["input_hash"],
                        checks={key: True for key in required},
                        evidence={},
                        verification_mode="preset_attested",
                    ),
                    ctx.data,
                    ctx.clock,
                )
            if stage >= 2:
                r2kvk = await execute_stage(
                    tx,
                    stage=2,
                    req=KvkNearestRequest(),
                    engine=kvk.nearest,
                    data=ctx.data,
                    clock=ctx.clock,
                    gated=False,
                )
                nearest = r2kvk.sections["kvk"]["nearest"]
                if nearest:
                    reqs.soil.kvk_selected_id = nearest[0]["kvk_id"]
                req2 = await execute_stage(tx, stage=2, req=reqs.soil, engine=soil.classify, data=ctx.data, clock=ctx.clock)
                if not req2.validation_ok:
                    stage_reached = 2
                elif stage >= 3:
                    gate = tx.session["gates"]["G2"]
                    required = required_checks(2, tx.session)
                    nearest = tx.session["kvk"].get("nearest") or []
                    await submit_gate(
                        tx,
                        "G2",
                        GateSubmitRequest(
                            input_hash=gate["input_hash"],
                            checks={key: True for key in required},
                            evidence={"kvk_selected_id": nearest[0]["kvk_id"] if nearest else None},
                            verification_mode="preset_attested",
                        ),
                        ctx.data,
                        ctx.clock,
                    )

        if stage_reached == 1 and r1.validation_ok and stage >= 2:
            stage_reached = 2
        if stage >= 3 and stage_reached == 2:
            r3 = await execute_stage(tx, stage=3, req=reqs.audit, engine=audit.retrofit, data=ctx.data, clock=ctx.clock)
            if not r3.validation_ok:
                stage_reached = 3
            else:
                stage_reached = 3
                if stage >= 4:
                    gate = tx.session["gates"]["G3"]
                    required = required_checks(3, tx.session)
                    await submit_gate(
                        tx,
                        "G3",
                        GateSubmitRequest(
                            input_hash=gate["input_hash"],
                            checks={key: True for key in required},
                            evidence={},
                            verification_mode="preset_attested",
                        ),
                        ctx.data,
                        ctx.clock,
                    )

        if stage >= 4 and stage_reached == 3:
            r4 = await execute_stage(tx, stage=4, req=reqs.hydraulics, engine=hydraulics.check, data=ctx.data, clock=ctx.clock)
            if not r4.validation_ok:
                stage_reached = 4
            else:
                stage_reached = 4
                if stage >= 5:
                    gate = tx.session["gates"]["G4"]
                    required = required_checks(4, tx.session)
                    await submit_gate(
                        tx,
                        "G4",
                        GateSubmitRequest(
                            input_hash=gate["input_hash"],
                            checks={key: True for key in required},
                            evidence={"bucket_runs_l": tx.session["hydraulics"].get("bucket_runs_l", [])},
                            verification_mode="preset_attested",
                        ),
                        ctx.data,
                        ctx.clock,
                    )

        if stage >= 5 and stage_reached == 4:
            r5 = await execute_stage(tx, stage=5, req=reqs.subsidy, engine=subsidy.match, data=ctx.data, clock=ctx.clock)
            if not r5.validation_ok:
                stage_reached = 5
            else:
                stage_reached = 5
                if stage >= 6:
                    gate = tx.session["gates"]["G5"]
                    required = required_checks(5, tx.session)
                    await submit_gate(
                        tx,
                        "G5",
                        GateSubmitRequest(
                            input_hash=gate["input_hash"],
                            checks={key: True for key in required},
                            evidence={"scheme_mode": tx.session["subsidy"].get("scheme_mode", "informational")},
                            verification_mode="preset_attested",
                        ),
                        ctx.data,
                        ctx.clock,
                    )

        if stage >= 6 and stage_reached == 5:
            r6 = await execute_stage(
                tx,
                stage=6,
                req=PlanCompileRequest(),
                engine=compile_plan_engine,
                data=ctx.data,
                clock=ctx.clock,
            )
            if r6.validation_ok:
                stage_reached = 6
            else:
                stage_reached = 6

        for n in range(1, min(stage, 6)):
            gate = tx.session["gates"][f"G{n}"]
            if gate["status"] != "passed" and gate["status"] in ("awaiting_hitl", "invalidated", "rejected"):
                if gate["status"] == "rejected":
                    break
                evidence = {}
                if n == 2:
                    nearest = tx.session["kvk"].get("nearest") or []
                    evidence = {"kvk_selected_id": nearest[0]["kvk_id"] if nearest else None}
                elif n == 4:
                    evidence = {"bucket_runs_l": tx.session["hydraulics"].get("bucket_runs_l", [])}
                elif n == 5:
                    evidence = {
                        "scheme_mode": tx.session["subsidy"].get("scheme_mode", "informational")
                    }
                required = required_checks(n, tx.session)
                body = GateSubmitRequest(
                    input_hash=gate["input_hash"],
                    checks={key: True for key in required},
                    evidence=evidence,
                    verification_mode="preset_attested",
                )
                await submit_gate(tx, f"G{n}", body, ctx.data, ctx.clock)

        data = {}
        for section in ("plot", "crop", "weather", "kvk", "soil", "resources", "hydraulics", "subsidy", "plan"):
            value = tx.session.get(section)
            if value:
                if section == "plan":
                    value = dict(value)
                    value.pop("simulator_profile", None)
                data[section] = value

        import gzip
        import json
        envelope = build_envelope(tx, data)
        envelope["preset_id"] = preset_id
        envelope["stage_reached"] = stage_reached
        if stage_reached == 6:
            size = len(gzip.compress(json.dumps(envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")))
            if size >= 15360:
                envelope["data"]["plan"] = response_view(envelope["data"]["plan"])

    return envelope

```
### backend/app/routers/plan.py
```text
from __future__ import annotations

import gzip
import json

from fastapi import APIRouter, Depends

from app.deps import Ctx, get_ctx
from app.engine.plan import round_plan_coords
from app.models.stage6 import PlanCompileRequest
from app.routers.runner import compile_plan_engine, run_stage

router = APIRouter(prefix="/v1")


@router.post("/plan/compile")
async def plan_compile(req: PlanCompileRequest, ctx: Ctx = Depends(get_ctx)):
    envelope = await run_stage(ctx, stage=6, req=req, engine=compile_plan_engine)
    plan = envelope["data"].get("plan")
    if plan is not None:
        size = len(gzip.compress(json.dumps(envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")))
        if size > 15360:
            rounded = round_plan_coords(plan, 5)
            envelope["data"]["plan"] = rounded
            flags = rounded.setdefault("flags", [])
            if "PAYLOAD_TOO_LARGE" not in flags:
                flags.append("PAYLOAD_TOO_LARGE")
            async with ctx.store.locked(ctx.device_id, ctx.session_id, create=False) as tx:
                stored = round_plan_coords(tx.session["plan"], 5)
                stored_flags = stored.setdefault("flags", [])
                if "PAYLOAD_TOO_LARGE" not in stored_flags:
                    stored_flags.append("PAYLOAD_TOO_LARGE")
                tx.session["plan"] = stored
                tx.touch(6, ctx.clock.now_iso())
    return envelope

```
## 4. Core Frontend Code (Full Contents)
### frontend/.env.example
```text
NEXT_PUBLIC_API_BASE=http://localhost:8000

```
### frontend/next.config.ts
```text
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import withSerwist from "@serwist/next";

const presetDir = path.join(process.cwd(), "..", "public", "presets");
const presetEntries = fs.readdirSync(presetDir).filter((name) => name.endsWith(".json")).map((name) => ({
  url: `/presets/${name}`,
  revision: crypto.createHash("md5").update(fs.readFileSync(path.join(presetDir, name))).digest("hex"),
}));

export default withSerwist({
  swSrc: "src/app/sw.ts",
  swDest: "public/sw.js",
  disable: process.env.NODE_ENV === "development",
  additionalPrecacheEntries: [
    { url: "/offline", revision: crypto.randomUUID() },
    { url: "/data/crops.json", revision: crypto.randomUUID() },
    { url: "/data/kvk_directory.json", revision: crypto.randomUUID() },
    { url: "/data/catalog_and_rules.json", revision: crypto.randomUUID() },
    { url: "/data/i18n.en.json", revision: crypto.randomUUID() },
    { url: "/data/i18n.hi.json", revision: crypto.randomUUID() },
    ...presetEntries,
  ],
})({
  reactStrictMode: true,
  poweredByHeader: false,
  eslint: { ignoreDuringBuilds: true },
});

```
### frontend/package.json
```text
{
  "name": "khet-os-frontend",
  "private": true,
  "scripts": {
    "predev": "node scripts/sync-public.mjs",
    "prebuild": "node scripts/sync-public.mjs",
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "typecheck": "tsc --noEmit",
    "lint": "node scripts/check-ui.mjs && tsc --noEmit",
    "test": "vitest run",
    "check:budget": "node scripts/check-budget.mjs"
  },
  "dependencies": {
    "next": "15.1.6",
    "react": "19.0.0",
    "react-dom": "19.0.0",
    "leaflet": "1.9.4",
    "@turf/area": "7.2.0",
    "@serwist/next": "9.0.11",
    "serwist": "9.0.11"
  },
  "devDependencies": {
    "typescript": "5.7.2",
    "vitest": "2.1.8",
    "tailwindcss": "3.4.17",
    "postcss": "8.4.49",
    "autoprefixer": "10.4.20",
    "@types/react": "19.0.2",
    "@types/react-dom": "19.0.2",
    "@types/node": "22.10.2",
    "@types/leaflet": "1.9.14"
  }
}

```
### frontend/src/app/sw.ts
```text
import { defaultCache } from "@serwist/next/worker";
import type { PrecacheEntry, SerwistGlobalConfig } from "serwist";
import { Serwist, CacheFirst, NetworkFirst, CacheableResponsePlugin, ExpirationPlugin } from "serwist";

declare global { interface WorkerGlobalScope extends SerwistGlobalConfig { __SW_MANIFEST: (PrecacheEntry|string)[] } }
declare const self: ServiceWorkerGlobalScope;

const serwist = new Serwist({
  precacheEntries: self.__SW_MANIFEST,
  skipWaiting: true,
  clientsClaim: true,
  navigationPreload: false,
  runtimeCaching: [
    { matcher: ({url}) => url.hostname==="server.arcgisonline.com" && url.pathname.includes("/World_Imagery/"), handler:new CacheFirst({cacheName:"esri-tiles-v1",plugins:[new CacheableResponsePlugin({statuses:[200]}),new ExpirationPlugin({maxEntries:60,maxAgeSeconds:30*24*3600,purgeOnQuotaError:true})]}), method:"GET"},
    { matcher: ({url,request}) => request.method==="GET"&&(url.pathname==="/v1/health"||url.pathname.startsWith("/v1/presets/")), handler:new NetworkFirst({cacheName:"api-get-v1",networkTimeoutSeconds:3}), method:"GET"},
    ...defaultCache,
  ],
  fallbacks:{entries:[{url:"/offline",matcher:({request})=>request.destination==="document"}]},
});
serwist.addEventListeners();

```
### frontend/src/lib/api.ts
```text
import type { AuditRetrofitRequest, CopilotAnswer, GateState, GateSubmitBody, HydraulicsRequest, KvkNearestRequest, Locale, PlotAnalyzeRequest, PresetApplyResponse, SimulatorProfileResponse, SoilClassifyRequest, SubsidyMatchRequest } from "@/types/khet";
interface ApiEnvelope<T> { data:T; gates:Record<string,GateState>; stage_updated_at:string; server_time:string }

export class ApiError extends Error {
  constructor(public status: number, public code: string, public field: string | null = null, public details: Record<string, unknown> = {}) {
    super(code);
  }
}
const base = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export function safeUuid(): string {
  const cryptoObject = globalThis.crypto;
  if (typeof cryptoObject?.randomUUID === "function") return cryptoObject.randomUUID();
  const bytes = new Uint8Array(16);
  cryptoObject.getRandomValues(bytes);
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0,8)}-${hex.slice(8,12)}-${hex.slice(12,16)}-${hex.slice(16,20)}-${hex.slice(20)}`;
}
function deviceId() {
  let value = localStorage.getItem("khet_device_id");
  if (!value) { value = safeUuid(); localStorage.setItem("khet_device_id", value); }
  return value;
}
export function sessionId() {
  let value = localStorage.getItem("khet_session_id");
  if (!value) { value = safeUuid(); localStorage.setItem("khet_session_id", value); }
  return value;
}
export function setSessionId(value: string) { localStorage.setItem("khet_session_id", value); }
async function request<T>(path: string, init: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${base}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        "X-Device-Id": deviceId(),
        "X-Session-Id": sessionId(),
        ...init.headers,
      },
    });
  } catch (error) {
    if (error instanceof TypeError) throw new ApiError(503, "OFFLINE_NO_RECOMPUTE");
    throw error;
  }
  if (!response.ok) {
    let payload: {error:{code:string;field:string|null;details?:Record<string,unknown>}} | null = null;
    try { payload = await response.json(); } catch { payload = null; }
    throw new ApiError(response.status, payload?.error.code ?? "REQUEST_VALIDATION_FAILED", payload?.error.field ?? null, payload?.error.details ?? {});
  }
  return response.json() as Promise<T>;
}
export const post = <T>(path: string, body: unknown): Promise<T> => request<T>(path, { method: "POST", body: JSON.stringify(body) });
export const get = <T>(path: string): Promise<T> => request<T>(path, { method: "GET" });

export const analyzePlot = (body: PlotAnalyzeRequest) => post<ApiEnvelope<{plot:unknown;crop:unknown;weather:unknown}>>("/v1/plot/analyze", body);
export const kvkNearest = (body: KvkNearestRequest) => post<ApiEnvelope<{kvk:unknown;soil:unknown}>>("/v1/kvk/nearest", body);
export const soilClassify = (body: SoilClassifyRequest) => post<ApiEnvelope<{soil:unknown}>>("/v1/soil/classify", body);
export const auditRetrofit = (body: AuditRetrofitRequest) => post<ApiEnvelope<{resources:unknown}>>("/v1/audit/retrofit", body);
export const hydraulicsCheck = (body: HydraulicsRequest) => post<ApiEnvelope<{hydraulics:unknown}>>("/v1/hydraulics/check", body);
export const subsidyMatch = (body: SubsidyMatchRequest) => post<ApiEnvelope<{subsidy:unknown}>>("/v1/subsidy/match", body);
export const compilePlan = () => post<ApiEnvelope<{plan:unknown}>>("/v1/plan/compile", {});
export const simulatorProfile = () => post<ApiEnvelope<{plan:{simulator_profile:SimulatorProfileResponse}}>>("/v1/simulator/profile", {});
export const submitGate = (gateId: string, body: GateSubmitBody) => post<ApiEnvelope<{gate:unknown;plan_status:string|null}>>(`/v1/gates/${gateId}/submit`, body);
export const applyPreset = (presetId: string, stage: number) => post<PresetApplyResponse>(`/v1/presets/${presetId}/apply?stage=${stage}`, {});
export const copilotAsk = (question: string, locale: Locale) => post<CopilotAnswer>("/v1/copilot/ask", {locale, question});
export const health = () => get<{data_version:string;server_time:string}>("/v1/health");

```
### frontend/src/lib/session.tsx
```text
"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { Envelope, GateState, Locale, PlanCompiled, PlotSection, CropSection, WeatherSection, SoilSection, KvkSection, ResourcesSection, HydraulicsSection, SubsidySection, PresetApplyResponse } from "@/types/khet";
import { ApiError, applyPreset as requestPreset, safeUuid, setSessionId } from "./api";
import { loadLocale, setLocale } from "./i18n";

export interface Snapshot {
  session_id: string; preset_id: string | null;
  plot: PlotSection | null; crop: CropSection | null; weather: WeatherSection | null;
  soil: SoilSection | null; kvk: KvkSection | null; resources: ResourcesSection | null;
  hydraulics: HydraulicsSection | null; subsidy: SubsidySection | null;
  plan: PlanCompiled | null; gates: Record<string, GateState>;
  stage_updated_at: string | null; simProfile: unknown | null;
}
function emptySnapshot(): Snapshot {
  return { session_id: safeUuid(), preset_id: null, plot:null,crop:null,weather:null,soil:null,kvk:null,resources:null,hydraulics:null,subsidy:null,plan:null,gates:{},stage_updated_at:null,simProfile:null };
}
interface ContextValue {
  locale: Locale; snapshot: Snapshot; activePresetId: string|null; online:boolean; i18nVersion:number;
  setLocale: (locale:Locale)=>void; applyEnvelope:(env:Envelope<unknown> & {preset_id?:string})=>Promise<void>;
  applyPreset:(presetId:string,stage:number)=>Promise<PresetApplyResponse>;
  callStage:<T>(fn:()=>Promise<Envelope<T>>)=>Promise<Envelope<T>|null>;
  resetSession:()=>void; loading:boolean; ready:boolean; error:string|null;
}
const Context = createContext<ContextValue|null>(null);

export function SessionProvider({children}:{children:ReactNode}) {
  const [locale, updateLocale] = useState<Locale>(() => typeof window !== "undefined" && localStorage.getItem("khet_locale")==="hi" ? "hi" : "en");
  const [snapshot, setSnapshot] = useState<Snapshot>(emptySnapshot);
  const [online, setOnline] = useState(true);
  const [loading, setLoading] = useState(false);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string|null>(null);
  const pendingSnapshotCommits = useRef<Array<{stage_updated_at:string;resolve:()=>void}>>([]);
  const readyWaiters = useRef<Array<()=>void>>([]);
  const [i18nVersion,setI18nVersion] = useState(0);

  useEffect(() => {
    setOnline(navigator.onLine);
    const restore = () => setOnline(navigator.onLine);
    window.addEventListener("online", restore); window.addEventListener("offline", restore);
    const raw = localStorage.getItem("khet_snapshot_v1");
    if (raw) {
      try { const restored = JSON.parse(raw) as Snapshot; setSnapshot(restored); setSessionId(restored.session_id); } catch { localStorage.removeItem("khet_snapshot_v1"); }
    }
    setReady(true);
    return () => { window.removeEventListener("online", restore); window.removeEventListener("offline", restore); };
  }, []);

  useEffect(() => {
    if (!ready) return;
    localStorage.setItem("khet_snapshot_v1", JSON.stringify(snapshot));
    setSessionId(snapshot.session_id);
    readyWaiters.current.splice(0).forEach((resolve) => resolve());
    pendingSnapshotCommits.current = pendingSnapshotCommits.current.filter((pending) => {
      if (pending.stage_updated_at !== snapshot.stage_updated_at) return true;
      pending.resolve();
      return false;
    });
  }, [snapshot,ready]);

  useEffect(() => {
    let active = true;
    void (async () => {
      await loadLocale("en");
      if (!active) return;
      if (locale === "hi") await loadLocale("hi");
      if (!active) return;
      setLocale(locale);
      setI18nVersion((version)=>version+1);
    })();
    return () => { active = false; };
  }, [locale]);
  const changeLocale = useCallback((value:Locale) => { updateLocale(value); }, []);
  const waitForReady = useCallback(() => ready
    ? Promise.resolve()
    : new Promise<void>((resolve) => readyWaiters.current.push(resolve)), [ready]);
  const applyEnvelope = useCallback((env:Envelope<unknown> & {preset_id?:string}) => new Promise<void>((resolve) => {
    pendingSnapshotCommits.current.push({stage_updated_at:env.stage_updated_at,resolve});
    setSnapshot((old) => {
      const next = { ...old };
      const data = env.data as Record<string, unknown>;
      for (const section of ["plot","crop","weather","soil","kvk","resources","hydraulics","subsidy","plan","simProfile"]) {
        const value = data[section];
        if (value !== null && value !== undefined) {
          const oldValue = (next as unknown as Record<string,unknown>)[section];
          if (oldValue && typeof oldValue === "object" && typeof value === "object") {
            const merged: Record<string,unknown> = { ...(oldValue as Record<string,unknown>) };
            for (const [key, item] of Object.entries(value as Record<string,unknown>)) if (item !== null) merged[key] = item;
            (next as unknown as Record<string,unknown>)[section] = merged;
          } else (next as unknown as Record<string,unknown>)[section] = value;
        }
      }
      if (env.preset_id !== undefined) next.preset_id = env.preset_id;
      next.gates = env.gates;
      next.stage_updated_at = env.stage_updated_at;
      return next;
    });
  }), []);
  const commitPreset = useCallback(async (presetId:string, stage:number) => {
    await waitForReady();
    const env = await requestPreset(presetId, stage);
    await applyEnvelope(env);
    return env;
  }, [applyEnvelope,waitForReady]);
  const callStage = useCallback(async <T,>(fn:()=>Promise<Envelope<T>>) => {
    setLoading(true); setError(null);
    try { const env = await fn(); await applyEnvelope(env); return env; }
    catch (cause) { setError(cause instanceof ApiError ? cause.code : "REQUEST_VALIDATION_FAILED"); return null; }
    finally { setLoading(false); }
  }, [applyEnvelope]);
  const resetSession = useCallback(() => {
    const fresh = emptySnapshot(); setSnapshot(fresh); setSessionId(fresh.session_id); localStorage.removeItem("khet_snapshot_v1");
  }, []);
  const value = useMemo(() => ({
    locale, snapshot, activePresetId:snapshot.preset_id, online, i18nVersion, setLocale:changeLocale,
    applyEnvelope, applyPreset:commitPreset, callStage, resetSession, loading, ready, error,
  }), [locale,snapshot,online,i18nVersion,changeLocale,applyEnvelope,commitPreset,callStage,resetSession,loading,ready,error]);
  return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function useKhet() {
  const value = useContext(Context);
  if (!value) throw new Error("useKhet used outside SessionProvider");
  return value;
}

```
### frontend/src/lib/gates.ts
```text
import type { Snapshot } from "./session";

export function requiredChecks(n: number, snapshot: Snapshot): string[] {
  const mode = snapshot.soil?.mode;
  const subsidy = snapshot.subsidy;
  const checks: Record<number,string[]> = {
    1:["boundary_matches_field","crop_and_sowing_confirmed","area_reasonable_confirmed"],
    2: mode === "district_baseline"
      ? ["kvk_reviewed","sampling_guide_understood","provisional_acknowledged"]
      : ["kvk_reviewed","sampling_guide_understood","soil_values_copied_from_card"],
    3:["inventory_physically_seen","pump_nameplate_read","pipe_measured","spare_phone_tested"],
    4:["bucket_test_physically_done","pipe_measurements_confirmed","power_hours_confirmed"],
    5: subsidy?.scheme_mode === "informational" ? [] : ["dealer_quote_obtained","bis_marks_verified","net_payable_accepted"],
    6:["handover_cards_shared","earthing_verified","ct_sensor_and_relay_installed","live_cutoff_test_done"],
  };
  return checks[n] ?? [];
}
export function gateKeysForGate(n:number) { return requiredChecks(n, {} as Snapshot); }
export function isStageReachable(n:number, snapshot:Snapshot):boolean {
  if (snapshot.preset_id) return true;
  if (n === 1) return true;
  return snapshot.gates[`G${n-1}`]?.status === "passed";
}

```
### frontend/src/types/khet.ts
```text
export type Locale = "en" | "hi";
export type GateStatus = "locked" | "active" | "awaiting_hitl" | "passed" | "rejected" | "invalidated";
export type VerificationMode = "on_site" | "remote_attested" | "preset_attested" | "electrician_signed";

export interface GateState {
  gate_id: "G1" | "G2" | "G3" | "G4" | "G5" | "G6";
  stage: number;
  status: GateStatus;
  verification_mode: VerificationMode | null;
  checks: Record<string, boolean>;
  evidence: Record<string, unknown>;
  input_hash: string;
  verified_at: string | null;
  rejected_reason: string | null;
}
export interface ErrorBody {
  error: { code: string; message_en: string; message_hi: string; field: string | null; retryable: boolean; details?: Record<string, unknown> };
}
export interface Envelope<T> {
  data: T;
  gates: Record<string, GateState>;
  stage_updated_at: string;
  server_time: string;
}

export interface PlotSection {
  pin: { lat: number; lng: number; accuracy_m: number | null };
  polygon: { type: "Polygon"; coordinates: number[][][] };
  area_m2: number; area_ha: number; area_acres: number; area_bigha: number;
  ha_per_bigha_used: number; bigha_basis: string; area_source: string;
  centroid: { lat: number; lng: number }; state_code: string; bigha_state_code: string;
  district_code: string; ha_per_bigha_override: number | null; validation_flags: string[];
}
export interface CropSection {
  crop_id: string; sowing_date: string; days_after_sowing: number; growth_stage: string;
  kc_today: number; total_cycle_days: number; recommended_method: string;
}
export interface WeatherSection {
  source: string; fetched_at: string | null;
  daily: Array<{ date: string; precip_mm: number; et0_mm: number }>;
  rain_7d_mm: number; effective_rain_7d_mm: number; et0_7d_mm: number;
  net_irrigation_need_7d_mm: number;
}
export interface KvkItem {
  kvk_id: string; name: string; host_institution: string | null; district: string;
  distance_km: number; phone: string | null; soil_testing_lab: boolean;
  coord_precision: string; tel_uri: string | null; geo_uri: string;
}
export interface SamplingPlan {
  composite_samples: number; points_per_composite: number; depth_cm: number;
  points: { type: "FeatureCollection"; features: Array<{ type: "Feature"; geometry: { type: "Point"; coordinates: number[] }; properties: { composite_id: string; sequence: number } }> };
}
export interface KvkSection { nearest: KvkItem[]; kvk_selected_id: string | null; flags: string[] }
export interface SoilSection {
  mode: string; confidence: string; sample_status: string; district_code: string | null;
  baseline_source: string | null; shc_issue_date: string | null; n_kg_ha: number;
  p_kg_ha: number; k_kg_ha: number; ph: number; ec_ds_m: number; oc_pct: number;
  n_class: string; p_class: string; k_class: string; ph_class: string; ec_class: string;
  oc_class: string; advisory_flags: string[]; sampling_plan: SamplingPlan | null;
}
export interface InventorySection {
  pump: { present: boolean; pump_type: string | null; hp: number | null; starter_type: string | null; age_years: number; reuse_status: string; starter_reuse_status: string };
  mainline: { present: boolean; diameter_mm: number | null; length_m: number | null; material: string | null; reuse_status: string };
  filter: { present: boolean; reuse_status: string };
  sump_tank_l: number; existing_drip_ha: number; existing_sprinkler_ha: number;
}
export interface ResourcesSection {
  budget_inr: number; budget_inr_per_ha: number; budget_band: string; smartphone_comfort: string;
  ui_mode: string; network_type: string; has_spare_android: boolean;
  spare_android: { android_version: number; ram_gb: number } | null; gateway_qualified: boolean;
  inventory: InventorySection; retrofit_flags: string[];
}
export interface HydraulicsSection {
  q_lph: number; velocity_m_s: number; velocity_class: string; hf_per_100m: number;
  friction_class: string; zone_count: number; zone_area_ha: number;
  zone_run_minutes: number; total_run_minutes: number; water_sufficiency: string;
  deficit_pct: number; planned_area_ha: number; deficit_resolution: string | null;
  flags: string[]; [key: string]: unknown;
}
export interface KusumSection {
  component: string | null; eligible: boolean; eligible_hp_for_cfa: number | null;
  indicative_cfa_inr: number | null; reason: string | null; note: string; note_hi: string;
}
export interface SubsidySection {
  gross_inr: number; pmksy_subsidy_inr: number; net_payable_inr: number; affordable: boolean;
  subsidy_rate_pct: number; subsidy_area_ha: number; not_subsidised_inr: number;
  price_basis: string; scheme_mode: string; kusum: KusumSection; flags: string[];
  [key: string]: unknown;
}
export interface BomLine { sku_id: string; name_en: string; name_hi: string; unit: string; required_qty: number; reused_qty: number; delta_qty: number; reuse_status: string; unit_price_inr: number; line_total_inr: number; pmksy_eligible: boolean; bis_required: boolean; bis_standard_ref: string | null; zone_ids: string[] }
export interface ReusedItem { sku_id: string; name_en: string; name_hi: string; reused_qty: number; reuse_status: string }
export interface OptionalLine { sku_id: string; name_en: string; name_hi: string; unit_price_inr: number; counted_in_gross: false }
export interface Zone { zone_id: string; valve_id: string; area_ha: number; zone_area_ha: number; run_minutes: number; start_time_local: string; polygon: { type: "Polygon"; coordinates: number[][][] } }
export interface ScheduleDay { day: number; date: string; owner: string; title_en: string; title_hi: string; tasks: Array<{en:string;hi:string}> }
export interface IrrigationSlot { zone_id: string; start_time_local: string; run_minutes: number }
export interface BilingualText { en: string; hi: string }
export interface MandiCard { issued_on: string; crop_id: string; crop_name_en: string; crop_name_hi: string; area_ha: number; area_acres: number; zone_count: number; zone_area_ha: number; delta_line_count: number; gross_inr: number; price_basis: string; reused_do_not_sell: BilingualText[]; docs_required: BilingualText[]; bis_note: BilingualText; disclaimer: BilingualText }
export interface ElectricianCard { pump_type: string|null; starter_type: string; electrician_check_flag: boolean; rated_current_a: number; dry_run_threshold_a: number; overcurrent_threshold_a: number; wiring_steps: Array<{step:number;text:BilingualText}>; safety_line: BilingualText }
export interface SimulatorProfile {
  basis: string; rated_current_a: number; dry_run_threshold_a: number; overcurrent_threshold_a: number;
  dry_run_confirm_s: number; dry_run_sim_current_a: number; series: Array<{ tick: number; zone_id: string; valve_id: string; current_a: number; flow_lph: number }>;
}
export interface SimulatorProfileResponse {
  profile_basis: "electric"|"equivalent_electric_demo"; rated_current_a: number;
  dry_run_threshold_a: number; overcurrent_threshold_a: number; dry_run_confirm_s: number;
  dry_run_sim_current_a: number; expected_flow_lph: number; dry_flow_threshold_lph: number;
  cooldown_s: number; series_len: number; current_a_series: number[]; flow_lph_series: number[];
  voltage_v_series: number[]; soil_moisture_pct_series: number[]; dry_current_a_series: number[];
  dry_flow_lph_series: number[]; zones: Array<{zone_id:string;valve_id:string;run_minutes:number}>;
}
export interface PlanCompiled {
  status: string; confidence: string; zone_count: number; zones: Zone[]; delta_bom: BomLine[];
  reused_items: ReusedItem[]; optional_lines: OptionalLine[]; gross_inr: number;
  flags: string[]; mandi_card: MandiCard; electrician_card: ElectricianCard;
  schedule_7d: ScheduleDay[]; irrigation_schedule: IrrigationSlot[];
  simulator_profile: SimulatorProfileResponse | null; [key: string]: unknown;
}

export interface PlotAnalyzeRequest { locale: Locale; preset_id?: string; pin: {lat:number;lng:number;accuracy_m:number|null}; polygon:{type:"Polygon";coordinates:number[][][]}; state_code:string|null; bigha_state_code:string|null; district_code:string|null; ha_per_bigha_override:number|null; crop_id:string; sowing_date:string }
export interface KvkNearestRequest { kvk_selected_id?: string }
export interface SoilClassifyRequest { mode:string; sample_status:string; n_kg_ha?:number|null; p_kg_ha?:number|null; k_kg_ha?:number|null; ph?:number|null; ec_ds_m?:number|null; oc_pct?:number|null; shc_issue_date?:string|null; district_code?:string|null; kvk_selected_id?:string|null }
export interface AuditRetrofitRequest { budget_inr:number; smartphone_comfort:string; network_type:string; has_spare_android:boolean; spare_android:{android_version:number;ram_gb:number}|null; inventory: InventorySection }
export interface HydraulicsRequest { water_source:string; pump_hp?:number|null; planned_pump_hp?:number|null; planned_pump_type?:string|null; pipe_diameter_mm:number; pipe_material:string; distance_m:number; power_source:string; power_start_local:string; power_hours_per_day?:number|null; container_capacity_l:number; bucket_runs_l:number[]; irrigation_method:string|null; planned_area_ha?:number|null; deficit_resolution?:string|null; design_et0_mm_day_seed?:number|null }
export interface SubsidyMatchRequest { total_landholding_ha:number|null; dealer_quote_inr:number|null; subsidy_pursued:boolean; docs_ready:{land_record:boolean;id_proof:boolean;bank_passbook:boolean;dealer_quote:boolean}; bis_marks_verified:boolean; phase_zone_ids:string[]; upsize_mainline:boolean }
export interface PlanCompileRequest { [key:string]: never }
export interface GateSubmitBody { input_hash:string; checks:Record<string,boolean>; evidence:Record<string,unknown>; verification_mode:VerificationMode|null; reconfirm:boolean }
export interface PresetApplyResponse extends Envelope<{plot:Record<string,unknown>|null;crop:Record<string,unknown>|null;weather:Record<string,unknown>|null;soil:Record<string,unknown>|null;kvk:Record<string,unknown>|null;resources:Record<string,unknown>|null;hydraulics:Record<string,unknown>|null;subsidy:Record<string,unknown>|null;plan:Record<string,unknown>|null}> { preset_id:string; stage_reached:number }
export interface CopilotAnswer { answer:string; source:"llm"| "fallback"; error:string|null; summary_hash:string }

```
## 5. Contract & Doc Drift Check
### Backend Pydantic models and route declarations
```text
MODEL FILE: backend/app/models/__init__.py
MODEL FILE: backend/app/models/common.py
MODEL FILE: backend/app/models/copilot.py
MODEL FILE: backend/app/models/envelope.py
MODEL FILE: backend/app/models/gates.py
MODEL FILE: backend/app/models/session.py
MODEL FILE: backend/app/models/stage1.py
MODEL FILE: backend/app/models/stage2.py
MODEL FILE: backend/app/models/stage3.py
MODEL FILE: backend/app/models/stage4.py
MODEL FILE: backend/app/models/stage5.py
MODEL FILE: backend/app/models/stage6.py
ROUTER FILE: backend/app/routers/__init__.py
ROUTER FILE: backend/app/routers/copilot.py
ROUTER FILE: backend/app/routers/gates.py
ROUTER FILE: backend/app/routers/health.py
ROUTER FILE: backend/app/routers/plan.py
ROUTER FILE: backend/app/routers/presets.py
ROUTER FILE: backend/app/routers/runner.py
ROUTER FILE: backend/app/routers/simulator.py
ROUTER FILE: backend/app/routers/stages.py
```
### Exact router path scan
```text
backend\app\routers\copilot.py:22: @router.post("/copilot/ask", response_model=CopilotAnswer)
backend\app\routers\gates.py:16: @router.post("/gates/{gate_id}/submit")
backend\app\routers\health.py:6: @router.get("/health")
backend\app\routers\plan.py:16: @router.post("/plan/compile")
backend\app\routers\presets.py:17: @router.get("/presets/{preset_id}")
backend\app\routers\presets.py:22: @router.post("/presets/{preset_id}/apply")
backend\app\routers\simulator.py:12: @router.post("/simulator/profile")
backend\app\routers\stages.py:15: @router.post("/plot/analyze")
backend\app\routers\stages.py:20: @router.post("/kvk/nearest")
backend\app\routers\stages.py:25: @router.post("/soil/classify")
backend\app\routers\stages.py:30: @router.post("/audit/retrofit")
backend\app\routers\stages.py:35: @router.post("/hydraulics/check")
backend\app\routers\stages.py:40: @router.post("/subsidy/match")
```
### Mismatches found
```text
1. Envelope.stage_updated_at: backend model is dict[str, UtcTimestamp]; frontend Envelope and Snapshot declare string/null.
2. GateState.input_hash: backend GateState input_hash is str | None; frontend GateState declares string.
3. PlanCompiled: backend PlanCompiled has design_area_ha, price_basis, phased, phase_zone_ids, upsize_mainline, bom_empty, compiled_at; frontend PlanCompiled does not declare these fields.
4. PlanCompiled: frontend declares mandi_card, electrician_card, schedule_7d, irrigation_schedule, simulator_profile; backend plan compile response uses plan/PlanSection; no plan field mismatch in endpoint envelope, but frontend PlanCompiled also omits plan-level backend fields above.
5. HandoverCards in Stage6 receives mandi and electrician only, while HandoverCards props require delta: BomLine[]. This is the live npm build/typecheck mismatch.
6. HydraulicsRequest: frontend includes pump_hp, planned_pump_hp, planned_pump_type, pipe_diameter_mm, pipe_material, distance_m, power_source, power_start_local, power_hours_per_day, container_capacity_l, bucket_runs_l, irrigation_method, planned_area_ha, deficit_resolution, design_et0_mm_day_seed. Backend same fields, plus defaults and constraints.
7. HydraulicsSection: frontend omits backend fields water_source, pump_hp, planned_pump_hp, planned_pump_type, pipe_diameter_mm, pipe_material, distance_m, power_start_local, power_hours_per_day, power_hours_defaulted, container_capacity_l, bucket_runs_l, irrigation_method, design_et0_mm_day_seed, run_spread_pct, inner_diameter_mm, friction_loss_m, recommended_pipe_diameter_mm, design_et0_mm_day, etc_peak_mm_day, gross_demand_l_ha_day, total_demand_l_day, effective_run_hours, daily_deliverable_l, irrigable_area_ha_per_day, schedule_fits, required_storage_l. Frontend HydraulicsSection declares only a subset.
8. SubsidySection: frontend omits backend fields normative_cap_inr, eligible_actual_inr, eligible_cost_inr, and may omit exact subset details; backend also has subsidy_pursued, total_landholding_ha, dealer_quote_inr, docs_ready, bis_marks_verified, phase_zone_ids, upsize_mainline.
9. Backend model says data can contain [key:string]: unknown in frontend for Hydraulics/Subsidy, but frontend specific interfaces do not model every backend field.
10. Health: frontend health type has data_version and server_time only; backend HealthResponse also returns status and schema_version.
11. PresetApplyResponse: frontend and backend agree on preset_id/stage_reached and Envelope shape, but section payloads are dict[str,Any]/unknown in both sides.
12. CopilotAnswer: frontend fields answer, source llm|fallback, error, summary_hash match backend CopilotAnswer.
13. PlotAnalyzeRequest: frontend sowing_date is string and backend is dt.date; JSON wire representation is string in both.
14. Backend enforces extra=forbid; frontend preset apply sends no preset sections directly, and frontend request bodies match model fields for listed endpoints.
15. Endpoint set: frontend has health, presets apply, plot, kvk, soil, audit, hydraulics, subsidy, plan compile, simulator profile, gates submit, copilot ask. Backend also exposes preset GET /v1/presets/{preset_id}; frontend api.ts has no wrapper for it, and backend has no runner route in current routers despite presence of runner.py.
```
### docs/04_AUDIT_AND_PATCHES.md unresolved patches/issues reflected in current code
```text
P0-1 explicit routes: reflected; main.py includes explicit include_router calls and no dynamic registry.
P0-2 GateLock non-POST guard and CORS middleware: reflected in guard.py/main.py.
P0-3 DataBundle mutation guard: check app/data/loader.py, app/engine/bom.py and public static loader usage.
P0-4 all request fields in hashes: not fully verifiable as all-request-field parity from hashing.py alone; test_hash_covers_all_request_fields is not listed in collected test filenames.
P0-5 planned area/demand values: tests include plan/golden coverage, but no dedicated test named for the three exact values found in patch text.
P0-6 Preset C full JSON: public/presets/jalna_tomato_0_8ha.json exists.
P0-7 electrical formula contract: inspect live electrics.py and tests for exact formula/rounding.
P0-8 power_start_local: present in backend HydraulicsRequest/HydraulicsSection and frontend HydraulicsRequest.
P0-9 separate i18n en/hi: reflected in public/data and next.config.
P0-10 area tolerance .8%: not established by repository search evidence; no exact tolerance change identified in requested core files.
P0-11 Prompt/process history items: not implementation facts.
P0-12 next@15/react@19/tailwind pins: package.json pins Next/React/Tailwind, but build still npm run next build rather than next build --webpack.
P0-13 SW defaultCache and offline: defaultCache is spread in sw.ts and offline fallback exists; POST handler is absent.
P0-14 deps UUID validation: reflected for device/session IDs; Ctx does not expose client_updated_at and settings lacks allowed_origin field.
P1-1 synthetic reused pump/starter/gateway items: not resolved by a direct flag search in core plan code.
P1-2 sync queue module: no frontend sync.ts was found in the requested or globbed frontend source listing.
P1-3 upsize/phase fields moved to Subsidy: reflected in backend model stage5 and frontend SubsidyMatchRequest declares phase_zone_ids/upsize_mainline.
P1-4 polygon clipping before equal-area split: not established by core output.
P1-5 deficit schedule scaling/DEFICIT_IRRIGATION flag: not established by core output.
P1-6 KUSUM >7.5/7.5 CFA behavior: inspect subsidy engine/model if exact unresolved patch parity is required.
P1-7 ET0 mid-season seed behavior: inspect crop/zone engine, tests.
P1-8 None merge behavior and kvk echo: inspect cascade/session merge.
P1-9 weather AsyncClient lifespan/reset_cache: not established in core files.
P1-10 simulator hp assert: inspect simulator.py.
P1-11 provider Exception wrapping: reflected in copilot router.
P1-12 i18n missing code keys: docs lists C12 keys; current i18n keys must be compared by exact key set.
P1-13 unsupported state validation and i18n: no exact PLOT_STATE_UNSUPPORTED key confirmed in the requested core scan.
P1-14 migration and Supabase RLS: no migrations directory or database migration file found.
P1-15 CI workflow/pip PYTHONPATH/package-lock commit: no .github/workflows directory found; package-lock exists locally and render docker settings partly match.
P1-16 plan_text bilingual block: not found in the core i18n grep.
P2-1 sync simplification queue: absent sync.ts.
P2-2 firewall digits-only: live firewall.py still contains phone-like regex scrubbing and numeric leak detection.
P2-3 plan.display: not declared in frontend PlanCompiled or backend PlanCompiled.
P2-4 gross vs dealer quote: backend subsidy engine explicitly returns catalog gross and dealer quote affects eligible_actual.
P2-5 make_icons.py: no script found in frontend/scripts glob.
P2-6 T-K1 independent fixture formula: test fixtures and geo tests must be inspected for exact implementation.
P2-7 raw Leaflet wrapper: inspect LeafletMap and app usage.
P2-8 docs filenames: docs/04 exists, but 03 backend contract filename check is separate.
```
### Open/unresolved exact issue list in the audit document
```text
Listed i18n code keys missing in audit: AUDIT_NO_PUMP, AUDIT_EXISTING_SYSTEM_CONFLICT, KVK_NONE_IN_STATE_SHARD, KVK_PHONE_MISSING, KVK_COORD_APPROXIMATE, SOIL_EC_HIGH, SOIL_MODE_SWITCH_AFTER_PASS, SUB_LANDHOLDING_MISSING, SUB_QUOTE_BELOW_CAP, SUB_NEGATIVE_NET, GATE_EVIDENCE_INVALID, GATE_CHECKS_UNKNOWN, SESSION_FORBIDDEN, PRESET_NOT_FOUND, PLOT_POLYGON_NOT_CLOSED, COPILOT_OFFLINE_FAQ.
Listed KvkSection.dump shallow-merge issue: kvk_selected_id: None may erase selection.
Listed preset mapping issue: preset extra offsets and nested plot incompatible with extra=forbid and flat PlotAnalyzeRequest.
```
## 6. SaaS Readiness Facts
### Feature matrix
```text
Authentication: no; only UUID session/device header validation and device-to-session ownership in backend/app/deps.py and backend/app/db.py.
Multi-tenancy/user isolation: no application tenant model; session isolation is device/session-keyed with one session owner.
DB migrations: no; MemoryStore only; no migration files or migration runner.
Rate limiting: yes, limited to Co-Pilot at 10 calls per hour per device/session in backend/app/db.py and backend/app/routers/copilot.py.
CORS restrictions: yes, allow_origins from ALLOWED_ORIGIN comma-separated settings, allow GET/POST/OPTIONS and three headers in backend/app/main.py and backend/app/config.py.
LLM token/cost caps: partial; max_tokens=260, provider 10/hour rate limit, no aggregate token/cost budget or account billing control.
Request timeouts: yes, LLM 8 seconds and weather 3 seconds; no general FastAPI middleware request timeout found.
Structured logging/observability: no structured logging/metrics/tracing; Python logging used for provider exceptions in copilot router.
CI/CD workflows (.github/workflows/): no workflow directory or workflow files found.
```
### hardcoded secret risk, fallback/mocks, and static JSON dependencies
```text
Hardcoded secret risk: no production secret value in backend/.env.example or render.yaml; LLM_API_KEY is runtime sync: false.
Hardcoded demo key risk: test files use test-key and mock LLM endpoints only.
Mock/fallback: backend/app/copilot/fallback.py provides local templated fallback.
Mock/fallback: missing LLM key returns COPILOT_OFFLINE_FAQ.
Mock/fallback: provider timeout, malformed payload, or exception returns fallback.
Mock/fallback: weather engine uses cache or public crops climatology fallback.
Static JSON dependency: public/data/crops.json
Static JSON dependency: public/data/kvk_directory.json
Static JSON dependency: public/data/catalog_and_rules.json
Static JSON dependency: public/data/i18n.en.json
Static JSON dependency: public/data/i18n.hi.json
Static JSON dependency: public/presets/nashik_onion_1_5ha.json
Static JSON dependency: public/presets/karnal_wheat_3_2ha.json
Static JSON dependency: public/presets/jalna_tomato_0_8ha.json
Demo/misleading data facts: public/data/crops.json source_note says seed values/illustrative district and state means.
Demo/misleading data facts: catalog data, subsidy, ET0, weather, and BOM values are deterministic demo/static or fallback data paths.
```
