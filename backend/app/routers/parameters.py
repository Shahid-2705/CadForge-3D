from typing import Dict, Optional, Union
from fastapi import APIRouter
from pydantic import BaseModel

from app.cad_kernel.ast_parametizer import inject_parameters
from app.cad_kernel.sandbox_runner import execute_cad_script
from app.schemas import CompileResult, ParameterUpdateRequest

router = APIRouter(prefix="/api", tags=["parameters"])


class ParameterBatchUpdateRequest(BaseModel):
    code: str
    overrides: Optional[Dict[str, float]] = None
    parameter_name: Optional[str] = None
    new_value: Optional[float] = None


@router.post("/parameters/update", response_model=CompileResult)
async def update_parameter(req: ParameterBatchUpdateRequest) -> CompileResult:
    """
    Modifies top-level numeric parameters via Python AST mutation and re-evaluates
    geometry in <300ms without calling the LLM when feature topology is unchanged.
    """
    overrides = req.overrides or {}
    if req.parameter_name and req.new_value is not None:
        overrides[req.parameter_name] = req.new_value

    mutated_code = inject_parameters(req.code, overrides)
    result = execute_cad_script(mutated_code)
    result.code = mutated_code
    return result
