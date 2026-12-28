import asyncio
import math
import os
import time
from typing import Any

import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import types

from .retriever import gather_evidence_for_claim
from .schemas import MODEL_ID, BatchVerificationResponse, ExtractedClaim, ExtractionResponse
from .security import safe_eval_math

load_dotenv()


def extract_claims(client: genai.Client, text: str) -> list[ExtractedClaim]:
    prompt = (
        "Split the text below into individual, verifiable factual claims.\n"
        "- `primary_entity`: canonical Wikipedia page title for the subject (e.g. 'Earth', 'Speed of light').\n"
        "- `search_query`: 1 neutral query to look up the ground truth.\n"
        "- If an explicit math calculation appears, extract `math_expression` and `stated_math_result`.\n\n"
        f"TEXT:\n{text}"
    )
    resp = client.models.generate_content(
        model=MODEL_ID,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtractionResponse,
            temperature=0.0,
        ),
    )
    parsed = ExtractionResponse.model_validate_json(resp.text)
    for idx, c in enumerate(parsed.claims, 1):
        c.claim_id = f"C{idx:03d}"
    return parsed.claims


def verify_batch_with_llm(client: genai.Client, gathered_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    evidence_bundle = []
    for item in gathered_items:
        c: ExtractedClaim = item["claim"]
        math_note = "None"
        if c.math_expression and c.stated_math_result is not None:
            computed = safe_eval_math(c.math_expression)
            if computed is not None:
                is_match = math.isclose(computed, c.stated_math_result, rel_tol=1e-3, abs_tol=1e-2)
                math_note = f"{c.math_expression} = {computed} (Stated: {c.stated_math_result}, Match: {is_match})"

        evidence_bundle.append({
            "claim_id": c.claim_id,
            "claim_text": c.claim_text,
            "math_verification": math_note,
            "sources": item["sources"],
        })

    prompt = (
        "Check each claim strictly against the provided sources and math check:\n"
        "- Only mark SUPPORTED if a source confirms the fact or number.\n"
        "- Allow close approximations (e.g. ~71% vs 70.8%, or 8,849m vs 8,848.86m) as SUPPORTED.\n"
        "- Mark CONTRADICTED on direct conflicts (e.g. 3rd planet vs 4th planet) or debunked myths.\n"
        "- When CONTRADICTED, write a short correction based on the sources.\n\n"
        f"EVIDENCE:\n{evidence_bundle}"
    )

    resp = client.models.generate_content(
        model=MODEL_ID,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=BatchVerificationResponse,
            temperature=0.0,
        ),
    )
    verified = BatchVerificationResponse.model_validate_json(resp.text)
    verified_map = {v.claim_id: v.model_dump() for v in verified.results}

    final_results = []
    for item in gathered_items:
        cid = item["claim"].claim_id
        v_data = verified_map.get(cid, {})
        verdict = v_data.get("verdict", "INSUFFICIENT_EVIDENCE")
        confidence = v_data.get("confidence", 0)
        if verdict == "INSUFFICIENT_EVIDENCE":
            confidence = min(confidence, 35)
        needs_review = verdict == "INSUFFICIENT_EVIDENCE" or confidence < 70

        final_results.append({
            "claim_id": cid,
            "claim_text": item["claim"].claim_text,
            "verdict": verdict,
            "confidence": confidence,
            "needs_human_review": needs_review,
            "reasoning": v_data.get("reasoning", ""),
            "correction": v_data.get("correction"),
            "sources": v_data.get("source_judgments", []),
        })
    return final_results

async def verify_text_async(text: str, api_key: str | None = None) -> dict[str, Any]:
    resolved_key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not resolved_key:
        raise ValueError("A Gemini API key is required.")

    t0 = time.perf_counter()
    client = genai.Client(api_key=resolved_key)
    t0 = time.perf_counter()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    claims = await asyncio.to_thread(extract_claims, client, text)
    if not claims:
        return {"elapsed_seconds": round(time.perf_counter() - t0, 2), "claims": []}

    # Instantiate inside the active event loop so Streamlit reruns don't raise loop-binding errors
    search_semaphore = asyncio.Semaphore(4)
    async with httpx.AsyncClient() as http:
        gathered = await asyncio.gather(
            *(gather_evidence_for_claim(http, c, search_semaphore) for c in claims)
        )

    results = await asyncio.to_thread(verify_batch_with_llm, client, gathered)

    return {
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "total_claims": len(results),
        "supported": sum(1 for r in results if r["verdict"] == "SUPPORTED"),
        "contradicted": sum(1 for r in results if r["verdict"] == "CONTRADICTED"),
        "needs_review": sum(1 for r in results if r["needs_human_review"]),
        "claims": results,
    }


def verify_text(text: str, api_key: str | None = None) -> dict[str, Any]:
    return asyncio.run(verify_text_async(text, api_key=api_key))
