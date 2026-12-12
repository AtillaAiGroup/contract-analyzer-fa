"""Typed data model for analysis results.

All results are plain dataclasses with ``to_dict()`` so the JSON report is a
faithful, lossless rendering of the in-memory report.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Clause:
    """One contract clause/article (ماده/بند) after splitting."""

    index: int  # 1-based position in the document
    heading: str  # e.g. "ماده ۳" or "" for preamble/paragraph fallback
    title: str  # short title after the heading, if any
    text: str  # original (un-normalized) clause text
    types: list[str] = field(default_factory=list)  # detected clause types
    type_labels_fa: list[str] = field(default_factory=list)
    matched_keywords: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Extraction:
    """A single extracted value (amount, percent, date, or duration)."""

    kind: str  # "amount" | "percent" | "date" | "duration"
    raw: str  # matched text in normalized form (ASCII digits)
    clause_index: int | None  # clause it came from, None = whole document
    value: float | None = None  # numeric value where meaningful
    unit: str | None = None  # e.g. "تومان", "درصد", "ماه"
    value_toman: float | None = None  # amounts normalized to Toman

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RiskSignal:
    """One flagged risk, with its transparent weight and Persian explanation."""

    code: str  # stable machine-readable code, e.g. "unilateral_termination"
    title_fa: str
    weight: int  # points contributed to the 0-100 risk score
    explanation_fa: str  # why this was flagged, in Persian
    clause_index: int | None = None
    evidence: str = ""  # short snippet from the (normalized) contract text

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AnalysisReport:
    """Full result of :func:`contract_analyzer_fa.analyze`."""

    clauses: list[Clause]
    extractions: list[Extraction]
    risks: list[RiskSignal]
    risk_score: int  # 0..100, sum of risk weights, capped
    risk_level: str  # "low" | "medium" | "high" | "very_high"
    risk_level_fa: str
    clause_type_counts: dict[str, int]
    missing_clause_types: list[str]  # expected types not found anywhere
    char_count: int
    disclaimer_fa: str = (
        "این گزارش حاصل تحلیل قاعده‌محور (rule-based) یک نسخه نمایشی است؛ "
        "مشاوره حقوقی نیست و جایگزین بررسی وکیل نمی‌شود."
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "risk_score": self.risk_score,
            "risk_level": self.risk_level,
            "risk_level_fa": self.risk_level_fa,
            "char_count": self.char_count,
            "clause_count": len(self.clauses),
            "clause_type_counts": self.clause_type_counts,
            "missing_clause_types": self.missing_clause_types,
            "clauses": [c.to_dict() for c in self.clauses],
            "extractions": [e.to_dict() for e in self.extractions],
            "risks": [r.to_dict() for r in self.risks],
            "disclaimer_fa": self.disclaimer_fa,
            "engine": "rule-based demo (no LLM)",
        }
