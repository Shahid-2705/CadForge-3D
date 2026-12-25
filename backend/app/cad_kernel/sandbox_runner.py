import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from threading import Lock
from typing import Dict, Optional, Union

from app.config import settings
from app.schemas import BoundingBox, CADMetrics, CompileResult, ParameterSlider, ValidationReport


CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
_worker_lock = Lock()


def _cleanup_old_runs(base_dir: Path, max_keep: int = 25) -> None:
    """Retains the most recent runs and purges older ones to avoid disk clutter."""
    try:
        run_dirs = [
            d for d in base_dir.iterdir()
            if d.is_dir() and d.name.startswith("run_")
        ]
        if len(run_dirs) > max_keep:
            import shutil
            run_dirs.sort(key=lambda d: d.stat().st_mtime)
            for d in run_dirs[: len(run_dirs) - max_keep]:
                shutil.rmtree(d, ignore_errors=True)
    except Exception:
        pass


def execute_cad_script(
    code: str,
    output_dir: Optional[Union[str, Path]] = None,
    timeout: Optional[int] = None,
    *,
    include_glb_base64: bool = True,
) -> CompileResult:
    """Serialize CAD workers, which share export aliases and run retention."""
    with _worker_lock:
        return _execute_cad_script(code, output_dir, timeout, include_glb_base64)


def _execute_cad_script(
    code: str,
    output_dir: Optional[Union[str, Path]],
    timeout: Optional[int],
    include_glb_base64: bool,
) -> CompileResult:
    """
    Executes a CadQuery Python script in an isolated Windows subprocess sandbox.
    Returns a validated CompileResult with 3D model paths, telemetry metrics, and sliders.
    """
    exec_timeout = timeout or settings.kernel_timeout_seconds
    start_time = time.perf_counter()

    if output_dir:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        import uuid
        _cleanup_old_runs(settings.output_dir, max_keep=25)
        out_path = settings.output_dir / f"run_{uuid.uuid4().hex[:8]}"
        out_path.mkdir(parents=True, exist_ok=True)

    script_path = out_path / "script.py"
    script_path.write_text(code, encoding="utf-8")

    # Command to execute worker
    cmd = [
        sys.executable,
        "-m",
        "app.cad_kernel.worker",
        str(script_path),
        str(out_path),
    ]
    if not include_glb_base64:
        cmd.append("--no-inline-glb")

    backend_dir = str(settings.backend_root)
    env = os.environ.copy()
    env["PYTHONPATH"] = backend_dir + (os.pathsep + env.get("PYTHONPATH", "") if "PYTHONPATH" in env else "")

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=exec_timeout,
            cwd=backend_dir,
            env=env,
            creationflags=CREATE_NO_WINDOW,
        )

        stdout = proc.stdout
        stderr = proc.stderr
        execution_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        # Parse worker JSON output
        if "===CADFORGE_RESULT_BEGIN===" in stdout and "===CADFORGE_RESULT_END===" in stdout:
            part = stdout.split("===CADFORGE_RESULT_BEGIN===")[1].split("===CADFORGE_RESULT_END===")[0].strip()
            data = json.loads(part)

            if data.get("success"):
                raw_metrics = data.get("metrics", {})
                bbox_data = raw_metrics.get("bounding_box", {})
                raw_val = data.get("validation", {})
                validation_rep = ValidationReport(**raw_val) if raw_val else None

                metrics = CADMetrics(
                    bounding_box=BoundingBox(**bbox_data),
                    volume_cm3=raw_metrics.get("volume_cm3", 0.0),
                    volume_mm3=raw_metrics.get("volume_mm3", 0.0),
                    surface_area_mm2=raw_metrics.get("surface_area_mm2", 0.0),
                    is_watertight=raw_metrics.get("is_watertight", False),
                    face_count=raw_metrics.get("face_count", 0),
                    edge_count=raw_metrics.get("edge_count", 0),
                    vertex_count=raw_val.get("vertex_count", 0) if raw_val else 0,
                    solid_count=raw_val.get("solid_count", 1) if raw_val else 1,
                )
                params = [ParameterSlider(**p) for p in data.get("parameters", [])]
                files = data.get("files", {})

                from app.schemas import FeatureItem
                f_tree = [FeatureItem(**f) for f in data.get("feature_tree", [])]

                return CompileResult(
                    success=True,
                    code=code,
                    parameters=params,
                    metrics=metrics,
                    validation=validation_rep,
                    feature_tree=f_tree,
                    step_url=files.get("step_path"),
                    stl_url=files.get("stl_path"),
                    glb_url=files.get("glb_path"),
                    glb_base64=files.get("glb_base64"),
                    dxf_3d_url=files.get("dxf_3d_path"),
                    dwg_3d_url=files.get("dwg_3d_path"),
                    dwg_3d_status=files.get("dwg_3d_status"),
                    dxf_2d_url=files.get("dxf_2d_path"),
                    dwg_2d_url=files.get("dwg_2d_path"),
                    dwg_2d_status=files.get("dwg_2d_status"),
                    dwg_url=files.get("dwg_path"),
                    dxf_url=files.get("dxf_path"),
                    dwg_status=files.get("dwg_status"),
                    py_url=files.get("py_path"),
                    execution_ms=data.get("execution_ms", execution_ms),
                )
            else:
                return CompileResult(
                    success=False,
                    code=code,
                    error_type=data.get("error_type", "ExecutionError"),
                    traceback=data.get("traceback") or stderr,
                    line_number=data.get("line_number"),
                    execution_ms=data.get("execution_ms", execution_ms),
                )

        # In case the worker crashed without printing markers
        return CompileResult(
            success=False,
            code=code,
            error_type="WorkerCrashError",
            traceback=f"Process exited with code {proc.returncode}.\nSTDOUT: {stdout}\nSTDERR: {stderr}",
            execution_ms=execution_ms,
        )

    except subprocess.TimeoutExpired:
        execution_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return CompileResult(
            success=False,
            code=code,
            error_type="TimeoutExpired",
            traceback=f"CadQuery kernel execution timed out after {exec_timeout} seconds (infinite loop or complex B-Rep booleans).",
            execution_ms=execution_ms,
        )
    except Exception as exc:
        execution_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return CompileResult(
            success=False,
            code=code,
            error_type=type(exc).__name__,
            traceback=str(exc),
            execution_ms=execution_ms,
        )
