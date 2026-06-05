#!/usr/bin/env python
"""Lance psdrf_agreg_placettes (etape 5 du pipeline)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.psdrf_agreg_placettes import psdrf_agreg_placettes


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--rep", type=Path, default=ROOT / "data")
    p.add_argument("--disp", nargs="*", type=int, default=None)
    p.add_argument(
        "--groups",
        nargs="*",
        default=None,
        help="Regroupements simples a calculer (ex: Strate Habitat Groupe)",
    )
    p.add_argument(
        "--keep-group",
        type=str,
        default=None,
        help=(
            "Si un regroupement multiple est demandé, conserve cette variable "
            "(ex: Habitat). Sinon, la premiere est gardee."
        ),
    )
    args = p.parse_args()
    print(f"psdrf_agreg_placettes rep={args.rep.resolve()} disp={args.disp or 'tous'}")
    groups_df = None
    if args.groups:
        groups_df = pd.DataFrame({"V1": args.groups})
    tab = psdrf_agreg_placettes(
        args.rep.resolve(),
        results_by_group_to_get=groups_df,
        disp_list=args.disp,
        keep_group=args.keep_group,
    )
    print(f"Tableaux: {len(tab)} — ex. {sorted(tab.keys())[:5]}")


if __name__ == "__main__":
    main()
