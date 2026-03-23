"""
AI Review Agent — Human-in-the-Loop (HITL) Translation Quality Agent.

This agent evaluates translated segments using an LLM and applies intelligent
routing logic:

1. **Glossary-heavy segments** → Routed directly to `UNDER_REVIEW` for human
   review, because they contain domain-specific terminology that only a human
   expert can validate.

2. **Routine segments** → Evaluated by the AI agent. The agent produces:
   - A confidence score (0.0–1.0)
   - A verdict: APPROVED or REJECTED
   - A reason explaining the verdict

3. **Low-confidence segments** → Even if the AI says APPROVED, segments with
   confidence < 0.7 are routed to `UNDER_REVIEW` for human verification.

The agent also stores per-segment feedback (reason + confidence) so the frontend
can display actionable insights to the human reviewer.
"""

from sqlalchemy.orm import Session
from app.models.segment import Segment, SegmentStatus
from app.models.project import Project
from app.models.glossary import GlossaryEntry
from app.config import settings
import asyncio
import re
import json
import logging
from dataclasses import dataclass, asdict
from typing import Optional

logger = logging.getLogger(__name__)

# Confidence threshold: below this, even "APPROVED" verdicts get routed to human
CONFIDENCE_THRESHOLD = 0.70


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------
@dataclass
class AgentVerdict:
    """Result of the AI agent evaluation for a single segment."""
    status: str              # "APPROVED", "REJECTED", or "UNDER_REVIEW"
    confidence: float        # 0.0 – 1.0
    reason: str              # Human-readable explanation
    glossary_flagged: bool   # True if routed because of glossary terms
    glossary_terms: list     # Which glossary terms were found


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------
REVIEW_SYSTEM_PROMPT = """You are a senior Localization Quality Assurance Agent.
Your task is to rigorously evaluate a translated text segment against its source.

TARGET LANGUAGE: {target_language}
TONE PROFILE: {tone_profile}
{style_rules_section}
{glossary_section}

EVALUATION CRITERIA:
1. ACCURACY — The translation must faithfully convey the original meaning with no additions, omissions, or distortions.
2. FLUENCY — The translation must read naturally in the target language with correct grammar.
3. TONE — The translation must match the required tone profile.
4. TERMINOLOGY — If glossary terms are present, verify they are translated exactly as specified.
5. FORMATTING — Punctuation, capitalization, and structural elements must be preserved.

RESPOND WITH ONLY THIS JSON FORMAT (no markdown fences, no extra text):
{{"verdict": "APPROVED" or "REJECTED", "confidence": 0.0 to 1.0, "reason": "brief explanation"}}"""


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------
def _build_review_prompt(
    project: Project, source_text: str, target_text: str, db: Session
) -> str:
    """Build the full review prompt including project context."""
    # Style rules
    style_rules_section = ""
    if project.style_rules:
        rules = "\n".join(
            f"- [{r.rule_type}] {r.rule_value}" for r in project.style_rules
        )
        style_rules_section = f"STYLE RULES:\n{rules}"

    # Glossary
    glossary_entries = (
        db.query(GlossaryEntry)
        .filter(GlossaryEntry.project_id == project.id)
        .all()
    )
    glossary_section = ""
    if glossary_entries:
        entries = "\n".join(
            f'- "{g.source_term}" → "{g.target_term}"' for g in glossary_entries
        )
        glossary_section = f"MANDATORY GLOSSARY:\n{entries}"

    system_prompt = REVIEW_SYSTEM_PROMPT.format(
        target_language=project.target_lang,
        tone_profile=(
            project.tone_profile.value
            if hasattr(project.tone_profile, "value")
            else project.tone_profile
        ),
        style_rules_section=style_rules_section,
        glossary_section=glossary_section,
    )

    user_prompt = (
        f"SOURCE TEXT:\n{source_text}\n\n"
        f"TRANSLATION TO EVALUATE:\n{target_text}"
    )

    return system_prompt, user_prompt


# ---------------------------------------------------------------------------
# LLM callers
# ---------------------------------------------------------------------------
async def _call_openai(system_prompt: str, user_prompt: str) -> str:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    response = await client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        max_tokens=200,
    )
    return response.choices[0].message.content.strip()


async def _call_ollama(system_prompt: str, user_prompt: str) -> str:
    import httpx

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/chat",
            json={
                "model": settings.LLM_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
                "format": "json",
            },
        )
        response.raise_for_status()
        data = response.json()
        return data.get("message", {}).get("content", "").strip()


# ---------------------------------------------------------------------------
# Glossary detection (HITL routing)
# ---------------------------------------------------------------------------
def _detect_glossary_terms(
    source_text: str, glossary_entries: list[GlossaryEntry]
) -> list[str]:
    """Return a list of glossary source terms found in the segment."""
    if not glossary_entries:
        return []

    found = []
    for entry in glossary_entries:
        pattern = r"\b" + re.escape(entry.source_term) + r"\b"
        if re.search(pattern, source_text, re.IGNORECASE):
            found.append(entry.source_term)
    return found


# ---------------------------------------------------------------------------
# Core evaluation
# ---------------------------------------------------------------------------
async def _evaluate_segment(
    segment: Segment,
    project: Project,
    db: Session,
    glossary_entries: list[GlossaryEntry],
) -> AgentVerdict:
    """Evaluate a single segment and return an AgentVerdict."""

    # Step 1: Check for glossary terms → HITL routing
    found_terms = _detect_glossary_terms(segment.source_text, glossary_entries)
    if found_terms:
        return AgentVerdict(
            status="UNDER_REVIEW",
            confidence=0.0,
            reason=(
                f"Contains glossary terms ({', '.join(found_terms)}). "
                "Routed for human verification of correct terminology usage."
            ),
            glossary_flagged=True,
            glossary_terms=found_terms,
        )

    # Step 2: AI evaluation
    system_prompt, user_prompt = _build_review_prompt(
        project, segment.source_text, segment.target_text, db
    )

    try:
        if settings.LLM_PROVIDER == "openai":
            raw = await _call_openai(system_prompt, user_prompt)
        elif settings.LLM_PROVIDER == "ollama":
            raw = await _call_ollama(system_prompt, user_prompt)
        else:
            # No LLM configured — auto-approve
            return AgentVerdict(
                status="APPROVED",
                confidence=1.0,
                reason="No LLM provider configured; auto-approved.",
                glossary_flagged=False,
                glossary_terms=[],
            )

        # Parse LLM JSON response
        # Strip markdown code fences if present
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = "\n".join(cleaned.split("\n")[1:])
        if cleaned.endswith("```"):
            cleaned = "\n".join(cleaned.split("\n")[:-1])
        cleaned = cleaned.strip()

        result = json.loads(cleaned)
        verdict = result.get("verdict", "REJECTED").upper()
        confidence = float(result.get("confidence", 0.5))
        reason = result.get("reason", "No reason provided by agent.")

        # Clamp confidence
        confidence = max(0.0, min(1.0, confidence))

        # Step 3: Low-confidence override → route to human
        if confidence < CONFIDENCE_THRESHOLD:
            return AgentVerdict(
                status="UNDER_REVIEW",
                confidence=confidence,
                reason=f"Low confidence ({confidence:.0%}): {reason}",
                glossary_flagged=False,
                glossary_terms=[],
            )

        final_status = "APPROVED" if verdict == "APPROVED" else "REJECTED"
        return AgentVerdict(
            status=final_status,
            confidence=confidence,
            reason=reason,
            glossary_flagged=False,
            glossary_terms=[],
        )

    except json.JSONDecodeError as e:
        logger.warning(f"Agent returned non-JSON for segment {segment.id}: {e}")
        return AgentVerdict(
            status="UNDER_REVIEW",
            confidence=0.0,
            reason="Agent response could not be parsed. Routed for human review.",
            glossary_flagged=False,
            glossary_terms=[],
        )
    except Exception as e:
        logger.error(f"Agent evaluation failed for segment {segment.id}: {e}")
        return AgentVerdict(
            status="UNDER_REVIEW",
            confidence=0.0,
            reason=f"Agent error: {str(e)}. Routed for human review.",
            glossary_flagged=False,
            glossary_terms=[],
        )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
async def run_auto_review(
    project_id: int, project: Project, db: Session
) -> dict:
    """
    Run the HITL auto-review agent on all TRANSLATED segments.

    Returns a structured report:
    {
        "processed": int,
        "approved": int,
        "rejected": int,
        "under_review": int,
        "details": [{ segment_id, order_index, status, confidence, reason, glossary_flagged }, ...]
    }
    """
    segments_to_review = (
        db.query(Segment)
        .filter(
            Segment.project_id == project_id,
            Segment.status.in_([SegmentStatus.TRANSLATED, SegmentStatus.REJECTED]),
        )
        .order_by(Segment.order_index)
        .all()
    )

    if not segments_to_review:
        return {
            "processed": 0,
            "approved": 0,
            "rejected": 0,
            "under_review": 0,
            "details": [],
        }

    glossary_entries = (
        db.query(GlossaryEntry)
        .filter(GlossaryEntry.project_id == project_id)
        .all()
    )

    # Concurrency limiter for LLM calls
    semaphore = asyncio.Semaphore(5)
    results = []

    async def process(segment: Segment):
        async with semaphore:
            verdict = await _evaluate_segment(
                segment, project, db, glossary_entries
            )

        # Map verdict to DB status
        status_map = {
            "APPROVED": SegmentStatus.APPROVED,
            "REJECTED": SegmentStatus.REJECTED,
            "UNDER_REVIEW": SegmentStatus.UNDER_REVIEW,
        }
        segment.status = status_map.get(verdict.status, SegmentStatus.UNDER_REVIEW)

        results.append(
            {
                "segment_id": segment.id,
                "order_index": segment.order_index,
                "status": verdict.status.lower(),
                "confidence": round(verdict.confidence, 2),
                "reason": verdict.reason,
                "glossary_flagged": verdict.glossary_flagged,
                "glossary_terms": verdict.glossary_terms,
            }
        )

    tasks = [process(seg) for seg in segments_to_review]
    await asyncio.gather(*tasks)

    db.commit()

    # Sort by order_index for consistent output
    results.sort(key=lambda r: r["order_index"])

    report = {
        "processed": len(results),
        "approved": sum(1 for r in results if r["status"] == "approved"),
        "rejected": sum(1 for r in results if r["status"] == "rejected"),
        "under_review": sum(1 for r in results if r["status"] == "under_review"),
        "details": results,
    }

    return report
