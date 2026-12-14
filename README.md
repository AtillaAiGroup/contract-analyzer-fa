# contract-analyzer-fa — تحلیل‌گر قرارداد فارسی

**A Persian contract clause/risk extraction demo: splits a contract into
ماده/بند clauses, labels each clause type, extracts amounts, dates and
durations, and flags risk signals with a transparent weighted score and
Persian explanations. Rule-based, zero dependencies, CLI + RTL web UI.**

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-orange)](#)
[![AtillAI](https://img.shields.io/badge/by-AtillAI-orange)](https://atillai.ir)

![Measured demo output on the bundled fictional contract: risk score 45/100 from three weighted signals, clause types detected and values extracted](docs/assets/results.svg)

![Architecture: normalize, split clauses, classify and extract, apply risk rules, render the report](docs/assets/architecture.svg)

*Figures are generated from a real run on the bundled fictional contract
(risk 45/100, 11 clauses) by
[`scripts/make_figures.py`](scripts/make_figures.py) — regenerate with
`pip install -e ".[figures]" && python scripts/make_figures.py`.*

> **Honest scope / دامنه صادقانه:** This is a **rule-based demo** — keyword
> patterns and regular expressions, **no LLM and no machine learning**. It is
> **not legal advice** and does not replace a lawyer's review. Every label
> shows the exact keywords that matched, and the risk score is a plain sum of
> documented weights, so you can audit every decision.
>
> این یک **نسخه نمایشی قاعده‌محور** است؛ **مدل زبانی (LLM) نیست** و
> **مشاوره حقوقی محسوب نمی‌شود**. نسخه تولیدی AtillAI با مدل زبانی در
> [atillai.ir](https://atillai.ir) ارائه می‌شود.

## چه کاری می‌کند؟ / What it does

- **تفکیک بندها** — متن قرارداد را بر اساس «ماده / بند / تبصره» (و در نبود
  آن‌ها، شماره‌گذاری یا پاراگراف) به بندها تقسیم می‌کند؛ مقدمه حذف نمی‌شود.
- **تشخیص نوع بند** — پرداخت، فسخ، وجه التزام/جریمه، محرمانگی، مسئولیت،
  مدت، حل اختلاف و فورس ماژور، همراه با کلیدواژه‌های یافت‌شده به‌عنوان شاهد.
- **استخراج مقادیر** — مبلغ (تومان/ریال، با «میلیون/میلیارد» و جداکننده
  هزارگان، نرمال‌شده به تومان)، درصد (`۳۰ درصد`، `٪۳۰`، `30%`)، تاریخ شمسی
  (`۱۴۰۵/۰۹/۲۱` و `۲۱ آذر ۱۴۰۵`) و مدت (`۱۲ ماه`، `دو سال`).
- **سیگنال‌های ریسک با امتیاز شفاف** — فسخ یک‌طرفه (۲۰)، مسئولیت نامحدود
  (۲۰)، وجه التزام سنگین ≥۲۰٪ (۱۵) و ≥۵۰٪ (۲۵)، نبود بند پرداخت (۱۵)،
  تمدید خودکار (۱۰)، اسقاط خیارات (۱۰)، نبود بند حل اختلاف (۸)، مهلت
  پرداخت ≥۹۰ روز (۸) و… امتیاز نهایی جمع وزن‌ها با سقف ۱۰۰ است؛ هر سیگنال
  توضیح فارسی و شاهد متنی دارد.
- **گزارش** — خروجی JSON (ساخت‌یافته، برای برنامه‌ها) و Markdown فارسی
  (برای انسان)، به‌علاوه رابط وب راست‌چین سفید/نارنجی.

## نصب / Install

Python 3.10+، بدون هیچ وابستگی خارجی (فقط کتابخانه استاندارد):

```bash
pip install git+https://github.com/AtillaAiGroup/contract-analyzer-fa.git
# or from a clone:
git clone https://github.com/AtillaAiGroup/contract-analyzer-fa.git
cd contract-analyzer-fa && pip install .
```

## استفاده / Usage

```bash
atillai-contract demo                          # analyze the bundled sample contract
atillai-contract demo --write sample.txt       # write the sample contract to a file
atillai-contract analyze contract.txt          # Persian Markdown report
atillai-contract analyze contract.txt --format json --out report.json
cat contract.txt | atillai-contract analyze - --format json   # stdin
atillai-contract serve                         # web UI at http://127.0.0.1:8000
atillai-contract serve --port 9000
```

رابط وب: متن قرارداد را بچسبانید و «تحلیل قرارداد» را بزنید؛ بندها،
مقادیر استخراج‌شده و سیگنال‌های ریسک نمایش داده می‌شوند. پردازش کاملاً
محلی است و متن از دستگاه شما خارج نمی‌شود. یک API ساده هم هست:
`POST /api/analyze` با بدنه `{"contract": "..."}` پاسخ JSON می‌دهد.

### Python API

```python
from contract_analyzer_fa import analyze, render_markdown

report = analyze(open("contract.txt", encoding="utf-8").read())
print(report.risk_score, report.risk_level_fa)     # e.g. 45 زیاد
for risk in report.risks:
    print(risk.code, risk.weight, risk.explanation_fa)
print(render_markdown(report))
```

## نمونه خروجی / Example output

خروجی واقعی `atillai-contract demo` روی قرارداد نمونهٔ داخل مخزن
([`examples/sample_contract.txt`](examples/sample_contract.txt) — قراردادی
خیالی که عمداً چند سیگنال ریسک دارد)، کوتاه‌شده:

```markdown
# گزارش تحلیل قرارداد

- **امتیاز ریسک:** ۴۵ از ۱۰۰ (سطح ریسک: زیاد)
- **تعداد بندها:** ۱۱

## سیگنال‌های ریسک

### فسخ یک‌طرفه (بند ۹) — وزن ۲۰
در متن، حق فسخ یک‌طرفه یا فسخ بدون قید و شرط دیده می‌شود؛ ...

### وجه التزام / جریمه سنگین (بند ۶) — وزن ۱۵
در بند جریمه، درصد ۳۰٪ ذکر شده است؛ ...

### تمدید خودکار (بند ۳) — وزن ۱۰
قرارداد به‌صورت خودکار تمدید می‌شود؛ ...

## بندها
| # | عنوان | نوع بند | کلیدواژه‌های یافت‌شده |
| ۴ | ماده ۳ مبلغ قرارداد و نحوه پرداخت | پرداخت و مبلغ | پرداخت، مبلغ قرارداد، پیش پرداخت، صورت وضعیت، قسط |
| ۱۰ | ماده ۹ فورس ماژور | فورس ماژور (قوه قاهره) | فورس ماژور، قوه قاهره، حوادث غیرمترقبه |
```

## معماری / Architecture

```
src/contract_analyzer_fa/
  normalize.py   # Persian/Arabic digit + letter normalization, ZWNJ handling
  splitter.py    # ماده/بند/تبصره clause splitting (numbered/paragraph fallback)
  classifier.py  # keyword-pattern clause types (8 types, with evidence)
  extract.py     # amounts / percents / Jalali dates / durations (regex)
  risks.py       # transparent weighted risk rules + Persian explanations
  analyzer.py    # pipeline: split -> classify -> extract -> risks
  report.py      # JSON + Persian Markdown rendering
  sample.py      # bundled fictional sample contract
  web.py         # stdlib http.server RTL web UI (white/orange)
  cli.py         # atillai-contract: analyze / demo / serve
```

محدودیت‌های شناخته‌شده: الگوهای کلیدواژه‌ای ممکن است بندهایی با ادبیات
متفاوت را از دست بدهند یا اشتباه برچسب بزنند؛ وزن‌های ریسک انتخاب‌های
نمایشی‌اند، نه قضاوت حقوقی؛ متن اسکن‌شده/OCR و فایل Word/PDF پشتیبانی
نمی‌شود (ورودی، متن ساده UTF-8 است).

## تست‌ها / Tests

```bash
pip install pytest && python -m pytest -q
# بدون pytest هم اجرا می‌شود:
python -m unittest discover -s tests
```

## نسخه تولیدی / Production version

این مخزن لایهٔ شفاف و قابل‌ممیزیِ تفکیک بند و استخراج را نشان می‌دهد.
نسخه تولیدی AtillAI — تحلیل عمیق‌تر قرارداد با مدل زبانی، خلاصه‌سازی و
پاسخ به پرسش دربارهٔ بندها — در **[atillai.ir](https://atillai.ir)**
ارائه می‌شود. برای پروژه‌های مشابه (پردازش اسناد فارسی، RAG، چت‌بات)
از همان سایت با ما در تماس باشید.

This repository demonstrates the transparent clause-splitting/extraction
layer. The production AtillAI service (LLM-based contract analysis) is at
**[atillai.ir](https://atillai.ir)**.

## مجوز / License

MIT — see [LICENSE](LICENSE). © AtillAI.
