"""Command-line interface: ``atillai-contract``.

Examples:
    atillai-contract demo                     # analyze the bundled sample
    atillai-contract demo --write sample.txt  # write the sample contract
    atillai-contract analyze contract.txt --format md
    cat contract.txt | atillai-contract analyze -
    atillai-contract serve --port 8000        # Persian RTL web UI
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .analyzer import analyze
from .report import render_json, render_markdown
from .sample import SAMPLE_CONTRACT
from .web import serve


def _emit(text: str, fmt: str, out: str | None) -> int:
    try:
        report = analyze(text)
    except ValueError as exc:
        print(f"خطا: {exc}", file=sys.stderr)
        return 2
    rendered = render_json(report) if fmt == "json" else render_markdown(report)
    if out:
        Path(out).write_text(rendered, encoding="utf-8")
        print(f"گزارش در {out} نوشته شد "
              f"(امتیاز ریسک: {report.risk_score}/100 — {report.risk_level_fa})")
    else:
        print(rendered)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="atillai-contract",
        description="Persian contract clause/risk analyzer "
                    "(rule-based demo by AtillAI — not legal advice, no LLM).",
    )
    parser.add_argument("--version", action="version",
                        version=f"atillai-contract {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="analyze a .txt file or stdin ('-')")
    p_analyze.add_argument("file", help="path to a UTF-8 .txt contract, or '-' for stdin")
    p_analyze.add_argument("--format", choices=("json", "md"), default="md",
                           help="report format (default: md)")
    p_analyze.add_argument("--out", help="write the report to this file instead of stdout")

    p_demo = sub.add_parser("demo", help="analyze the bundled sample contract")
    p_demo.add_argument("--format", choices=("json", "md"), default="md")
    p_demo.add_argument("--out", help="write the report to this file instead of stdout")
    p_demo.add_argument("--write", metavar="PATH",
                        help="also write the sample contract text to PATH")

    p_serve = sub.add_parser("serve", help="serve the Persian RTL web UI")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "serve":
        serve(host=args.host, port=args.port)
        return 0

    if args.command == "demo":
        if args.write:
            Path(args.write).write_text(SAMPLE_CONTRACT, encoding="utf-8")
            print(f"قرارداد نمونه در {args.write} نوشته شد", file=sys.stderr)
        return _emit(SAMPLE_CONTRACT, args.format, args.out)

    # analyze
    if args.file == "-":
        text = sys.stdin.read()
    else:
        path = Path(args.file)
        if not path.is_file():
            print(f"خطا: فایل یافت نشد: {path}", file=sys.stderr)
            return 2
        text = path.read_text(encoding="utf-8")
    return _emit(text, args.format, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
