"""
llm_client.py — Ollama/Gemma client wrapper with retry and timeout.
"""
import time
from typing import Generator
from backend.config import settings
from backend.logger import get_logger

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
        opts: dict = {"temperature": temp}
        if "gemma4" in model.lower() or "7b" in model.lower() or "8b" in model.lower():
            opts["num_gpu"] = 0

        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                response = self._ollama.chat(
                    model=model,
                    messages=messages,
                    format="json",
                    options={"num_gpu": 0},
                )
                return response["message"]["content"]
            except Exception as exc:
                log.warning("LLM attempt %d/%d failed with model %s: %s", attempt, _MAX_RETRIES, model, exc)
                opts["num_gpu"] = 0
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
        opts: dict = {}
        if "gemma4" in model.lower():
            opts["num_gpu"] = 0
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
