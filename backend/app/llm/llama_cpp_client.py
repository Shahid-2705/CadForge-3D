import logging
import time
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.config import settings

logger = logging.getLogger("cadforge.llama_cpp")


class LlamaCppClient:
    """Client for local llama-server."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
    ):
        self.base_url = (base_url or settings.llm_api_base).rstrip("/")
        self.model = model or settings.llm_model
        self.api_key = api_key or settings.llm_api_key

    async def is_available(self) -> bool:
        """Checks if llama-server.exe endpoint is alive."""
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                res = await client.get(f"{self.base_url}/models")
                return res.status_code == 200
        except Exception:
            return False

    async def list_models(self) -> List[Dict[str, Any]]:
        """Lists models reported by llama-server."""
        try:
            async with httpx.AsyncClient(timeout=2.0, headers={"Authorization": f"Bearer {self.api_key}"}) as client:
                res = await client.get(f"{self.base_url}/models")
                if res.status_code == 200:
                    data = res.json()
                    return data.get("data", [])
        except Exception as exc:
            logger.debug(f"llama-server list_models: {exc}")
        return []

    async def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> Tuple[str, Dict[str, Any]]:
        """Sends a chat completion request to llama-server."""
        target_model = model or self.model
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }

        start_time = time.perf_counter()
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()

        latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        usage = data.get("usage", {})
        completion_tokens = usage.get("completion_tokens", 0)
        tokens_per_sec = data.get("timings", {}).get("predicted_per_second", 0.0)
        if not tokens_per_sec and latency_ms > 0 and completion_tokens > 0:
            tokens_per_sec = round(completion_tokens / (latency_ms / 1000.0), 2)

        content = data["choices"][0]["message"]["content"]
        telemetry = {
            "backend": "llama_cpp",
            "model": target_model,
            "latency_ms": latency_ms,
            "tokens_per_second": tokens_per_sec,
        }
        return content, telemetry


llama_cpp_client = LlamaCppClient()
