import base64
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union
import numpy as np


def export_cad_models(
    solid_or_assembly: Any,
    output_dir: Union[str, Path],
    file_prefix: str = "model",
    tolerance: float = 0.05,
    angular_tolerance: float = 0.1,
    params: Optional[Dict[str, float]] = None,
    *,
    include_glb_base64: bool = True,
) -> Dict[str, Any]:
    """
    Exports a CadQuery object to two completely separate pipelines:
    1. Pipeline A (3D Models): STEP (B-Rep solids), STL (CAM mesh), GLB (PBR scene),
       3D DXF (AutoCAD 3D MESH with layer separation), and 3D DWG (if ODA installed).
    2. Pipeline B (2D Drawings): 2D DXF and 2D DWG drafting sheets with A4 Title Block & BOM.
    """
    import cadquery as cq
    import trimesh

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------------------
    # 1. 3D Model Files (STEP, STL, GLB)
    # -------------------------------------------------------------
    step_path = out_dir / f"{file_prefix}.step"
    stl_path = out_dir / f"{file_prefix}.stl"
    glb_path = out_dir / f"{file_prefix}.glb"

    # Export STEP (ISO 10303-21)
    if isinstance(solid_or_assembly, cq.Assembly):
        try:
            solid_or_assembly.save(str(step_path))
        except Exception:
            cq.exporters.export(solid_or_assembly.toCompound(), str(step_path), exportType="STEP")
        cq.exporters.export(
            solid_or_assembly.toCompound(),
            str(stl_path),
            exportType="STL",
            tolerance=tolerance,
            angularTolerance=angular_tolerance,
        )
    else:
        cq.exporters.export(solid_or_assembly, str(step_path), exportType="STEP")
        cq.exporters.export(
            solid_or_assembly,
            str(stl_path),
            exportType="STL",
            tolerance=tolerance,
            angularTolerance=angular_tolerance,
        )

    # Export GLB (glTF 2.0 multi-material scene)
    glb_exported = False
    try:
        if isinstance(solid_or_assembly, cq.Assembly) and solid_or_assembly.children:
            scene = trimesh.Scene()
            for child in solid_or_assembly.children:
                try:
                    c_shape = child.toCompound()
                    tess_res = c_shape.tessellate(tolerance, angular_tolerance)
                    if tess_res and len(tess_res) >= 2:
                        raw_v, raw_f = tess_res[0], tess_res[1]
                        v_coords = np.array([[v.x, v.y, v.z] for v in raw_v], dtype=np.float32)
                        f_idx = np.array(raw_f, dtype=np.int32)
                        sub_mesh = trimesh.Trimesh(vertices=v_coords, faces=f_idx, process=True)
                        if child.color:
                            col = [int(min(1.0, max(0.0, c)) * 255) for c in child.color.toTuple()]
                        else:
                            col = [180, 195, 215, 255]
                        sub_mesh.visual = trimesh.visual.ColorVisuals(
                            mesh=sub_mesh,
                            vertex_colors=np.full((len(v_coords), 4), col, dtype=np.uint8),
                        )
                        scene.add_geometry(sub_mesh, node_name=child.name or "part")
                except Exception:
                    continue

            if len(scene.geometry) > 0:
                glb_bytes = scene.export(file_type="glb")
                glb_path.write_bytes(glb_bytes)
                glb_exported = True

        if not glb_exported:
            if isinstance(solid_or_assembly, cq.Assembly):
                shape = solid_or_assembly.toCompound()
            elif isinstance(solid_or_assembly, cq.Workplane):
                val = solid_or_assembly.val()
                shape = val if isinstance(val, (cq.Compound, cq.Solid, cq.Shape)) else solid_or_assembly.combine().val()
            else:
                shape = solid_or_assembly

            tess_res = shape.tessellate(tolerance, angular_tolerance)
            if tess_res and len(tess_res) >= 2:
                raw_verts, raw_triangles = tess_res[0], tess_res[1]
                verts = [[float(v.x), float(v.y), float(v.z)] for v in raw_verts]
                faces = np.array(raw_triangles, dtype=np.int32)
                vertices = np.array(verts, dtype=np.float32)

                mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
                mesh.visual = trimesh.visual.ColorVisuals(
                    mesh=mesh,
                    vertex_colors=np.full((len(vertices), 4), [180, 195, 215, 255], dtype=np.uint8),
                )
                glb_bytes = mesh.export(file_type="glb")
                glb_path.write_bytes(glb_bytes)
                glb_exported = True
    except Exception:
        glb_exported = False

    if not glb_exported:
        mesh = trimesh.load(str(stl_path), force="mesh")
        mesh.visual = trimesh.visual.ColorVisuals(
            mesh=mesh,
            vertex_colors=np.full((len(mesh.vertices), 4), [180, 195, 215, 255], dtype=np.uint8),
        )
        glb_bytes = mesh.export(file_type="glb")
        glb_path.write_bytes(glb_bytes)

    inline_glb = None
    if include_glb_base64:
        encoded_glb = base64.b64encode(glb_path.read_bytes()).decode("ascii")
        inline_glb = f"data:model/gltf-binary;base64,{encoded_glb}"

    # -------------------------------------------------------------
    # 2. Pipeline A (AutoCAD 3D Model: 3D DXF & 3D DWG)
    # -------------------------------------------------------------
    from app.cad_kernel.dxf_3d_exporter import export_3d_dxf
    dxf_3d_path = out_dir / f"{file_prefix}_3d.dxf"
    dwg_3d_path = out_dir / f"{file_prefix}_3d.dwg"
    dxf_3d_res = export_3d_dxf(
        solid_or_assembly,
        dxf_path=dxf_3d_path,
        dwg_path=dwg_3d_path,
        tolerance=tolerance,
        angular_tolerance=angular_tolerance,
    )
    dwg_3d_status = dxf_3d_res.get("dwg_status", "DXF 3D generated")

    # -------------------------------------------------------------
    # 3. Pipeline B (AutoCAD 2D Engineering Drawing: 2D DXF & 2D DWG)
    # -------------------------------------------------------------
    from app.cad_kernel.drawing_generator import generate_engineering_drawing
    dxf_2d_path = out_dir / f"{file_prefix}_drawing_2d.dxf"
    dwg_2d_path = out_dir / f"{file_prefix}_drawing_2d.dwg"
    dwg_2d_status = "Not converted"
    try:
        drawing_res = generate_engineering_drawing(
            solid_or_assembly,
            dxf_path=dxf_2d_path,
            dwg_path=dwg_2d_path,
            params=params,
        )
        dwg_2d_status = drawing_res.get("dwg_status", "DXF 2D drawing generated")
    except Exception as exc:
        dwg_2d_status = f"Drawing generation error: {exc}"

    # Also maintain primary "model.dxf" as the 3D model (so AutoCAD opens 3D directly!)
    dxf_default_path = out_dir / f"{file_prefix}.dxf"
    if dxf_3d_path.exists():
        dxf_default_path.write_bytes(dxf_3d_path.read_bytes())

    # -------------------------------------------------------------
    # 4. Standard Sync into d:/cad/exports for local access
    # -------------------------------------------------------------
    try:
        shared_export_dir = Path("d:/cad/exports")
        shared_export_dir.mkdir(parents=True, exist_ok=True)
        if step_path.exists():
            (shared_export_dir / "BBB_Microfluidic_3D.step").write_bytes(step_path.read_bytes())
            (shared_export_dir / "model_3d.step").write_bytes(step_path.read_bytes())
        if stl_path.exists():
            (shared_export_dir / "BBB_Microfluidic_3D.stl").write_bytes(stl_path.read_bytes())
            (shared_export_dir / "model_3d.stl").write_bytes(stl_path.read_bytes())
        if glb_path.exists():
            (shared_export_dir / "BBB_Microfluidic_3D.glb").write_bytes(glb_path.read_bytes())
            (shared_export_dir / "model_3d.glb").write_bytes(glb_path.read_bytes())
        if dxf_3d_path.exists():
            (shared_export_dir / "BBB_Microfluidic_3D.dxf").write_bytes(dxf_3d_path.read_bytes())
            (shared_export_dir / "model_3d.dxf").write_bytes(dxf_3d_path.read_bytes())
        if dwg_3d_path.exists() and dwg_3d_path.stat().st_size > 0:
            (shared_export_dir / "BBB_Microfluidic_3D.dwg").write_bytes(dwg_3d_path.read_bytes())
            (shared_export_dir / "model_3d.dwg").write_bytes(dwg_3d_path.read_bytes())
        if dxf_2d_path.exists():
            (shared_export_dir / "BBB_Microfluidic_Engineering_2D.dxf").write_bytes(dxf_2d_path.read_bytes())
            (shared_export_dir / "model_drawing_2d.dxf").write_bytes(dxf_2d_path.read_bytes())
        if dwg_2d_path.exists() and dwg_2d_path.stat().st_size > 0:
            (shared_export_dir / "BBB_Microfluidic_Engineering_2D.dwg").write_bytes(dwg_2d_path.read_bytes())
            (shared_export_dir / "model_drawing_2d.dwg").write_bytes(dwg_2d_path.read_bytes())
    except Exception:
        pass

    return {
        "step_path": str(step_path),
        "stl_path": str(stl_path),
        "glb_path": str(glb_path),
        "glb_base64": inline_glb,
        # 3D Model outputs
        "dxf_3d_path": str(dxf_3d_path) if dxf_3d_path.exists() else None,
        "dwg_3d_path": str(dwg_3d_path) if (dwg_3d_path.exists() and dwg_3d_path.stat().st_size > 0) else None,
        "dwg_3d_status": dwg_3d_status,
        # 2D Drawing outputs
        "dxf_2d_path": str(dxf_2d_path) if dxf_2d_path.exists() else None,
        "dwg_2d_path": str(dwg_2d_path) if (dwg_2d_path.exists() and dwg_2d_path.stat().st_size > 0) else None,
        "dwg_2d_status": dwg_2d_status,
        # Default convenience aliases
        "dxf_path": str(dxf_3d_path) if dxf_3d_path.exists() else str(dxf_2d_path),
        "dwg_path": str(dwg_3d_path) if (dwg_3d_path.exists() and dwg_3d_path.stat().st_size > 0) else None,
        "dwg_status": dwg_3d_status,
    }
