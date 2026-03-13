"""Project and StyleRule models."""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum as SAEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base


class ToneProfile(str, enum.Enum):
    FORMAL = "formal"
    TECHNICAL = "technical"
    CASUAL = "casual"
    SOCIAL = "social"
    LEGAL = "legal"
    MEDICAL = "medical"


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, default="")
    source_lang = Column(String(10), nullable=False)  # e.g. "en"
    target_lang = Column(String(10), nullable=False)  # e.g. "fr"
    tone_profile = Column(SAEnum(ToneProfile), default=ToneProfile.FORMAL)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    owner = relationship("User", back_populates="projects")
    segments = relationship("Segment", back_populates="project", cascade="all, delete-orphan")
    glossary_entries = relationship("GlossaryEntry", back_populates="project", cascade="all, delete-orphan")
    style_rules = relationship("StyleRule", back_populates="project", cascade="all, delete-orphan")


class StyleRule(Base):
    __tablename__ = "style_rules"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    rule_type = Column(String(100), nullable=False)   # e.g. "punctuation", "capitalization", "tone"
    rule_value = Column(Text, nullable=False)          # e.g. "Use Oxford comma", "No contractions"
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="style_rules")
