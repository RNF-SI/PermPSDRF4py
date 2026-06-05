#!/usr/bin/env python
"""Exporte les archives pickle (tables/) vers .Rdata pour R."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.psdrf_pkl2rdata import ALL_ARCHIVE_KEYS, psdrf_pkl2rdata


def main() -> None:
    p = argparse.ArgumentParser(
        description=(
            "Convertit les pickles PSDRF en archives .Rdata "
            "(donnees brutes, tables brutes, elaborees placettes, elaborees)."
        )
    )
    p.add_argument(
        "--rep",
        type=Path,
        required=True,
        help="Repertoire de travail (ex. out/239-Aiguebelette)",
    )
    p.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Dossier de sortie (defaut: <rep>/tables_R)",
    )
    p.add_argument(
        "--which",
        nargs="+",
        choices=ALL_ARCHIVE_KEYS,
        default=list(ALL_ARCHIVE_KEYS),
        help="Archives a exporter (defaut: toutes)",
    )
    args = p.parse_args()
    rep = args.rep.resolve()

    print(f"Source: {rep / 'tables'}")
    paths = psdrf_pkl2rdata(rep, which=args.which, out_dir=args.out_dir)
    print("Fichiers:")
    for path in paths:
        print(f"  {path}")


if __name__ == "__main__":
    main()
