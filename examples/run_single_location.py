"""Compatibility wrapper for the root-level single-location runner.

Preferred command from the project root:
    python run_single_location.py
"""

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from run_single_location import main


if __name__ == "__main__":
    main()
