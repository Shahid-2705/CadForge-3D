# Free-Only Model Setup Guide for CadForge-3D

CadForge-3D strictly enforces a **Free-Only LLM Policy**. Paid APIs (OpenAI, Anthropic, Gemini, paid Hugging Face endpoints) are prohibited.

---

## 1. Supported Free Open-Weight Models

| Model | Size | Quantization | Target Engine | Purpose |
|---|---|---|---|---|
| `Qwen/Qwen2.5-Coder-7B-Instruct` | 7B | Q4_K_M (4-bit) | Ollama / llama.cpp | Primary CAD Code Generation |
| `deepseek-ai/DeepSeek-R1-Distill-Qwen-7B` | 7B | Q4_K_M (4-bit) | Ollama / llama.cpp | Engineering Intent Reasoning |
| `Qwen/Qwen3-8B` | 8B | Q4_K_M (4-bit) | Ollama | General Design Reasoning |
| `cadforge-parametric-kernel-v2` | Native | C++ B-Rep | Built-in | Universal Offline Parametric Engine |

---

## 2. Option A: Ollama with NVIDIA GPU (Recommended)

1. Download and install Ollama for Windows from [ollama.com](https://ollama.com/download/windows).
2. Open PowerShell and run:
   ```powershell
   .\scripts\download_models.ps1 -Backend ollama -Model qwen2.5-coder:7b
   ```
3. Verify Ollama is running:
   ```powershell
   curl http://127.0.0.1:11434/api/tags
   ```

---

## 3. Option B: CUDA-Accelerated llama-server.exe

1. Place your GGUF model file into `backend/training/gguf_models/cadforge-qwen2.5-coder-7b-Q4_K_M.gguf`.
2. Launch the server using:
   ```powershell
   .\scripts\start_llama_server.ps1
   ```
   This offloads layers to the RTX 5060 (`-ngl 99`) with quantized KV cache (`-ctk q8_0 -ctv q8_0`) and pins threads to Performance cores (`0x5555`).

---

## 4. Option C: Hugging Face Serverless Free Tier

For cloud inference without local installation:
1. Obtain a free Hugging Face User Access Token from [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).
2. Set in `.env`:
   ```bash
   HF_TOKEN=hf_your_free_token_here
   ALLOW_PAID_APIS=false
   ```
3. Note: If Hugging Face rate limits or becomes unavailable, CadForge-3D automatically falls back to local inference without ever incurring charges.

---

## 5. Option D: Universal Offline Parametric Engine (Always Ready)

If offline or if no LLM server is active, CadForge-3D's **Universal Feature Engine** translates complex mechanical requirements (motor housings, planetary gearboxes, hydraulic cylinders, heat sinks, clamps, enclosures, microfluidic chips, etc.) directly into genuine, validated OpenCASCADE B-Rep geometry with zero external network access.
