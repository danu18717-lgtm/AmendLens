# AmendLens

AmendLens is a bilingual Constitutional Amendment Explorer for Indian citizens. It provides source-linked constitutional browsing and an awareness API. The installable Capacitor Android APK is the final deliverable. The React browser build supports local development and testing.

## Run locally on Windows

Install Node.js 22.12+ and Python 3.11+. From the repository root:

```powershell
npm.cmd ci
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

In a second terminal run `npm.cmd run dev` and open http://localhost:5173. The backend API reference is at http://localhost:8000/docs. See [.env.example](.env.example) for optional process variables. Keep the development server local.

After installing the dependencies, double-click [START_AMENDLENS.bat](START_AMENDLENS.bat) from File Explorer. It starts FastAPI and Vite, checks the API, model (when installed), frontend assets and proxy, then opens http://localhost:5173/ in the default browser. Logs and server PIDs are reported under the project's ignored artifacts/logs directory and in the startup console. The launcher automatically uses the extracted artifacts/models/AmendLens_XLMR_v0.1.0 directory or an explicit AMENDLENS_MODEL_DIR. If a port is in use by a previous manual launch, close that server from its own console before restarting.

Open the localhost URL for development. Opening index.html as a file shows startup instructions because the browser needs Vite to serve and transform the React and TypeScript modules.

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

## Official corpus and ingestion

Install current backend requirements before running the Windows launcher. In **Official evidence**, inspect the live document catalog and links. Startup populates the database from the pinned, bundled originals. The [edition manifest](data/metadata/constitution.json) and [structure assessment](data/metadata/CONSTITUTION_STRUCTURE.md) document the source and version checks.

From the repository root, with the project Python environment:

```powershell
.\.venv\Scripts\python.exe -m backend.app.ingest seed
.\.venv\Scripts\python.exe -m backend.app.ingest report
.\.venv\Scripts\python.exe -m backend.app.ingest download data/metadata/constitution.json constitution-en "Sixth pocket-size edition"
.\.venv\Scripts\python.exe -m backend.app.ingest import data/metadata/constitution.json constitution-en "Sixth pocket-size edition" "C:\path\to\official-file.pdf"
```

Use the import form when you obtained the official file in a browser. The checksum must match the verified manifest. The CLI's --db and --dataset options can point to a separate database and dataset directory when placed before the subcommand. For a new unreviewed document, use a separate manifest entry with pending status. Apply reviewed manifests to newly ingested editions. A duplicate import does not change an existing edition's verification. The public catalog contains only verified editions.

## Constitutional explorers

Open Explore to search Articles, filter reviewed amendments and browse the timeline. Use the in-app footnote sheets to open the official PDF at the matching page. The application shows the reviewed subset of amendment mappings and keeps pending candidates internal to public histories.

The launcher normally builds the English constitutional index after loading the source PDFs. To rebuild or inspect the index statistics from the repository root:

```powershell
.\.venv\Scripts\python.exe -m backend.app.constitution_index
```

The API routes are documented at http://localhost:8000/docs. For counts and verification scope, see [constitutional mapping](data/metadata/CONSTITUTION_MAPPING.md).

## Local constitutional review

See the [reviewer workflow](data/metadata/PHASE_3_1_REVIEW.md). Start FastAPI locally with AMENDLENS_REVIEW_TOKEN set in the server process and open http://localhost:8000/review. Use the reviewer page to inspect individual original PDF pages, record decisions and review statistics. Keep the reviewer server local.

## Phase 4 official legal references

Use Explore to search Indian Laws, Court Judgments and Legal Aid. Open the official source from a detail screen or save the reference for later. The proposed 14-label classifier taxonomy is available in legal_domains.json.

The existing import command accepts a prepared and independently verified edition manifest. After importing a verified legal PDF, link it to a registered instrument. For example, after importing a reviewed edition with the corresponding document key and version:

```powershell
.\.venv\Scripts\python.exe -m backend.app.ingest link-legal-edition consumer-protection-act-2019 consumer-protection-act-2019 reviewed-edition
```

The version in this example is a placeholder for the edition version in your import manifest. The public catalogue distinguishes source references from archived editions. The direct official source remains available while section-level review is pending.

## Phase 5.7 local classifier

Install the optional CPU model runtime alongside the backend dependencies. From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-ml.txt
.\.venv\Scripts\python.exe -m backend.app.model_artifacts `
  'artifacts/models/AmendLens_XLMR_v0.1.0.zip' `
  'artifacts/models/AmendLens_XLMR_v0.1.0'
$env:AMENDLENS_MODEL_DIR = (Resolve-Path 'artifacts/models/AmendLens_XLMR_v0.1.0').Path
$env:OMP_NUM_THREADS = '4'
$env:MKL_NUM_THREADS = '4'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Use the installer once per destination. If port 8000 is already in use, start on a different loopback port or stop the existing instance before enabling the classifier. The current server does not adopt environment settings from a newly opened PowerShell window. The model can take longer to load on Windows than the existing launcher's readiness window.

GET /api/ml/status reports operational availability and model identity. POST /api/ml/classify accepts the existing scenario shape with text and language en or kn. If no domain meets the original threshold, the API returns clarification_required and a localized prompt. Domain predictions are experimental routing metadata. The existing scenario and evidence API remain compatible, and the UI has not been connected to these predictions.

Run the benchmark with

```powershell
.\.venv\Scripts\python.exe -m backend.app.benchmark_classifier `
  'artifacts/models/AmendLens_XLMR_v0.1.0' --iterations 3
```

## Evidence retrieval

Phase 6 adds evidence-only search at GET /api/retrieval/status and POST /api/retrieval/search. On Windows, the launcher automatically selects artifacts/models/BAAI-bge-m3-phase6 and artifacts/retrieval. Install the pinned FAISS dependency in the project virtual environment from backend/requirements-retrieval.txt. AMENDLENS_EMBEDDING_DIR and AMENDLENS_VECTOR_DIR can override these paths. Relative overrides are resolved from the project directory. Keep the verified embedding and index files in place before startup. Run python -m backend.retrieval_cli --help for local inspection. See [the Phase 6 report](PHASE_6_RETRIEVAL_REPORT.md) for the verified corpus, offline vector setup and evaluation limits.

## Awareness pilot

`POST /api/awareness/explain` accepts `text` and `language` (`en` or `kn`). Providers are disabled by default. The API returns verified excerpts, source links and explicit evidence gaps. Entries in `official_references` are reference links. The legacy Scenario Analyzer uses `POST /api/scenarios`. See [Phase 7.3](PHASE_7_3_REPORT.md) for evaluation and synchronization.

See [Phase 7.4](PHASE_7_4_REPORT.md) for the offline bilingual harness, provider pilot setup, grounding limitations and the incremental desktop bundle.
