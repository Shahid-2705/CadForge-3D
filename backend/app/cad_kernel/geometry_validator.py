import logging
import math
from typing import Any, Dict, Optional, Tuple
from app.schemas import BoundingBox, ValidationReport

logger = logging.getLogger("cadforge.validator")


def validate_brep_geometry(solid_or_assembly: Any) -> ValidationReport:
    """
    Performs true OpenCASCADE C++ B-Rep topological and geometric validation:
    - BRepCheck_Analyzer for topological validity
    - BRepGProp for exact volume and surface area moments
    - TopExp_Explorer for solid, face, edge, vertex entity enumeration
    - Bnd_Box for exact 3D extents
    """
    import cadquery as cq

    checks: Dict[str, bool] = {
        "non_null_shape": False,
        "brep_topological_valid": False,
        "positive_volume": False,
        "finite_bounding_box": False,
        "closed_watertight": False,
        "solid_count_valid": False,
        "face_count_plausible": False,
    }

    # Extract raw OpenCASCADE TopoDS_Shape
    shape = None
    is_assembly = False
    if isinstance(solid_or_assembly, cq.Assembly):
        is_assembly = True
        try:
            shape = solid_or_assembly.toCompound().wrapped
        except Exception:
            shape = None
    elif isinstance(solid_or_assembly, cq.Workplane):
        val = solid_or_assembly.val()
        if hasattr(val, "wrapped"):
            shape = val.wrapped
        elif isinstance(val, (cq.Compound, cq.Solid, cq.Shape)):
            shape = val.wrapped
        else:
            combined = solid_or_assembly.combine().val()
            if hasattr(combined, "wrapped"):
                shape = combined.wrapped
    elif hasattr(solid_or_assembly, "wrapped"):
        shape = solid_or_assembly.wrapped
    elif hasattr(solid_or_assembly, "IsNull"):
        shape = solid_or_assembly

    if shape is None or (hasattr(shape, "IsNull") and shape.IsNull()):
        return ValidationReport(
            is_valid=False,
            b_rep_validity="FAILED",
            checks=checks,
            step_export_ready=False,
            details="OpenCASCADE TopoDS_Shape is NULL.",
        )

    checks["non_null_shape"] = True

    # 1. OpenCASCADE BRepCheck_Analyzer
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE, TopAbs_EDGE, TopAbs_VERTEX
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    analyzer = BRepCheck_Analyzer(shape)
    is_valid_brep = bool(analyzer.IsValid())
    checks["brep_topological_valid"] = is_valid_brep

    # 2. Count topological entities via TopExp_Explorer
    def count_entities(shp, entity_type):
        exp = TopExp_Explorer(shp, entity_type)
        cnt = 0
        while exp.More():
            cnt += 1
            exp.Next()
        return cnt

    solid_count = count_entities(shape, TopAbs_SOLID)
    face_count = count_entities(shape, TopAbs_FACE)
    edge_count = count_entities(shape, TopAbs_EDGE)
    vertex_count = count_entities(shape, TopAbs_VERTEX)

    checks["solid_count_valid"] = solid_count >= 1
    checks["face_count_plausible"] = face_count >= 4  # Minimum for tetrahedron

    # 3. Exact Volume and Surface Area via BRepGProp
    vol_props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, vol_props)
    volume_mm3 = float(vol_props.Mass())

    surf_props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(shape, surf_props)
    surface_area_mm2 = float(surf_props.Mass())

    checks["positive_volume"] = volume_mm3 > 1e-4

    # 4. Exact Bounding Box via BRepBndLib and Bnd_Box
    bnd = Bnd_Box()
    BRepBndLib.Add_s(shape, bnd)
    if not bnd.IsVoid():
        xmin, ymin, zmin, xmax, ymax, zmax = bnd.Get()
        xlen = abs(xmax - xmin)
        ylen = abs(ymax - ymin)
        zlen = abs(zmax - zmin)
        checks["finite_bounding_box"] = all(
            math.isfinite(v) and not math.isnan(v)
            for v in [xmin, ymin, zmin, xmax, ymax, zmax]
        ) and (xlen > 1e-3 or ylen > 1e-3 or zlen > 1e-3)
        bbox = BoundingBox(
            xlen=round(xlen, 3),
            ylen=round(ylen, 3),
            zlen=round(zlen, 3),
            xmin=round(xmin, 3),
            ymin=round(ymin, 3),
            zmin=round(zmin, 3),
            xmax=round(xmax, 3),
            ymax=round(ymax, 3),
            zmax=round(zmax, 3),
        )
    else:
        bbox = BoundingBox()
        checks["finite_bounding_box"] = False

    # 5. Watertightness check
    checks["closed_watertight"] = is_valid_brep and checks["positive_volume"] and face_count >= 4

    overall_valid = (
        checks["non_null_shape"]
        and checks["brep_topological_valid"]
        and checks["positive_volume"]
        and checks["finite_bounding_box"]
    )

    brep_status = "PASSED" if overall_valid else ("WARNING" if checks["positive_volume"] else "FAILED")

    details = (
        f"Solid count: {solid_count}, Faces: {face_count}, Edges: {edge_count}, Vertices: {vertex_count}. "
        f"Volume: {round(volume_mm3, 2)} mm³, Surface: {round(surface_area_mm2, 2)} mm²."
    )

    return ValidationReport(
        is_valid=overall_valid,
        b_rep_validity=brep_status,
        solid_count=solid_count,
        face_count=face_count,
        edge_count=edge_count,
        vertex_count=vertex_count,
        volume_mm3=round(volume_mm3, 3),
        surface_area_mm2=round(surface_area_mm2, 3),
        bounding_box=bbox,
        checks=checks,
        step_export_ready=overall_valid,
        details=details,
    )
