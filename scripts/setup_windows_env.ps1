# PowerShell automated environment installer for CadForge-3D on Windows 11

$ErrorActionPreference = "Stop"
$WorkspaceRoot = (Resolve-Path "$PSScriptRoot\..").Path

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "CadForge-3D: Native Windows Environment Setup" -ForegroundColor Cyan
Write-Host "Workspace: $WorkspaceRoot" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Check Python
$PythonExe = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
if (-not $PythonExe) {
    Write-Error "Python 3.10+ is required on PATH."
}
Write-Host "[1/4] Found Python: $PythonExe" -ForegroundColor Green

# 2. Virtual Environment Setup
$VenvDir = Join-Path $WorkspaceRoot ".venv"
if (-not (Test-Path $VenvDir)) {
    Write-Host "[2/4] Creating virtual environment at $VenvDir..." -ForegroundColor Yellow
    & python -m venv $VenvDir
} else {
    Write-Host "[2/4] Virtual environment exists at $VenvDir." -ForegroundColor Green
}

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"

# 3. Install Python Dependencies
Write-Host "[3/4] Installing backend Python packages (CadQuery, OpenCASCADE, Trimesh, FastAPI)..." -ForegroundColor Yellow
& $VenvPip install -r (Join-Path $WorkspaceRoot "backend\requirements.txt")

# 4. Install Frontend Dependencies
$FrontendDir = Join-Path $WorkspaceRoot "frontend"
if (Test-Path (Join-Path $FrontendDir "package.json")) {
    Write-Host "[4/4] Installing frontend npm dependencies..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    npm install
    Pop-Location
}

Write-Host "`n[SUCCESS] CadForge-3D Windows environment setup is complete!" -ForegroundColor Green
Write-Host "Run .\scripts\run_studio.ps1 to launch the full studio." -ForegroundColor Cyan
