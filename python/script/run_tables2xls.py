#!/usr/bin/env python
"""Exporte TabPla / Tableaux vers Excel (un onglet par table)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.psdrf_tables2xls import (
    load_table_names_file,
    psdrf_tables2xls,
    psdrf_tables2xls_both,
    psdrf_tables2xls_r,
)


def main() -> None:
    p = argparse.ArgumentParser(
        description="Export des tables agrégées PSDRF vers Excel"
    )
    p.add_argument("--rep", type=Path, default=ROOT / "data", help="repPSDRF")
    p.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Fichier .xlsx (ou dossier si --source both)",
    )
    p.add_argument(
        "--style",
        choices=("r", "simple"),
        default="r",
        help=(
            "r=classeur type psdrf_Tables2Xls.R (Sommaire + Feuil1..n, TabPla+Tableaux) ; "
            "simple=un onglet par table (export rapide)"
        ),
    )
    p.add_argument(
        "--source",
        choices=("disp", "pla", "both"),
        default="disp",
        help="(style simple) disp=Tableaux, pla=TabPla, both=deux fichiers",
    )
    p.add_argument(
        "--all-nonempty",
        action="store_true",
        help="(style r) exporter toutes les tables non vides (max 254 feuilles)",
    )
    p.add_argument(
        "--per-disp",
        action="store_true",
        help="(style r) un classeur par dispositif au lieu d'un classeur combiné",
    )
    p.add_argument(
        "--disp",
        nargs="*",
        type=int,
        default=None,
        help="Filtrer les lignes sur NumDisp (ex: 239 205)",
    )
    p.add_argument(
        "--max-sheets",
        type=int,
        default=200,
        help="Onglets max par fichier (Excel limite 255 ; découpe en _part001, ...)",
    )
    p.add_argument(
        "--tables-file",
        type=Path,
        default=None,
        help=(
            "Fichier texte : un nom de table par ligne "
            "(ex. data/tables/tabpla_names_r_selection.txt)"
        ),
    )
    p.add_argument(
        "--include-groups",
        nargs="+",
        default=None,
        metavar="GROUPE",
        help=(
            "(style r) Ajoute les tables psdrfDisp<Groupe>* alignées sur la sélection "
            "placette/dispositif. Ex. Strate Habitat Groupe — ou all pour tous les "
            f"regroupements présents dans les données"
        ),
    )
    args = p.parse_args()
    rep = args.rep.resolve()

    table_names = None
    if args.tables_file is not None:
        tables_path = args.tables_file.resolve()
        table_names = load_table_names_file(tables_path)
        print(f"Liste de tables: {tables_path} ({len(table_names)} noms)")

    if args.style == "r":
        paths = psdrf_tables2xls_r(
            rep,
            out_path=args.out,
            disp_list=args.disp,
            table_names=table_names,
            all_nonempty=args.all_nonempty,
            include_groups=args.include_groups,
            combine_dispositifs=not args.per_disp,
        )
    elif args.source == "both":
        out_dir = args.out.resolve() if args.out else rep / "tables"
        paths = psdrf_tables2xls_both(
            rep,
            out_dir=out_dir,
            disp_list=args.disp,
            table_names=table_names,
            max_sheets_per_file=args.max_sheets,
        )
    else:
        paths = psdrf_tables2xls(
            rep,
            out_path=args.out,
            source=args.source,
            disp_list=args.disp,
            table_names=table_names,
            max_sheets_per_file=args.max_sheets,
        )

    print(f"Terminé : {len(paths)} fichier(s)")
    for path in paths:
        print(f"  {path}")


if __name__ == "__main__":
    main()
