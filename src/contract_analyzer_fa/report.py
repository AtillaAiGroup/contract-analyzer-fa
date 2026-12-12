"""Render an :class:`AnalysisReport` as JSON or Persian Markdown."""

from __future__ import annotations

import json

from .classifier import label_fa
from .models import AnalysisReport
from .normalize import to_fa_digits

_KIND_FA = {"amount": "مبلغ", "percent": "درصد", "date": "تاریخ", "duration": "مدت"}


def render_json(report: AnalysisReport) -> str:
    """Serialize the report as pretty-printed UTF-8 JSON."""
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)


def render_markdown(report: AnalysisReport) -> str:
    """Render a human-readable Persian Markdown summary."""
    fa = to_fa_digits
    lines: list[str] = []
    lines.append("# گزارش تحلیل قرارداد")
    lines.append("")
    lines.append(f"- **امتیاز ریسک:** {fa(report.risk_score)} از {fa(100)} "
                 f"(سطح ریسک: {report.risk_level_fa})")
    lines.append(f"- **تعداد بندها:** {fa(len(report.clauses))}")
    lines.append(f"- **طول متن:** {fa(report.char_count)} نویسه")
    if report.missing_clause_types:
        missing = "، ".join(label_fa(t) for t in report.missing_clause_types)
        lines.append(f"- **بندهای مورد انتظارِ یافت‌نشده:** {missing}")
    lines.append("")

    lines.append("## سیگنال‌های ریسک")
    lines.append("")
    if not report.risks:
        lines.append("سیگنال ریسک مشخصی با قواعد این نسخه نمایشی یافت نشد.")
    for risk in report.risks:
        where = f" (بند {fa(risk.clause_index)})" if risk.clause_index else ""
        lines.append(f"### {risk.title_fa}{where} — وزن {fa(risk.weight)}")
        lines.append("")
        lines.append(risk.explanation_fa)
        if risk.evidence:
            lines.append("")
            lines.append(f"> {risk.evidence}")
        lines.append("")

    lines.append("## بندها")
    lines.append("")
    lines.append("| # | عنوان | نوع بند | کلیدواژه‌های یافت‌شده |")
    lines.append("|---|-------|---------|------------------------|")
    for clause in report.clauses:
        heading = fa(clause.heading) if clause.heading else "—"
        title = clause.title or "—"
        types = "، ".join(clause.type_labels_fa) or "نامشخص"
        keywords = "، ".join(
            kw for hits in clause.matched_keywords.values() for kw in hits
        ) or "—"
        lines.append(f"| {fa(clause.index)} | {heading} {title} | {types} | {keywords} |")
    lines.append("")

    lines.append("## مقادیر استخراج‌شده")
    lines.append("")
    if not report.extractions:
        lines.append("مبلغ، درصد، تاریخ یا مدتی یافت نشد.")
    else:
        lines.append("| نوع | مقدار | بند |")
        lines.append("|-----|-------|-----|")
        for ext in report.extractions:
            clause_ref = fa(ext.clause_index) if ext.clause_index else "—"
            lines.append(f"| {_KIND_FA.get(ext.kind, ext.kind)} | {fa(ext.raw)} | {clause_ref} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"*{report.disclaimer_fa}*")
    lines.append("")
    lines.append("*ساخته‌شده با نسخه نمایشی قاعده‌محور AtillAI — https://atillai.ir*")
    return "\n".join(lines) + "\n"
