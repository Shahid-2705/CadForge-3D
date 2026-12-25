from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool
from typing import Optional

from app.agents.repair_agent import repair_agent
from app.cad_kernel.sandbox_runner import execute_cad_script
from app.schemas import CompileRequest, CompileResult, RepairRequest, ValidationReport

router = APIRouter(prefix="/api", tags=["validation_and_repair"])


class ValidationRequest(BaseModel):
    code: str


@router.post("/validate", response_model=CompileResult)
def validate_cad_code(req: ValidationRequest) -> CompileResult:
    """
    Executes Python script in isolated sandbox and performs real OpenCASCADE
    topological B-Rep validation (BRepCheck_Analyzer, BRepGProp, TopExp_Explorer).
    """
    res = execute_cad_script(req.code)
    return res


@router.post("/repair", response_model=CompileResult)
async def repair_cad_code(req: RepairRequest) -> CompileResult:
    """
    Invokes the autonomous self-repair agent to diagnose and fix failing CadQuery code.
    """
    # Create mock initial compile result with error info
    initial_res = CompileResult(
        success=False,
        code=req.failed_code,
        error_type=req.error_type or "ExecutionError",
        traceback=req.error_traceback,
        line_number=req.line_number,
    )

    repaired_code, _ = await repair_agent.repair_code(
        prompt=req.original_prompt,
        failed_code=req.failed_code,
        compile_res=initial_res,
    )

    # Re-execute in sandbox
    result = await run_in_threadpool(execute_cad_script, repaired_code)
    return result
