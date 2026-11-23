import cadquery as cq
import ezdxf
from pathlib import Path
from app.agent.presets import PRESET_MODELS

code = PRESET_MODELS['bbb_microfluidic']['code']
globals_dict = {}
exec(code, globals_dict)
assy = globals_dict['result']

doc = ezdxf.new('R2018')
doc.header['$MEASUREMENT'] = 1
doc.header['$INSUNITS'] = 4  # Millimeters
msp = doc.modelspace()

layer_colors = {
    'Top_PMMA_Plate': 5,            # Blue
    'Top_PDMS_Vascular_Layer': 1,   # Red/Pink
    'PET_Porous_Membrane': 7,       # White
    'Bottom_PDMS_Brain_Layer': 4,   # Cyan
    'Bottom_PMMA_Plate': 5,         # Blue
    'Screw': 8,                     # Gray
    'Nut': 2,                       # Yellow
}

tolerance = 0.05
angular_tolerance = 0.1

print(f"Assembly children count: {len(assy.children)}")

for child in assy.children:
    child_name = child.name or "Component"
    c_shape = child.toCompound()
    tess = c_shape.tessellate(tolerance, angular_tolerance)
    if not tess or len(tess) < 2:
        continue
    
    raw_v, raw_f = tess[0], tess[1]
    verts = [(float(v.x), float(v.y), float(v.z)) for v in raw_v]
    faces = [tuple(f) for f in raw_f]
    
    # Pick layer color
    col = 7
    for k, c in layer_colors.items():
        if k.lower() in child_name.lower():
            col = c
            break
            
    if child_name not in doc.layers:
        doc.layers.add(child_name, color=col)
        
    mesh_entity = msp.add_mesh(dxfattribs={"layer": child_name})
    mesh_entity.dxf.subdivision_levels = 0
    with mesh_entity.edit_data() as mesh_data:
        mesh_data.vertices.extend(verts)
        mesh_data.faces.extend(faces)
        
    print(f"  Exported 3D Component '{child_name}': {len(verts)} vertices, {len(faces)} 3D faces on layer '{child_name}'")

out_3d_dxf = Path("d:/cad/exports/BBB_Microfluidic_3D.dxf")
doc.saveas(str(out_3d_dxf))
print(f"Genuine 3D DXF written to {out_3d_dxf} ({out_3d_dxf.stat().st_size} bytes)")

# Read back and verify 3D geometry
read_doc = ezdxf.readfile(str(out_3d_dxf))
meshes = [e for e in read_doc.modelspace() if e.dxftype() == 'MESH']
print(f"Verification: Found {len(meshes)} 3D MESH entities in modelspace!")
total_verts = sum(len(m.vertices) for m in meshes)
total_faces = sum(len(m.faces) for m in meshes)
print(f"Total 3D vertices: {total_verts}, Total 3D faces: {total_faces}")
all_z = [v[2] for m in meshes for v in m.vertices]
min_z, max_z = min(all_z), max(all_z)
print(f"Z Extents: min Z = {min_z:.2f} mm, max Z = {max_z:.2f} mm -> Height = {max_z - min_z:.2f} mm (TRUE 3D SOLID DEPTH)")
