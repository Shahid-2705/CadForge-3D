from typing import Any, Dict, List
from fastapi import APIRouter, HTTPException
from pathlib import Path

from app.agent.presets import PRESET_MODELS
from app.schemas import (
    ClarificationResponse,
    GenerateRequest,
    GenerateResult,
    GenerationStep,
)
from app.services.generation_service import generation_service

router = APIRouter(prefix="/api", tags=["generation"])


@router.post("/generate", response_model=GenerateResult)
async def generate_model(req: GenerateRequest, include_glb_base64: bool = True) -> GenerateResult:
    """
    Translates natural language prompts to parametric B-Rep solids
    via the 10-stage Agentic Pipeline and OpenCASCADE self-repair loop.
    """
    return await generation_service.execute_pipeline(req, include_glb_base64=include_glb_base64)


@router.post("/clarify", response_model=ClarificationResponse)
async def clarify_spec(req: GenerateRequest) -> ClarificationResponse:
    """
    Audits user design prompts and returns proactive specification clarification questions.
    """
    from app.agent.graph import audit_specification
    return await audit_specification(req.prompt)


@router.get("/design/{design_id}", response_model=GenerateResult)
async def get_design(design_id: str) -> GenerateResult:
    """Retrieves generated CAD design state, feature tree, and metrics by ID."""
    if design_id not in generation_service.designs:
        raise HTTPException(status_code=404, detail=f"Design '{design_id}' not found.")
    return generation_service.designs[design_id]


@router.get("/design/{design_id}/history", response_model=List[GenerationStep])
async def get_design_history(design_id: str) -> List[GenerationStep]:
    """Retrieves generation and repair iteration history for a design."""
    if design_id not in generation_service.design_history:
        raise HTTPException(status_code=404, detail=f"History for design '{design_id}' not found.")
    return generation_service.design_history[design_id]


@router.get("/presets")
async def list_presets() -> Dict[str, Any]:
    """Returns the library of 5 offline mechanical engineering presets."""
    return PRESET_MODELS
