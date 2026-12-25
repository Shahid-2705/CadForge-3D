import asyncio
import logging
from typing import Any, Dict, List, Optional, Tuple

from app.config import settings
from app.llm.huggingface_client import hf_client
from app.llm.llama_cpp_client import llama_cpp_client
from app.llm.ollama_client import ollama_client
from app.schemas import ModelInfo

logger = logging.getLogger("cadforge.model_router")


class ModelRouter:
    """Discover installed models and route requests through free backends."""

    async def _models_for(self, backend: str) -> List[ModelInfo]:
        context = settings.max_context_length
        if backend == "ollama":
            installed = await ollama_client.list_models()
            device = "CPU" if settings.ollama_gpu_layers == 0 else "GPU offload"
            return [
                ModelInfo(
                    name=name,
                    backend=backend,
                    is_online=True,
                    context_length=context,
                    quantization=(item.get("details") or {}).get("quantization_level"),
                    description=f"Local Ollama · {device}",
                )
                for item in installed
                if (name := item.get("name") or item.get("model"))
                and not (item.get("remote_host") or item.get("remote_model") or name.endswith(("-cloud", ":cloud")))
            ]
        if backend == "llama_cpp":
            return [
                ModelInfo(
                    name=item["id"],
                    backend=backend,
                    is_online=True,
                    context_length=context,
                    description="Local llama.cpp GGUF",
                )
                for item in await llama_cpp_client.list_models()
                if item.get("id")
            ]
        if backend == "huggingface" and await hf_client.is_available():
            return [
                ModelInfo(
                    name=name,
                    backend=backend,
                    is_online=True,
                    context_length=context,
                    description="Hugging Face free tier",
                )
                for name in dict.fromkeys((settings.hf_model, settings.hf_reasoning_model))
            ]
        return []

    async def get_available_models(self) -> List[ModelInfo]:
        groups = await asyncio.gather(
            *(self._models_for(backend) for backend in ("ollama", "llama_cpp", "huggingface"))
        )
        available = {(model.backend, model.name): model for group in groups for model in group}
        catalog = {
            "ollama": (settings.ollama_model, settings.ollama_reasoning_model, "qwen2.5-coder:7b", "deepseek-r1:7b"),
            "llama_cpp": (settings.llm_model,),
            "huggingface": (settings.hf_model,),
        }
        for backend, names in catalog.items():
            for name in dict.fromkeys(names):
                if (backend, name) not in available:
                    available[backend, name] = ModelInfo(
                        name=name,
                        backend=backend,
                        is_online=False,
                        context_length=settings.max_context_length,
                        quantization=None,
                        description="Configured model is unavailable.",
                    )
        return list(available.values()) + [
            ModelInfo(
                name="cadforge-deterministic-v2",
                backend="offline",
                is_online=True,
                context_length=0,
                quantization=None,
                description="Built-in parametric synthesis",
            )
        ]

    async def complete_chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        preferred_backend: Optional[str] = None,
        preferred_model: Optional[str] = None,
        role: str = "code",
    ) -> Tuple[str, Dict[str, Any]]:
        if settings.allow_paid_apis:
            raise PermissionError("Paid API access is strictly disabled by CadForge-3D policy.")

        clients = {"ollama": ollama_client, "llama_cpp": llama_cpp_client, "huggingface": hf_client}
        first = preferred_backend or settings.default_inference_backend
        if first == "offline":
            raise RuntimeError("Offline synthesis is selected.")

        defaults = {
            "ollama": settings.ollama_reasoning_model if role == "reasoning" else settings.ollama_model,
            "llama_cpp": settings.llm_model,
            "huggingface": settings.hf_reasoning_model if role == "reasoning" else settings.hf_model,
        }

        for backend in dict.fromkeys((first, *clients)):
            if backend not in clients:
                continue
            models = await self._models_for(backend)
            online = {model.name for model in models}
            candidates = [preferred_model if preferred_backend == backend else None, defaults[backend]]
            if backend == "ollama":
                candidates.extend(("qwen2.5-coder:7b", "qwen2.5:7b-instruct"))
            elif backend == "llama_cpp" and models:
                candidates.append(models[0].name)

            model = next((name for name in candidates if name in online), None)
            if model:
                try:
                    return await clients[backend].complete(
                        messages, model=model, temperature=temperature, max_tokens=max_tokens
                    )
                except Exception as exc:
                    logger.warning("%s inference failed: %s", backend, exc)

        raise RuntimeError("No available inference backend completed the request.")


model_router = ModelRouter()
