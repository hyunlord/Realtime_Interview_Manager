"""Ollama LLM backend implementation."""

import asyncio
from typing import AsyncIterator

import structlog

from interview_assistant.core.config import settings
from interview_assistant.llm.backends.base import LLMBackendBase, LLMResponse

logger = structlog.get_logger()


class OllamaBackend(LLMBackendBase):
    """LLM backend using local Ollama server."""

    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
    ):
        self.model = model or settings.ollama_model
        self.base_url = base_url or settings.ollama_base_url
        self._client = None

    def _get_client(self):
        """Get or create Ollama client."""
        if self._client is None:
            import ollama

            self._client = ollama.AsyncClient(host=self.base_url)
        return self._client

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        """Generate a response using Ollama."""
        client = self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = await client.chat(
                model=self.model,
                messages=messages,
                options={
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            )

            return LLMResponse(
                content=response["message"]["content"],
                model=self.model,
                finish_reason="stop",
                usage={
                    "prompt_tokens": response.get("prompt_eval_count", 0),
                    "completion_tokens": response.get("eval_count", 0),
                },
            )

        except Exception as e:
            logger.error("ollama_generation_error", error=str(e))
            raise

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> AsyncIterator[str]:
        """Generate a streaming response using Ollama."""
        client = self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            stream = await client.chat(
                model=self.model,
                messages=messages,
                options={
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
                stream=True,
            )

            async for chunk in stream:
                if chunk.get("message", {}).get("content"):
                    yield chunk["message"]["content"]

        except Exception as e:
            logger.error("ollama_stream_error", error=str(e))
            raise

    async def is_available(self) -> bool:
        """Check if Ollama server is available."""
        try:
            import ollama

            client = ollama.AsyncClient(host=self.base_url)
            await client.list()
            return True
        except Exception as e:
            logger.debug("ollama_not_available", error=str(e))
            return False
