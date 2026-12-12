"""Split Persian contract text into clauses/articles (ماده/بند/تبصره)."""

from __future__ import annotations

import re

from .models import Clause
from .normalize import NUMBER_WORDS, normalize

_NUM = r"(?:\d+|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")"

# A heading line such as:
#   ماده ۳ ـ مبلغ قرارداد      بند ۲) پرداخت      تبصره ۱: ...
#   ماده سوم: مدت قرارداد      ۴- تعهدات طرفین
_HEADING_RE = re.compile(
    r"^\s*(?P<kind>ماده|بند|تبصره|فصل)\s*"
    r"(?P<num>" + _NUM + r"(?:م|ام)?)?"
    r"\s*[-ـ–—:.)\]]?\s*(?P<rest>.*)$"
)
_NUMBERED_RE = re.compile(r"^\s*(?P<num>\d{1,3})\s*[-.)]\s+(?P<rest>\S.*)$")

_ORDINALS = {"اول": 1, "دوم": 2, "سوم": 3, "چهارم": 4, "پنجم": 5,
             "ششم": 6, "هفتم": 7, "هشتم": 8, "نهم": 9, "دهم": 10}


def _is_heading(line: str) -> re.Match[str] | None:
    """Return the heading match for *line*, or None.

    Guards against body lines that merely mention «ماده ۵ قانون ...»:
    a heading must be reasonably short, or the remainder after the number
    must look like a title (short, no sentence-ending verb phrase is too
    fragile to test, so length is the practical signal).
    """
    m = _HEADING_RE.match(line)
    if m and (m.group("num") or len(line) <= 60):
        rest = m.group("rest") or ""
        # Long remainder = probably a body sentence starting with ماده N.
        if len(rest) <= 80:
            return m
    return None


def split_clauses(text: str) -> list[Clause]:
    """Split *text* into clauses.

    Strategy, in order:
    1. Lines starting with ماده/بند/تبصره/فصل + number start a new clause.
    2. If no such headings exist, numbered lines (``۱- ...``) are used.
    3. Otherwise blank-line-separated paragraphs become clauses.

    Text before the first heading (title, parties, preamble) is kept as a
    clause with an empty heading so nothing is silently dropped.
    """
    normalized = normalize(text)
    lines = [ln for ln in normalized.splitlines()]

    # Pass 1: ماده/بند headings.
    starts: list[tuple[int, str, str]] = []  # (line_no, heading, title)
    for i, line in enumerate(lines):
        m = _is_heading(line)
        if m:
            num = (m.group("num") or "").strip()
            heading = f"{m.group('kind')} {num}".strip()
            starts.append((i, heading, (m.group("rest") or "").strip()))

    # Pass 2: numbered lines, only if pass 1 found nothing.
    if not starts:
        for i, line in enumerate(lines):
            m = _NUMBERED_RE.match(line)
            if m:
                starts.append((i, f"بند {m.group('num')}", m.group("rest").strip()))

    clauses: list[Clause] = []
    if starts:
        first = starts[0][0]
        preamble = "\n".join(lines[:first]).strip()
        if preamble:
            clauses.append(Clause(index=0, heading="", title="مقدمه", text=preamble))
        for pos, (line_no, heading, title) in enumerate(starts):
            end = starts[pos + 1][0] if pos + 1 < len(starts) else len(lines)
            body_lines = lines[line_no:end]
            # Drop the heading line itself if the title was on it and the
            # remaining body is non-empty; keep full text otherwise.
            body = "\n".join(body_lines).strip()
            clauses.append(Clause(index=0, heading=heading, title=title, text=body))
    else:
        for para in re.split(r"\n\s*\n", normalized):
            para = para.strip()
            if para:
                clauses.append(Clause(index=0, heading="", title="", text=para))

    for i, clause in enumerate(clauses, start=1):
        clause.index = i
    return clauses
