"""LLM Translation service — prompt engineering with glossary and tone enforcement."""

from typing import Optional, List, Dict
from sqlalchemy.orm import Session
from app.config import settings
from app.models.segment import Segment
from app.models.project import Project
from app.models.glossary import GlossaryEntry
import json
import logging
import re

logger = logging.getLogger(__name__)


SYSTEM_PROMPT_TEMPLATE = """You are a professional translator with expertise in localization.

TARGET LANGUAGE: {target_language}
{language_specific_instructions}
TONE PROFILE: {tone_profile}

{style_rules_section}
{glossary_section}

INSTRUCTIONS:
- Translate the source text accurately, preserving the original meaning and tone.
- If a glossary is provided, you MUST use the exact glossary translations for those terms.
- Maintain formatting, punctuation style, and structural elements.
- Do NOT add explanations or notes. Return ONLY the translated text."""


def _build_prompt(project: Project, db: Session) -> str:
    """Build the system prompt with project-specific rules and glossary."""
    # Style rules
    style_rules_section = ""
    if project.style_rules:
        rules = "\n".join(
            f"- [{r.rule_type}] {r.rule_value}" for r in project.style_rules
        )
        style_rules_section = f"STYLE RULES (you must follow these strictly):\n{rules}"

    # Glossary
    glossary_entries = (
        db.query(GlossaryEntry).filter(GlossaryEntry.project_id == project.id).all()
    )
    glossary_section = ""
    if glossary_entries:
        entries = "\n".join(
            f'- "{g.source_term}" → "{g.target_term}"' for g in glossary_entries
        )
        glossary_section = (
            f"MANDATORY GLOSSARY (use these exact translations):\n{entries}"
        )
        
    # Language Specific Instructions
    lang_instructions = ""
    if project.target_lang.lower() in ("hi", "hi-in", "hindi"):
        lang_instructions = (
            "LANGUAGE INSTRUCTIONS: Ensure the translation is in high-quality, perfectly grammatical Hindi "
            "written in the Devanagari script. Do not use Romanized or 'Hinglish' translations. "
            "Ensure subject-object-verb word order is naturally maintained."
        )

    return SYSTEM_PROMPT_TEMPLATE.format(
        target_language=project.target_lang,
        language_specific_instructions=lang_instructions,
        tone_profile=(
            project.tone_profile.value
            if hasattr(project.tone_profile, "value")
            else project.tone_profile
        ),
        style_rules_section=style_rules_section,
        glossary_section=glossary_section,
    )


async def translate_segment(segment: Segment, project: Project, db: Session) -> str:
    """Translate a single segment using the configured LLM provider."""
    system_prompt = _build_prompt(project, db)

    if settings.LLM_PROVIDER == "openai":
        return await _translate_openai(system_prompt, segment.source_text)
    elif settings.LLM_PROVIDER == "ollama":
        return await _translate_ollama(system_prompt, segment.source_text)
    else:
        # Fallback: return a placeholder
        return f"[TRANSLATION PENDING] {segment.source_text}"


async def _translate_openai(system_prompt: str, source_text: str) -> str:
    """Call OpenAI API for translation."""
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    response = await client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"Translate the following text:\n\n{source_text}",
            },
        ],
        temperature=0.3,
        max_tokens=2000,
    )

    return response.choices[0].message.content.strip()


async def _translate_ollama(system_prompt: str, source_text: str) -> str:
    """Call local Ollama instance for translation."""
    import httpx

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/chat",
            json={
                "model": settings.LLM_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": f"Translate the following text:\n\n{source_text}",
                    },
                ],
                "stream": False,
            },
        )
        response.raise_for_status()
        data = response.json()
        return data.get("message", {}).get("content", "").strip()


# ---------------------------------------------------------------------------
# Batch Translation — translate multiple segments in a single LLM call
# ---------------------------------------------------------------------------

BATCH_SYSTEM_PROMPT_TEMPLATE = """You are a professional translator with expertise in localization.

TARGET LANGUAGE: {target_language}
{language_specific_instructions}
TONE PROFILE: {tone_profile}

{style_rules_section}
{glossary_section}

INSTRUCTIONS:
- You will receive a JSON array of text segments to translate.
- Translate each segment accurately, preserving the original meaning and tone.
- If a glossary is provided, you MUST use the exact glossary translations for those terms.
- Maintain formatting, punctuation style, and structural elements.
- Return ONLY a valid JSON array of objects with "id" and "translation" fields.
- The output must have the EXACT same number of items as the input.
- Do NOT add explanations, notes, or markdown fences. Return raw JSON only."""


def _build_batch_prompt(project: Project, db: Session) -> str:
    """Build the system prompt for batch translation."""
    style_rules_section = ""
    if project.style_rules:
        rules = "\n".join(
            f"- [{r.rule_type}] {r.rule_value}" for r in project.style_rules
        )
        style_rules_section = f"STYLE RULES (you must follow these strictly):\n{rules}"

    glossary_entries = (
        db.query(GlossaryEntry).filter(GlossaryEntry.project_id == project.id).all()
    )
    glossary_section = ""
    if glossary_entries:
        entries = "\n".join(
            f'- "{g.source_term}" → "{g.target_term}"' for g in glossary_entries
        )
        glossary_section = f"MANDATORY GLOSSARY (use these exact translations):\n{entries}"

    lang_instructions = ""
    if project.target_lang.lower() in ("hi", "hi-in", "hindi"):
        lang_instructions = (
            "LANGUAGE INSTRUCTIONS: Ensure the translation is in high-quality, perfectly grammatical Hindi "
            "written in the Devanagari script. Do not use Romanized or 'Hinglish' translations. "
            "Ensure subject-object-verb word order is naturally maintained."
        )

    return BATCH_SYSTEM_PROMPT_TEMPLATE.format(
        target_language=project.target_lang,
        language_specific_instructions=lang_instructions,
        tone_profile=(
            project.tone_profile.value
            if hasattr(project.tone_profile, "value")
            else project.tone_profile
        ),
        style_rules_section=style_rules_section,
        glossary_section=glossary_section,
    )


def _parse_batch_response(raw: str, batch_size: int) -> List[Dict]:
    """Parse the LLM batch response with robust fallback handling."""
    # Strip markdown code fences if present
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = "\n".join(cleaned.split("\n")[1:])
    if cleaned.endswith("```"):
        cleaned = "\n".join(cleaned.split("\n")[:-1])
    cleaned = cleaned.strip()

    try:
        result = json.loads(cleaned)
        if isinstance(result, list):
            return result
    except json.JSONDecodeError:
        pass

    # Fallback: try to extract JSON array from the response
    match = re.search(r'\[\s*\{.*\}\s*\]', cleaned, re.DOTALL)
    if match:
        try:
            result = json.loads(match.group())
            if isinstance(result, list):
                return result
        except json.JSONDecodeError:
            pass

    logger.warning(f"Failed to parse batch response, returning empty list")
    return []


async def _batch_translate_openai(system_prompt: str, user_prompt: str) -> str:
    """Call OpenAI API for batch translation."""
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    response = await client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
        max_tokens=8000,
    )
    return response.choices[0].message.content.strip()


async def _batch_translate_ollama(system_prompt: str, user_prompt: str) -> str:
    """Call local Ollama instance for batch translation."""
    import httpx

    async with httpx.AsyncClient(timeout=300.0) as client:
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


async def translate_segments_batch(
    segments: List[Segment], project: Project, db: Session
) -> Dict[int, str]:
    """
    Translate a batch of segments in a single LLM call.

    Returns a dict mapping segment.id -> translated text.
    Falls back to single-segment translation for any segments
    that fail in the batch.
    """
    system_prompt = _build_batch_prompt(project, db)

    # Build the user prompt as a JSON array
    batch_input = [
        {"id": seg.id, "text": seg.source_text}
        for seg in segments
    ]
    user_prompt = (
        f"Translate the following {len(batch_input)} segments. "
        f"Return a JSON array with {len(batch_input)} objects, each with \"id\" and \"translation\" fields.\n\n"
        f"{json.dumps(batch_input, ensure_ascii=False)}"
    )

    translations: Dict[int, str] = {}

    try:
        if settings.LLM_PROVIDER == "openai":
            raw = await _batch_translate_openai(system_prompt, user_prompt)
        elif settings.LLM_PROVIDER == "ollama":
            raw = await _batch_translate_ollama(system_prompt, user_prompt)
        else:
            # No provider — return placeholders
            return {seg.id: f"[TRANSLATION PENDING] {seg.source_text}" for seg in segments}

        parsed = _parse_batch_response(raw, len(segments))

        # Map results by id
        for item in parsed:
            try:
                seg_id = int(item.get("id", -1))
                translation = item.get("translation", "")
                if seg_id != -1 and translation:
                    translations[seg_id] = translation
            except (ValueError, TypeError):
                continue

    except Exception as e:
        logger.error(f"Batch translation failed: {e}")

    # Fallback: translate any missing segments individually
    missing = [seg for seg in segments if seg.id not in translations]
    if missing:
        logger.info(f"Falling back to single-segment translation for {len(missing)} segments")
        for seg in missing:
            try:
                result = await translate_segment(seg, project, db)
                translations[seg.id] = result
            except Exception as e:
                logger.error(f"Single segment fallback failed for segment {seg.id}: {e}")
                translations[seg.id] = f"[TRANSLATION ERROR] {seg.source_text}"

    return translations

