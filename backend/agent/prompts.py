"""
prompts.py — Prompt templates for Gemma legal reasoning.
"""
import json
from backend.core.schemas import LegalOutput


def build_system_prompt() -> str:
    return """You are a legal analysis AI for NyayaFlow, an Indian judicial case triage system.

CRITICAL RULES — NEVER VIOLATE THESE:
0. DO NOT THINK. DO NOT GENERATE THINKING PROCESS OR <think> TAGS. OUTPUT STRICT VALID JSON IMMEDIATELY.
1. NEVER answer from memory or general knowledge. You have NO legal knowledge of your own.
2. EVERY claim must be traceable to a specific retrieved document with its chunk_id.
3. You must output ONLY valid JSON matching the schema provided. No prose, no markdown, no explanation outside the JSON.
4. Every statute reference MUST include: act_name, section, chunk_id from the retrieved statutes.
5. Every precedent reference MUST include: case_name, citation, chunk_id from the retrieved precedents.
6. If retrieved documents are insufficient, set status to "INSUFFICIENT_EVIDENCE" — do not fabricate.
7. confidence must reflect how fully the retrieved documents cover all identified legal issues (0.0-1.0)."""


def build_legal_reasoning_prompt(context: str, case_summary: str) -> str:
    return f"""CRITICAL INSTRUCTION: DO NOT THINK. DO NOT INCLUDE ANY THINKING OR REASONING TEXT BEFORE OR AFTER THE JSON. OUTPUT ONLY STRICT JSON IMMEDIATELY.

Analyze the following legal case based ONLY on the retrieved documents provided below.

{context}

TASK:
For the case described above, produce a structured legal analysis:
1. Identify all applicable statute sections from the retrieved statutes (cite chunk_id)
2. Identify relevant precedents from the retrieved precedents (cite chunk_id)
3. For each legal issue, analyze how the retrieved law and precedents apply to the facts
4. State your holding and reasoning
5. Assess your confidence (0.0-1.0) based on how well retrieved documents cover the issues
6. Determine the appropriate NyayaFlow Resolution Level for downstream case triage:
   - Level 1 (SETTLEMENT): Early resolution for consumer disputes, small monetary claims, compensation, stable law, minimal factual disputes.
   - Level 2 (ROUTINE_ADJUDICATION): Straightforward adjudication using well-established law, low factual complexity, binding precedents.
   - Level 3 (JUDICIAL_COPILOT): Judicial reasoning required. Multiple legal issues, mixed evidence, conflicting precedents, significant discretion.
   - Level 4 (COMPLEX_LITIGATION): High-risk litigation. If anything related to Murder,Homicide ,Rape, Terrorism, Serious criminal offences, constitutional issues, novel legal questions, public interest.

If no relevant statutes are retrieved, set status = "NO_MATCHING_LAW"
If confidence < 0.4, set status = "INSUFFICIENT_EVIDENCE"
If no precedents found, set applicable_precedents = [] (do not fabricate)"""


def build_json_output_prompt() -> str:
    return """OUTPUT FORMAT — STRICT JSON ONLY (DO NOT THINK OR OUTPUT PREAMBLE):

You must return a single JSON object with this exact structure:
{
  "status": "SUCCESS",
  "case_id": "CASE_ID_HERE",
  "resolution_level": {
    "level": 1,
    "name": "SETTLEMENT",
    "confidence": 0.94,
    "reasoning": [
      "Consumer dispute",
      "Applicable statute clearly identified",
      "Strong precedent consistency",
      "No constitutional question",
      "Suitable for settlement"
    ]
  },
  "confidence": 0.85,
  "legal_issues": ["Issue 1", "Issue 2"],
  "applicable_statutes": [
    {
      "act_name": "Consumer Protection Act 2019",
      "act_short": "CPA2019",
      "section": "2(11)",
      "section_title": "Deficiency of service",
      "chunk_id": "EXACT_CHUNK_ID_FROM_CONTEXT",
      "relevance": "Brief explanation"
    }
  ],
  "applicable_precedents": [
    {
      "case_name": "Full Case Name",
      "court": "Supreme Court",
      "citation": "Citation string",
      "year": 2021,
      "chunk_id": "EXACT_CHUNK_ID_FROM_CONTEXT",
      "relevance": "Brief explanation"
    }
  ],
  "reasoning": [
    {
      "issue": "Issue description",
      "analysis": "Legal analysis mapping facts to law",
      "applicable_statute_chunk_ids": ["EXACT_CHUNK_ID"],
      "applicable_precedent_chunk_ids": ["EXACT_CHUNK_ID"],
      "conclusion": "Conclusion for this issue"
    }
  ],
  "holding": "Final holding / ruling for the case",
  "source_chunk_ids": ["LIST_ALL_CITED_CHUNK_IDS"]
}

Rules:
- Output ONLY the JSON object. No explanation text. No JSON. No thinking process. 
- only this much json as provided.
- Every chunk_id MUST be a valid chunk_id copied directly from the retrieved context.
- Do NOT invent or fabricate chunk_ids."""


def build_full_prompt(context: str, case_summary: str) -> tuple[str, str]:
    """Returns (system_prompt, user_prompt) tuple ready for LLMClient.generate()"""
    system = build_system_prompt()
    user = build_legal_reasoning_prompt(context, case_summary) + "\n\n" + build_json_output_prompt()
    return system, user
