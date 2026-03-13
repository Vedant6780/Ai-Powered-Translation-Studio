"""Segment model — individual translation units."""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float, Enum as SAEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base


class SegmentStatus(str, enum.Enum):
    PENDING = "pending"
    TRANSLATED = "translated"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class MatchType(str, enum.Enum):
    EXACT = "exact"
    FUZZY = "fuzzy"
    NEW = "new"
    MANUAL = "manual"


class Segment(Base):
    __tablename__ = "segments"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    order_index = Column(Integer, nullable=False)           # Position in document
    source_text = Column(Text, nullable=False)
    target_text = Column(Text, default="")
    status = Column(SAEnum(SegmentStatus), default=SegmentStatus.PENDING)
    match_type = Column(SAEnum(MatchType), nullable=True)
    match_score = Column(Float, nullable=True)              # 0.0 - 1.0
    structure_tag = Column(String(50), default="paragraph") # heading, paragraph, list_item, table_cell
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    project = relationship("Project", back_populates="segments")
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    audit_logs = relationship("AuditLog", back_populates="segment", cascade="all, delete-orphan")
