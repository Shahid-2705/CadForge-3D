import sys
import json
from pathlib import Path
import urllib.request
import urllib.parse
import ezdxf
import cadquery as cq

BASE_URL = "http://127.0.0.1:8000"

def log(msg: str):
    print(f"[TEST] {msg}", flush=True)

def http_get(url: str):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as resp:
        return resp.status, resp.read()

def http_post_json(url: str, payload: dict):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))

def verify_assembly(preset_name: str, code: str, expected_solids: int, min_volume: float):
    log(f"\n--- Testing Assembly: {preset_name} (Expecting {expected_solids} solids) ---")
    status, compile_result = http_post_json(f"{BASE_URL}/api/compile", {"code": code})
    assert status == 200, f"Compile failed: {status}"
    assert compile_result["success"] is True, f"Compile returned error: {compile_result.get('traceback')}"

    log(f"Compilation succeeded in {compile_result['execution_ms']} ms")
    solids_reported = compile_result['metrics']['solid_count']
    log(f"Solids reported: {solids_reported}")
    log(f"Volume: {compile_result['metrics']['volume_mm3']:.2f} mm3")
    log(f"3D DXF URL: {compile_result.get('dxf_3d_url')}")
    log(f"2D DXF URL: {compile_result.get('dxf_2d_url')}")
    log(f"STEP URL: {compile_result.get('step_url')}")

    assert compile_result.get("step_url"), "step_url missing!"
    assert compile_result.get("dxf_3d_url"), "dxf_3d_url missing!"
    assert compile_result.get("dxf_2d_url"), "dxf_2d_url missing!"

    # OpenCASCADE STEP Validation
    step_path = Path(compile_result["step_url"])
    assert step_path.exists() and step_path.stat().st_size > 0, "STEP file missing or empty"
    imported_step = cq.importers.importStep(str(step_path))
    solids = imported_step.solids().vals()
    assert len(solids) == expected_solids, f"Expected {expected_solids} independent solids in STEP, found {len(solids)}"
    total_volume = sum(s.Volume() for s in solids)
    assert total_volume > min_volume, f"Total volume too low: {total_volume} < {min_volume}"
    bb = imported_step.val().BoundingBox()
    log(f"OpenCASCADE Re-Imported STEP: {len(solids)} solids verified. Total Volume: {total_volume:.2f} mm3. Bounds: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")

    # AutoCAD 3D Model DXF Validation
    dxf_3d_path = Path(compile_result["dxf_3d_url"])
    assert dxf_3d_path.exists() and dxf_3d_path.stat().st_size > 0, "3D DXF missing or empty"
    doc_3d = ezdxf.readfile(str(dxf_3d_path))
    msp_3d = doc_3d.modelspace()
    meshes = msp_3d.query('MESH')
    assert len(meshes) == expected_solids, f"Expected {expected_solids} MESH entities in 3D DXF, found {len(meshes)}"

    # Check Z coordinates: must NOT be flat (has physical thickness)
    all_z = []
    layer_names = set()
    for m in meshes:
        layer_names.add(m.dxf.layer)
        for v in m.vertices:
            all_z.append(v[2])

    min_z, max_z = min(all_z), max(all_z)
    z_depth = max_z - min_z
    log(f"3D DXF Entities: {len(meshes)} MESH objects across layers: {layer_names}")
    log(f"3D DXF Z Extents: min Z = {min_z:.2f} mm, max Z = {max_z:.2f} mm (Physical Height = {z_depth:.2f} mm)")
    assert z_depth >= 1.0, f"3D DXF appears flat! Z depth is only {z_depth} mm"

    # AutoCAD 2D Engineering Drawing DXF Validation
    dxf_2d_path = Path(compile_result["dxf_2d_url"])
    assert dxf_2d_path.exists() and dxf_2d_path.stat().st_size > 0, "2D DXF missing or empty"
    doc_2d = ezdxf.readfile(str(dxf_2d_path))
    msp_2d = doc_2d.modelspace()
    entity_counts = {}
    for e in msp_2d:
        dxftype = e.dxftype()
        entity_counts[dxftype] = entity_counts.get(dxftype, 0) + 1
    log(f"2D Engineering Drawing DXF Entities: {entity_counts}")
    assert "LINE" in entity_counts, "2D DXF missing projection LINE entities"
    assert "TEXT" in entity_counts or "MTEXT" in entity_counts, "2D DXF missing TEXT/MTEXT entities"

def main():
    log("=== Starting CadForge-3D Acceptance Test Suite ===")

    # 1. Health check
    status, body = http_get(f"{BASE_URL}/api/health")
    assert status == 200, f"Health check failed: {status}"
    health_data = json.loads(body.decode("utf-8"))
    log(f"Health OK: {health_data['service']} | Kernel: {health_data['kernel']}")

    # 2. Get presets
    status, body = http_get(f"{BASE_URL}/api/presets")
    assert status == 200
    presets = json.loads(body.decode("utf-8"))

    # Test BBB Microfluidic PMMA Fixture (13 components: 5 layers + 4 screws + 4 nuts)
    assert "bbb_microfluidic" in presets, "bbb_microfluidic preset missing!"
    verify_assembly("bbb_microfluidic", presets["bbb_microfluidic"]["code"], expected_solids=13, min_volume=35000.0)

    # Test BBB Chip Two-Layer Mixed Port (5 components: PDMS top, 2 O-rings, PET membrane, PDMS bottom)
    assert "bbb_chip_two_layer" in presets, "bbb_chip_two_layer preset missing!"
    verify_assembly("bbb_chip_two_layer", presets["bbb_chip_two_layer"]["code"], expected_solids=5, min_volume=2000.0)

    # 3. Dedicated REST API Export Endpoints Verification
    log("\nVerifying dedicated REST API export endpoints...")
    status, step_bytes = http_get(f"{BASE_URL}/api/export/3d/step")
    assert status == 200 and b"ISO-10303-21" in step_bytes, "GET /api/export/3d/step failed"
    log(" -> /api/export/3d/step OK (ISO-10303-21 header confirmed)")

    status, dxf3d_bytes = http_get(f"{BASE_URL}/api/export/3d/dxf")
    assert status == 200 and b"MESH" in dxf3d_bytes, "GET /api/export/3d/dxf failed"
    log(" -> /api/export/3d/dxf OK (3D MESH entities confirmed)")

    status, dxf2d_bytes = http_get(f"{BASE_URL}/api/export/2d/dxf")
    assert status == 200 and b"SECTION" in dxf2d_bytes, "GET /api/export/2d/dxf failed"
    log(" -> /api/export/2d/dxf OK (2D Drafting DXF confirmed)")

    status, py_bytes = http_get(f"{BASE_URL}/api/export/py")
    assert status == 200 and b"cadquery" in py_bytes, "GET /api/export/py failed"
    log(" -> /api/export/py OK (CadQuery Python script confirmed)")

    # 4. Check exports directory sync
    shared_export = Path("d:/cad/exports")
    expected_files = [
        "BBB_Microfluidic_3D.step",
        "BBB_Microfluidic_3D.dxf",
        "BBB_Microfluidic_3D.stl",
        "BBB_Microfluidic_3D.glb",
        "BBB_Microfluidic_Engineering_2D.dxf",
    ]
    for fn in expected_files:
        fp = shared_export / fn
        assert fp.exists() and fp.stat().st_size > 0, f"Export sync file missing: {fn}"
        log(f" -> Export File Sync Verified: {fn} ({fp.stat().st_size:,} bytes)")

    log("\n=== ALL ACCEPTANCE TESTS PASSED WITH 100% SUCCESS! ===")

if __name__ == "__main__":
    main()
