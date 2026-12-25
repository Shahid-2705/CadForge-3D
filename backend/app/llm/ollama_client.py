import logging
import time
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.config import settings

logger = logging.getLogger("cadforge.ollama")


class OllamaClient:
    """Local Ollama inference with a configurable CPU budget."""

    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model

    async def is_available(self) -> bool:
        """Checks if local Ollama daemon is active and reachable."""
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                return res.status_code == 200
        except Exception:
            return False

    async def list_models(self) -> List[Dict[str, Any]]:
        """Lists locally pulled models in Ollama."""
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                if res.status_code == 200:
                    data = res.json()
                    return data.get("models", [])
        except Exception as exc:
            logger.debug(f"Ollama list_models: {exc}")
        return []

    async def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Sends a chat completion request to local Ollama.
        Returns response text and inference telemetry (latency_ms, tokens_per_second).
        """
        target_model = model or self.model
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": False,
            "keep_alive": settings.ollama_keep_alive,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "num_gpu": settings.ollama_gpu_layers,
                "num_ctx": settings.max_context_length,
                "num_thread": settings.ollama_cpu_threads,
            },
        }

        start_time = time.perf_counter()
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

        latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        eval_count = data.get("eval_count", 0)
        eval_duration_ns = data.get("eval_duration", 0)
        tokens_per_sec = 0.0
        if eval_duration_ns > 0:
            tokens_per_sec = round(eval_count / (eval_duration_ns / 1e9), 2)
        elif latency_ms > 0 and eval_count > 0:
            tokens_per_sec = round(eval_count / (latency_ms / 1000.0), 2)

        content = data.get("message", {}).get("content", "")
        telemetry = {
            "backend": "ollama",
            "model": target_model,
            "latency_ms": latency_ms,
            "tokens_per_second": tokens_per_sec,
            "gpu_accelerated": settings.ollama_gpu_layers > 0,
        }
        return content, telemetry


ollama_client = OllamaClient()
