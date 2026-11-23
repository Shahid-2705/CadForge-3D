# CadForge-3D: Automated Dependency Installation Script for Windows 11

$ErrorActionPreference = "Stop"
$WorkspaceRoot = (Resolve-Path "$PSScriptRoot\..").Path

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "CadForge-3D: Windows 11 Dependency Setup" -ForegroundColor Cyan
Write-Host "Workspace: $WorkspaceRoot" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Virtual Environment
$VenvDir = Join-Path $WorkspaceRoot ".venv"
if (-not (Test-Path $VenvDir)) {
    Write-Host "[1/3] Creating virtual environment at $VenvDir..." -ForegroundColor Yellow
    & python -m venv $VenvDir
} else {
    Write-Host "[1/3] Virtual environment located at $VenvDir." -ForegroundColor Green
}

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"

# 2. Python Packages
Write-Host "[2/3] Installing Python dependencies (CadQuery 2.8+, OpenCASCADE, FastAPI, Trimesh)..." -ForegroundColor Yellow
& $VenvPip install -r (Join-Path $WorkspaceRoot "backend\requirements.txt")

# 3. Frontend Packages & Production Build
$FrontendDir = Join-Path $WorkspaceRoot "frontend"
if (Test-Path (Join-Path $FrontendDir "package.json")) {
    Write-Host "[3/3] Installing frontend dependencies and compiling production bundle..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    npm install
    npm run build
    Pop-Location
}

Write-Host "`n[SUCCESS] CadForge-3D dependency installation complete!" -ForegroundColor Green
Write-Host "Run .\scripts\run_studio.ps1 to launch." -ForegroundColor Cyan
