"""
Agent module: LLM client, prompts, hallucination verifier, and legal reasoning agent pipeline.
"""
from backend.agent.legal_agent import analyze
from backend.agent.llm_client import get_llm_client
from backend.agent.prompts import build_full_prompt
from backend.agent.verifier import verify

__all__ = [
    "get_llm_client",
    "build_full_prompt",
    "verify",
    "analyze",
]
