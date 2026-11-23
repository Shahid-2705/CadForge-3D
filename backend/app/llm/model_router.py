import logging
from typing import Any, Dict, List, Optional, Tuple

from app.config import settings
from app.llm.gpu_manager import gpu_manager
from app.llm.huggingface_client import hf_client
from app.llm.llama_cpp_client import llama_cpp_client
from app.llm.ollama_client import ollama_client
from app.schemas import ModelInfo

logger = logging.getLogger("cadforge.model_router")


class ModelRouter:
    """Unified free-only model routing and discovery for CAD generation."""

    def __init__(self):
        self.supported_models = [
            ModelInfo(
                name="qwen2.5-coder:7b",
                backend="ollama",
                is_online=False,
                context_length=8192,
                quantization="Q4_K_M (4-bit)",
                requires_paid=False,
                is_free=True,
                description="Primary CAD coding candidate optimized for RTX 5060 8GB VRAM.",
            ),
            ModelInfo(
                name="deepseek-r1:7b",
                backend="ollama",
                is_online=False,
                context_length=4096,
                quantization="Q4_K_M (4-bit)",
                requires_paid=False,
                is_free=True,
                description="Engineering design intent reasoning model.",
            ),
            ModelInfo(
                name="cadforge-qwen2.5-coder-7b",
                backend="llama_cpp",
                is_online=False,
                context_length=4096,
                quantization="Q4_K_M (GGUF)",
                requires_paid=False,
                is_free=True,
                description="Native Windows CUDA llama-server pinned to Intel i7-14650HX P-cores.",
            ),
            ModelInfo(
                name="Qwen/Qwen2.5-Coder-7B-Instruct",
                backend="huggingface",
                is_online=False,
                context_length=8192,
                quantization="Serverless Free Tier",
                requires_paid=False,
                is_free=True,
                description="Hugging Face free serverless inference API endpoint.",
            ),
            ModelInfo(
                name="cadforge-deterministic-v2",
                backend="offline",
                is_online=True,
                context_length=16384,
                quantization="Native C++ B-Rep",
                requires_paid=False,
                is_free=True,
                description="Built-in Universal Mechanical Parametric Synthesis Engine (always available offline).",
            ),
        ]

    async def get_available_models(self) -> List[ModelInfo]:
        """Discovers currently available models across all free backends."""
        models = []
        is_ollama = await ollama_client.is_available()
        is_llama = await llama_cpp_client.is_available()
        is_hf = await hf_client.is_available()

        for m in self.supported_models:
            updated = m.model_copy()
            if m.backend == "ollama":
                updated.is_online = is_ollama
            elif m.backend == "llama_cpp":
                updated.is_online = is_llama
            elif m.backend == "huggingface":
                updated.is_online = is_hf
            elif m.backend == "offline":
                updated.is_online = True
            models.append(updated)

        return models

    async def is_any_llm_available(self) -> bool:
        """Returns True if any free LLM backend (Ollama, llama.cpp, HF) is currently reachable."""
        if await ollama_client.is_available():
            return True
        if await llama_cpp_client.is_available():
            return True
        if await hf_client.is_available():
            return True
        return False

    async def complete_chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        preferred_backend: Optional[str] = None,
        preferred_model: Optional[str] = None,
        role: str = "code",  # "code" or "reasoning"
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Routes chat completion to the best available free inference engine.
        Priority:
        1. Preferred backend if specified and online
        2. Ollama with NVIDIA RTX 5060 CUDA
        3. llama.cpp with CUDA and Intel P-core affinity
        4. Hugging Face free tier
        """
        # Strict free check
        if settings.allow_paid_apis:
            raise PermissionError("Paid API access is strictly disabled by CadForge-3D policy.")

        # 1. Try preferred backend
        if preferred_backend == "ollama" and await ollama_client.is_available():
            try:
                return await ollama_client.complete(
                    messages,
                    model=preferred_model or settings.ollama_model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as e:
                logger.warning(f"Preferred Ollama failed: {e}")

        elif preferred_backend == "llama_cpp" and await llama_cpp_client.is_available():
            try:
                return await llama_cpp_client.complete(
                    messages,
                    model=preferred_model or settings.llm_model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as e:
                logger.warning(f"Preferred llama.cpp failed: {e}")

        elif preferred_backend == "huggingface" and await hf_client.is_available():
            try:
                return await hf_client.complete(
                    messages,
                    model=preferred_model or settings.hf_model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as e:
                logger.warning(f"Preferred Hugging Face failed: {e}")

        # 2. Priority check: Ollama on RTX 5060
        if await ollama_client.is_available():
            try:
                model_to_use = (
                    settings.ollama_reasoning_model if role == "reasoning" else settings.ollama_model
                )
                return await ollama_client.complete(
                    messages,
                    model=model_to_use,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as e:
                logger.warning(f"Ollama inference error: {e}")

        # 3. Priority check: llama-server.exe
        if await llama_cpp_client.is_available():
            try:
                return await llama_cpp_client.complete(
                    messages,
                    model=settings.llm_model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as e:
                logger.warning(f"llama-server inference error: {e}")

        # 4. Priority check: Hugging Face free tier
        if await hf_client.is_available():
            try:
                model_to_use = (
                    settings.hf_reasoning_model if role == "reasoning" else settings.hf_model
                )
                return await hf_client.complete(
                    messages,
                    model=model_to_use,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as e:
                logger.warning(f"Hugging Face free inference error: {e}")

        raise RuntimeError("No free LLM inference backend is currently active. Operating in deterministic mechanical synthesis mode.")


model_router = ModelRouter()
