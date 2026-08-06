$ErrorActionPreference = "Stop"

python -m pip install -r requirements.txt

if (-not (Test-Path "credentials.json")) {
    Write-Error "credentials.json is missing. Put it beside main.py before building."
}

python -m PyInstaller `
    --clean `
    --onefile `
    --name Parserx `
    --add-data "credentials.json;." `
    main.py

Write-Host ""
Write-Host "Build complete: dist\Parserx.exe"
