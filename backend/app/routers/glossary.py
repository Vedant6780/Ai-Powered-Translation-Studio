"""Glossary router — CRUD for terminology entries."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.glossary import GlossaryEntry
from app.schemas.glossary import GlossaryCreate, GlossaryUpdate, GlossaryResponse
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/glossary", tags=["Glossary"])


@router.post("/{project_id}", response_model=GlossaryResponse, status_code=status.HTTP_201_CREATED)
def create_entry(project_id: int, data: GlossaryCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Add a glossary entry to a project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    entry = GlossaryEntry(
        project_id=project_id,
        source_term=data.source_term,
        target_term=data.target_term,
        context=data.context or "",
        created_by=user.id,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/{project_id}", response_model=List[GlossaryResponse])
def list_entries(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """List all glossary entries for a project."""
    return db.query(GlossaryEntry).filter(GlossaryEntry.project_id == project_id).order_by(GlossaryEntry.source_term).all()


@router.put("/{project_id}/{entry_id}", response_model=GlossaryResponse)
def update_entry(project_id: int, entry_id: int, data: GlossaryUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Update a glossary entry."""
    entry = db.query(GlossaryEntry).filter(GlossaryEntry.id == entry_id, GlossaryEntry.project_id == project_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Glossary entry not found")

    if data.source_term is not None:
        entry.source_term = data.source_term
    if data.target_term is not None:
        entry.target_term = data.target_term
    if data.context is not None:
        entry.context = data.context

    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/{project_id}/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(project_id: int, entry_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Delete a glossary entry."""
    entry = db.query(GlossaryEntry).filter(GlossaryEntry.id == entry_id, GlossaryEntry.project_id == project_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Glossary entry not found")
    db.delete(entry)
    db.commit()
