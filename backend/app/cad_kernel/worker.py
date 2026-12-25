import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path


def run_worker(script_path: str, output_dir: str, include_glb_base64: bool = True):
    start_time = time.perf_counter()
    result_data = {
        "success": False,
        "metrics": {},
        "validation": {},
        "files": {},
        "parameters": [],
        "error_type": None,
        "traceback": None,
        "line_number": None,
        "execution_ms": 0.0,
    }

    try:
        script_file = Path(script_path)
        if not script_file.exists():
            raise FileNotFoundError(f"Script file not found: {script_path}")

        code = script_file.read_text(encoding="utf-8")

        # Import cadquery and dependencies in worker namespace
        import cadquery as cq
        import math
        import numpy as np

        from app.cad_kernel.exporter import export_cad_models
        from app.cad_kernel.metrics import extract_cad_metrics
        from app.cad_kernel.geometry_validator import validate_brep_geometry
        from app.cad_kernel.ast_parametizer import extract_parameters

        # Sandbox execution namespace
        exec_namespace = {
            "cq": cq,
            "cadquery": cq,
            "math": math,
            "np": np,
            "numpy": np,
            "__file__": str(script_file),
            "__name__": "__main__",
        }

        # Execute CadQuery script
        exec(code, exec_namespace)

        if "result" not in exec_namespace:
            raise ValueError(
                "CadQuery script must assign the final solid or assembly to a top-level variable named 'result'. Example: result = cq.Workplane('XY').box(10, 10, 10)"
            )

        result_obj = exec_namespace["result"]

        # Validate solid validity and volume
        if isinstance(result_obj, cq.Workplane):
            val = result_obj.val()
            if hasattr(val, "isValid") and not val.isValid():
                raise ValueError("OpenCASCADE B-Rep solid validity check failed: result.val().isValid() is False.")
            if hasattr(val, "Volume") and float(val.Volume()) <= 1e-6:
                raise ValueError(f"CadQuery solid volume is zero or negative ({float(val.Volume())} mm³). Check sketch dimensions and cut/union depths.")
        elif isinstance(result_obj, cq.Assembly):
            compound = result_obj.toCompound()
            if not compound.isValid():
                raise ValueError("OpenCASCADE B-Rep assembly validity check failed: assembly.toCompound().isValid() is False.")
            if float(compound.Volume()) <= 1e-6:
                raise ValueError("Assembly has zero volume.")
        elif hasattr(result_obj, "isValid"):
            if not result_obj.isValid():
                raise ValueError("OpenCASCADE B-Rep object is invalid.")

        # Full OpenCASCADE C++ B-Rep validation
        validation_report = validate_brep_geometry(result_obj)

        # Extract parametric sliders
        params = [p.model_dump() for p in extract_parameters(code)]
        param_dict = {p["name"]: float(p["value"]) for p in params if "name" in p and "value" in p}

        # Export models (STEP, STL, GLB, DXF, DWG)
        exported = export_cad_models(
            result_obj, output_dir=output_dir, file_prefix="model", params=param_dict,
            include_glb_base64=include_glb_base64,
        )

        # Also save verified Python script as model.py for direct PY export
        py_export_path = Path(output_dir) / "model.py"
        py_export_path.write_text(code, encoding="utf-8")
        exported["py_path"] = str(py_export_path)
        try:
            (Path("d:/cad/exports") / "bbb_on_chip_script.py").write_text(code, encoding="utf-8")
        except Exception:
            pass

        # Extract geometric metrics
        metrics = extract_cad_metrics(result_obj)

        # Extract assembly / feature tree items
        feature_tree = []
        if isinstance(result_obj, cq.Assembly) and result_obj.children:
            for idx, child in enumerate(result_obj.children):
                feature_tree.append({
                    "id": child.name or f"part_{idx+1}",
                    "type": "assembly_part",
                    "parameters": {},
                    "workplane": "XY",
                    "status": "valid",
                    "description": f"Assembly Component: {child.name}",
                })

        result_data["success"] = True
        result_data["metrics"] = metrics
        result_data["validation"] = validation_report.model_dump()
        result_data["files"] = exported
        result_data["parameters"] = params
        result_data["feature_tree"] = feature_tree

    except Exception as exc:
        exc_type = type(exc).__name__
        tb = traceback.format_exc()
        result_data["success"] = False
        result_data["error_type"] = exc_type
        result_data["traceback"] = tb

        # Extract line number from traceback if in the executed script
        tb_lines = traceback.extract_tb(sys.exc_info()[2])
        for frame in reversed(tb_lines):
            if frame.filename == str(script_file) or frame.filename == "<string>":
                result_data["line_number"] = frame.lineno
                break

    finally:
        result_data["execution_ms"] = round((time.perf_counter() - start_time) * 1000.0, 2)
        # Output clean JSON separator token for stdout parsing
        print("\n===CADFORGE_RESULT_BEGIN===")
        print(json.dumps(result_data))
        print("===CADFORGE_RESULT_END===")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python -m app.cad_kernel.worker <script_path> <output_dir>")
        sys.exit(1)
    run_worker(sys.argv[1], sys.argv[2], "--no-inline-glb" not in sys.argv[3:])
