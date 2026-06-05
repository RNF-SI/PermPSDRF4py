#!/usr/bin/env python
"""Lance psdrf_calculs (étape 3 du pipeline)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.io_paths import PROJECT_ROOT
from python.script.psdrf_calculs import psdrf_calculs


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--project", type=Path, default=PROJECT_ROOT)
    p.add_argument(
        "--rep",
        type=Path,
        required=True,
        help="Dossier campagne out/…/Campagne{annee}/",
    )
    p.add_argument("--disp", nargs="*", type=int, default=None)
    args = p.parse_args()
    rep = args.rep.resolve()
    disp = args.disp
    print(f"psdrf_calculs rep={rep} disp={disp or 'tous'}")
    psdrf_calculs(rep, disp_list=disp)


if __name__ == "__main__":
    main()
