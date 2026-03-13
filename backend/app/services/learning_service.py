"""Continuous learning service — updates TM and glossary when segments are approved."""

from sqlalchemy.orm import Session
from app.models.segment import Segment
from app.services.tm_service import add_to_tm


def on_segment_approved(segment: Segment, db: Session):
    """
    Triggered after a segment is approved by a reviewer.
    1. Add the approved source-target pair to Translation Memory (FAISS).
    2. Future: auto-extract glossary candidates from edited segments.
    """
    if segment.source_text and segment.target_text:
        add_to_tm(
            source_text=segment.source_text,
            target_text=segment.target_text,
            project_id=segment.project_id,
            extra_meta={
                "segment_id": segment.id,
                "match_type": segment.match_type.value if segment.match_type else "manual",
            },
        )
