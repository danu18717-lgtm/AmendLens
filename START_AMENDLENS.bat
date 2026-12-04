@echo off
setlocal
pushd "%~dp0" || exit /b 1

set "AMENDLENS_URL=http://localhost:5173/"
set "AMENDLENS_API=http://127.0.0.1:8000/api/health"

where node.exe >nul 2>&1
if errorlevel 1 goto setup
if not exist "node_modules\.bin\vite.cmd" goto setup
if not exist ".venv\Scripts\python.exe" goto setup
".venv\Scripts\python.exe" -c "import fastapi, pymupdf, uvicorn" >nul 2>&1
if errorlevel 1 goto setup

call :check_health
if errorlevel 1 start "AmendLens API" "%ComSpec%" /d /k ".venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000"

call :check_frontend
if errorlevel 1 start "AmendLens frontend" "%ComSpec%" /d /k "node_modules\.bin\vite.cmd --host localhost --port 5173 --strictPort"

echo Waiting for AmendLens...
powershell.exe -NoProfile -Command "$deadline = [DateTime]::UtcNow.AddSeconds(30); do { try { $client = Invoke-WebRequest -UseBasicParsing ($env:AMENDLENS_URL + '@vite/client') -TimeoutSec 2; $direct = Invoke-RestMethod $env:AMENDLENS_API -TimeoutSec 2; $proxy = Invoke-RestMethod ($env:AMENDLENS_URL + 'api/health') -TimeoutSec 2; $catalog = Invoke-RestMethod ($env:AMENDLENS_URL + 'api/knowledge') -TimeoutSec 2; if ($client.Content -match 'createHotContext' -and $direct.schema_version -eq 2 -and $direct.status -eq 'ok' -and $proxy.schema_version -eq 2 -and $proxy.status -eq 'ok' -and $catalog.analysis_available -eq $false) { exit 0 } } catch {}; Start-Sleep -Milliseconds 500 } while ([DateTime]::UtcNow -lt $deadline); exit 1"
if errorlevel 1 goto failed

echo Opening %AMENDLENS_URL%
start "" "%AMENDLENS_URL%"
if errorlevel 1 goto failed
popd
exit /b 0

:check_health
powershell.exe -NoProfile -Command "try { $r = Invoke-RestMethod $env:AMENDLENS_API -TimeoutSec 2; if ($r.status -eq 'ok' -and $r.schema_version -eq 2) { exit 0 } } catch {}; exit 1"
exit /b %errorlevel%

:check_frontend
powershell.exe -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing ($env:AMENDLENS_URL + '@vite/client') -TimeoutSec 2; if ($r.Content -match 'createHotContext') { exit 0 } } catch {}; exit 1"
exit /b %errorlevel%

:setup
echo Install the frontend and backend dependencies first. See README.md.
goto exit_error

:failed
echo Could not open AmendLens. Check the server windows and ports 5173 and 8000.
echo When both servers are ready, open %AMENDLENS_URL%

:exit_error
popd
if not defined AMENDLENS_NO_PAUSE pause
exit /b 1
