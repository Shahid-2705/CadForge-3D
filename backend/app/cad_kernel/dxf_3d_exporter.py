from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import cadquery as cq
import ezdxf
from ezdxf.addons import odafc


def export_3d_dxf(
    solid_or_assembly: Any,
    dxf_path: Union[str, Path],
    dwg_path: Optional[Union[str, Path]] = None,
    tolerance: float = 0.05,
    angular_tolerance: float = 0.1,
) -> Dict[str, Any]:
    """
    Exports a CadQuery Assembly or Solid as a genuine 3D AutoCAD DXF (and optionally DWG) model.
    Each assembly component is exported as a 3D MESH entity on its own dedicated AutoCAD layer.
    AutoCAD opens this file directly in 3D Modelspace, allowing 3DORBIT, isometric viewing,
    visual styles (Shaded, Conceptual, Realistic), and individual component layer control.
    """
    dxf_p = Path(dxf_path)
    dwg_p = Path(dwg_path) if dwg_path else None
    dxf_p.parent.mkdir(parents=True, exist_ok=True)

    doc = ezdxf.new("R2018")
    doc.header["$MEASUREMENT"] = 1
    doc.header["$INSUNITS"] = 4  # Millimeters
    msp = doc.modelspace()

    # Standard AutoCAD Color Index (ACI) mapping for assembly components
    layer_colors = {
        "pmma": 5,        # Blue
        "acrylic": 5,     # Blue
        "pdms": 1,        # Red
        "vascular": 1,    # Red/Pink
        "brain": 4,       # Cyan
        "membrane": 7,    # White
        "pet": 7,         # White
        "screw": 8,       # Gray
        "nut": 2,         # Yellow
        "fastener": 8,    # Gray
        "o_ring": 9,      # Dark Gray
        "gasket": 9,      # Dark Gray
    }

    components_exported = []
    total_vertices = 0
    total_faces = 0

    if isinstance(solid_or_assembly, cq.Assembly) and solid_or_assembly.children:
        for idx, child in enumerate(solid_or_assembly.children):
            name = child.name or f"Part_{idx+1}"
            clean_name = name.replace(" ", "_")
            c_shape = child.toCompound()

            tess = c_shape.tessellate(tolerance, angular_tolerance)
            if not tess or len(tess) < 2:
                continue

            raw_v, raw_f = tess[0], tess[1]
            verts = [(float(v.x), float(v.y), float(v.z)) for v in raw_v]
            faces = [tuple(f) for f in raw_f]

            # Choose ACI color based on component name
            col = 7
            for key_substr, aci_col in layer_colors.items():
                if key_substr in clean_name.lower():
                    col = aci_col
                    break

            if clean_name not in doc.layers:
                doc.layers.add(clean_name, color=col)

            mesh = msp.add_mesh(dxfattribs={"layer": clean_name})
            mesh.dxf.subdivision_levels = 0
            with mesh.edit_data() as mesh_data:
                mesh_data.vertices.extend(verts)
                mesh_data.faces.extend(faces)

            components_exported.append(clean_name)
            total_vertices += len(verts)
            total_faces += len(faces)
    else:
        # Single solid or compound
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

        tess = shape.tessellate(tolerance, angular_tolerance)
        if tess and len(tess) >= 2:
            raw_v, raw_f = tess[0], tess[1]
            verts = [(float(v.x), float(v.y), float(v.z)) for v in raw_v]
            faces = [tuple(f) for f in raw_f]

            layer_name = "3D_SOLID_MODEL"
            if layer_name not in doc.layers:
                doc.layers.add(layer_name, color=5)

            mesh = msp.add_mesh(dxfattribs={"layer": layer_name})
            mesh.dxf.subdivision_levels = 0
            with mesh.edit_data() as mesh_data:
                mesh_data.vertices.extend(verts)
                mesh_data.faces.extend(faces)

            components_exported.append(layer_name)
            total_vertices += len(verts)
            total_faces += len(faces)

    # Save 3D DXF file
    doc.saveas(str(dxf_p))

    # Genuine 3D DWG conversion attempt via ODA File Converter
    dwg_converted = False
    dwg_error = None
    if dwg_p:
        try:
            if hasattr(odafc, "is_installed") and odafc.is_installed():
                odafc.export_dwg(doc, str(dwg_p))
                dwg_converted = True
            else:
                dwg_error = "ODA File Converter is not installed. Genuine 3D DXF generated natively for AutoCAD 3D. To work with native 3D solids in AutoCAD, import the 3D STEP file via AutoCAD's IMPORT command."
        except Exception as exc:
            dwg_error = str(exc)

    return {
        "dxf_path": str(dxf_p),
        "dwg_path": str(dwg_p) if (dwg_p and dwg_converted) else None,
        "dwg_status": "converted" if dwg_converted else (dwg_error or "ODA File Converter not installed"),
        "components_count": len(components_exported),
        "total_vertices": total_vertices,
        "total_faces": total_faces,
    }
