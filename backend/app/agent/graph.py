import logging
from typing import Any, Dict, List, Optional, Tuple

from app.agent.presets import PRESET_MODELS
from app.cad_kernel.feature_engine import feature_engine
from app.cad_kernel.sandbox_runner import execute_cad_script
from app.schemas import (
    ClarificationResponse,
    ClarifyQuestion,
    GenerateRequest,
    GenerateResult,
    GenerationStep,
)
from app.services.generation_service import generation_service

logger = logging.getLogger("cadforge.agent")


def synthesize_offline_parametric_model(prompt: str) -> Tuple[str, str]:
    """
    Synthesizes genuine parametric CadQuery code using the Universal Feature Engine.
    Preserves offline compatibility while generating real mechanical geometry for unseen designs.
    """
    thought, code, _ = feature_engine.synthesize(prompt)
    return thought, code


async def audit_specification(prompt: str) -> ClarificationResponse:
    """Proactively checks if critical engineering dimensions are missing."""
    from app.agents.intent_analyzer import intent_analyzer
    intent = intent_analyzer.analyze_intent(prompt)
    dims = intent.get("dimensions", {})

    if not dims:
        return ClarificationResponse(
            needs_clarification=True,
            summary=f"Design request for '{prompt}' needs critical dimensions.",
            questions=[
                ClarifyQuestion(
                    id="length",
                    question="Overall length of the part?",
                    default_value=80.0,
                    unit="mm",
                    options=["40mm", "60mm", "80mm (Standard)", "120mm"],
                ),
                ClarifyQuestion(
                    id="width",
                    question="Overall width of the part?",
                    default_value=50.0,
                    unit="mm",
                    options=["30mm", "50mm (Standard)", "80mm"],
                ),
                ClarifyQuestion(
                    id="thickness",
                    question="Plate / wall thickness?",
                    default_value=6.0,
                    unit="mm",
                    options=["3mm (Sheet)", "6mm (Standard)", "12mm (Heavy-Duty)"],
                ),
            ],
        )

    return ClarificationResponse(
        needs_clarification=False,
        questions=[],
        summary="Specification is complete.",
    )


async def execute_generation_and_repair_loop(request: GenerateRequest) -> GenerateResult:
    """Delegates to GenerationService to run the full 10-stage Agentic Pipeline."""
    return await generation_service.execute_pipeline(request)
