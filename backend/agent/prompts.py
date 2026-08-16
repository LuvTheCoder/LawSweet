"""
prompts.py — Compact prompt templates for Gemma legal reasoning.

Optimized for speed: minimal token count while preserving legal accuracy.
"""
import json
from backend.core.schemas import LegalOutput


def build_system_prompt() -> str:
    return """You are NyayaFlow, an Indian legal case triage AI. Output STRICT VALID JSON only. No thinking, no preamble, no markdown.

Rules:
1. Use ONLY retrieved documents. Never use memory or general knowledge.
2. Every chunk_id must come from retrieved context.
3. If documents insufficient: status="INSUFFICIENT_EVIDENCE".
4. confidence = how well retrieved docs cover the issues (0.0-1.0)."""


def build_legal_reasoning_prompt(context: str, case_summary: str) -> str:
    return f"""Analyze this case using ONLY retrieved documents below. Output JSON immediately.

{context}

TASK: Produce structured legal analysis JSON with:
- applicable_statutes (with chunk_ids from above)
- applicable_precedents (with chunk_ids from above)
- reasoning per legal issue
- resolution_level: Level 1=SETTLEMENT, 2=ROUTINE_ADJUDICATION, 3=JUDICIAL_COPILOT, 4=COMPLEX_LITIGATION (murder/rape/terrorism/constitutional)
- If no statutes found: status="NO_MATCHING_LAW"
- If confidence<0.4: status="INSUFFICIENT_EVIDENCE"
- If no precedents: applicable_precedents=[]"""


def build_json_output_prompt() -> str:
    return """Return ONE JSON object with this structure:
{"status":"SUCCESS","case_id":"ID","resolution_level":{"level":1,"name":"SETTLEMENT","confidence":0.9,"reasoning":["reason"]},"confidence":0.85,"legal_issues":["issue"],"applicable_statutes":[{"act_name":"Act","act_short":"ACT","section":"1","section_title":"Title","chunk_id":"CHUNK_ID","relevance":"why"}],"applicable_precedents":[{"case_name":"Name","court":"Court","citation":"Cite","year":2023,"chunk_id":"CHUNK_ID","relevance":"why"}],"reasoning":[{"issue":"Issue","analysis":"Analysis","applicable_statute_chunk_ids":["ID"],"applicable_precedent_chunk_ids":["ID"],"conclusion":"Conclusion"}],"holding":"Final holding","source_chunk_ids":["ALL_CITED_IDS"]}

Rules: Output ONLY JSON. No text before or after. All chunk_ids must be from retrieved context."""


def build_full_prompt(context: str, case_summary: str) -> tuple[str, str]:
    """Returns (system_prompt, user_prompt) tuple ready for LLMClient.generate()"""
    system = build_system_prompt()
    user = build_legal_reasoning_prompt(context, case_summary) + "\n\n" + build_json_output_prompt()
    return system, user
