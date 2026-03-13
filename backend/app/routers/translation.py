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

router = APIRouter(prefix="/translation", tags=["Translation"])


@router.post("/{project_id}/translate", response_model=List[SegmentResponse])
async def translate_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Run the translation pipeline for all pending segments in a project.
    Pipeline: Embed → Search TM → Classify Match → LLM Fallback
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

    # Phase 3+4 services (lazy import for phase-by-phase build)
    from app.services.tm_service import search_tm
    from app.services.llm_service import translate_segment

    for segment in pending:
        # Step 1: Search Translation Memory
        tm_result = search_tm(segment.source_text, project_id)

        if tm_result and tm_result["score"] >= 0.99:
            # Exact match — auto-fill
            segment.target_text = tm_result["target_text"]
            segment.match_type = MatchType.EXACT
            segment.match_score = tm_result["score"]
            segment.status = SegmentStatus.TRANSLATED
        elif tm_result and tm_result["score"] >= 0.75:
            # Fuzzy match — use as suggestion but still mark translated
            segment.target_text = tm_result["target_text"]
            segment.match_type = MatchType.FUZZY
            segment.match_score = tm_result["score"]
            segment.status = SegmentStatus.TRANSLATED
        else:
            # New — use LLM
            translation = await translate_segment(segment, project, db)
            segment.target_text = translation
            segment.match_type = MatchType.NEW
            segment.match_score = 0.0
            segment.status = SegmentStatus.TRANSLATED

    db.commit()
    for s in pending:
        db.refresh(s)

    return pending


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

    return {
        "total_segments": total,
        "translated": translated,
        "approved": approved,
        "pending": total - translated,
        "progress_percent": round((translated / total * 100), 1) if total > 0 else 0,
    }
