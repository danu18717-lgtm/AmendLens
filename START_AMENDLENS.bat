@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0START_AMENDLENS.ps1" %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" if not defined AMENDLENS_NO_PAUSE pause
exit /b %RESULT%
