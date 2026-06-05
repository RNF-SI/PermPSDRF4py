#!/usr/bin/env python
"""Génère la coquille du carnet PSDRF (étape 0)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from python.template.carnet.psdrf_edit_carnet import psdrf_edit_carnet


def main() -> None:
    p = argparse.ArgumentParser(
        description="Carnet PSDRF — étape 0 (coquille LaTeX)"
    )
    p.add_argument(
        "--project",
        type=Path,
        default=ROOT,
        help="Racine du dépôt PermPSDRF4py (défaut : dossier du dépôt)",
    )
    p.add_argument(
        "--rep",
        type=Path,
        default=None,
        help="(Compat.) Alias de --project — racine du dépôt, pas le dossier campagne",
    )
    p.add_argument(
        "--disp",
        type=int,
        required=True,
        help="Numéro de dispositif (ex. 239)",
    )
    p.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Dossier campagne out/…/Campagne{annee}/ (défaut : détection auto)",
    )
    p.add_argument(
        "--pdf",
        action="store_true",
        help="Compiler en PDF avec pdflatex si installé",
    )
    p.add_argument(
        "--groups",
        nargs="+",
        default=None,
        help=(
            "Colonnes de regroupement des analyses (optionnel). "
            "Si absent, pas de section « Analyse par regroupement ». "
            "Ex: --groups Strate Habitat"
        ),
    )
    p.add_argument(
        "--no-conservation",
        action="store_true",
        help="Ne pas inclure le chapitre État de conservation (radar RNF).",
    )
    p.add_argument(
        "--ign",
        action="store_true",
        help="Inclure le chapitre comparaison IFN (CSV dans tables/IGN/).",
    )
    p.add_argument(
        "--ign-data-dir",
        type=Path,
        default=None,
        help="Répertoire des tables IGN (défaut : tables/IGN sous la racine projet).",
    )
    args = p.parse_args()
    project = args.rep.resolve() if args.rep is not None else args.project.resolve()
    tex = psdrf_edit_carnet(
        project,
        args.disp,
        rep_sav=args.out_dir,
        compile_pdf=args.pdf,
        groups=args.groups,
        include_conservation=not args.no_conservation,
        include_ign=args.ign,
        ign_data_dir=args.ign_data_dir,
    )
    print(f"Carnet .tex écrit : {tex}")
    pdf = tex.with_suffix(".pdf")
    if args.pdf and pdf.is_file():
        print(f"PDF : {pdf}")
    elif args.pdf:
        print("PDF non produit (pdflatex absent ou échec silencieux).")


if __name__ == "__main__":
    main()
