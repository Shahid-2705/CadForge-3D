# CadForge-3D: Universal AI-Powered Parametric CAD Studio Launcher
# Native Windows 11 launcher for FastAPI CAD Kernel and React Studio

$WorkspaceRoot = (Resolve-Path "$PSScriptRoot\..").Path
$VenvPython = Join-Path $WorkspaceRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    $VenvPython = "python.exe"
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "Starting CadForge-3D Native Windows Studio v2.0" -ForegroundColor Cyan
Write-Host "Studio URL: http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "Target CPU: Intel Core i7-14650HX (16 Cores, 24 Threads)" -ForegroundColor Cyan
Write-Host "Target GPU: NVIDIA GeForce RTX 5060 Laptop (8GB GDDR7)" -ForegroundColor Cyan
Write-Host "Strict Free LLM Policy: Active" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Run quick environment diagnostic
& "$PSScriptRoot\check_environment.ps1"

# 2. Launch browser at Studio URL after brief startup delay
Start-Job -ScriptBlock {
    Start-Sleep -Seconds 2
    Start-Process "http://127.0.0.1:8000"
} | Out-Null

# 3. Launch FastAPI Studio Server (serves API and compiled Web UI)
Push-Location "$WorkspaceRoot\backend"
try {
    Write-Host "`n[Studio] Launching FastAPI OpenCASCADE Kernel on http://127.0.0.1:8000..." -ForegroundColor Green
    & "$VenvPython" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
} finally {
    Pop-Location
    Write-Host "`n[Studio] Studio stopped cleanly." -ForegroundColor Yellow
}
