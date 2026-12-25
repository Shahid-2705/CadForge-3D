import time
from fastapi import APIRouter, HTTPException
from app.cad_kernel.ast_parametizer import inject_parameters
from app.cad_kernel.sandbox_runner import execute_cad_script
from app.schemas import CompileRequest, CompileResult

router = APIRouter(prefix="/api", tags=["compilation"])


@router.post("/compile", response_model=CompileResult)
def compile_cad_code(req: CompileRequest, include_glb_base64: bool = True) -> CompileResult:
    """
    Re-compiles CadQuery Python code or applies dynamic parametric slider overrides
    in under 300ms using the isolated native Windows kernel sandbox.
    """
    code_to_run = req.code

    # Apply parameter overrides if supplied via AST mutator
    if req.overrides:
        code_to_run = inject_parameters(code_to_run, req.overrides)

    result = execute_cad_script(code_to_run, include_glb_base64=include_glb_base64)
    # Ensure code returned contains any AST mutations applied
    result.code = code_to_run
    return result
