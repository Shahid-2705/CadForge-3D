import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.llm.gpu_manager import gpu_manager
from app.routers import (
    compile,
    export,
    generate,
    models,
    parameters,
    uploads,
    validation,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("cadforge")

app = FastAPI(
    title="CadForge-3D: Native Windows 3D AI Parametric CAD Studio",
    version="2.0.0",
    description="Local-first AI Parametric CAD Kernel translating natural language to B-Rep solids natively on Windows 11 with RTX 5060 GPU acceleration.",
)

# Enable CORS for local Vite frontend and Studio UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all API routers
app.include_router(compile.router)
app.include_router(generate.router)
app.include_router(models.router)
app.include_router(validation.router)
app.include_router(parameters.router)
app.include_router(export.router)
app.include_router(uploads.router)


@app.get("/api/health")
async def health_check():
    """System health check and dynamic hardware capability telemetry."""
    hw = gpu_manager.get_hardware_telemetry()
    return {
        "status": "healthy",
        "service": "CadForge-3D Kernel Studio",
        "platform": "Windows 11 Native",
        "kernel": "OpenCASCADE 7.9+ / CadQuery 2.8+",
        "hardware_profile": {
            "gpu": hw.gpu_name,
            "vram_total_gb": hw.total_vram_gb,
            "vram_free_gb": hw.free_vram_gb,
            "vram_used_gb": hw.used_vram_gb,
            "gpu_temp_c": hw.gpu_temp_c,
            "gpu_utilization_pct": hw.gpu_utilization_pct,
            "cuda_driver": hw.cuda_driver_version,
            "target_cpu": hw.cpu_name,
            "cpu_cores": hw.cpu_cores,
            "cpu_threads": hw.cpu_threads,
            "ram_total_gb": hw.ram_total_gb,
            "ram_available_gb": hw.ram_available_gb,
            "affinity_mask": settings.llama_affinity_mask,
            "kernel_timeout_seconds": settings.kernel_timeout_seconds,
        },
    }


@app.get("/api/download")
async def download_file(path: str):
    """Secure endpoint for downloading generated STEP, STL, GLB, DXF, DWG, or PY files."""
    file_path = Path(path)
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Requested CAD file not found.")

    ext = file_path.suffix.lower()
    media_types = {
        ".step": "application/step",
        ".stp": "application/step",
        ".stl": "model/stl",
        ".glb": "model/gltf-binary",
        ".dwg": "application/acad",
        ".dxf": "application/dxf",
        ".py": "text/x-python",
    }
    media_type = media_types.get(ext, "application/octet-stream")
    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type=media_type,
    )


# Mount frontend production build if available for unified hosting
frontend_dist = settings.project_root / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=settings.debug)
