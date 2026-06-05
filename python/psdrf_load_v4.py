#!/usr/bin/env python
"""Point d'entrée pipeline PSDRF v4 (miroir psdrf_Load_V4.R)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Délégation vers run_load (étendre selon besoins)
from python.script.run_load import main

if __name__ == "__main__":
    main()
