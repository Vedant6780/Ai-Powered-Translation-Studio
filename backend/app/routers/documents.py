"""Documents router — file upload and segment retrieval."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.segment import Segment, SegmentStatus
from app.schemas.segment import SegmentResponse
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/{project_id}/upload", response_model=List[SegmentResponse])
async def upload_document(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Upload a PDF or DOCX document and extract segments."""
    project = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Validate file type
    filename = file.filename.lower()
    if not filename.endswith((".pdf", ".docx")):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported")

    content = await file.read()

    # Import parser dynamically (Phase 2 service)
    from app.services.document_parser import parse_document
    parsed_segments = parse_document(filename, content)

    # Store segments in DB
    created_segments = []
    for idx, seg in enumerate(parsed_segments):
        segment = Segment(
            project_id=project_id,
            order_index=idx,
            source_text=seg["text"],
            structure_tag=seg.get("tag", "paragraph"),
            status=SegmentStatus.PENDING,
        )
        db.add(segment)
        created_segments.append(segment)

    db.commit()
    for s in created_segments:
        db.refresh(s)

    return created_segments


@router.get("/{project_id}/segments", response_model=List[SegmentResponse])
def get_segments(
    project_id: int,
    status_filter: str = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Get all segments for a project, optionally filtered by status."""
    query = db.query(Segment).filter(Segment.project_id == project_id).order_by(Segment.order_index)
    if status_filter:
        query = query.filter(Segment.status == status_filter)
    return query.all()
