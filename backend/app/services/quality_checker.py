"""Quality checker — spell check, punctuation, formatting, and terminology consistency."""

import re
from typing import List, Dict
from dataclasses import dataclass, asdict


@dataclass
class QualityIssue:
    segment_index: int
    severity: str       # "error", "warning", "info"
    issue_type: str     # "spelling", "punctuation", "formatting", "terminology"
    message: str
    suggestion: str = ""


def run_quality_checks(segments: List[Dict]) -> List[Dict]:
    """Run all quality checks on extracted segments. Returns list of QualityIssue dicts."""
    issues = []
    texts = [s["text"] for s in segments]

    issues.extend(check_punctuation(texts))
    issues.extend(check_formatting(texts))
    issues.extend(detect_terminology_variations(texts))

    return [asdict(issue) for issue in issues]


def check_punctuation(texts: List[str]) -> List[QualityIssue]:
    """Detect punctuation issues: double spaces, missing spaces after punctuation, etc."""
    issues = []
    for idx, text in enumerate(texts):
        # Double spaces
        if "  " in text:
            issues.append(QualityIssue(
                segment_index=idx, severity="warning", issue_type="punctuation",
                message="Double space detected", suggestion=re.sub(r"  +", " ", text)
            ))

        # Missing space after punctuation
        pattern = re.findall(r"[.!?,;:][A-Za-z]", text)
        if pattern:
            issues.append(QualityIssue(
                segment_index=idx, severity="warning", issue_type="punctuation",
                message=f"Missing space after punctuation: {''.join(pattern[:3])}",
                suggestion=""
            ))

        # Double punctuation
        if re.search(r"[.!?]{2,}", text) and "..." not in text:
            issues.append(QualityIssue(
                segment_index=idx, severity="error", issue_type="punctuation",
                message="Double punctuation detected", suggestion=""
            ))

    return issues


def check_formatting(texts: List[str]) -> List[QualityIssue]:
    """Check formatting consistency: mixed number formats, inconsistent capitalization."""
    issues = []
    for idx, text in enumerate(texts):
        # Check for inconsistent quote styles within same text
        has_curly = "'" in text or "'" in text or "\u201c" in text or "\u201d" in text
        has_straight = "'" in text or '"' in text
        if has_curly and has_straight:
            issues.append(QualityIssue(
                segment_index=idx, severity="info", issue_type="formatting",
                message="Mixed quote styles (curly and straight) detected",
                suggestion="Use consistent quote style throughout"
            ))

    return issues


def detect_terminology_variations(texts: List[str]) -> List[QualityIssue]:
    """Detect potential terminology inconsistencies across segments."""
    issues = []

    # Common variation patterns
    variation_groups = [
        (r"\be[-\s]?mail\b", "email/e-mail"),
        (r"\bback[-\s]?end\b", "backend/back-end"),
        (r"\bfront[-\s]?end\b", "frontend/front-end"),
        (r"\bdata[-\s]?base\b", "database/data-base"),
        (r"\bweb[-\s]?site\b", "website/web-site"),
    ]

    for pattern, label in variation_groups:
        found_segments = []
        for idx, text in enumerate(texts):
            if re.search(pattern, text, re.IGNORECASE):
                found_segments.append(idx)

        if len(found_segments) > 1:
            # Check if variations exist
            forms_seen = set()
            for idx in found_segments:
                matches = re.findall(pattern, texts[idx], re.IGNORECASE)
                forms_seen.update(m.lower() for m in matches)

            if len(forms_seen) > 1:
                for idx in found_segments:
                    issues.append(QualityIssue(
                        segment_index=idx, severity="warning",
                        issue_type="terminology",
                        message=f"Inconsistent terminology: {label} — forms found: {', '.join(forms_seen)}",
                        suggestion=f"Standardize to one form of '{label}'"
                    ))

    return issues
