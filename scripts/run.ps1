<#
Logo Maker helper for Windows 11 (PowerShell).
  .\scripts\run.ps1            start the app on http://127.0.0.1:8000
  .\scripts\run.ps1 test       run the unit tests
  .\scripts\run.ps1 fonts      download the open-license fonts
  .\scripts\run.ps1 check      Django system check
#>
param([string]$Command = "run", [string]$Port = "8000")
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

# 1) Create the virtual environment on first run.
if (-not (Test-Path ".venv")) {
  Write-Host "[setup] creating virtual environment (.venv)"
  python -m venv .venv
}
$py = ".\.venv\Scripts\python.exe"

# 2) Install dependencies only when requirements.txt changed.
$stamp = ".venv\.requirements.sha256"
$current = (Get-FileHash requirements.txt -Algorithm SHA256).Hash
if (-not (Test-Path $stamp) -or (Get-Content $stamp) -ne $current) {
  Write-Host "[setup] installing dependencies"
  & $py -m pip install --quiet --upgrade pip
  & $py -m pip install --quiet -r requirements.txt
  Set-Content -Path $stamp -Value $current
}

# 3) Run the requested command.
switch ($Command) {
  "run"   { & $py manage.py check; & $py manage.py migrate --noinput --verbosity 0; if (-not (Get-ChildItem assets\fonts -Recurse -Include *.ttf,*.otf -ErrorAction SilentlyContinue)) { Write-Host "[hint] no fonts yet: run .\scripts\run.ps1 fonts once, then reload the page" }; Write-Host "[run] open http://127.0.0.1:$Port (Ctrl+C to stop)"; & $py manage.py runserver "127.0.0.1:$Port" }
  "test"  { & $py manage.py test -v 2 }
  "check" { & $py manage.py check }
  "fonts" { & $py scripts\fetch_fonts.py }
  default { Write-Host "Usage: .\scripts\run.ps1 [run|test|check|fonts]"; exit 2 }
}
