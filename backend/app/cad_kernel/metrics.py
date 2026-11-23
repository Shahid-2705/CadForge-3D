import os
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union
import numpy as np


def extract_cad_metrics(solid_or_assembly: Any) -> Dict[str, Any]:
    """Extract geometric metrics from a CadQuery Workplane, Shape, or Assembly."""
    import cadquery as cq

    if isinstance(solid_or_assembly, cq.Assembly):
        shape = solid_or_assembly.toCompound()
    elif isinstance(solid_or_assembly, cq.Workplane):
        val = solid_or_assembly.val()
        if isinstance(val, (cq.Compound, cq.Solid, cq.Shape)):
            shape = val
        else:
            shape = solid_or_assembly.combine().val()
    else:
        shape = solid_or_assembly

    # Bounding box
    bbox = shape.BoundingBox()
    xlen = float(bbox.xlen)
    ylen = float(bbox.ylen)
    zlen = float(bbox.zlen)
    xmin = float(bbox.xmin)
    ymin = float(bbox.ymin)
    zmin = float(bbox.zmin)
    xmax = float(bbox.xmax)
    ymax = float(bbox.ymax)
    zmax = float(bbox.zmax)

    # Volume and Area
    try:
        volume_mm3 = float(shape.Volume())
        if abs(volume_mm3) <= 1e-6 and hasattr(shape, "Solids"):
            solids = shape.Solids()
            if solids:
                volume_mm3 = sum(float(s.Volume()) for s in solids)
    except Exception:
        volume_mm3 = 0.0
    volume_cm3 = volume_mm3 / 1000.0

    try:
        surface_area_mm2 = float(shape.Area())
        if abs(surface_area_mm2) <= 1e-6 and hasattr(shape, "Faces"):
            faces = shape.Faces()
            if faces:
                surface_area_mm2 = sum(float(f.Area()) for f in faces)
    except Exception:
        surface_area_mm2 = 0.0

    # Watertight & validity
    is_valid = bool(shape.isValid())
    is_closed = False
    try:
        is_closed = bool(shape.isClosed())
    except Exception:
        is_closed = is_valid and (volume_mm3 > 1e-6)

    # Face and edge counts
    try:
        face_count = len(shape.Faces())
    except Exception:
        face_count = 0

    try:
        edge_count = len(shape.Edges())
    except Exception:
        edge_count = 0

    return {
        "bounding_box": {
            "xlen": round(xlen, 3),
            "ylen": round(ylen, 3),
            "zlen": round(zlen, 3),
            "xmin": round(xmin, 3),
            "ymin": round(ymin, 3),
            "zmin": round(zmin, 3),
            "xmax": round(xmax, 3),
            "ymax": round(ymax, 3),
            "zmax": round(zmax, 3),
        },
        "volume_cm3": round(volume_cm3, 4),
        "volume_mm3": round(volume_mm3, 2),
        "surface_area_mm2": round(surface_area_mm2, 2),
        "is_watertight": is_closed and is_valid and (volume_mm3 > 1e-6),
        "face_count": face_count,
        "edge_count": edge_count,
        "is_valid": is_valid,
    }


def compute_chamfer_and_iou(
    mesh_pred_path: Union[str, Path],
    mesh_gt_path: Union[str, Path],
    num_samples: int = 2048,
) -> Tuple[float, float]:
    """Compute bidirectional Chamfer Distance and 3D Bounding-Box/Voxel IoU between predicted and reference meshes."""
    import trimesh
    from scipy.spatial import cKDTree

    pred = trimesh.load(str(mesh_pred_path), force="mesh")
    gt = trimesh.load(str(mesh_gt_path), force="mesh")

    # Sample points on surface
    pts_pred, _ = trimesh.sample.sample_surface(pred, num_samples)
    pts_gt, _ = trimesh.sample.sample_surface(gt, num_samples)

    tree_gt = cKDTree(pts_gt)
    dists_pred_to_gt, _ = tree_gt.query(pts_pred)

    tree_pred = cKDTree(pts_pred)
    dists_gt_to_pred, _ = tree_pred.query(pts_gt)

    chamfer = float((np.mean(dists_pred_to_gt**2) + np.mean(dists_gt_to_pred**2)) / 2.0)

    # Compute 3D AABB IoU
    pred_bounds = pred.bounds  # [[minx, miny, minz], [maxx, maxy, maxz]]
    gt_bounds = gt.bounds

    inter_min = np.maximum(pred_bounds[0], gt_bounds[0])
    inter_max = np.minimum(pred_bounds[1], gt_bounds[1])
    inter_dims = np.maximum(0.0, inter_max - inter_min)
    inter_vol = float(np.prod(inter_dims))

    pred_vol = float(np.prod(np.maximum(0.0, pred_bounds[1] - pred_bounds[0])))
    gt_vol = float(np.prod(np.maximum(0.0, gt_bounds[1] - gt_bounds[0])))
    union_vol = pred_vol + gt_vol - inter_vol

    iou = float(inter_vol / union_vol) if union_vol > 0 else 0.0

    return chamfer, iou
