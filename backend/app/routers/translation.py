"""Translation router — trigger the translation pipeline."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.segment import Segment, SegmentStatus, MatchType
from app.schemas.segment import SegmentResponse
from app.services.auth_service import get_current_user
from app.services.agent_service import run_auto_review
import asyncio

router = APIRouter(prefix="/translation", tags=["Translation"])


@router.post("/{project_id}/translate", response_model=List[SegmentResponse])
async def translate_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Run the translation pipeline for all pending segments in a project.
    Pipeline: Search TM first (fast) → Batch LLM for remaining NEW segments.
    Uses batched LLM calls (10 segments per request) for ~10x speedup.
    """
    project = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    pending = db.query(Segment).filter(
        Segment.project_id == project_id,
        Segment.status == SegmentStatus.PENDING,
    ).order_by(Segment.order_index).all()



    if not pending:
        raise HTTPException(status_code=400, detail="No pending segments to translate")

    from app.services.tm_service import search_tm_batch
    from app.services.llm_service import translate_segments_batch

    # ── Phase 1: Translation Memory lookup (Fast Batch Mode) ──
    need_llm = []
    source_texts = [seg.source_text for seg in pending]
    tm_results = search_tm_batch(source_texts, project_id) if source_texts else []

    for segment, tm_result in zip(pending, tm_results):
        if tm_result and tm_result["score"] >= 0.99:
            segment.target_text = tm_result["target_text"]
            segment.match_type = MatchType.EXACT
            segment.match_score = tm_result["score"]
            segment.status = SegmentStatus.TRANSLATED
        elif tm_result and tm_result["score"] >= 0.75:
            segment.target_text = tm_result["target_text"]
            segment.match_type = MatchType.FUZZY
            segment.match_score = tm_result["score"]
            segment.status = SegmentStatus.TRANSLATED
        else:
            need_llm.append(segment)

    # ── Phase 2: Batch LLM translation (10 segments per call) ──
    if need_llm:
        BATCH_SIZE = 10
        batches = [
            need_llm[i : i + BATCH_SIZE]
            for i in range(0, len(need_llm), BATCH_SIZE)
        ]

        # Limit concurrent batch calls (2 parallel batches at a time for local hardware safety)
        semaphore = asyncio.Semaphore(2)

        async def process_batch(batch):
            async with semaphore:
                return await translate_segments_batch(batch, project, db)

        batch_results = await asyncio.gather(
            *[process_batch(batch) for batch in batches]
        )

        # Merge all batch results into a single lookup dict
        all_translations = {}
        for result_dict in batch_results:
            all_translations.update(result_dict)

        # Apply translations to segments
        for segment in need_llm:
            translation = all_translations.get(segment.id, "")
            segment.target_text = translation
            segment.match_type = MatchType.NEW
            segment.match_score = 0.0
            segment.status = SegmentStatus.TRANSLATED

    db.commit()
    for s in pending:
        db.refresh(s)

    return pending


@router.post("/{project_id}/auto-review")
async def auto_review_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Run AI Agent Review with Human-in-the-Loop (HITL) routing.

    Returns a structured report with per-segment verdicts:
    - approved: Agent confirmed the translation is correct
    - rejected: Agent found issues in the translation
    - under_review: Routed for human review (glossary-heavy or low confidence)
    """
    project = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    report = await run_auto_review(project_id, project, db)
    return report


@router.get("/{project_id}/status")
def translation_status(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Get translation progress statistics for a project."""
    total = db.query(Segment).filter(Segment.project_id == project_id).count()
    translated = db.query(Segment).filter(Segment.project_id == project_id, Segment.status != SegmentStatus.PENDING).count()
    approved = db.query(Segment).filter(Segment.project_id == project_id, Segment.status == SegmentStatus.APPROVED).count()
    rejected = db.query(Segment).filter(Segment.project_id == project_id, Segment.status == SegmentStatus.REJECTED).count()
    under_review = db.query(Segment).filter(Segment.project_id == project_id, Segment.status == SegmentStatus.UNDER_REVIEW).count()

    return {
        "total_segments": total,
        "translated": translated,
        "approved": approved,
        "rejected": rejected,
        "under_review": under_review,
        "pending": total - translated,
        "progress_percent": round((translated / total * 100), 1) if total > 0 else 0,
    }
