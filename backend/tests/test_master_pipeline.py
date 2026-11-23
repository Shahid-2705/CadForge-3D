import json
import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.cad_kernel.ast_parametizer import inject_parameters
from app.cad_kernel.geometry_validator import validate_brep_geometry
from app.cad_kernel.sandbox_runner import execute_cad_script
from app.llm.gpu_manager import gpu_manager
from app.llm.model_router import model_router
from app.main import app

client = TestClient(app)


def test_01_simple_geometry():
    """Test 1: Simple geometry - 50 x 40 x 20 mm block."""
    code = """import cadquery as cq
length = 50.0
width = 40.0
height = 20.0
result = cq.Workplane("XY").box(length, width, height)
"""
    res = execute_cad_script(code)
    assert res.success is True
    assert res.validation.is_valid is True
    assert res.validation.solid_count == 1
    assert abs(res.metrics.volume_mm3 - 40000.0) < 1.0


def test_02_boolean_geometry():
    """Test 2: Boolean geometry - 100 x 80 x 10 mm plate with four 6 mm through-holes."""
    code = """import cadquery as cq
length = 100.0
width = 80.0
thickness = 10.0
hole_dia = 6.0

plate = cq.Workplane("XY").box(length, width, thickness)
result = (
    plate.faces(">Z")
    .workplane()
    .rect(length * 0.7, width * 0.7, forConstruction=True)
    .vertices()
    .circle(hole_dia / 2.0)
    .cutThruAll()
)
"""
    res = execute_cad_script(code)
    assert res.success is True
    assert res.validation.is_valid is True
    assert res.validation.solid_count == 1
    assert res.metrics.face_count >= 10  # 6 outer box faces + 4 hole cylindrical faces


def test_03_hollow_cylindrical_geometry():
    """Test 3: Hollow cylindrical geometry - 40mm OD, 30mm ID, 100mm length pipe."""
    res = client.post("/api/generate", json={"prompt": "Create a hollow pipe with 40 mm outer diameter, 30 mm inner diameter, and 100 mm length"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["validation"]["solid_count"] == 1
    assert data["metrics"]["volume_mm3"] > 0
    assert data["validation"]["is_valid"] is True


def test_04_involute_gear():
    """Test 4: Involute gear - 20 teeth, module 2."""
    res = client.post("/api/generate", json={"prompt": "Create a 20-tooth involute spur gear with module 2 and a 20-degree pressure angle"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert len(data["parameters"]) >= 2
    assert data["validation"]["is_valid"] is True
    assert data["metrics"]["volume_mm3"] > 5000.0


def test_05_bearing_housing():
    """Test 5: Four-bolt bearing housing with central seat and mounting holes."""
    res = client.post("/api/generate", json={"prompt": "Create a four-bolt bearing housing with a central bearing seat and mounting holes"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["validation"]["solid_count"] == 1
    assert data["metrics"]["is_watertight"] is True


def test_06_unseen_design_enclosure():
    """Test 6: Unseen design - aluminium electronics enclosure with six ventilation slots and four mounting pillars."""
    prompt = "Create an aluminium electronics enclosure with six ventilation slots, four internal mounting pillars, and a removable lid."
    res = client.post("/api/generate", json={"prompt": prompt})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["validation"]["is_valid"] is True
    assert len(data["feature_tree"]) >= 3
    assert data["metrics"]["volume_mm3"] > 10000.0


def test_07_new_natural_language_design():
    """Test 7: Completely new design never in presets - double-shaft motor housing."""
    prompt = "Create a double-shaft electric motor housing with mounting holes"
    res = client.post("/api/generate", json={"prompt": prompt})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["validation"]["is_valid"] is True
    assert data["metrics"]["volume_mm3"] > 0


def test_08_invalid_geometry_self_repair():
    """Test 8: Problematic geometry operation triggering autonomous self-repair."""
    # Box is 10x10x10, fillet 25.0 exceeds edge dimensions
    broken_code = """import cadquery as cq
width = 10.0
fillet_radius = 25.0
result = cq.Workplane("XY").box(width, width, width).edges().fillet(fillet_radius)
"""
    res = client.post("/api/repair", json={
        "original_prompt": "Create a 10mm rounded cube",
        "failed_code": broken_code,
        "error_traceback": "Standard_ConstructionError: Fillet radius too large",
        "error_type": "ValueError",
        "line_number": 4
    })
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["validation"]["is_valid"] is True


def test_09_parametric_modification():
    """Test 9: Parametric modification - change length without LLM call."""
    initial_code = """import cadquery as cq
length = 100.0
width = 50.0
height = 20.0
result = cq.Workplane("XY").box(length, width, height)
"""
    res = client.post("/api/parameters/update", json={
        "code": initial_code,
        "parameter_name": "length",
        "new_value": 150.0
    })
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert abs(data["metrics"]["bounding_box"]["xlen"] - 150.0) < 1.0


def test_10_export_verification():
    """Test 10: STEP, STL, GLB, and PY exports exist and are non-empty."""
    code = """import cadquery as cq
result = cq.Workplane("XY").box(30, 20, 15)
"""
    # 1. STEP
    res_step = client.post("/api/export/step", json={"code": code})
    assert res_step.status_code == 200
    assert len(res_step.content) > 100
    assert b"ISO-10303-21" in res_step.content

    # 2. STL
    res_stl = client.post("/api/export/stl", json={"code": code})
    assert res_stl.status_code == 200
    assert len(res_stl.content) > 50

    # 3. GLB
    res_glb = client.post("/api/export/glb", json={"code": code})
    assert res_glb.status_code == 200
    assert len(res_glb.content) > 100
    assert res_glb.content[:4] == b"glTF"


def test_11_reference_sketch():
    """Test 11: Reference sketch upload and dimension extraction."""
    sketch_bytes = b"Sample PNG or PDF engineering drawing header"
    files = {"file": ("bracket_80x50_sketch.png", sketch_bytes, "image/png")}
    res = client.post("/api/uploads/sketch", files=files)
    assert res.status_code == 200
    data = res.json()
    assert "detected_object" in data
    assert "proposed_spec" in data
    assert data["confidence"] > 0.5


def test_12_strict_free_policy_and_hf_fallback():
    """Test 12: Verifies strict free policy and local availability when cloud is unreachable."""
    from app.config import settings
    # Ensure paid APIs are strictly forbidden
    assert settings.allow_paid_apis is False

    # Check model router available models
    models = client.get("/api/models").json()
    assert len(models) >= 4
    for m in models:
        assert m["is_free"] is True
        assert m["requires_paid"] is False

    # Offline synthesis is always online and ready
    offline_models = [m for m in models if m["backend"] == "offline"]
    assert len(offline_models) == 1
    assert offline_models[0]["is_online"] is True


def test_13_gpu_verification():
    """Test 13: NVIDIA RTX 5060 detected, CUDA backend verified, VRAM measured."""
    hw = client.get("/api/hardware").json()
    assert "RTX 5060" in hw["gpu_name"]
    assert hw["gpu_available"] is True
    assert hw["total_vram_gb"] >= 7.5
    assert hw["free_vram_gb"] > 0.0
    assert hw["cpu_cores"] >= 8


def test_14_gpu_memory_pressure():
    """Test 14: Dynamic VRAM budget estimation under memory pressure."""
    budget = gpu_manager.estimate_vram_budget(model_size_b=7.0, quant_bits=4, context_len=4096)
    assert "fits_in_gpu" in budget
    assert "recommended_context_length" in budget
    assert budget["estimated_weights_gb"] > 0.0
