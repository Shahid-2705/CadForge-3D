import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "OpenCASCADE" in data["kernel"]


def test_presets_endpoint():
    res = client.get("/api/presets")
    assert res.status_code == 200
    data = res.json()
    assert "spur_gear" in data
    assert "bearing_housing" in data
    assert "nema17_mount" in data
    assert "l_bracket" in data
    assert "heatsink" in data


def test_compile_endpoint():
    code = """import cadquery as cq
width = 25.0
result = cq.Workplane("XY").box(width, width, width)
"""
    res = client.post("/api/compile", json={"code": code})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["metrics"]["is_watertight"] is True
    assert len(data["parameters"]) >= 1
    assert data["glb_base64"].startswith("data:model/gltf-binary;base64,")


def test_compile_with_overrides():
    code = """import cadquery as cq
width = 20.0
result = cq.Workplane("XY").box(width, width, width)
"""
    res = client.post(
        "/api/compile",
        params={"include_glb_base64": False},
        json={"code": code, "overrides": {"width": 40.0}},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["metrics"]["bounding_box"]["xlen"] == 40.0
    assert data["glb_base64"] is None
    preview = client.get("/api/download", params={"path": data["glb_url"]})
    assert preview.status_code == 200
    assert preview.content.startswith(b"glTF")


def test_generate_endpoint_offline_synthesis():
    res = client.post("/api/generate", json={"prompt": "Create an involute spur gear with 20 teeth and 12mm bore"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["metrics"]["volume_mm3"] > 0
    assert len(data["parameters"]) > 0


def test_clarify_endpoint():
    res = client.post("/api/clarify", json={"prompt": "make a mounting bracket"})
    assert res.status_code == 200
    data = res.json()
    assert "needs_clarification" in data
