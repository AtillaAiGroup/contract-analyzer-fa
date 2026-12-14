#!/usr/bin/env python3
"""Regenerate docs/assets/{results,architecture}.svg from a real demo run.

Style: warm legal-dossier / parchment, serif type, burgundy + amber.
Every number is measured by running ``analyze(SAMPLE_CONTRACT)`` — the
bundled fictional contract — in this process.  Nothing is hard-coded
except English display labels for the clause-type / risk codes.

Usage (matplotlib is a figures-only dependency, not a runtime one):
    pip install -e ".[figures]"
    python scripts/make_figures.py
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Wedge

from contract_analyzer_fa import SAMPLE_CONTRACT, analyze

OUT = ROOT / "docs" / "assets"
INK, BURG, AMBER, SAND, PAPER, MUTED = (
    "#2b2118", "#7a1f2b", "#c07a1e", "#e8dcc4", "#fbf6ea", "#7a6a55")
TYPE_LABEL = {
    "payment": "Payment", "duration": "Duration", "penalty": "Penalty",
    "confidentiality": "Confidentiality", "liability": "Liability",
    "termination": "Termination", "force_majeure": "Force majeure",
    "dispute": "Dispute resolution",
}
RISK_LABEL = {
    "unilateral_termination": "Unilateral termination",
    "heavy_penalty": "Heavy penalty (30%)",
    "auto_renewal": "Automatic renewal",
}


def style() -> None:
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["DejaVu Serif", "Georgia"],
        "text.color": INK, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
        "xtick.color": MUTED, "ytick.color": INK, "svg.fonttype": "none",
        "figure.facecolor": PAPER, "axes.facecolor": PAPER,
        "savefig.facecolor": PAPER,
    })


def results(report) -> None:
    fig = plt.figure(figsize=(12, 4.3))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.82, 1.55, 1.2],
                          left=0.045, right=0.98, top=0.80, bottom=0.14,
                          wspace=0.48)
    fig.text(0.045, 0.93, "Bundled fictional contract — measured demo output",
             fontsize=15, fontweight="bold", color=BURG)
    fig.text(0.045, 0.875,
             f"Rule-based analysis of {report.char_count:,} characters · "
             f"{report.clause_count if hasattr(report, 'clause_count') else len(report.clauses)} clauses · "
             "not legal advice",
             fontsize=9.5, color=MUTED)

    # --- gauge: risk score on a 0-100 arc ---
    ax = fig.add_subplot(gs[0]); ax.set_axis_off(); ax.set_aspect("equal")
    ax.set_xlim(-1.25, 1.25); ax.set_ylim(-0.75, 1.25)
    ax.add_patch(Wedge((0, 0), 1.0, 0, 180, width=0.30, facecolor=SAND))
    ax.add_patch(Wedge((0, 0), 1.0, 180 - 1.8 * report.risk_score, 180,
                       width=0.30, facecolor=BURG))
    ax.text(0, 0.18, str(report.risk_score), ha="center", fontsize=34,
            fontweight="bold", color=BURG)
    ax.text(0, -0.22, f"risk score / 100\nlevel: {report.risk_level}",
            ha="center", va="top", fontsize=10, color=MUTED)
    ax.text(-1.02, -0.12, "0", ha="center", fontsize=9, color=MUTED)
    ax.text(1.02, -0.12, "100", ha="center", fontsize=9, color=MUTED)
    ax.set_title("Weighted score", fontsize=11, pad=2)

    # --- risk contributions (the weights that sum to the score) ---
    ax = fig.add_subplot(gs[1])
    risks = sorted(report.risks, key=lambda r: r.weight)
    labels = [f"{RISK_LABEL.get(r.code, r.code)} · cl.{r.clause_index}"
              for r in risks]
    bars = ax.barh(labels, [r.weight for r in risks],
                   color=[AMBER, "#a8542a", BURG][:len(risks)], height=0.55)
    for bar, r in zip(bars, risks):
        ax.text(r.weight + 0.6, bar.get_y() + bar.get_height() / 2,
                f"+{r.weight}", va="center", fontsize=11, fontweight="bold")
    ax.set_xlim(0, max(r.weight for r in risks) * 1.28)
    ax.set_xlabel("weight added to the score", fontsize=9.5)
    ax.set_title(f"{len(risks)} risk signals fired — weights sum to "
                 f"{sum(r.weight for r in risks)}", fontsize=11, loc="left")
    ax.tick_params(labelsize=9.5); ax.grid(axis="x", color=SAND)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)

    # --- clause types + extraction kinds ---
    ax = fig.add_subplot(gs[2])
    counts = sorted(report.clause_type_counts.items(), key=lambda kv: kv[1])
    bars = ax.barh([TYPE_LABEL.get(k, k) for k, _ in counts],
                   [v for _, v in counts], color="#8a6d3b", height=0.58)
    for bar, (_, v) in zip(bars, counts):
        ax.text(v + 0.08, bar.get_y() + bar.get_height() / 2, str(v),
                va="center", fontsize=10, fontweight="bold")
    kinds = Counter(e.kind for e in report.extractions)
    ax.set_xlim(0, max(v for _, v in counts) * 1.22)
    ax.set_xlabel("clauses carrying the label (multi-label)", fontsize=9.5)
    ax.set_title("Clause types detected", fontsize=11, loc="left")
    ax.tick_params(labelsize=9.5); ax.grid(axis="x", color=SAND)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    items = [f"{k} ×{v}" for k, v in sorted(kinds.items())]
    ax.text(0.98, 0.10,
            "extracted:\n" + " · ".join(items[:2]) + "\n" + " · ".join(items[2:]),
            transform=ax.transAxes, ha="right", fontsize=8.8, color=BURG,
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=SAND))

    fig.savefig(OUT / "results.svg")
    plt.close(fig)


def architecture(report) -> None:
    fig, ax = plt.subplots(figsize=(12, 3.7))
    ax.set_axis_off(); ax.set_xlim(0, 12); ax.set_ylim(0, 3.7)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.02)
    ax.text(0.15, 3.42, "How a contract becomes an auditable report",
            fontsize=15, fontweight="bold", color=BURG)
    ax.text(0.15, 3.08, "Every label keeps its matched keywords as evidence; "
            "the score is a plain sum of documented weights. No LLM, no ML.",
            fontsize=9.5, color=MUTED)
    kinds = Counter(e.kind for e in report.extractions)
    steps = [
        ("Persian contract\ntext", f"{report.char_count:,} chars\n(sample)"),
        ("Normalize", "digits · letters\nZWNJ handling"),
        ("Split clauses", f"article / clause headings\n→ {len(report.clauses)} clauses"),
        ("Classify + extract",
         f"{len(report.clause_type_counts)} clause types\n"
         f"{sum(kinds.values())} values extracted"),
        ("Risk rules", f"{len(report.risks)} signals fired\n"
         f"score {report.risk_score}/100"),
        ("Report", "JSON · Persian\nMarkdown · RTL web UI"),
    ]
    w, gap, y, h = 1.72, 0.24, 0.75, 1.75
    for i, (title, sub) in enumerate(steps):
        x = 0.15 + i * (w + gap)
        last = i == len(steps) - 1
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
            fc=BURG if last else "white", ec=BURG if i else AMBER, lw=1.6))
        ax.text(x + w / 2, y + h - 0.42, title, ha="center", va="center",
                fontsize=10.5, fontweight="bold",
                color="white" if last else BURG)
        ax.text(x + w / 2, y + 0.52, sub, ha="center", va="center",
                fontsize=8.8, color="#f3e2c7" if last else MUTED)
        if i < len(steps) - 1:
            ax.add_patch(FancyArrowPatch(
                (x + w + 0.02, y + h / 2), (x + w + gap - 0.02, y + h / 2),
                arrowstyle="-|>", mutation_scale=14, color=AMBER, lw=1.8))
    ax.text(0.15, 0.38, "Modules: normalize.py → splitter.py → classifier.py + "
            "extract.py → risks.py → report.py / web.py   ·   zero dependencies",
            fontsize=9, color=MUTED, family="monospace")
    fig.savefig(OUT / "architecture.svg")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    style()
    report = analyze(SAMPLE_CONTRACT)
    results(report)
    architecture(report)
    print(f"risk={report.risk_score} clauses={len(report.clauses)} "
          f"risks={len(report.risks)} extractions={len(report.extractions)}")
    print(f"wrote {OUT}/results.svg and {OUT}/architecture.svg")


if __name__ == "__main__":
    main()
