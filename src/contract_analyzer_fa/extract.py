"""Extract amounts, percentages, dates, and durations from clause text.

All extraction runs on normalized text (ASCII digits, ZWNJ as space), so
``۳۰ درصد``, ``٪۳۰`` and ``30%`` are all found by the same patterns.
"""

from __future__ import annotations

import re

from .models import Clause, Extraction
from .normalize import NUMBER_WORDS, normalize

_NUMBER = r"\d{1,3}(?:[,٬]\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"

_AMOUNT_RE = re.compile(
    r"(?P<num>" + _NUMBER + r")\s*"
    r"(?P<scale>میلیارد|میلیون|هزار)?\s*"
    r"(?P<unit>تومان|ریال)"
)
_PERCENT_RE = re.compile(
    r"(?:(?P<num1>" + _NUMBER + r")\s*(?:درصد|٪|%))"
    r"|(?:(?:٪|%)\s*(?P<num2>" + _NUMBER + r"))"
)
_DATE_NUMERIC_RE = re.compile(r"\b(?P<y>1[34]\d{2})[/\-.](?P<m>\d{1,2})[/\-.](?P<d>\d{1,2})\b")
_MONTHS = ("فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
           "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند")
_DATE_WORD_RE = re.compile(
    r"(?P<d>\d{1,2})\s+(?P<month>" + "|".join(_MONTHS) + r")\s+(?P<y>1[34]\d{2})"
)
_WORD_ALT = "|".join(sorted(NUMBER_WORDS, key=len, reverse=True))
_DURATION_RE = re.compile(
    r"(?P<num>\d+|" + _WORD_ALT + r")\s*"
    r"(?P<unit>روز|هفته|ماه|سال)(?:ه|ای)?\b"
)

_SCALE = {"هزار": 1_000, "میلیون": 1_000_000, "میلیارد": 1_000_000_000}


def _to_float(raw: str) -> float:
    return float(raw.replace(",", "").replace("٬", ""))


def extract_from_text(text: str, clause_index: int | None = None) -> list[Extraction]:
    """Extract all values from one block of text."""
    norm = normalize(text)
    found: list[Extraction] = []

    for m in _AMOUNT_RE.finditer(norm):
        value = _to_float(m.group("num")) * _SCALE.get(m.group("scale") or "", 1)
        unit = m.group("unit")
        found.append(Extraction(
            kind="amount", raw=m.group(0).strip(), clause_index=clause_index,
            value=value, unit=unit,
            value_toman=value if unit == "تومان" else value / 10,
        ))

    for m in _PERCENT_RE.finditer(norm):
        raw_num = m.group("num1") or m.group("num2")
        found.append(Extraction(
            kind="percent", raw=m.group(0).strip(), clause_index=clause_index,
            value=_to_float(raw_num), unit="درصد",
        ))

    for m in _DATE_NUMERIC_RE.finditer(norm):
        found.append(Extraction(
            kind="date", raw=m.group(0), clause_index=clause_index,
            value=None, unit="تاریخ شمسی",
        ))
    for m in _DATE_WORD_RE.finditer(norm):
        found.append(Extraction(
            kind="date", raw=m.group(0), clause_index=clause_index,
            value=None, unit="تاریخ شمسی",
        ))

    for m in _DURATION_RE.finditer(norm):
        raw_num = m.group("num")
        value = float(raw_num) if raw_num.isdigit() else float(NUMBER_WORDS[raw_num])
        found.append(Extraction(
            kind="duration", raw=m.group(0).strip(), clause_index=clause_index,
            value=value, unit=m.group("unit"),
        ))

    return found


def extract_all(clauses: list[Clause]) -> list[Extraction]:
    """Extract values clause by clause (keeps the clause reference)."""
    out: list[Extraction] = []
    for clause in clauses:
        out.extend(extract_from_text(clause.text, clause_index=clause.index))
    return out
