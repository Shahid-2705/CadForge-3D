import json
import logging
import time
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.config import settings

logger = logging.getLogger("cadforge.huggingface")


class HuggingFaceClient:
    """Free-only client for Hugging Face free serverless inference endpoints."""

    def __init__(self, token: Optional[str] = None, model: Optional[str] = None):
        self.token = token or settings.hf_token
        self.model = model or settings.hf_model
        self.base_url = "https://api-inference.huggingface.co/models"

    async def is_available(self) -> bool:
        """Verifies if Hugging Face token is provided and free model is available."""
        if not self.token or not self.token.strip():
            return False
        # Ensure strict free policy
        if settings.allow_paid_apis:
            logger.warning("Strict free policy violated: allow_paid_apis must be False.")
            return False

        try:
            headers = {"Authorization": f"Bearer {self.token}"}
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(f"https://huggingface.co/api/models/{self.model}", headers=headers)
                return res.status_code == 200
        except Exception:
            return False

    async def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> Tuple[str, Dict[str, Any]]:
        """Sends inference request to free Hugging Face model."""
        if not self.token:
            raise ValueError("Hugging Face inference requires a free HF_TOKEN in .env")

        target_model = model or self.model
        url = f"https://router.huggingface.co/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": target_model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }

        start_time = time.perf_counter()
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        latency_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        usage = data.get("usage", {})
        completion_tokens = usage.get("completion_tokens", 0)
        tokens_per_sec = 0.0
        if latency_ms > 0 and completion_tokens > 0:
            tokens_per_sec = round(completion_tokens / (latency_ms / 1000.0), 2)

        content = data["choices"][0]["message"]["content"]
        telemetry = {
            "backend": "huggingface",
            "model": target_model,
            "latency_ms": latency_ms,
            "tokens_per_second": tokens_per_sec,
            "gpu_accelerated": False,
        }
        return content, telemetry


hf_client = HuggingFaceClient()
