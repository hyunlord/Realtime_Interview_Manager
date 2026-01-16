"""Application configuration management."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="INTERVIEW_",
    )

    # Server settings
    host: str = "127.0.0.1"
    port: int = 8765
    debug: bool = False

    # Audio settings
    sample_rate: int = 16000
    channels: int = 1
    chunk_duration_ms: int = 1000
    vad_threshold: float = 0.5

    # Whisper settings
    whisper_model: Literal["tiny", "base", "small", "medium", "large-v3"] = "base"
    whisper_device: Literal["auto", "cpu", "cuda", "mps"] = "auto"
    whisper_compute_type: Literal["auto", "int8", "float16", "float32"] = "auto"
    whisper_language: str | None = None  # None for auto-detect

    # LLM settings
    llm_backend: Literal["ollama", "claude", "openai"] = "ollama"
    ollama_model: str = "llama3.2"
    ollama_base_url: str = "http://localhost:11434"
    claude_api_key: str | None = None
    claude_model: str = "claude-sonnet-4-20250514"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o"

    # Context settings
    max_context_turns: int = 10
    context_summary_threshold: int = 5

    # Paths
    models_dir: Path = Field(default_factory=lambda: Path.home() / ".interview-assistant/models")
    data_dir: Path = Field(default_factory=lambda: Path.home() / ".interview-assistant/data")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
