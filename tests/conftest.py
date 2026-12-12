"""Make the src-layout package importable when running pytest from a clone
without installing (CI installs the package, so this is a no-op there)."""

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
if SRC.is_dir() and str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
