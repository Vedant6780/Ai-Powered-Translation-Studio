"""LLM Translation service — prompt engineering with glossary and tone enforcement."""

from typing import Optional
from sqlalchemy.orm import Session
from app.config import settings
from app.models.segment import Segment
from app.models.project import Project
from app.models.glossary import GlossaryEntry


SYSTEM_PROMPT_TEMPLATE = """You are a professional translator with expertise in localization.

TARGET LANGUAGE: {target_language}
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

    return SYSTEM_PROMPT_TEMPLATE.format(
        target_language=project.target_lang,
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
