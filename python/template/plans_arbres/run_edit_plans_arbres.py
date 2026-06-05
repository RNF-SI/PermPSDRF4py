#!/usr/bin/env python
"""Génère les plans d'arbres pour la remesure (PDF par dispositif)."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from python.script.psdrf_edit_plans_arbres import psdrf_edit_plans_arbres


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(
        description="Plans d'arbres PSDRF — remesure (miroir psdrf_EditPlansArbres.R)"
    )
    p.add_argument(
        "--project",
        type=Path,
        default=ROOT,
        help="Racine du dépôt PermPSDRF4py",
    )
    p.add_argument(
        "--rep",
        type=Path,
        default=None,
        help="Dossier out/{num}-{nom}/ ou Campagne{annee}/ (défaut : --project)",
    )
    p.add_argument(
        "--disp",
        type=int,
        nargs="+",
        required=True,
        help="Numéro(s) de dispositif (ex. 239)",
    )
    args = p.parse_args()
    rep = (args.rep or args.project).resolve()
    pdfs = psdrf_edit_plans_arbres(
        rep,
        disp_list=args.disp,
        rep_data=rep,
    )
    for pdf in pdfs:
        print(f"PDF : {pdf}")


if __name__ == "__main__":
    main()
