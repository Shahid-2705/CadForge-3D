# Starts a local llama.cpp server with one CPU inference slot by default.
param (
    [string]$ModelPath = "$PSScriptRoot\..\backend\training\gguf_models\cadforge-qwen2.5-3b-Q4_K_M.gguf",
    [ValidateRange(1, 65535)][int]$Port = 8080,
    [string]$LlamaServerPath = "llama-server.exe",
    [ValidateRange(1, 256)][int]$Threads = [Math]::Min(8, [Math]::Max(1, [Math]::Floor([Environment]::ProcessorCount / 2))),
    [ValidateRange(1, 256)][int]$BatchThreads = $Threads,
    [ValidateRange(1024, 131072)][int]$ContextLength = 4096,
    [ValidateRange(0, 999)][int]$GpuLayers = 0
)

if (-not (Test-Path -LiteralPath $ModelPath -PathType Leaf)) {
    throw "GGUF model not found at '$ModelPath'. Pass -ModelPath with the path to a local GGUF file."
}
$server = Get-Command $LlamaServerPath -CommandType Application -ErrorAction Stop
$model = (Resolve-Path -LiteralPath $ModelPath).Path
$serverArgs = @(
    "-m", $model,
    "-ngl", "$GpuLayers",
    "-c", "$ContextLength",
    "-t", "$Threads",
    "-tb", "$BatchThreads",
    "--parallel", "1",
    "--host", "127.0.0.1",
    "--port", "$Port"
)

Write-Host "llama.cpp on 127.0.0.1:${Port} using $Threads generation threads and $GpuLayers GPU layers."
& $server.Source @serverArgs
exit $LASTEXITCODE
