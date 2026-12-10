# Khet-OS

Khet-OS helps farmers plan irrigation, reuse equipment they already own, and prepare a practical installation and subsidy plan. Its calculations are designed to be deterministic and explainable.

## Run the backend

```powershell
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Run the frontend

```powershell
cd frontend
npm install
npm run dev
```

## Run backend tests

```powershell
cd backend
python -m pytest -q
```

## Documentation precedence

`docs/COPILOT_PROMPTS.md` > `docs/04_AUDIT_AND_PATCHES.md` > `docs/03_BACKEND_CONTRACT.md` > `docs/02_SYSTEM_ARCHITECTURE.md` > `docs/01_PRD_AND_DOMAIN_SPEC.md`. For visuals, `docs/UI.md` takes precedence.

## Offline Stage 6 test

1. Run `cd frontend && npm run build && npm start`.
2. Open Stage 6 once while online, using a preset such as `/demo?preset=nashik_onion_1_5ha&stage=6`.
3. Set the browser offline.
4. Reload the page and confirm that the Mandi card, Electrician card, 7-day schedule and simulator still render from the cached plan and profile.
