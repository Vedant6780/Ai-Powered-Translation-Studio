"""Pydantic schemas for Project and StyleRule."""

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# --- Style Rule ---
class StyleRuleCreate(BaseModel):
    rule_type: str
    rule_value: str


class StyleRuleResponse(BaseModel):
    id: int
    rule_type: str
    rule_value: str

    class Config:
        from_attributes = True


# --- Project ---
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    source_lang: str
    target_lang: str
    tone_profile: Optional[str] = "formal"
    style_rules: Optional[List[StyleRuleCreate]] = []


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    tone_profile: Optional[str] = None


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: str
    source_lang: str
    target_lang: str
    tone_profile: str
    owner_id: int
    created_at: datetime
    style_rules: List[StyleRuleResponse] = []

    class Config:
        from_attributes = True


class ProjectListResponse(BaseModel):
    id: int
    name: str
    source_lang: str
    target_lang: str
    tone_profile: str
    created_at: datetime

    class Config:
        from_attributes = True
