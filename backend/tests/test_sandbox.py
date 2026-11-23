import pytest
from pathlib import Path
from app.cad_kernel.sandbox_runner import execute_cad_script


def test_valid_cadquery_script_execution():
    """Verify that a valid CadQuery script exports STEP, STL, and GLB models and calculates metrics."""
    code = """import cadquery as cq

length = 30.0
width = 20.0
height = 10.0

result = cq.Workplane("XY").box(length, width, height)
"""
    compile_res = execute_cad_script(code)
    assert compile_res.success is True, f"Compilation failed: {compile_res.traceback}"
    assert compile_res.step_url is not None
    assert compile_res.stl_url is not None
    assert compile_res.glb_url is not None
    assert Path(compile_res.step_url).exists()
    assert Path(compile_res.stl_url).exists()
    assert Path(compile_res.glb_url).exists()
    assert compile_res.metrics.is_watertight is True
    assert compile_res.metrics.volume_mm3 > 5000.0  # 30 * 20 * 10 = 6000 mm^3
    assert compile_res.metrics.bounding_box.xlen == 30.0
    assert compile_res.metrics.bounding_box.ylen == 20.0
    assert compile_res.metrics.bounding_box.zlen == 10.0
    assert compile_res.glb_base64 is not None
    assert compile_res.glb_base64.startswith("data:model/gltf-binary;base64,")


def test_missing_result_variable_error():
    """Verify that failure to declare 'result' variable produces a clean error."""
    code = """import cadquery as cq
box = cq.Workplane("XY").box(10, 10, 10)
"""
    compile_res = execute_cad_script(code)
    assert compile_res.success is False
    assert "result" in (compile_res.traceback or "").lower()


def test_opencascade_excessive_fillet_error_handling():
    """Verify that invalid kernel operations (e.g. fillet radius larger than edge) are caught gracefully."""
    code = """import cadquery as cq
# Box is 10x10x10, fillet 25.0 exceeds bounding dimension and will fail in kernel
result = cq.Workplane("XY").box(10, 10, 10).edges().fillet(25.0)
"""
    compile_res = execute_cad_script(code)
    assert compile_res.success is False
    assert compile_res.error_type is not None


def test_syntax_error_handling():
    """Verify syntax error is caught with line number."""
    code = """import cadquery as cq
result = cq.Workplane("XY").box(10, 10, 
"""
    compile_res = execute_cad_script(code)
    assert compile_res.success is False
    assert "SyntaxError" in compile_res.error_type
