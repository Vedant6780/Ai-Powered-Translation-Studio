"""Document parser — PDF and DOCX text extraction with structure preservation."""

import io
from typing import List, Dict


def parse_document(filename: str, content: bytes) -> List[Dict]:
    """
    Parse a document and extract text segments with structural tags.
    Returns a list of dicts: [{"text": "...", "tag": "paragraph|heading|list_item|table_cell"}]
    """
    if filename.endswith(".pdf"):
        return _parse_pdf(content)
    elif filename.endswith(".docx"):
        return _parse_docx(content)
    else:
        raise ValueError(f"Unsupported file type: {filename}")


def _parse_pdf(content: bytes) -> List[Dict]:
    """Extract text from PDF using pdfplumber with structure heuristics."""
    import pdfplumber

    segments = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            # Extract text
            text = page.extract_text()
            if not text:
                continue

            lines = text.split("\n")
            for line in lines:
                line = line.strip()
                if not line:
                    continue

                # Heuristic: short uppercase lines are likely headings
                tag = "paragraph"
                if len(line) < 80 and line.isupper():
                    tag = "heading"
                elif line.startswith(("•", "-", "●", "○", "*")):
                    tag = "list_item"
                elif line[0].isdigit() and "." in line[:4]:
                    tag = "list_item"

                segments.append({"text": line, "tag": tag})

            # Extract tables
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    for cell in row:
                        if cell and cell.strip():
                            segments.append({"text": cell.strip(), "tag": "table_cell"})

    return segments


def _parse_docx(content: bytes) -> List[Dict]:
    """Extract text from DOCX using python-docx with style-based tagging."""
    from docx import Document

    doc = Document(io.BytesIO(content))
    segments = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        style_name = (para.style.name or "").lower()

        if "heading" in style_name:
            tag = "heading"
        elif "list" in style_name or "bullet" in style_name:
            tag = "list_item"
        else:
            tag = "paragraph"

        segments.append({"text": text, "tag": tag})

    # Extract tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text = cell.text.strip()
                if text:
                    segments.append({"text": text, "tag": "table_cell"})

    return segments
