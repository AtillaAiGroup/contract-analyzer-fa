"""contract-analyzer-fa — Persian contract clause/risk extraction demo.

Rule-based and fully transparent: keyword patterns, regex extraction, and a
weighted risk score with Persian explanations.  No LLM, no machine learning,
no third-party dependencies.  The production version (LLM-based) lives at
https://atillai.ir — this package is an honest, inspectable demo of the
clause-splitting / extraction layer.
"""

from .analyzer import analyze
from .models import AnalysisReport, Clause, Extraction, RiskSignal
from .report import render_json, render_markdown
from .sample import SAMPLE_CONTRACT
from .splitter import split_clauses

__version__ = "0.1.0"
__all__ = [
    "analyze",
    "split_clauses",
    "render_json",
    "render_markdown",
    "SAMPLE_CONTRACT",
    "AnalysisReport",
    "Clause",
    "Extraction",
    "RiskSignal",
    "__version__",
]
