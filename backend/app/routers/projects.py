"""Projects router — CRUD for projects and style rules."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.user import User
from app.models.project import Project, StyleRule, ToneProfile
from app.schemas.project import (
    ProjectCreate, ProjectUpdate, ProjectResponse, ProjectListResponse, StyleRuleCreate, StyleRuleResponse
)
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Create a new translation project."""
    project = Project(
        name=data.name,
        description=data.description or "",
        source_lang=data.source_lang,
        target_lang=data.target_lang,
        tone_profile=ToneProfile(data.tone_profile) if data.tone_profile else ToneProfile.FORMAL,
        owner_id=user.id,
    )
    db.add(project)
    db.flush()

    for rule in (data.style_rules or []):
        db.add(StyleRule(project_id=project.id, rule_type=rule.rule_type, rule_value=rule.rule_value))

    db.commit()
    db.refresh(project)
    return project


@router.get("/", response_model=List[ProjectListResponse])
def list_projects(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """List all projects owned by the current user."""
    return db.query(Project).filter(Project.owner_id == user.id).order_by(Project.created_at.desc()).all()


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Get a single project by ID."""
    project = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(project_id: int, data: ProjectUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Update project metadata."""
    project = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if data.name is not None:
        project.name = data.name
    if data.description is not None:
        project.description = data.description
    if data.tone_profile is not None:
        project.tone_profile = ToneProfile(data.tone_profile)

    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Delete a project and all associated data."""
    project = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()


# --- Style Rules ---
@router.post("/{project_id}/style-rules", response_model=StyleRuleResponse, status_code=status.HTTP_201_CREATED)
def add_style_rule(project_id: int, data: StyleRuleCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Add a style rule to a project."""
    project = db.query(Project).filter(Project.id == project_id, Project.owner_id == user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    rule = StyleRule(project_id=project_id, rule_type=data.rule_type, rule_value=data.rule_value)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/{project_id}/style-rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_style_rule(project_id: int, rule_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Remove a style rule."""
    rule = db.query(StyleRule).filter(StyleRule.id == rule_id, StyleRule.project_id == project_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Style rule not found")
    db.delete(rule)
    db.commit()
