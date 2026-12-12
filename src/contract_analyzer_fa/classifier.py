"""Keyword-pattern clause-type detection.

Deliberately transparent: every detected type lists the exact keywords that
matched, so a reviewer can see *why* a clause was labelled.  This is a
rule-based demo — no machine learning, no LLM.
"""

from __future__ import annotations

import re

from .normalize import normalize

# clause type -> (Persian label, keyword patterns on normalized text)
CLAUSE_TYPES: dict[str, tuple[str, tuple[str, ...]]] = {
    "payment": ("پرداخت و مبلغ", (
        "پرداخت", "مبلغ قرارداد", "پیش پرداخت", "پیشپرداخت", "صورت وضعیت",
        "اقساط", "قسط", "حق الزحمه", "دستمزد", "اجرت", "ثمن", "تسویه حساب",
        "واریز", "چک",
    )),
    "termination": ("فسخ و خاتمه", (
        "فسخ", "خاتمه قرارداد", "انحلال", "لغو قرارداد", "اقاله", "برهم زدن",
    )),
    "penalty": ("جریمه و وجه التزام", (
        "وجه التزام", "جریمه", "خسارت تاخیر", "خسارت تأخیر", "دیرکرد",
        "ضمانت اجرا",
    )),
    "confidentiality": ("محرمانگی", (
        "محرمانه", "عدم افشا", "افشا", "اسرار", "اطلاعات محرمانه",
    )),
    "liability": ("مسئولیت و جبران خسارت", (
        "مسئولیت", "جبران خسارت", "مسئول", "ضامن", "تعهد به جبران",
    )),
    "duration": ("مدت قرارداد", (
        "مدت قرارداد", "مدت اجرا", "مدت اعتبار", "از تاریخ", "تا تاریخ",
        "شروع قرارداد", "پایان قرارداد", "تمدید",
    )),
    "dispute": ("حل اختلاف", (
        "حل اختلاف", "اختلاف", "داوری", "داور", "مرجع قضایی", "دادگاه",
        "حل و فصل", "مراجع صالح",
    )),
    "force_majeure": ("فورس ماژور (قوه قاهره)", (
        "فورس ماژور", "قوه قاهره", "حوادث غیرمترقبه", "حادثه غیرمترقبه",
        "بلایای طبیعی",
    )),
}

# Types a typical services contract is expected to contain; absence is
# reported (and, for payment, scored as a risk).
EXPECTED_TYPES: tuple[str, ...] = (
    "payment", "termination", "duration", "dispute",
)


def classify_clause(text: str) -> tuple[list[str], dict[str, list[str]]]:
    """Return (types, matched_keywords) for one clause's text.

    Types are ordered by number of distinct matched keywords (strongest
    first), so ``types[0]`` is the primary type.
    """
    norm = normalize(text)
    matched: dict[str, list[str]] = {}
    for ctype, (_label, keywords) in CLAUSE_TYPES.items():
        hits = [kw for kw in keywords
                if re.search(r"(?<![\w])" + re.escape(kw), norm)]
        if hits:
            matched[ctype] = hits
    # Most keyword hits first; ties broken toward the more specific types
    # (a penalty clause mentioning پرداخت is still primarily a penalty).
    priority = {"penalty": 0, "termination": 1, "confidentiality": 2,
                "force_majeure": 3, "dispute": 4, "liability": 5,
                "duration": 6, "payment": 7}
    types = sorted(matched, key=lambda t: (-len(matched[t]), priority.get(t, 99)))
    return types, matched


def label_fa(clause_type: str) -> str:
    """Persian label for a clause type code."""
    return CLAUSE_TYPES.get(clause_type, (clause_type, ()))[0]
