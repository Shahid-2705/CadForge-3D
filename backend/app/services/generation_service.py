import ast
import logging
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from starlette.concurrency import run_in_threadpool

from app.agents import (
    cad_generator,
    engineering_validator,
    feature_planner,
    intent_analyzer,
    repair_agent,
    specification_agent,
)
from app.cad_kernel.sandbox_runner import execute_cad_script
from app.config import settings
from app.schemas import (
    CompileResult,
    DesignSpecification,
    FeaturePlan,
    GenerateRequest,
    GenerateResult,
    GenerationStep,
    ValidationReport,
)

logger = logging.getLogger("cadforge.generation_service")


class GenerationService:
    """Orchestrates the complete 10-stage Agentic CAD Generation Pipeline."""

    def __init__(self):
        # In-memory design storage for /api/design/{design_id}
        self.designs: Dict[str, GenerateResult] = {}
        self.design_history: Dict[str, List[GenerationStep]] = {}

    def _static_ast_security_check(self, code: str) -> Tuple[bool, Optional[str]]:
        """Static AST security audit before executing in isolated subprocess."""
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return False, f"SyntaxError in generated CadQuery code: {e}"

        forbidden_modules = {"subprocess", "socket", "http", "urllib", "shutil", "ctypes"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_mod = alias.name.split(".")[0]
                    if root_mod in forbidden_modules:
                        return False, f"Security Violation: Forbidden module '{root_mod}' imported."
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root_mod = node.module.split(".")[0]
                    if root_mod in forbidden_modules:
                        return False, f"Security Violation: Forbidden module '{root_mod}' imported."
            elif isinstance(node, ast.Call):
                # Detect eval() or exec() calls inside user code
                if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec", "compile", "__import__"}:
                    return False, f"Security Violation: Dangerous call '{node.func.id}()' is prohibited."

        return True, None

    async def execute_pipeline(self, request: GenerateRequest, *, include_glb_base64: bool = True) -> GenerateResult:
        """Executes the full agentic CAD generation and self-repair pipeline."""
        start_time = time.perf_counter()
        design_id = f"des_{uuid.uuid4().hex[:10]}"
        history: List[GenerationStep] = []

        prompt = request.prompt.strip()

        # Incorporate clarification answers if provided
        augmented_prompt = prompt
        if request.clarification_answers:
            details = ", ".join(f"{k}: {v}" for k, v in request.clarification_answers.items())
            augmented_prompt += f" (Engineering parameters: {details})"

        # Stage 1: Design Intent Analysis
        # Stage 2: Engineering Specification Generation
        spec = specification_agent.generate_specification(augmented_prompt, request.clarification_answers)

        # Stage 3: Engineering Specification Validation
        spec_valid, spec_warnings = engineering_validator.validate_specification(spec)
        if not spec_valid:
            logger.warning(f"Specification validation warnings: {spec_warnings}")

        # Stage 4: Parametric Feature Planning
        plan = feature_planner.plan_features(augmented_prompt, spec)

        # Stage 5: CADQuery Code Generation
        thought, code, telemetry = await cad_generator.generate_code(
            augmented_prompt,
            spec,
            plan,
            preferred_backend=request.preferred_backend,
            preferred_model=request.preferred_model,
        )

        # Stage 6: Python AST Security & Syntax Validation
        is_safe, sec_error = self._static_ast_security_check(code)
        if not is_safe:
            # Fall back to sanitized universal feature engine
            from app.cad_kernel.feature_engine import feature_engine
            thought, code, plan = feature_engine.synthesize(augmented_prompt, spec)

        # Stage 7: Isolated Subprocess Execution
        compile_res = await run_in_threadpool(execute_cad_script, code, include_glb_base64=include_glb_base64)
        history.append(
            GenerationStep(
                turn=1,
                action="Initial Feature Synthesis",
                code=code,
                success=compile_res.success,
                error=compile_res.traceback if not compile_res.success else None,
                execution_ms=compile_res.execution_ms,
            )
        )

        # Stage 8 & 9: OpenCASCADE Geometry Validation & Autonomous Self-Repair Loop
        attempts = 1
        current_code = code

        while not compile_res.success and attempts <= settings.max_repair_retries:
            repair_code, repair_thought = await repair_agent.repair_code(
                prompt=augmented_prompt,
                failed_code=current_code,
                compile_res=compile_res,
                preferred_backend=(
                    "offline" if telemetry.get("backend") == "offline_universal_engine"
                    else request.preferred_backend
                ),
                preferred_model=request.preferred_model,
            )
            if repair_code == current_code:
                break
            attempts += 1
            current_code = repair_code
            if repair_thought:
                thought = (thought or "") + f"\n[Repair Turn {attempts}]: {repair_thought}"

            compile_res = await run_in_threadpool(
                execute_cad_script, current_code, include_glb_base64=include_glb_base64
            )
            history.append(
                GenerationStep(
                    turn=attempts,
                    action=f"Self-Repair Attempt {attempts - 1}",
                    code=current_code,
                    success=compile_res.success,
                    error=compile_res.traceback if not compile_res.success else None,
                    execution_ms=compile_res.execution_ms,
                )
            )

        total_execution_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        result = GenerateResult(
            design_id=design_id,
            success=compile_res.success,
            prompt=request.prompt,
            thought=thought,
            specification=spec,
            feature_plan=plan,
            feature_tree=plan.features,
            code=current_code,
            parameters=compile_res.parameters,
            metrics=compile_res.metrics,
            validation=compile_res.validation,
            step_url=compile_res.step_url,
            stl_url=compile_res.stl_url,
            glb_url=compile_res.glb_url,
            glb_base64=compile_res.glb_base64,
            dxf_3d_url=compile_res.dxf_3d_url,
            dwg_3d_url=compile_res.dwg_3d_url,
            dwg_3d_status=compile_res.dwg_3d_status,
            dxf_2d_url=compile_res.dxf_2d_url,
            dwg_2d_url=compile_res.dwg_2d_url,
            dwg_2d_status=compile_res.dwg_2d_status,
            dwg_url=compile_res.dwg_url,
            dxf_url=compile_res.dxf_url,
            dwg_status=compile_res.dwg_status,
            py_url=compile_res.py_url,
            attempts=attempts,
            history=history,
            error_type=compile_res.error_type,
            traceback=compile_res.traceback,
            execution_ms=total_execution_ms,
            inference_backend=telemetry.get("backend"),
            inference_latency_ms=telemetry.get("latency_ms"),
            tokens_per_second=telemetry.get("tokens_per_second"),
        )

        # Store design in history
        self.designs[design_id] = result
        self.design_history[design_id] = history

        return result


generation_service = GenerationService()
