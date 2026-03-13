"""Review router — segment review and audit trail."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone
from app.database import get_db
from app.models.user import User
from app.models.segment import Segment, SegmentStatus
from app.models.audit import AuditLog
from app.schemas.segment import SegmentResponse, SegmentReview
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/review", tags=["Review"])


@router.put("/segments/{segment_id}", response_model=SegmentResponse)
def review_segment(
    segment_id: int,
    review: SegmentReview,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Accept, edit, or reject a translated segment."""
    segment = db.query(Segment).filter(Segment.id == segment_id).first()
    if not segment:
        raise HTTPException(status_code=404, detail="Segment not found")

    old_text = segment.target_text

    if review.action == "accept":
        segment.status = SegmentStatus.APPROVED
        segment.reviewer_id = user.id
        segment.approved_at = datetime.now(timezone.utc)
    elif review.action == "edit":
        if not review.edited_text:
            raise HTTPException(status_code=400, detail="edited_text required for edit action")
        segment.target_text = review.edited_text
        segment.status = SegmentStatus.APPROVED
        segment.reviewer_id = user.id
        segment.approved_at = datetime.now(timezone.utc)
    elif review.action == "reject":
        segment.status = SegmentStatus.REJECTED
        segment.reviewer_id = user.id
    else:
        raise HTTPException(status_code=400, detail="Invalid action. Use: accept, edit, reject")

    # Create audit log
    audit = AuditLog(
        segment_id=segment.id,
        user_id=user.id,
        action=review.action,
        old_value=old_text,
        new_value=segment.target_text,
    )
    db.add(audit)

    # Trigger continuous learning on approval (Phase 5)
    if segment.status == SegmentStatus.APPROVED:
        try:
            from app.services.learning_service import on_segment_approved
            on_segment_approved(segment, db)
        except ImportError:
            pass  # Service not yet implemented

    db.commit()
    db.refresh(segment)
    return segment


@router.get("/audit/{project_id}")
def get_audit_trail(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Get full audit trail for a project's segments."""
    logs = (
        db.query(AuditLog)
        .join(Segment, AuditLog.segment_id == Segment.id)
        .filter(Segment.project_id == project_id)
        .order_by(AuditLog.timestamp.desc())
        .all()
    )
    return [
        {
            "id": log.id,
            "segment_id": log.segment_id,
            "user_id": log.user_id,
            "user_name": log.user.full_name if log.user else "Unknown",
            "action": log.action,
            "old_value": log.old_value,
            "new_value": log.new_value,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
        }
        for log in logs
    ]
