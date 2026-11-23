from typing import List
from fastapi import APIRouter

from app.llm.gpu_manager import gpu_manager
from app.llm.model_router import model_router
from app.schemas import HardwareStatus, ModelInfo

router = APIRouter(prefix="/api", tags=["models_and_hardware"])


@router.get("/models", response_model=List[ModelInfo])
async def list_available_models():
    """Returns dynamically discovered free models and local inference backends."""
    return await model_router.get_available_models()


@router.get("/hardware", response_model=HardwareStatus)
async def get_hardware_status():
    """Returns real-time telemetry from NVIDIA RTX 5060 and Intel i7-14650HX."""
    return gpu_manager.get_hardware_telemetry()
