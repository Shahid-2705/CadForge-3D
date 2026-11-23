# CadForge-3D: Universal AI-Powered Parametric CAD Studio
### Local-First OpenCASCADE B-Rep Generation Studio with Free LLMs & NVIDIA RTX 5060 Acceleration

CadForge-3D is an engineering-grade 3D AI Parametric CAD Studio built natively on Windows 11 for the **Intel Core i7-14650HX** (16 Cores, 24 Threads) and **NVIDIA GeForce RTX 5060 Laptop GPU** (8GB GDDR7 VRAM).

Translates natural language prompts and reference engineering sketches into real, editable, topologically validated **OpenCASCADE Boundary-Representation (B-Rep)** 3D solids (`.step`, `.stl`, `.glb`, `.py`).

---

## Key Highlights

- **Universal Geometry Generation Engine**: Seamlessly synthesizes previously unseen mechanical designs (hydraulic cylinders, double-shaft motor housings, planetary gearboxes, extrusions with convective cooling fins, microfluidic chips, adjustable clamps, electronics enclosures) rather than relying on fixed template keyword matching.
- **Strict Free-Only LLM Policy**: Supports local Ollama with CUDA acceleration, CUDA-enabled llama.cpp, and optional free Hugging Face serverless endpoints. Paid API endpoints are strictly prohibited.
- **NVIDIA RTX 5060 8GB GPU Acceleration**: Dynamic VRAM budget profiling, real-time `nvidia-smi` telemetry tracking (VRAM used/free, temperature, GPU load), FlashAttention, and layer offloading.
- **True OpenCASCADE C++ B-Rep Validation**: Full topological audits using `BRepCheck_Analyzer`, `BRepGProp`, `TopExp_Explorer`, and `Bnd_Box` verifying watertightness, volume, face counts, and bounding dimensions.
- **Autonomous Multi-Turn Self-Repair (Seek-CAD)**: Automatically intercepts kernel errors (fillets too large, non-planar face selection, unclosed wires) and executes up to 3 repair turns to guarantee a valid solid.
- **Instant AST Parametric Slider Engine**: Parses Python AST to extract parameters and mutates values in under 300ms without calling an LLM when topology is unchanged.
- **Reference Sketch to CAD**: Upload PNG, JPG, JPEG, or PDF engineering drawings, automatically extract dimension annotations, and confirm specifications before CAD synthesis.
- **Full Multi-Format CAD Exporters**: Generates and verifies ISO 10303-21 STEP, binary STL, binary glTF (GLB) with PBR metal aesthetic, and executable CadQuery Python (`.py`) scripts.

---

## Architecture Overview

```
USER PROMPT / REFERENCE SKETCH
            |
            v
   DESIGN INTENT ANALYZER
            |
            v
ENGINEERING SPECIFICATION GENERATOR
            |
            v
  SPECIFICATION VALIDATOR
            |
            v
 PARAMETRIC FEATURE PLANNER
            |
            v
  CADQUERY CODE GENERATOR (Ollama / llama.cpp / Feature Engine)
            |
            v
 PYTHON AST & SECURITY VALIDATOR
            |
            v
 ISOLATED WINDOWS WORKER (CREATE_NO_WINDOW)
            |
            v
 OPEN CASCADE GEOMETRY VALIDATOR (BRepCheck_Analyzer)
            |
            +--- (If Invalid) ---> [AUTONOMOUS SELF-REPAIR AGENT] ---+
            |                                                        |
            v <------------------------------------------------------+
   FINAL B-REP MODEL
            |
            +---> Three.js WebGL2 CAD Viewport (GLB)
            +---> STEP (ISO 10303-21) / STL / GLB / PY Exports
            +---> Live Parametric AST Sliders (<300ms)
```

---

## Quickstart Guide

### 1. Check Hardware & Environment
```powershell
.\scripts\check_environment.ps1
.\scripts\check_gpu.ps1
```

### 2. Launch Full Studio (Backend + Web UI)
```powershell
.\scripts\run_studio.ps1
```
Open **`http://127.0.0.1:8000`** in your browser.

### 3. Run Automated Automated Test Suite
```powershell
$env:PYTHONPATH = "D:\cad\backend"
.\.venv\Scripts\pytest backend\tests -v
```

### 4. (Optional) Download Free Local Models
```powershell
.\scripts\download_models.ps1 -Backend ollama -Model qwen2.5-coder:7b
```

---

## API Endpoints

- `GET /api/health`: Real-time hardware telemetry and kernel readiness.
- `GET /api/models`: Dynamic discovery of available free inference backends.
- `GET /api/hardware`: Real-time RTX 5060 VRAM, GPU util, temp, and CPU affinity.
- `POST /api/generate`: End-to-end 10-stage Agentic CAD generation and repair.
- `POST /api/compile`: Sub-300ms code compilation and slider mutation.
- `POST /api/validate`: Real OpenCASCADE B-Rep topological validation.
- `POST /api/repair`: Autonomous self-repair turn execution.
- `POST /api/parameters/update`: Live AST numeric parameter modification.
- `POST /api/export/step`: ISO 10303-21 STEP B-Rep file export.
- `POST /api/export/stl`: Binary STL mesh export.
- `POST /api/export/glb`: Binary glTF (GLB) mesh export.
- `POST /api/uploads/sketch`: Reference drawing upload and dimension extraction.
- `GET /api/design/{design_id}`: Retrieves design state and feature tree.
- `GET /api/presets`: Offline mechanical engineering presets library.

---

## Documentation

- [GPU Setup & RTX 5060 Optimization Guide](docs/GPU_SETUP_GUIDE.md)
- [Free-Only Model Setup Guide](docs/MODEL_SETUP_GUIDE.md)
- [Troubleshooting & Diagnostics Guide](docs/TROUBLESHOOTING.md)
