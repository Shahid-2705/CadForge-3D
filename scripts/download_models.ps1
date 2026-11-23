# CadForge-3D: Free Open-Weight Model Downloader for Ollama and llama.cpp
# Strictly Free Models: Qwen2.5-Coder-7B-Instruct & DeepSeek-R1-Distill-Qwen-7B

param (
    [string]$Backend = "ollama",
    [string]$Model = "qwen2.5-coder:7b"
)

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "CadForge-3D: Free-Only Model Downloader" -ForegroundColor Cyan
Write-Host "Policy: Paid APIs Strictly Prohibited. Local GPU Inference." -ForegroundColor Cyan
Write-Host "Target: RTX 5060 8GB GDDR7 (4-bit Quantization)" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

if ($Backend -eq "ollama") {
    $OllamaCmd = Get-Command ollama.exe -ErrorAction SilentlyContinue
    if (-not $OllamaCmd) {
        Write-Host "[NOTE] Ollama is not installed or not in PATH." -ForegroundColor Yellow
        Write-Host "To install Ollama on Windows 11:" -ForegroundColor White
        Write-Host "  1. Download from: https://ollama.com/download/windows" -ForegroundColor White
        Write-Host "  2. Run installer and launch Ollama." -ForegroundColor White
        Write-Host "  3. Execute: ollama run qwen2.5-coder:7b" -ForegroundColor White
        Write-Host "`nCadForge-3D will operate in Universal Parametric Synthesis mode offline." -ForegroundColor Green
        exit 0
    }

    Write-Host "[Ollama] Pulling CAD coding candidate: $Model..." -ForegroundColor Green
    & ollama pull $Model

    Write-Host "[Ollama] Pulling engineering reasoning model: deepseek-r1:7b..." -ForegroundColor Green
    & ollama pull deepseek-r1:7b

    Write-Host "`n[SUCCESS] Models downloaded to local Ollama with RTX 5060 CUDA acceleration!" -ForegroundColor Green
} else {
    Write-Host "[llama.cpp] For CUDA llama-server.exe, place GGUF models into:" -ForegroundColor Cyan
    Write-Host "  backend\training\gguf_models\" -ForegroundColor White
    Write-Host "Recommended: Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf" -ForegroundColor White
    Write-Host "Then launch using .\scripts\start_llama_server.ps1" -ForegroundColor Green
}
