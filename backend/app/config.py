import os
from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application runtime settings for Windows native CAD studio."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Server configuration
    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = True

    # Windows paths
    project_root: Path = Path(__file__).resolve().parent.parent.parent
    backend_root: Path = Path(__file__).resolve().parent.parent
    output_dir: Path = project_root / "generated_models"
    uploads_dir: Path = project_root / "generated_models" / "uploads"

    # Execution sandbox settings
    kernel_timeout_seconds: int = 60
    max_repair_retries: int = 3

    # LLM Inference settings - Strict Free Policy
    allow_paid_apis: bool = False
    default_inference_backend: str = "ollama"  # ollama, llama_cpp, huggingface, transformers

    # Ollama settings
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5-coder:3b"
    ollama_reasoning_model: str = "qwen2.5-coder:3b"
    ollama_gpu_layers: int = Field(0, ge=0)
    ollama_cpu_threads: int = Field(default_factory=lambda: min(8, max(1, (os.cpu_count() or 2) // 2)), ge=1)
    ollama_keep_alive: str = "5m"

    # llama.cpp settings
    llama_server_url: str = "http://127.0.0.1:8080"
    llm_api_base: str = "http://127.0.0.1:8080/v1"
    llm_api_key: str = "local"
    llm_model: str = "cadforge-qwen2.5-coder-7b"
    llm_temperature: float = 0.2
    llm_timeout_seconds: float = 240.0
    llm_max_output_tokens: int = Field(1536, ge=256)

    # Hugging Face Free-Tier inference settings
    hf_token: Optional[str] = None
    hf_model: str = "Qwen/Qwen2.5-Coder-7B-Instruct"
    hf_reasoning_model: str = "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B"

    # Hardware & VRAM constraints (RTX 5060 8GB GDDR7 & i7-14650HX)
    target_gpu_vram_gb: float = 8.0
    reserved_vram_gb: float = 1.5  # Reserved for Windows OS DWM & desktop
    max_context_length: int = 4096
    llama_affinity_mask: str = "0x5555"  # P-core affinity mask
    p_core_threads: int = 8
    total_threads: int = 24


settings = Settings()
settings.output_dir.mkdir(parents=True, exist_ok=True)
settings.uploads_dir.mkdir(parents=True, exist_ok=True)
