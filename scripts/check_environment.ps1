# CadForge-3D: Native Windows 11 Environment Verification Script

$ErrorActionPreference = "Continue"
$WorkspaceRoot = (Resolve-Path "$PSScriptRoot\..").Path
$VenvPython = Join-Path $WorkspaceRoot ".venv\Scripts\python.exe"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "CadForge-3D: Windows 11 Environment Diagnostic" -ForegroundColor Cyan
Write-Host "Workspace: $WorkspaceRoot" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. OS Version
try {
    $OSCaption = (Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue).Caption
} catch {
    $OSCaption = $null
}
if (-not $OSCaption) {
    $OSCaption = "Windows 11 ($([System.Environment]::OSVersion.VersionString))"
}
Write-Host "[1/6] Operating System: $OSCaption" -ForegroundColor Green

# 2. Python & Virtual Environment
if (Test-Path $VenvPython) {
    $PyVer = & $VenvPython -c "import sys; print(sys.version.split()[0])"
    Write-Host "[2/6] Virtualenv Python: $PyVer ($VenvPython)" -ForegroundColor Green
} else {
    Write-Host "[2/6] Python Virtualenv: NOT FOUND at .venv. Run .\scripts\install_dependencies.ps1." -ForegroundColor Red
}

# 3. CadQuery & OpenCASCADE
if (Test-Path $VenvPython) {
    $CQCheck = & $VenvPython -c "
try:
    import cadquery as cq
    import OCP
    v = cq.Workplane('XY').box(10, 10, 10).val()
    print('OK: CadQuery', cq.__version__, '| OCP Ready | Box Volume:', v.Volume())
except Exception as e:
    print('ERROR:', e)
"
    if ($CQCheck -match "^OK") {
        Write-Host "[3/6] CAD Kernel: $CQCheck" -ForegroundColor Green
    } else {
        Write-Host "[3/6] CAD Kernel Failure: $CQCheck" -ForegroundColor Red
    }
}

# 4. Node.js & Frontend Tooling
$NodeCmd = Get-Command node.exe -ErrorAction SilentlyContinue
$NpmCmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
if ($NodeCmd -and $NpmCmd) {
    $NodeVer = & node -v
    Write-Host "[4/6] Node.js Environment: $NodeVer ($($NodeCmd.Source))" -ForegroundColor Green
} else {
    Write-Host "[4/6] Node.js / npm: NOT FOUND. Required for frontend development." -ForegroundColor Yellow
}

# 5. Local AI Inference Daemons
$OllamaCmd = Get-Command ollama.exe -ErrorAction SilentlyContinue
if ($OllamaCmd) {
    Write-Host "[5/6] Ollama Daemon: Installed ($($OllamaCmd.Source))" -ForegroundColor Green
} else {
    Write-Host "[5/6] Ollama Daemon: Not found in PATH. CadForge-3D will use built-in Universal Engine or llama.cpp." -ForegroundColor Yellow
}

# 6. Production Frontend Build
$DistHtml = Join-Path $WorkspaceRoot "frontend\dist\index.html"
if (Test-Path $DistHtml) {
    Write-Host "[6/6] Production Web UI Build: Present ($DistHtml)" -ForegroundColor Green
} else {
    Write-Host "[6/6] Production Web UI Build: Missing. Run 'npm run build' inside frontend/." -ForegroundColor Yellow
}

Write-Host "`nEnvironment check completed successfully." -ForegroundColor Cyan
