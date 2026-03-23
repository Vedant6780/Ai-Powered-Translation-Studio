"""Document exporter — reconstructs original files with translated text."""

import os
import io
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException
from docx import Document

from app.models.segment import Segment, SegmentStatus

UPLOAD_DIR = "data/uploads"
EXPORT_DIR = "data/exports"

# Ensure directories exist
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)


def export_project_document(project_id: int, project_name: str, db: Session) -> str:
    """Reconstruct a translated document from segments and save it to EXPORT_DIR."""
    
    original_docx_path = os.path.join(UPLOAD_DIR, f"project_{project_id}.docx")
    has_original = os.path.exists(original_docx_path)

    # 1. Fetch all segments for the project, ordered exactly as they were parsed
    segments = db.query(Segment).filter(Segment.project_id == project_id).order_by(Segment.order_index).all()
    if not segments:
        raise ValueError("No segments found for this project.")
        
    # sanitize project_name
    safe_name = "".join(c for c in project_name if c.isalnum() or c in (' ', '-', '_')).strip()
    export_filename = f"translated_{safe_name}.docx"
    export_path = os.path.join(EXPORT_DIR, export_filename)

    if has_original:
        # In-place replacement
        _export_docx_inplace(original_docx_path, export_path, segments)
    else:
        # Generic generated DOCX (for PDFs or if original DOCX is missing)
        _export_generic_docx(export_path, segments)

    return export_path


def _export_docx_inplace(original_path: str, export_path: str, segments: list):
    """Reconstructs the DOCX by iterating nodes in the exact same deterministic order used during parsing."""
    doc = Document(original_path)
    
    segment_idx = 0
    total_segments = len(segments)
    
    def get_next_text():
        nonlocal segment_idx
        if segment_idx < total_segments:
            seg = segments[segment_idx]
            segment_idx += 1
            # Use target_text if available, else fallback to source_text
            return seg.target_text if seg.target_text else seg.source_text
        return ""

    # 1. Replace paragraph text (respecting headings and lists)
    for para in doc.paragraphs:
        if para.text.strip():
            new_text = get_next_text()
            # Clear existing runs and set new text in the first run to preserve paragraph style
            if para.runs:
                para.runs[0].text = new_text
                for r in para.runs[1:]:
                    r.text = ""
            else:
                para.add_run(new_text)

    # 2. Replace table cell text
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    new_text = get_next_text()
                    if cell.paragraphs:
                        cell.paragraphs[0].text = new_text
                        for p in cell.paragraphs[1:]:
                            p.text = ""
                    else:
                        cell.add_paragraph(new_text)

    doc.save(export_path)


def _export_generic_docx(export_path: str, segments: list):
    """Creates a basic DOCX for PDFs where in-place replacement isn't possible."""
    doc = Document()
    
    for seg in segments:
        text = seg.target_text if seg.target_text else seg.source_text
        
        if seg.structure_tag == "heading":
            doc.add_heading(text, level=1)
        elif seg.structure_tag == "list_item":
            doc.add_paragraph(text, style='List Bullet')
        else:
            doc.add_paragraph(text)
            
    doc.save(export_path)
