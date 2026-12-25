import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from app.agent.prompts import SELF_REPAIR_SYSTEM_PROMPT
from app.cad_kernel.sandbox_runner import execute_cad_script
from app.config import settings
from app.llm.model_router import model_router
from app.schemas import CompileResult, GenerationStep

logger = logging.getLogger("cadforge.agents.repair")


class RepairAgent:
    """Agent 6: Autonomous Self-Repair Agent for OpenCASCADE kernel exceptions."""

    async def repair_code(
        self,
        prompt: str,
        failed_code: str,
        compile_res: CompileResult,
        preferred_backend: Optional[str] = None,
        preferred_model: Optional[str] = None,
    ) -> Tuple[str, Optional[str]]:
        """
        Diagnoses failure, queries LLM or applies AST/geometry repair heuristics,
        and returns corrected Python script.
        """
        if (preferred_backend or settings.default_inference_backend) != "offline":
            try:
                traceback_tail = (compile_res.traceback or "")[-1500:]
                repair_prompt = (
                    f"Original Prompt: {prompt}\n\n"
                    f"Failed CadQuery Script:\n```python\n{failed_code}\n```\n\n"
                    f"OpenCASCADE / Python Exception:\n{compile_res.error_type}: {traceback_tail}\n"
                    f"Failing Line Number: {compile_res.line_number}\n\n"
                    f"Please analyze the kernel error (e.g. fillet radius too large, non-planar face selection, "
                    f"unclosed wire, or boolean intersection) and provide the corrected, valid CadQuery code."
                )
                messages = [
                    {"role": "system", "content": SELF_REPAIR_SYSTEM_PROMPT},
                    {"role": "user", "content": repair_prompt},
                ]
                raw, _ = await model_router.complete_chat(
                    messages=messages,
                    temperature=0.1,
                    max_tokens=settings.llm_max_output_tokens,
                    preferred_backend=preferred_backend,
                    preferred_model=preferred_model,
                    role="code",
                )
                from app.agents.cad_generator import cad_generator
                thought, repaired_code = cad_generator._parse_thought_and_code(raw)
                if repaired_code and "result" in repaired_code:
                    return repaired_code, thought
            except Exception as exc:
                logger.warning(f"LLM self-repair failed: {exc}. Using deterministic heuristics.")

        # Deterministic Geometry & AST Repair Heuristics
        repaired_code = failed_code
        thought = "Applied automated OpenCASCADE geometry repair heuristics."

        err_text = (compile_res.traceback or "").lower()

        # 1. Fillet or Chamfer failures (radius exceeds edge or no edges selected)
        if "fillet" in err_text or "radius" in err_text:
            repaired_code = re.sub(r"fillet_radius\s*=\s*[0-9.]+", "fillet_radius = 0.5", repaired_code)
            repaired_code = re.sub(r"\.fillet\([0-9.]+\)", ".fillet(0.5)", repaired_code)
            repaired_code = re.sub(r"\.edges\([^)]*\)\.fillet\([^)]*\)", ".faces('>Z').edges().fillet(0.5)", repaired_code)
            thought = "Reduced fillet radius to 0.5mm to avoid topological self-intersection."

        if "chamfer" in err_text:
            repaired_code = re.sub(r"\.edges\([^)]*\)\.chamfer\([^)]*\)", ".faces('>Z').edges().chamfer(0.5)", repaired_code)
            thought = "Protected chamfer call with planar face edge selection."

        # 2. Non-planar face workplane selection failure
        if "must be planar faces" in err_text or "multiple objects selected" in err_text:
            repaired_code = re.sub(r"\.faces\([^)]*\)\.workplane\(\)", '.workplane("XY")', repaired_code)
            thought = "Replaced ambiguous non-planar face selector with standardized XY workplane."

        # 3. Missing result variable assignment
        if "result" not in repaired_code:
            # Find the last assigned variable
            assigned_vars = re.findall(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*=", repaired_code, flags=re.MULTILINE)
            last_var = assigned_vars[-1] if assigned_vars else "solid"
            repaired_code += f"\nresult = {last_var}\n"
            thought = f"Assigned final object '{last_var}' to 'result'."

        # 4. Zero volume or unclosed solid
        if "volume is zero" in err_text or "invalid b-rep" in err_text:
            # Fallback to solid feature generation
            from app.cad_kernel.feature_engine import feature_engine
            _, repaired_code, _ = feature_engine.synthesize(prompt)
            thought = "Regenerated robust manifold geometry from universal feature engine."

        return repaired_code, thought


repair_agent = RepairAgent()
