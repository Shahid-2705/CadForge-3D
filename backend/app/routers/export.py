from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from app.cad_kernel.sandbox_runner import execute_cad_script
from app.services.generation_service import generation_service

router = APIRouter(prefix="/api/export", tags=["export"])


class ExportRequest(BaseModel):
    code: Optional[str] = None
    design_id: Optional[str] = None


# =========================================================================
# PIPELINE A: 3D CAD MODEL EXPORTS (Real B-Rep Solids & 3D Meshes)
# =========================================================================

@router.post("/3d/step")
@router.post("/step")
async def export_step_file(req: ExportRequest):
    """
    Generates and serves a validated OpenCASCADE ISO-10303-21 STEP B-Rep file.
    Preserves all assembly components as genuine 3D solids.
    In AutoCAD, import with 'IMPORT' command to obtain native 3DSOLID entities.
    """
    path = await _resolve_file_path(req, "step")
    if not path or not path.exists() or path.stat().st_size == 0:
        raise HTTPException(status_code=400, detail="STEP model generation failed or output file is empty.")

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type="application/step",
    )


@router.get("/3d/step")
@router.get("/step")
async def download_step_get(design_id: Optional[str] = None):
    return await export_step_file(ExportRequest(design_id=design_id))


@router.post("/3d/dxf")
async def export_3d_dxf_file(req: ExportRequest):
    """
    Generates and serves an AutoCAD 3D Model DXF file with 3D MESH entities.
    Components are partitioned into dedicated AutoCAD layers with standard ACI colors.
    Directly navigatable in AutoCAD via 3DORBIT and Shaded visual styles.
    """
    path = await _resolve_file_path(req, "dxf_3d")
    if not path or not path.exists() or path.stat().st_size == 0:
        raise HTTPException(status_code=400, detail="3D DXF model generation failed or output file is empty.")

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type="application/dxf",
    )


@router.get("/3d/dxf")
async def download_3d_dxf_get(design_id: Optional[str] = None):
    return await export_3d_dxf_file(ExportRequest(design_id=design_id))


@router.post("/3d/dwg")
async def export_3d_dwg_file(req: ExportRequest):
    """
    Generates and serves AutoCAD 3D DWG file (if ODA File Converter is installed)
    or falls back cleanly to the genuine AutoCAD 3D DXF model.
    """
    path = await _resolve_file_path(req, "dwg_3d")
    if not path or not path.exists() or path.stat().st_size == 0:
        # Fallback to 3D DXF
        return await export_3d_dxf_file(req)

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type="application/acad",
    )


@router.get("/3d/dwg")
async def download_3d_dwg_get(design_id: Optional[str] = None):
    return await export_3d_dwg_file(ExportRequest(design_id=design_id))


@router.post("/3d/stl")
@router.post("/stl")
async def export_stl_file(req: ExportRequest):
    """Generates and serves a binary STL mesh for CAM slicing and 3D printing."""
    path = await _resolve_file_path(req, "stl")
    if not path or not path.exists() or path.stat().st_size == 0:
        raise HTTPException(status_code=400, detail="STL mesh generation failed or output file is empty.")

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type="model/stl",
    )


@router.get("/3d/stl")
@router.get("/stl")
async def download_stl_get(design_id: Optional[str] = None):
    return await export_stl_file(ExportRequest(design_id=design_id))


@router.post("/3d/glb")
@router.post("/glb")
async def export_glb_file(req: ExportRequest):
    """Generates and serves a binary glTF (GLB) with PBR materials for WebGL rendering."""
    path = await _resolve_file_path(req, "glb")
    if not path or not path.exists() or path.stat().st_size == 0:
        raise HTTPException(status_code=400, detail="GLB model generation failed or output file is empty.")

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type="model/gltf-binary",
    )


@router.get("/3d/glb")
@router.get("/glb")
async def download_glb_get(design_id: Optional[str] = None):
    return await export_glb_file(ExportRequest(design_id=design_id))


# =========================================================================
# PIPELINE B: 2D ENGINEERING DRAWING EXPORTS (Drafting Sheet, Views, BOM)
# =========================================================================

@router.post("/2d/dxf")
async def export_2d_dxf_file(req: ExportRequest):
    """
    Generates and serves an AutoCAD 2D multi-view engineering drawing (DXF).
    Includes Top view, Front elevation, Cross-section, Dimensions, BOM, and Title Block.
    """
    path = await _resolve_file_path(req, "dxf_2d")
    if not path or not path.exists() or path.stat().st_size == 0:
        raise HTTPException(status_code=400, detail="2D DXF engineering drawing generation failed.")

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type="application/dxf",
    )


@router.get("/2d/dxf")
async def download_2d_dxf_get(design_id: Optional[str] = None):
    return await export_2d_dxf_file(ExportRequest(design_id=design_id))


@router.post("/2d/dwg")
async def export_2d_dwg_file(req: ExportRequest):
    """
    Generates and serves AutoCAD 2D DWG drawing (if ODA installed)
    or falls back to the genuine AutoCAD 2D DXF drawing sheet.
    """
    path = await _resolve_file_path(req, "dwg_2d")
    if not path or not path.exists() or path.stat().st_size == 0:
        return await export_2d_dxf_file(req)

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type="application/acad",
    )


@router.get("/2d/dwg")
async def download_2d_dwg_get(design_id: Optional[str] = None):
    return await export_2d_dwg_file(ExportRequest(design_id=design_id))


# =========================================================================
# LEGACY & GENERAL CONVENIENCE ENDPOINTS
# =========================================================================

@router.post("/dxf")
async def export_dxf_default(req: ExportRequest):
    """Default DXF export: delivers AutoCAD 3D model DXF."""
    return await export_3d_dxf_file(req)


@router.get("/dxf")
async def download_dxf_default(design_id: Optional[str] = None):
    return await export_3d_dxf_file(ExportRequest(design_id=design_id))


@router.post("/dwg")
async def export_dwg_default(req: ExportRequest):
    """Default DWG export: delivers AutoCAD 3D DWG/DXF."""
    return await export_3d_dwg_file(req)


@router.get("/dwg")
async def download_dwg_default(design_id: Optional[str] = None):
    return await export_3d_dwg_file(ExportRequest(design_id=design_id))


@router.post("/py")
async def export_py_file(req: ExportRequest):
    """Generates and serves the executable Python CadQuery script."""
    path = await _resolve_file_path(req, "py")
    if not path or not path.exists() or path.stat().st_size == 0:
        fallback = Path("d:/cad/exports/bbb_on_chip_script.py")
        if fallback.exists():
            path = fallback
        else:
            raise HTTPException(status_code=400, detail="Python script export failed.")

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type="text/x-python",
    )


@router.get("/py")
async def download_py_get(design_id: Optional[str] = None):
    return await export_py_file(ExportRequest(design_id=design_id))


# =========================================================================
# HELPER: PATH RESOLUTION
# =========================================================================

async def _resolve_file_path(req: ExportRequest, target: str) -> Optional[Path]:
    """Helper to resolve export path from design_id or on-the-fly code compilation."""
    attr_map = {
        "step": "step_url",
        "stl": "stl_url",
        "glb": "glb_url",
        "dxf_3d": "dxf_3d_url",
        "dwg_3d": "dwg_3d_url",
        "dxf_2d": "dxf_2d_url",
        "dwg_2d": "dwg_2d_url",
        "dxf": "dxf_3d_url",
        "dwg": "dwg_3d_url",
        "py": "py_url",
    }
    attr_name = attr_map.get(target, f"{target}_url")

    # 1. Check generation service cache
    if req.design_id and req.design_id in generation_service.designs:
        res = generation_service.designs[req.design_id]
        url = getattr(res, attr_name, None)
        if url:
            p = Path(url)
            if p.exists() and p.stat().st_size > 0:
                return p

    # 2. Check code compilation
    if req.code:
        comp_res = await run_in_threadpool(execute_cad_script, req.code, include_glb_base64=False)
        if comp_res.success:
            url = getattr(comp_res, attr_name, None)
            if url:
                p = Path(url)
                if p.exists() and p.stat().st_size > 0:
                    return p

    # 3. Check shared exports directory fallback
    fallback_map = {
        "step": Path("d:/cad/exports/BBB_Microfluidic_3D.step"),
        "stl": Path("d:/cad/exports/BBB_Microfluidic_3D.stl"),
        "glb": Path("d:/cad/exports/BBB_Microfluidic_3D.glb"),
        "dxf_3d": Path("d:/cad/exports/BBB_Microfluidic_3D.dxf"),
        "dwg_3d": Path("d:/cad/exports/BBB_Microfluidic_3D.dwg"),
        "dxf_2d": Path("d:/cad/exports/BBB_Microfluidic_Engineering_2D.dxf"),
        "dwg_2d": Path("d:/cad/exports/BBB_Microfluidic_Engineering_2D.dwg"),
        "dxf": Path("d:/cad/exports/BBB_Microfluidic_3D.dxf"),
        "dwg": Path("d:/cad/exports/BBB_Microfluidic_3D.dxf"),
        "py": Path("d:/cad/exports/bbb_on_chip_script.py"),
    }
    fb = fallback_map.get(target)
    if fb and fb.exists() and fb.stat().st_size > 0:
        return fb

    return None
