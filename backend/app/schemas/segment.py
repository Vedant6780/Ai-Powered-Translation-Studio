"""Pydantic schemas for Segment."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class SegmentResponse(BaseModel):
    id: int
    project_id: int
    order_index: int
    source_text: str
    target_text: str
    status: str
    match_type: Optional[str] = None
    match_score: Optional[float] = None
    structure_tag: str
    created_at: datetime

    class Config:
        from_attributes = True


class SegmentReview(BaseModel):
    action: str          # "accept", "edit", "reject"
    edited_text: Optional[str] = None


class SegmentTranslation(BaseModel):
    target_text: str
    match_type: str
    match_score: Optional[float] = None
