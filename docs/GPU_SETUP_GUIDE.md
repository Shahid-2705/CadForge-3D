# NVIDIA GeForce RTX 5060 8GB GDDR7 Setup & Optimization Guide

This guide details configuring and optimizing NVIDIA GeForce RTX 5060 Laptop GPU (8GB GDDR7) with Intel Core i7-14650HX (16 Cores, 24 Threads) on Windows 11.

---

## 1. Hardware Specifications & Budget

- **GPU**: NVIDIA GeForce RTX 5060 Laptop GPU
- **VRAM**: 8151 MiB (~8 GB GDDR7)
- **Host CPU**: Intel Core i7-14650HX (8 Performance Cores + 8 Efficient Cores, 24 Threads)
- **NVIDIA Driver**: 621.14+ (CUDA 12.5 / 13.5 Driver Support)

### VRAM Allocation Budget (8.0 GB Total)
| Component | Budget | Notes |
|---|---|---|
| Model Weights (7B Q4_K_M) | ~4.2 GB | Qwen2.5-Coder-7B or DeepSeek-R1-7B |
| KV Cache (4096 context) | ~0.8 GB | FP16 or Q8_0 quantized KV cache |
| Windows 11 DWM / Desktop | ~1.5 GB | Windows Display Driver Model OS reserve |
| **Total Allocation** | **~6.5 GB** | **Leaves >1.5 GB Headroom on 8GB VRAM** |

---

## 2. Verifying GPU Hardware Acceleration

Run the diagnostic script:
```powershell
.\scripts\check_gpu.ps1
```

Or query via Python:
```python
from app.llm.gpu_manager import gpu_manager
telemetry = gpu_manager.get_hardware_telemetry()
print(f"GPU: {telemetry.gpu_name} | VRAM: {telemetry.used_vram_gb}/{telemetry.total_vram_gb} GB")
```

---

## 3. Workload Segregation

- **NVIDIA GPU (CUDA)**:
  - Large Language Model Inference (Ollama / llama.cpp / Transformers)
  - Natural Language Intent Extraction
  - Engineering Specification Reasoning
  - CadQuery Code Generation & Self-Repair Reasoning
- **Intel CPU (Performance Cores)**:
  - OpenCASCADE C++ Geometric Kernel (`OCP`)
  - B-Rep Topological Validation (`BRepCheck_Analyzer`, `BRepGProp`)
  - STEP, STL, and GLB Tessellation Exporters
  - Python AST Parametric Parsing & Live Mutation (<300ms)

---

## 4. Intel i7-14650HX Performance Core CPU Affinity

CadForge-3D automatically pins generation threads to Intel Performance cores using affinity mask `0x5555` (8 P-Cores), preventing thread migration to Efficient cores.
