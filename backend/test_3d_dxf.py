import ezdxf

doc = ezdxf.new('R2018')
doc.header['$MEASUREMENT'] = 1
doc.header['$INSUNITS'] = 4
msp = doc.modelspace()

mesh = msp.add_mesh(dxfattribs={'layer': 'TOP_PMMA'})
mesh.dxf.subdivision_levels = 0

verts = [
    (0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0),
    (0, 0, 10), (10, 0, 10), (10, 10, 10), (0, 10, 10)
]
faces = [
    (0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
    (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)
]
with mesh.edit_data() as data:
    data.set_mesh(vertices=verts, faces=faces)

doc.saveas('d:/cad/exports/test_3d_mesh.dxf')
print('3D MESH DXF generated successfully!')

# Test 3DFACE / POLYFACE as well:
doc2 = ezdxf.new('R2018')
doc2.header['$MEASUREMENT'] = 1
doc2.header['$INSUNITS'] = 4
msp2 = doc2.modelspace()

pface = msp2.add_polyface(dxfattribs={'layer': 'TOP_PMMA'})
for f in faces:
    pts = [verts[idx] for idx in f]
    pface.append_face(pts)

doc2.saveas('d:/cad/exports/test_3d_polyface.dxf')
print('3D POLYFACE DXF generated successfully!')
