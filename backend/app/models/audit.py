"""Audit log model — tracks all review actions."""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    segment_id = Column(Integer, ForeignKey("segments.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(50), nullable=False)  # "translated", "edited", "approved", "rejected"
    old_value = Column(Text, default="")
    new_value = Column(Text, default="")
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    segment = relationship("Segment", back_populates="audit_logs")
    user = relationship("User", back_populates="audit_logs")
