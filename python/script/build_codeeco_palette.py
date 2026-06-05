#!/usr/bin/env python3
"""
Génère template/carnet/data/codeeco_palette.json à partir de CodeEcologie.

À lancer après mise à jour de PsdrfListes.xlsx (run_load), pas à chaque carnet.

Exemples :
  python scripts/PermPSDRF2_py/build_codeeco_palette.py --codes out/239-Aiguebelette/tables/psdrfCodes.pkl
  python scripts/PermPSDRF2_py/build_codeeco_palette.py --excel chemin/PsdrfListes.xlsx
"""

from __future__ import annotations

import argparse
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from python.template.carnet.codeeco_palette import (  # noqa: E402
    build_palette_from_codeecologie,
    save_codeeco_palette,
)


def _load_code_ecologie(*, codes_pkl: Path | None, excel: Path | None):
    import pandas as pd

    if codes_pkl is not None:
        data = pickle.loads(codes_pkl.read_bytes())
        if isinstance(data, dict) and "CodeEcologie" in data:
            return data["CodeEcologie"]
        raise SystemExit(f"CodeEcologie introuvable dans {codes_pkl}")
    if excel is not None:
        from python.script.io_excel import read_sheet

        return read_sheet(
            excel,
            "CodeEcologie",
            ["Codification", "Code", "Descriptif", "Couleur"],
        )
    raise SystemExit("Indiquer --codes ou --excel")


def main() -> None:
    parser = argparse.ArgumentParser(description="Génère codeeco_palette.json")
    parser.add_argument("--codes", type=Path, help="psdrfCodes.pkl")
    parser.add_argument("--excel", type=Path, help="PsdrfListes.xlsx")
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "template" / "carnet" / "data" / "codeeco_palette.json",
    )
    args = parser.parse_args()
    if not args.codes and not args.excel:
        parser.error("Indiquer --codes ou --excel")

    ce = _load_code_ecologie(codes_pkl=args.codes, excel=args.excel)
    palette = build_palette_from_codeecologie(ce)
    out = save_codeeco_palette(palette, args.out)
    print(f"Palette écrite : {out} ({len(palette)} entrées)")


if __name__ == "__main__":
    main()
