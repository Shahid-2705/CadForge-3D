import pytest
from app.cad_kernel.ast_parametizer import extract_parameters, inject_parameters


def test_ast_parameter_extraction():
    code = """import cadquery as cq

# --- Dimensions ---
length = 80.0       # mm
width = 50.0        # mm
thickness = 6.0     # mm
num_holes = 4       # count
fillet_radius = 2.5 # mm

result = cq.Workplane("XY").box(length, width, thickness)
"""
    sliders = extract_parameters(code)
    param_map = {s.name: s for s in sliders}

    assert "length" in param_map
    assert param_map["length"].value == 80.0
    assert param_map["length"].is_integer is False
    assert param_map["length"].min_val <= 8.0
    assert param_map["length"].max_val >= 240.0
    assert param_map["length"].unit == "mm"

    assert "num_holes" in param_map
    assert param_map["num_holes"].value == 4
    assert param_map["num_holes"].is_integer is True
    assert param_map["num_holes"].unit == "count"


def test_ast_parameter_mutation():
    code = """import cadquery as cq
length = 80.0
width = 50.0
num_holes = 4

result = cq.Workplane("XY").box(length, width, 10)
"""
    overrides = {"length": 120.0, "width": 65.5, "num_holes": 6}
    mutated = inject_parameters(code, overrides)

    assert "length = 120.0" in mutated
    assert "width = 65.5" in mutated
    assert "num_holes = 6" in mutated
    assert "result = cq.Workplane('XY').box(length, width, 10)" in mutated or "result = cq.Workplane(\"XY\").box(length, width, 10)" in mutated
