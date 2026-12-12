"""Persian text normalization helpers (standard library only).

The analyzer works on a *normalized copy* of the input so that keyword
patterns do not have to enumerate every spelling variant (Arabic ي/ك,
Persian/Arabic-Indic digits, tatweel, optional diacritics).  The original
text is always kept for display/evidence snippets.
"""

from __future__ import annotations

import re

# Persian (۰-۹) and Arabic-Indic (٠-٩) digits -> ASCII digits.
_DIGIT_MAP: dict[str, str] = {}
for _i in range(10):
    _DIGIT_MAP[chr(0x06F0 + _i)] = str(_i)  # ۰۱۲۳۴۵۶۷۸۹
    _DIGIT_MAP[chr(0x0660 + _i)] = str(_i)  # ٠١٢٣٤٥٦٧٨٩

_CHAR_MAP = {
    "ي": "ی",  # Arabic yeh -> Persian yeh
    "ك": "ک",  # Arabic kaf -> Persian kaf
    "ة": "ه",
    "ؤ": "و",
    "إ": "ا",
    "أ": "ا",
    "ٱ": "ا",
    "ۀ": "ه",
}

_DIACRITICS = re.compile(r"[ً-ٰٟـ]")  # harakat + tatweel
_WHITESPACE = re.compile(r"[ \t ]+")


def to_ascii_digits(text: str) -> str:
    """Convert Persian/Arabic-Indic digits in *text* to ASCII digits."""
    return "".join(_DIGIT_MAP.get(ch, ch) for ch in text)


_FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"


def to_fa_digits(value: object) -> str:
    """Render *value* with Persian digits (for reports/UI)."""
    return "".join(_FA_DIGITS[int(ch)] if ch.isdigit() else ch for ch in str(value))


def normalize(text: str) -> str:
    """Return a normalized copy of *text* for pattern matching.

    - Arabic letter variants folded to Persian forms
    - diacritics/tatweel removed
    - digits converted to ASCII
    - ZWNJ replaced by a plain space so ``می‌شود`` and ``می شود`` match alike
    - runs of spaces/tabs collapsed (newlines preserved: clause splitting
      depends on line structure)
    """
    text = "".join(_CHAR_MAP.get(ch, ch) for ch in text)
    text = _DIACRITICS.sub("", text)
    text = to_ascii_digits(text)
    text = text.replace("\u200c", " ")  # ZWNJ -> space
    lines = [_WHITESPACE.sub(" ", line).strip() for line in text.splitlines()]
    return "\n".join(lines)


# Persian number words used in durations / clause numbering.
NUMBER_WORDS: dict[str, int] = {
    "یک": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5, "شش": 6, "هفت": 7,
    "هشت": 8, "نه": 9, "ده": 10, "یازده": 11, "دوازده": 12, "پانزده": 15,
    "بیست": 20, "سی": 30, "چهل": 40, "پنجاه": 50, "شصت": 60, "نود": 90,
}
