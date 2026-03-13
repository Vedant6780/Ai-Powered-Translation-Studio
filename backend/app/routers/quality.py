"""Quality validation router — source quality checks and AI-assisted fixes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.segment import Segment
from app.services.auth_service import get_current_user
from app.services.quality_checker import run_quality_checks

router = APIRouter(prefix="/quality", tags=["Quality Validation"])


@router.get("/{project_id}/validate")
def validate_source_quality(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Run source quality checks on all segments for a project.
    Returns issues with severity levels and suggestions.
    """
    segments = (
        db.query(Segment)
        .filter(Segment.project_id == project_id)
        .order_by(Segment.order_index)
        .all()
    )
    if not segments:
        raise HTTPException(
            status_code=404, detail="No segments found for this project"
        )

    segment_dicts = [{"text": s.source_text, "tag": s.structure_tag} for s in segments]
    issues = run_quality_checks(segment_dicts)

    return {
        "project_id": project_id,
        "total_segments": len(segments),
        "total_issues": len(issues),
        "issues": issues,
    }
