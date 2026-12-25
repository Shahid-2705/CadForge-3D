# CadForge-3D: Universal AI-Powered Parametric CAD Studio
### Local-First OpenCASCADE B-Rep Generation Studio with CPU Inference

CadForge-3D is an engineering-grade 3D AI Parametric CAD Studio built natively on Windows 11 for the **Intel Core i7-14650HX** (16 Cores, 24 Threads) and **NVIDIA GeForce RTX 5060 Laptop GPU** (8GB GDDR7 VRAM).

Translates natural language prompts and reference engineering sketches into real, editable, topologically validated **OpenCASCADE Boundary-Representation (B-Rep)** 3D solids (`.step`, `.stl`, `.glb`, `.py`).

---

## Key Highlights

- **Universal Geometry Generation Engine**: Seamlessly synthesizes previously unseen mechanical designs (hydraulic cylinders, double-shaft motor housings, planetary gearboxes, extrusions with convective cooling fins, microfluidic chips, adjustable clamps, electronics enclosures) rather than relying on fixed template keyword matching.
- Ollama and llama.cpp default to **CPU inference** with configurable threads and context. Both support optional GPU layer offload. Hugging Face free inference is also supported.
- **Hardware telemetry** reports CPU and memory information alongside NVIDIA VRAM, temperature, and utilization.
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

### 1. Set up local inference

CadForge defaults to Ollama with CPU-only inference. The studio shows installed models in **Inference engine**, and the built-in geometry engine is available without a model server.

For a smaller CPU model, start Ollama and pull the recommended 3B coder model:

```powershell
ollama pull qwen2.5-coder:3b
```

The CPU profile uses up to eight threads by default, a 4,096-token context, and a five-minute model keep-alive. To tune it for your machine, copy `.env.example` to `.env` at the project root and set `OLLAMA_CPU_THREADS`, `MAX_CONTEXT_LENGTH`, or `OLLAMA_KEEP_ALIVE`. Set `OLLAMA_GPU_LAYERS=99` to opt into GPU offload. For a local GGUF, use `scripts/start_llama_server.ps1 -ModelPath <path>` and set `DEFAULT_INFERENCE_BACKEND=llama_cpp`.

### 2. Launch Full Studio (Backend + Web UI)

```powershell
Push-Location frontend
npm ci
npm run build
Pop-Location
.\scripts\run_studio.ps1
```
Open **`http://127.0.0.1:8000`** in your browser.

Choose an example or enter a design brief. Adjust dimensions in the inspector and click **Apply** to rebuild once. Use **Export** to download the solid, mesh, drawing, or CadQuery script.

### 3. Run the automated test suite
```powershell
$env:PYTHONPATH = "D:\cad\backend"
$previousBackend = $env:DEFAULT_INFERENCE_BACKEND
$env:DEFAULT_INFERENCE_BACKEND = "offline"
.\.venv\Scripts\pytest backend\tests -v
$env:DEFAULT_INFERENCE_BACKEND = $previousBackend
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
