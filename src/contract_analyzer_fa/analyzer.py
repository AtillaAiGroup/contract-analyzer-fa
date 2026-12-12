"""Top-level analysis pipeline: split -> classify -> extract -> risks."""

from __future__ import annotations

from .classifier import EXPECTED_TYPES, classify_clause, label_fa
from .extract import extract_all
from .models import AnalysisReport
from .risks import detect_risks, score_and_level
from .splitter import split_clauses


def analyze(text: str) -> AnalysisReport:
    """Analyze Persian contract *text* and return a structured report.

    Raises:
        ValueError: if *text* is empty or whitespace only.
    """
    if not text or not text.strip():
        raise ValueError("متن قرارداد خالی است / contract text is empty")

    clauses = split_clauses(text)
    type_counts: dict[str, int] = {}
    for clause in clauses:
        types, matched = classify_clause(clause.text)
        clause.types = types
        clause.type_labels_fa = [label_fa(t) for t in types]
        clause.matched_keywords = matched
        for t in types:
            type_counts[t] = type_counts.get(t, 0) + 1

    extractions = extract_all(clauses)
    risks = detect_risks(clauses, extractions, type_counts)
    score, level, level_fa = score_and_level(risks)
    missing = [t for t in EXPECTED_TYPES if type_counts.get(t, 0) == 0]

    return AnalysisReport(
        clauses=clauses,
        extractions=extractions,
        risks=risks,
        risk_score=score,
        risk_level=level,
        risk_level_fa=level_fa,
        clause_type_counts=type_counts,
        missing_clause_types=missing,
        char_count=len(text),
    )
