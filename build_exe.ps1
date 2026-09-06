param([string]$Python = "python")
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    & $Python -m pip install -r requirements-lock.txt
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed" }
    & $Python -m PyInstaller --noconfirm --clean --onefile --windowed --name Parserx gui.py
    if ($LASTEXITCODE -ne 0) { throw "Build failed" }
    Write-Host "Build complete: $PSScriptRoot\dist\Parserx.exe"
    Write-Host "For Gmail, place credentials.json in the project config folder."
} finally {
    Pop-Location
}
