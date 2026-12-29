@echo off
rem Opens Doughbound in its own Edge window. Works from any folder, including names with spaces, # or %%.
setlocal DisableDelayedExpansion
set "PAGE=%~dp0index.html"
if not exist "%PAGE%" (
  echo Doughbound could not find its files. Keep this file inside the Doughbound folder.
  pause
  exit /b 1
)
set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" (
  start "" "%PAGE%"
  exit /b
)
for /f "usebackq delims=" %%U in (`powershell -NoProfile -Command "([Uri]$env:PAGE).AbsoluteUri.Replace('#','%%23')"`) do set "URL=%%U"
if not defined URL set "URL=%PAGE%"
start "" "%EDGE%" --app="%URL%" --start-maximized --autoplay-policy=no-user-gesture-required
