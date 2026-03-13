"""Pydantic schemas for Glossary."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class GlossaryCreate(BaseModel):
    source_term: str
    target_term: str
    context: Optional[str] = ""


class GlossaryUpdate(BaseModel):
    source_term: Optional[str] = None
    target_term: Optional[str] = None
    context: Optional[str] = None


class GlossaryResponse(BaseModel):
    id: int
    project_id: int
    source_term: str
    target_term: str
    context: str
    created_at: datetime

    class Config:
        from_attributes = True
