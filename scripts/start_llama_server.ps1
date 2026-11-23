# PowerShell launcher for llama-server.exe on Windows 11 Native
# Pins generation threads to Intel i7-14650HX P-cores (Affinity 0x5555)
# Offloads layers to NVIDIA RTX 5060 8GB GDDR7 with quantized KV cache

param (
    [string]$ModelPath = "$PSScriptRoot\..\backend\training\gguf_models\cadforge-qwen2.5-3b-Q4_K_M.gguf",
    [int]$Port = 8080,
    [string]$LlamaServerPath = "llama-server.exe"
)

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "CadForge-3D: Native Windows llama-server Launcher" -ForegroundColor Cyan
Write-Host "Target CPU: Intel i7-14650HX (Affinity 0x5555: 8 P-Cores)" -ForegroundColor Cyan
Write-Host "Target GPU: NVIDIA RTX 5060 Laptop (8GB VRAM Budget)" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# Flags:
# -ngl 99: Offload all model layers to RTX 5060 GPU
# -c 4096: Context size 4096 tokens
# -ctk q8_0 -ctv q8_0: 8-bit quantized KV cache (<1.2 GB VRAM for KV cache)
# -t 8: 8 generation threads locked to 8 Performance cores
# -tb 16: 16 batch processing threads
# --prio 2: High process priority
# --flash-attn: FlashAttention for reduced VRAM and high token throughput

$Arguments = @(
    "-m", "`"$ModelPath`"",
    "-ngl", "99",
    "-c", "4096",
    "-ctk", "q8_0",
    "-ctv", "q8_0",
    "-t", "8",
    "-tb", "16",
    "--prio", "2",
    "--flash-attn",
    "--host", "127.0.0.1",
    "--port", "$Port"
)

Write-Host "Starting $LlamaServerPath with flags: $($Arguments -join ' ')" -ForegroundColor Yellow

try {
    $proc = Start-Process -FilePath $LlamaServerPath -ArgumentList $Arguments -PassThru -NoNewWindow
    # Set Intel i7-14650HX Performance-Core processor affinity mask (0x5555)
    $proc.ProcessorAffinity = [IntPtr]0x5555
    Write-Host "[OK] Process ID $($proc.Id) assigned CPU Affinity 0x5555 (P-cores only)." -ForegroundColor Green
    $proc.WaitForExit()
} catch {
    Write-Host "[NOTE] $LlamaServerPath not found in PATH or models directory." -ForegroundColor Yellow
    Write-Host "CadForge-3D will automatically operate in deterministic mechanical synthesis fallback mode." -ForegroundColor Green
}
