#!/usr/bin/env python
"""Lance psdrf_agreg_arbres (etape 4 du pipeline)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.annexes import results_by_plot_from_table_names
from python.script.psdrf_agreg_arbres import psdrf_agreg_arbres


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--rep", type=Path, default=ROOT / "data")
    p.add_argument("--disp", nargs="*", type=int, default=None)
    p.add_argument(
        "--tables",
        nargs="*",
        default=None,
        help="Noms de tables psdrfPla* (sinon jeu par defaut)",
    )
    args = p.parse_args()
    rep = args.rep.resolve()
    results = None
    if args.tables:
        results = results_by_plot_from_table_names(args.tables)
    print(f"psdrf_agreg_arbres rep={rep} disp={args.disp or 'tous'}")
    tab = psdrf_agreg_arbres(rep, results_by_plot_to_get=results, disp_list=args.disp)
    print(f"Tables TabPla: {len(tab)} — ex. {sorted(tab.keys())[:5]}")


if __name__ == "__main__":
    main()
