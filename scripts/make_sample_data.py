"""Build the sample register. Run from the repo root:

python scripts/make_sample_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from variation_order_tracker.cli import (SAMPLE_COMPLETION,
                                         SAMPLE_CONTRACT_SUM, SAMPLE_PROJECT,
                                         sample_variations)
from variation_order_tracker.store import save_register

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "sample_register.json"
    save_register(out, SAMPLE_PROJECT, SAMPLE_CONTRACT_SUM,
                  SAMPLE_COMPLETION, sample_variations())
    print(f"Wrote {out}")
