# Temporary HTTPS tunnel

Stop the existing process on port 8000 from its own terminal. From the repository root, start FastAPI in a new PowerShell terminal.

```powershell
Set-Location 'C:\Users\danu1\Desktop\My projects\AmendLens'
$env:AMENDLENS_PUBLIC_MODE = 'true'
$env:AMENDLENS_CORS_ORIGINS = 'https://amendlens.onrender.com'
$env:AMENDLENS_PUBLIC_REQUESTS_PER_MINUTE = '120'
$env:AMENDLENS_PUBLIC_MAX_BODY_BYTES = '65536'
$env:AMENDLENS_PUBLIC_INFERENCE_REQUESTS = '1'
# Set AMENDLENS_PUBLIC_ALLOW_GROQ = 'true' (with GROQ_API_KEY in .env) to enable Groq in public demo mode.
$env:AMENDLENS_PUBLIC_ALLOW_GROQ = 'false'
$env:AMENDLENS_LLM_PROVIDER = 'disabled'
$env:AMENDLENS_LLM_ALLOW_BILLABLE = 'false'
$env:AMENDLENS_MODEL_DIR = (Resolve-Path 'artifacts/models/AmendLens_XLMR_v0.1.0').Path
$env:AMENDLENS_EMBEDDING_DIR = (Resolve-Path 'artifacts/models/BAAI-bge-m3-phase6').Path
$env:AMENDLENS_VECTOR_DIR = (Resolve-Path 'artifacts/retrieval').Path
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:OMP_NUM_THREADS = '4'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1 --limit-concurrency 24 --no-access-log --no-proxy-headers
```

Once FastAPI reports startup complete, run these commands from a second PowerShell terminal. Install `cloudflared` from the [official Windows downloads](https://developers.cloudflare.com/tunnel/downloads/#windows) if it is missing.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/health'
cloudflared tunnel --url http://127.0.0.1:8000
```

In the Render frontend service, set the build environment variable `VITE_API_URL` to the printed HTTPS `trycloudflare.com` origin, with no `/api` suffix, and redeploy the frontend. The value is embedded at build time. If the Quick Tunnel URL changes, update the variable and redeploy again. Keep FastAPI bound to loopback. Stop the tunnel first and then FastAPI with Ctrl+C when the demo ends. [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)

Public mode removes review, model and retrieval endpoints, startup diagnostics and API documentation. It also forces external providers off. CORS grants browser access to the configured HTTPS origins. Direct HTTP clients with the tunnel URL can still call the public API. The rolling rate limit is shared across clients in this one process. Awareness admits one request by default and the model runs one job at a time. Requests larger than 64 KiB return HTTP 413. The supplied Uvicorn command disables access logs, and public API exception handling omits request and exception payloads. For a temporary demo, use test scenarios without personal details. Cloudflare terminates public HTTPS.
