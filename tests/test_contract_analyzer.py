"""Tests for contract-analyzer-fa.

Written as unittest TestCases so they run both under pytest and with plain
``python -m unittest discover -s tests`` (no pytest install required).
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from contract_analyzer_fa import SAMPLE_CONTRACT, analyze, render_json, render_markdown
from contract_analyzer_fa.classifier import classify_clause
from contract_analyzer_fa.cli import main as cli_main
from contract_analyzer_fa.extract import extract_from_text
from contract_analyzer_fa.normalize import normalize, to_ascii_digits, to_fa_digits
from contract_analyzer_fa.splitter import split_clauses
from contract_analyzer_fa.web import render_page


class TestNormalize(unittest.TestCase):
    def test_persian_and_arabic_digits(self):
        self.assertEqual(to_ascii_digits("۱۴۰۵ و ١٢٣"), "1405 و 123")

    def test_arabic_letters_folded_and_zwnj(self):
        self.assertEqual(normalize("مي‌شود كتاب"), "می شود کتاب")

    def test_to_fa_digits(self):
        self.assertEqual(to_fa_digits(45), "۴۵")


class TestSplitter(unittest.TestCase):
    def test_splits_on_made_headings(self):
        text = "مقدمه قرارداد\n\nماده ۱ ـ موضوع\nمتن اول\n\nماده ۲ ـ مبلغ\nمتن دوم"
        clauses = split_clauses(text)
        self.assertEqual(len(clauses), 3)  # preamble + 2 articles
        self.assertEqual(clauses[1].heading, "ماده 1")
        self.assertEqual(clauses[1].title, "موضوع")
        self.assertEqual([c.index for c in clauses], [1, 2, 3])

    def test_splits_on_band_and_tabsareh(self):
        text = "بند ۱) پرداخت\nمتن\nتبصره ۱: توضیح\nمتن تبصره"
        clauses = split_clauses(text)
        self.assertEqual([c.heading for c in clauses], ["بند 1", "تبصره 1"])

    def test_numbered_fallback(self):
        clauses = split_clauses("۱- پرداخت مبلغ\n۲- فسخ قرارداد")
        self.assertEqual(len(clauses), 2)

    def test_paragraph_fallback(self):
        clauses = split_clauses("پاراگراف اول درباره پرداخت.\n\nپاراگراف دوم درباره فسخ.")
        self.assertEqual(len(clauses), 2)

    def test_body_line_mentioning_made_is_not_heading(self):
        long_line = "ماده ۵ قانون مدنی در خصوص اقامتگاه اشخاص مقرر می‌دارد که " + "توضیح " * 30
        clauses = split_clauses("ماده ۱ ـ موضوع\n" + long_line)
        self.assertEqual(len(clauses), 1)


class TestClassifier(unittest.TestCase):
    def test_detects_each_clause_type(self):
        cases = {
            "payment": "مبلغ قرارداد در سه قسط پرداخت می‌شود",
            "termination": "هر یک از طرفین حق فسخ قرارداد را دارد",
            "penalty": "وجه التزام تأخیر روزانه محاسبه می‌شود",
            "confidentiality": "اطلاعات محرمانه نباید افشا شود",
            "liability": "پیمانکار مسئول جبران خسارت است",
            "duration": "مدت قرارداد از تاریخ امضا آغاز می‌شود",
            "dispute": "اختلاف از طریق داوری حل و فصل می‌شود",
            "force_majeure": "در صورت فورس ماژور و قوه قاهره تعهدات متوقف می‌شود",
        }
        for expected, text in cases.items():
            with self.subTest(expected=expected):
                types, matched = classify_clause(text)
                self.assertIn(expected, types)
                self.assertTrue(matched[expected])  # evidence keywords present

    def test_unknown_clause_has_no_type(self):
        types, _ = classify_clause("این بند درباره موضوع کلی قرارداد است")
        self.assertEqual(types, [])


class TestExtract(unittest.TestCase):
    def test_amount_with_separators_and_scale(self):
        found = extract_from_text("مبلغ ۴۸۰٬۰۰۰٬۰۰۰ تومان و ۵۰ میلیون تومان دیگر")
        amounts = [e for e in found if e.kind == "amount"]
        self.assertEqual(amounts[0].value_toman, 480_000_000)
        self.assertEqual(amounts[1].value_toman, 50_000_000)

    def test_rial_converted_to_toman(self):
        found = extract_from_text("مبلغ ۱۰۰٬۰۰۰٬۰۰۰ ریال")
        self.assertEqual(found[0].value_toman, 10_000_000)

    def test_percent_forms(self):
        for text in ("۳۰ درصد", "٪۳۰", "30%"):
            with self.subTest(text=text):
                percents = [e for e in extract_from_text(text) if e.kind == "percent"]
                self.assertEqual(percents[0].value, 30)

    def test_dates_numeric_and_word(self):
        found = extract_from_text("از ۱۴۰۵/۰۹/۲۱ تا ۲۱ آذر ۱۴۰۶")
        dates = [e for e in found if e.kind == "date"]
        self.assertEqual(len(dates), 2)

    def test_durations_digit_and_word(self):
        found = extract_from_text("ظرف ۳۰ روز و حداکثر دو سال")
        durations = {(e.value, e.unit) for e in found if e.kind == "duration"}
        self.assertIn((30.0, "روز"), durations)
        self.assertIn((2.0, "سال"), durations)


class TestRisksAndReport(unittest.TestCase):
    def test_sample_contract_end_to_end(self):
        report = analyze(SAMPLE_CONTRACT)
        self.assertEqual(len(report.clauses), 11)  # preamble + 10 articles
        codes = {r.code for r in report.risks}
        self.assertIn("unilateral_termination", codes)
        self.assertIn("auto_renewal", codes)
        self.assertIn("heavy_penalty", codes)
        # Liability is capped in the sample, so it must NOT be flagged.
        self.assertNotIn("unlimited_liability", codes)
        self.assertEqual(report.risk_score,
                         min(100, sum(r.weight for r in report.risks)))
        self.assertEqual(report.missing_clause_types, [])

    def test_unlimited_liability_flagged_without_cap(self):
        report = analyze("ماده ۱ ـ مسئولیت\nپیمانکار مسئولیت نامحدود در جبران خسارت دارد.")
        self.assertIn("unlimited_liability", {r.code for r in report.risks})

    def test_missing_payment_and_dispute_flagged(self):
        report = analyze("ماده ۱ ـ موضوع\nموضوع قرارداد ارائه خدمات مشاوره است.")
        codes = {r.code for r in report.risks}
        self.assertIn("missing_payment_terms", codes)
        self.assertIn("missing_dispute_clause", codes)
        self.assertIn("payment", report.missing_clause_types)

    def test_heavy_penalty_threshold(self):
        mild = analyze("ماده ۱ ـ وجه التزام\nجریمه تأخیر ۱۰ درصد مبلغ قرارداد است. "
                       "مبلغ قرارداد ۱۰۰ میلیون تومان پرداخت می‌شود. "
                       "اختلاف با داوری حل می‌شود.")
        self.assertNotIn("heavy_penalty", {r.code for r in mild.risks})
        heavy = analyze("ماده ۱ ـ وجه التزام\nجریمه تأخیر ۶۰ درصد مبلغ قرارداد است. "
                        "مبلغ قرارداد ۱۰۰ میلیون تومان پرداخت می‌شود. "
                        "اختلاف با داوری حل می‌شود.")
        risk = next(r for r in heavy.risks if r.code == "heavy_penalty")
        self.assertEqual(risk.weight, 25)

    def test_score_capped_and_level(self):
        text = ("ماده ۱ ـ فسخ\nکارفرما حق فسخ یک‌طرفه دارد و مسئولیت نامحدود بر عهده "
                "پیمانکار است و قرارداد تمدید خودکار دارد و اسقاط کلیه خیارات شد.")
        report = analyze(text)
        self.assertLessEqual(report.risk_score, 100)
        self.assertIn(report.risk_level, ("high", "very_high"))

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            analyze("   \n  ")

    def test_json_report_is_valid_and_honest(self):
        data = json.loads(render_json(analyze(SAMPLE_CONTRACT)))
        self.assertEqual(data["engine"], "rule-based demo (no LLM)")
        self.assertIn("مشاوره حقوقی نیست", data["disclaimer_fa"])
        self.assertEqual(data["clause_count"], 11)

    def test_markdown_report_contents(self):
        md = render_markdown(analyze(SAMPLE_CONTRACT))
        self.assertIn("امتیاز ریسک", md)
        self.assertIn("فسخ یک‌طرفه", md)
        self.assertIn("atillai.ir", md)


class TestCliAndWeb(unittest.TestCase):
    def test_cli_demo_json(self, capsys=None):
        # Works under both pytest (capsys unused) and unittest: just check
        # the exit code; output shape is covered by report tests.
        self.assertEqual(cli_main(["demo", "--format", "json"]), 0)

    def test_cli_missing_file_returns_2(self):
        self.assertEqual(cli_main(["analyze", "/nonexistent/contract.txt"]), 2)

    def test_web_page_rtl_and_escaped(self):
        page = render_page(contract="<script>alert(1)</script>",
                           report=analyze(SAMPLE_CONTRACT))
        self.assertIn('dir="rtl"', page)
        self.assertIn("امتیاز ریسک", page)
        self.assertNotIn("<script>alert(1)</script>", page)  # escaped


if __name__ == "__main__":
    unittest.main()
