"""Glossary model — enterprise terminology pairs."""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class GlossaryEntry(Base):
    __tablename__ = "glossary_entries"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    source_term = Column(String(500), nullable=False)
    target_term = Column(String(500), nullable=False)
    context = Column(Text, default="")       # Usage context or domain note
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="glossary_entries")
    creator = relationship("User", foreign_keys=[created_by])
