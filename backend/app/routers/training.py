"""Training router — import bilingual pairs to seed Translation Memory."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.services.auth_service import get_current_user
from app.services.tm_service import add_to_tm

router = APIRouter(prefix="/training", tags=["Training & Learning"])


class BilingualPair(BaseModel):
    source_text: str
    target_text: str


class BulkImportRequest(BaseModel):
    pairs: List[BilingualPair]


@router.post("/{project_id}/import")
def bulk_import_tm(
    project_id: int,
    data: BulkImportRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Import bilingual text pairs to seed the Translation Memory for a project.
    Accepts a JSON body with a list of source-target pairs.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    imported = 0
    for pair in data.pairs:
        if pair.source_text.strip() and pair.target_text.strip():
            add_to_tm(
                source_text=pair.source_text.strip(),
                target_text=pair.target_text.strip(),
                project_id=project_id,
                extra_meta={"match_type": "imported"},
            )
            imported += 1

    return {
        "project_id": project_id,
        "imported_pairs": imported,
        "total_submitted": len(data.pairs),
    }


@router.post("/{project_id}/import-file")
async def import_bilingual_file(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Import a TSV/CSV file of bilingual pairs (source\\ttarget per line).
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    content = (await file.read()).decode("utf-8", errors="ignore")
    lines = content.strip().split("\n")

    imported = 0
    for line in lines:
        # Support tab or comma separated
        parts = line.split("\t") if "\t" in line else line.split(",", 1)
        if len(parts) >= 2:
            source = parts[0].strip().strip('"')
            target = parts[1].strip().strip('"')
            if source and target:
                add_to_tm(
                    source_text=source,
                    target_text=target,
                    project_id=project_id,
                    extra_meta={"match_type": "imported"},
                )
                imported += 1

    return {
        "project_id": project_id,
        "imported_pairs": imported,
        "total_lines": len(lines),
    }
