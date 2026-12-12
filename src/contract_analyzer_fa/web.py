"""Single-page Persian RTL web UI served by ``http.server`` (stdlib only).

White/orange AtillAI theme.  Paste a contract, submit, and see clauses,
extracted values, and risk signals.  No JavaScript framework, no external
assets, and the pasted text never leaves the local machine.
"""

from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from .analyzer import analyze
from .models import AnalysisReport
from .normalize import to_fa_digits
from .sample import SAMPLE_CONTRACT

_MAX_BODY = 2_000_000  # bytes; generous for a contract, stops abuse

_PAGE = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>تحلیل‌گر قرارداد | AtillAI</title>
<style>
  :root {{ --orange:#f97316; --orange-dark:#ea580c; --ink:#1f2937; --muted:#6b7280;
           --line:#fed7aa; --bg:#fff7ed; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Tahoma, Vazirmatn, sans-serif; background:var(--bg);
          color:var(--ink); line-height:1.9; }}
  header {{ background:#fff; border-bottom:3px solid var(--orange); padding:18px 24px; }}
  header h1 {{ margin:0; font-size:22px; }}
  header h1 span {{ color:var(--orange-dark); }}
  header p {{ margin:4px 0 0; color:var(--muted); font-size:13px; }}
  main {{ max-width:960px; margin:24px auto; padding:0 16px 48px; }}
  .card {{ background:#fff; border:1px solid var(--line); border-radius:14px;
           padding:20px; margin-bottom:18px; box-shadow:0 2px 10px rgba(249,115,22,.08); }}
  textarea {{ width:100%; min-height:260px; border:1px solid var(--line); border-radius:10px;
              padding:12px; font-family:inherit; font-size:14px; line-height:2; resize:vertical; }}
  button {{ background:var(--orange); color:#fff; border:0; border-radius:10px;
            padding:10px 28px; font-family:inherit; font-size:15px; cursor:pointer; }}
  button:hover {{ background:var(--orange-dark); }}
  .score {{ font-size:34px; font-weight:bold; color:var(--orange-dark); }}
  .risk {{ border-right:4px solid var(--orange); background:#fff7ed; border-radius:8px;
           padding:10px 14px; margin:10px 0; }}
  .risk b {{ color:var(--orange-dark); }}
  blockquote {{ margin:6px 0; color:var(--muted); font-size:13px; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th, td {{ border-bottom:1px solid #ffedd5; padding:8px; text-align:right; vertical-align:top; }}
  th {{ color:var(--orange-dark); }}
  .tag {{ display:inline-block; background:#ffedd5; color:#9a3412; border-radius:999px;
          padding:1px 10px; margin:2px; font-size:12px; }}
  footer {{ text-align:center; color:var(--muted); font-size:12px; padding:20px; }}
  a {{ color:var(--orange-dark); }}
</style>
</head>
<body>
<header>
  <h1>تحلیل‌گر قرارداد <span>AtillAI</span></h1>
  <p>نسخه نمایشی قاعده‌محور (rule-based) — بدون مدل زبانی؛ مشاوره حقوقی نیست.
     متن شما فقط روی همین دستگاه پردازش می‌شود.</p>
</header>
<main>
  <section class="card">
    <form method="post" action="/analyze">
      <label for="contract"><b>متن قرارداد را بچسبانید:</b></label>
      <textarea id="contract" name="contract" placeholder="ماده ۱ ـ ...">{contract}</textarea>
      <p><button type="submit">تحلیل قرارداد</button></p>
    </form>
  </section>
  {result}
</main>
<footer>ساخته‌شده با ❤ در <a href="https://atillai.ir">AtillAI — atillai.ir</a>
 · نسخه تولیدی با مدل زبانی در سایت اصلی</footer>
</body>
</html>
"""


def _render_result(report: AnalysisReport) -> str:
    fa = to_fa_digits
    parts: list[str] = ['<section class="card">']
    parts.append(
        f'<div>امتیاز ریسک: <span class="score">{fa(report.risk_score)}</span>'
        f' از {fa(100)} — سطح ریسک: <b>{html.escape(report.risk_level_fa)}</b>'
        f' · {fa(len(report.clauses))} بند</div>'
    )
    if report.risks:
        parts.append("<h2>سیگنال‌های ریسک</h2>")
        for risk in report.risks:
            where = f" (بند {fa(risk.clause_index)})" if risk.clause_index else ""
            parts.append(
                f'<div class="risk"><b>{html.escape(risk.title_fa)}{where}</b>'
                f" — وزن {fa(risk.weight)}<br>{html.escape(risk.explanation_fa)}"
                + (f"<blockquote>{html.escape(risk.evidence)}</blockquote>"
                   if risk.evidence else "")
                + "</div>"
            )
    else:
        parts.append("<p>سیگنال ریسک مشخصی یافت نشد.</p>")

    parts.append("<h2>بندها</h2><table><tr><th>#</th><th>عنوان</th><th>نوع بند</th></tr>")
    for clause in report.clauses:
        tags = "".join(f'<span class="tag">{html.escape(t)}</span>'
                       for t in clause.type_labels_fa) or "نامشخص"
        title = html.escape(f"{clause.heading} {clause.title}".strip() or "—")
        parts.append(f"<tr><td>{fa(clause.index)}</td><td>{title}</td><td>{tags}</td></tr>")
    parts.append("</table>")

    if report.extractions:
        parts.append("<h2>مقادیر استخراج‌شده</h2><p>")
        parts.append("".join(
            f'<span class="tag">{html.escape(fa(e.raw))}</span>'
            for e in report.extractions
        ))
        parts.append("</p>")
    parts.append(f"<p><small>{html.escape(report.disclaimer_fa)}</small></p>")
    parts.append("</section>")
    return "\n".join(parts)


def render_page(contract: str = "", report: AnalysisReport | None = None) -> str:
    """Render the full HTML page, optionally with an analysis result."""
    return _PAGE.format(
        contract=html.escape(contract),
        result=_render_result(report) if report is not None else "",
    )


class _Handler(BaseHTTPRequestHandler):
    server_version = "AtillAIContractDemo/0.1"

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass  # keep the demo console quiet

    def _send(self, body: str, content_type: str = "text/html; charset=utf-8",
              status: int = 200) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        if self.path in ("/", "/index.html"):
            self._send(render_page(contract=SAMPLE_CONTRACT))
        elif self.path == "/health":
            self._send('{"status": "ok"}', "application/json")
        else:
            self._send("یافت نشد", status=404)

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        if length > _MAX_BODY:
            self._send("متن بیش از حد بزرگ است", status=413)
            return
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        if self.path == "/api/analyze":
            try:
                text = str(json.loads(raw).get("contract", ""))
                report = analyze(text)
            except (ValueError, json.JSONDecodeError) as exc:
                self._send(json.dumps({"error": str(exc)}, ensure_ascii=False),
                           "application/json; charset=utf-8", status=400)
                return
            self._send(json.dumps(report.to_dict(), ensure_ascii=False),
                       "application/json; charset=utf-8")
            return
        if self.path != "/analyze":
            self._send("یافت نشد", status=404)
            return
        text = parse_qs(raw).get("contract", [""])[0]
        try:
            report = analyze(text)
        except ValueError:
            self._send(render_page(contract=text))
            return
        self._send(render_page(contract=text, report=report))


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Serve the web UI until interrupted (Ctrl+C)."""
    server = ThreadingHTTPServer((host, port), _Handler)
    print(f"تحلیل‌گر قرارداد AtillAI: http://{host}:{port}  (Ctrl+C برای توقف)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nمتوقف شد.")
    finally:
        server.server_close()
