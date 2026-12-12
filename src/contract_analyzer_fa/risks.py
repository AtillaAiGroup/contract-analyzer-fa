"""Transparent, weighted risk rules.

Every rule is a readable pattern + a fixed weight + a Persian explanation.
The risk score is simply the sum of triggered weights, capped at 100 —
there is no hidden model.  Weights are editorial choices for a demo, not
legal judgments; they are documented here and in the README.
"""

from __future__ import annotations

import re

from .models import Clause, Extraction, RiskSignal
from .normalize import normalize, to_fa_digits

# (code, title_fa, weight, pattern, explanation_fa)
_TEXT_RULES: tuple[tuple[str, str, int, str, str], ...] = (
    (
        "unilateral_termination", "فسخ یک‌طرفه", 20,
        r"فسخ یک ?طرفه|حق فسخ.{0,40}(?:بدون|هر زمان|به تشخیص)|"
        r"(?:کارفرما|طرف اول|شرکت).{0,60}حق فسخ",
        "در متن، حق فسخ یک‌طرفه یا فسخ بدون قید و شرط دیده می‌شود؛ "
        "طرف مقابل ممکن است بدون اخطار و جبران، قرارداد را پایان دهد.",
    ),
    (
        "unlimited_liability", "مسئولیت نامحدود / بدون سقف", 20,
        r"مسئولیت نامحدود|بدون سقف|مسئول جبران (?:کلیه|تمامی|همه) خسارت|"
        r"کلیه خسارات?.{0,30}بر عهده",
        "مسئولیت بدون سقف مشخص تعریف شده است؛ در قراردادهای متعارف سقف "
        "مسئولیت معمولاً به مبلغ قرارداد یا درصدی از آن محدود می‌شود.",
    ),
    (
        "auto_renewal", "تمدید خودکار", 10,
        r"تمدید خودکار|به صورت خودکار تمدید|خودبه ?خود تمدید",
        "قرارداد به‌صورت خودکار تمدید می‌شود؛ اگر قصد پایان همکاری دارید، "
        "مهلت اعلام عدم تمدید را در تقویم ثبت کنید.",
    ),
    (
        "waiver_of_rights", "اسقاط حق اعتراض / خیارات", 10,
        r"اسقاط (?:کلیه )?خیارات|حق هرگونه اعتراض.{0,20}سلب|"
        r"اسقاط حق اعتراض",
        "اسقاط خیارات یا سلب حق اعتراض در متن آمده است؛ این بند دامنه "
        "اعتراض حقوقی بعدی را محدود می‌کند.",
    ),
    (
        "late_payment_no_penalty", "نبود ضمانت اجرای تأخیر پرداخت", 8,
        r"تاخیر در پرداخت.{0,50}(?:موجب|باعث).{0,30}(?:نخواهد|نمی شود|نیست)",
        "برای تأخیر در پرداخت، ضمانت اجرایی پیش‌بینی نشده یا صراحتاً نفی "
        "شده است؛ وصول مطالبات در صورت تأخیر دشوارتر می‌شود.",
    ),
)


def _snippet(norm_text: str, match: re.Match[str], width: int = 90) -> str:
    start = max(0, match.start() - 25)
    end = min(len(norm_text), match.end() + 25)
    snippet = norm_text[start:end].replace("\n", " ").strip()
    return ("…" if start else "") + snippet[:width] + ("…" if end < len(norm_text) else "")


def detect_risks(
    clauses: list[Clause],
    extractions: list[Extraction],
    clause_type_counts: dict[str, int],
) -> list[RiskSignal]:
    """Apply all risk rules and return the triggered signals."""
    risks: list[RiskSignal] = []

    # 1) Pattern rules, evaluated per clause (keeps the clause reference).
    for clause in clauses:
        norm = normalize(clause.text)
        for code, title, weight, pattern, explanation in _TEXT_RULES:
            # A stated liability cap negates the "unlimited" reading.
            if (code == "unlimited_liability" and "سقف مسئولیت" in norm
                    and "بدون سقف" not in norm and "نامحدود" not in norm):
                continue
            m = re.search(pattern, norm)
            if m:
                risks.append(RiskSignal(
                    code=code, title_fa=title, weight=weight,
                    explanation_fa=explanation, clause_index=clause.index,
                    evidence=_snippet(norm, m),
                ))

    # 2) Heavy penalty percentage: a percent inside a penalty clause.
    penalty_clause_ids = {c.index for c in clauses if "penalty" in c.types}
    for ext in extractions:
        if ext.kind != "percent" or ext.value is None:
            continue
        if ext.clause_index not in penalty_clause_ids:
            continue
        if ext.value >= 50:
            weight = 25
        elif ext.value >= 20:
            weight = 15
        else:
            continue
        risks.append(RiskSignal(
            code="heavy_penalty", title_fa="وجه التزام / جریمه سنگین",
            weight=weight,
            explanation_fa=(
                f"در بند جریمه، درصد {to_fa_digits(int(ext.value))}٪ ذکر شده است؛ "
                "وجه التزام‌های بالای ۲۰٪ مبلغ قرارداد معمولاً سنگین تلقی "
                "می‌شوند و تناسب آن با خسارت واقعی باید بررسی شود."
            ),
            clause_index=ext.clause_index, evidence=ext.raw,
        ))

    # 3) Missing payment terms: no payment clause, or a payment clause
    #    without any amount anywhere in the contract.
    has_amount = any(e.kind == "amount" for e in extractions)
    if clause_type_counts.get("payment", 0) == 0:
        risks.append(RiskSignal(
            code="missing_payment_terms", title_fa="نبود بند پرداخت", weight=15,
            explanation_fa=(
                "هیچ بندی درباره مبلغ و نحوه پرداخت یافت نشد؛ مبلغ، زمان‌بندی "
                "و شرایط پرداخت باید صریح در قرارداد بیاید."
            ),
        ))
    elif not has_amount:
        risks.append(RiskSignal(
            code="missing_payment_amount", title_fa="نامشخص بودن مبلغ پرداخت",
            weight=10,
            explanation_fa=(
                "بند پرداخت وجود دارد اما هیچ مبلغ مشخصی (تومان/ریال) در متن "
                "یافت نشد؛ ابهام در مبلغ منشأ اختلاف است."
            ),
        ))

    # 4) Missing dispute-resolution clause.
    if clause_type_counts.get("dispute", 0) == 0:
        risks.append(RiskSignal(
            code="missing_dispute_clause", title_fa="نبود بند حل اختلاف",
            weight=8,
            explanation_fa=(
                "مرجع حل اختلاف (داوری یا دادگاه صالح) مشخص نشده است؛ در "
                "صورت بروز اختلاف، مسیر رسیدگی از پیش روشن نیست."
            ),
        ))

    # 5) Very long payment window mentioned in a payment clause.
    payment_clause_ids = {c.index for c in clauses if "payment" in c.types}
    for ext in extractions:
        if (ext.kind == "duration" and ext.unit == "روز"
                and ext.value is not None and ext.value >= 90
                and ext.clause_index in payment_clause_ids):
            risks.append(RiskSignal(
                code="long_payment_window", title_fa="مهلت پرداخت طولانی",
                weight=8,
                explanation_fa=(
                    f"مهلت پرداخت {to_fa_digits(int(ext.value))} روز ذکر شده "
                    "است؛ مهلت‌های ۹۰ روزه و بیشتر فشار نقدینگی ایجاد می‌کنند."
                ),
                clause_index=ext.clause_index, evidence=ext.raw,
            ))
            break  # one signal is enough

    # Stable order: heaviest first.
    risks.sort(key=lambda r: -r.weight)
    return risks


def score_and_level(risks: list[RiskSignal]) -> tuple[int, str, str]:
    """Return (score 0-100, level code, level label in Persian)."""
    score = min(100, sum(r.weight for r in risks))
    if score < 20:
        return score, "low", "کم"
    if score < 45:
        return score, "medium", "متوسط"
    if score < 70:
        return score, "high", "زیاد"
    return score, "very_high", "بسیار زیاد"
