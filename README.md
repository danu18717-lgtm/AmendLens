# AmendLens

AmendLens is a scenario-based Constitutional Amendment Explorer for Indian citizens. This Phase 1 checkpoint includes the scenario workspace, application navigation and backend contract. The knowledge database starts empty and legal analysis is explicitly unavailable.

## Run locally on Windows

Install Node.js 22.12+ and Python 3.11+. From the repository root:

```powershell
npm.cmd ci
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

In a second terminal run `npm.cmd run dev` and open http://localhost:5173. The backend API reference is at http://localhost:8000/docs. See [.env.example](.env.example) for optional process variables. Keep the development server local.

## Demonstrate

Choose a suggested scenario, edit it and submit. The interface reports the backend's knowledge status without generating legal guidance. Switch the UI to ಕನ್ನಡ, try the dark theme and open an explorer to see its rollout status. Scenario text is kept in memory for the current view and is excluded from the database.

## Verify

```powershell
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
.\.venv\Scripts\python.exe -m pytest backend
```

[Specification](PROJECT_SPEC.md) · [Architecture](ARCHITECTURE.md) · [Plan](IMPLEMENTATION_PLAN.md) · [Dataset plan](DATASET_PLAN.md) · [Status](DEVELOPMENT_STATUS.md)
