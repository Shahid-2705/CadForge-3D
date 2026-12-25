import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from app.agent.prompts import COT_GENERATOR_SYSTEM_PROMPT
from app.cad_kernel.feature_engine import feature_engine
from app.config import settings
from app.llm.model_router import model_router
from app.schemas import DesignSpecification, FeaturePlan

logger = logging.getLogger("cadforge.agents.generator")


class CadGenerator:
    """Agent 5: CADQuery Code Generator."""

    async def generate_code(
        self,
        prompt: str,
        spec: DesignSpecification,
        plan: FeaturePlan,
        preferred_backend: Optional[str] = None,
        preferred_model: Optional[str] = None,
    ) -> Tuple[Optional[str], str, Dict[str, Any]]:
        """
        Generates production-grade, executable Python CadQuery code.
        Uses online LLM if available, falling back seamlessly to UniversalFeatureEngine.
        """
        if (preferred_backend or settings.default_inference_backend) != "offline":
            try:
                dimensions = ", ".join(f"{name}={value:g}" for name, value in spec.dimensions.items())
                operations = ", ".join(dict.fromkeys(feature.type for feature in plan.features))
                user_msg = (
                    f"Design: {prompt}\n"
                    f"Dimension hints ({spec.units}): {dimensions}\n"
                    f"Suggested operations: {operations}"
                )
                messages = [
                    {"role": "system", "content": COT_GENERATOR_SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                ]

                raw_response, telemetry = await model_router.complete_chat(
                    messages=messages,
                    temperature=0.2,
                    max_tokens=settings.llm_max_output_tokens,
                    preferred_backend=preferred_backend,
                    preferred_model=preferred_model,
                    role="code",
                )
                thought, code = self._parse_thought_and_code(raw_response)
                if code and "cadquery" in code and "result" in code:
                    return thought, code, telemetry
            except Exception as exc:
                logger.warning(f"Online LLM code generation failed: {exc}. Using feature engine fallback.")

        # Offline Universal Parametric Synthesis Engine
        started = time.perf_counter()
        thought, code, _ = feature_engine.synthesize(prompt, spec)
        telemetry = {
            "backend": "offline_universal_engine",
            "model": "cadforge-parametric-kernel-v2",
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        }
        return thought, code, telemetry

    def _parse_thought_and_code(self, raw_output: str) -> Tuple[Optional[str], str]:
        """Extracts thinking process and executable Python CadQuery code from model output."""
        thought = None
        code = ""

        # Extract <think> ... </think>
        if "<think>" in raw_output and "</think>" in raw_output:
            parts = raw_output.split("<think>", 1)[1].split("</think>", 1)
            thought = parts[0].strip()
            remaining = parts[1]
        else:
            remaining = raw_output

        # Extract code block
        if "<code>" in remaining and "</code>" in remaining:
            code = remaining.split("<code>", 1)[1].split("</code>", 1)[0].strip()
        elif "```python" in remaining:
            code = remaining.split("```python", 1)[1].split("```", 1)[0].strip()
        elif "```" in remaining:
            code = remaining.split("```", 1)[1].split("```", 1)[0].strip()
        else:
            code = remaining.strip()

        # Clean markdown artifacts if any
        if code.startswith("python\n"):
            code = code[7:]

        return thought, code


cad_generator = CadGenerator()
