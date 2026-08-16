"""
llm_client.py — Ollama/Gemma client wrapper with retry, timeout, and GPU offloading.
"""
import time
from typing import Generator
from backend.core.config import settings
from backend.core.logger import get_logger

log = get_logger(__name__)
_MAX_RETRIES = 3


class LLMClient:
    def __init__(self) -> None:
        try:
            import ollama as _ollama
            self._ollama = _ollama
        except ImportError:
            raise ImportError("pip install ollama")
        self._model = settings.ollama_model
        log.info("LLMClient ready: model=%s url=%s", self._model, settings.ollama_base_url)

    def generate(self, system_prompt: str, user_prompt: str, temperature: float | None = None) -> str:
        temp = temperature if temperature is not None else settings.llm_temperature
        model = settings.ollama_model
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        opts = {
            "temperature": temp,
            "num_predict": 1000,       # Cap output tokens to prevent runaway generation
            "num_ctx": 4096,           # Smaller context window = faster prompt eval
            "num_gpu": 99,             # Offload ALL possible layers to GPU
            "num_thread": 8,           # Use multiple CPU threads for any CPU-bound layers
        }
        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                response = self._ollama.chat(
                    model=model,
                    messages=messages,
                    format="json",
                    options=opts,
                )
                content = response.get("message", {}).get("content", "")
                if content and content.strip():
                    return content

                log.warning("Ollama returned empty content with format='json' (attempt %d). Retrying without format constraint...", attempt)
                response_raw = self._ollama.chat(
                    model=model,
                    messages=messages,
                    options=opts,
                )
                content_raw = response_raw.get("message", {}).get("content", "")
                if content_raw and content_raw.strip():
                    return content_raw
            except Exception as exc:
                log.warning("LLM attempt %d/%d failed with model %s: %s", attempt, _MAX_RETRIES, model, exc)
                if attempt < _MAX_RETRIES:
                    time.sleep(2 ** attempt)
                else:
                    raise ConnectionError(f"Ollama unreachable after {_MAX_RETRIES} attempts: {exc}") from exc
        return ""

    def stream(self, system_prompt: str, user_prompt: str) -> Generator[str, None, None]:
        model = settings.ollama_model
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        opts = {"num_gpu": 99, "num_ctx": 4096, "num_thread": 8}
        for chunk in self._ollama.chat(model=model, messages=messages, stream=True, options=opts):
            yield chunk["message"]["content"]

    def is_available(self) -> bool:
        try:
            self._ollama.list()
            return True
        except Exception:
            return False


_client: LLMClient | None = None

def get_llm_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
