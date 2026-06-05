#!/usr/bin/env python
"""Contrôles de cohérence après chargement + comparaison optionnelle avec .Rdata R."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.id_arbre import summarize_id_arbre
from python.script.io_paths import OBJECTS_CODES, OBJECTS_DONNEES_BRUTES
from python.script.io_storage import load_psdrf_codes, load_psdrf_donnees_brutes


def _summary_df(name: str, df: pd.DataFrame) -> None:
    line = f"  {name}: {len(df)} lignes × {len(df.columns)} col."
    if "NumDisp" in df.columns and len(df) > 0:
        line += f" | NumDisp={sorted(df['NumDisp'].dropna().unique().tolist())}"
    if "Cycle" in df.columns and len(df) > 0:
        line += f" | cycles={sorted(df['Cycle'].dropna().unique().tolist())}"
    print(line)


def validate(rep: Path) -> None:
    codes = load_psdrf_codes(rep)
    brutes = load_psdrf_donnees_brutes(rep)

    print("=== psdrfCodes.pkl ===")
    for key in OBJECTS_CODES:
        if key not in codes:
            print(f"  MANQUANT: {key}")
        else:
            _summary_df(key, codes[key])

    print("\n=== psdrfDonneesBrutes.pkl ===")
    for key in OBJECTS_DONNEES_BRUTES:
        obj = brutes.get(key)
        if obj is None:
            print(f"  MANQUANT: {key}")
        elif isinstance(obj, pd.DataFrame):
            _summary_df(key, obj)
        else:
            print(f"  {key}: {type(obj)}")

    ida = brutes["IdArbres"]
    val = brutes["ValArbres"]
    if len(ida) > 0 and len(val) > 0:
        n_per_tree = val.groupby("IdArbre").size()
        print(
            f"\n  Lien permanent : {len(ida)} IdArbres, {len(val)} ValArbres "
            f"| mesures/arbre min={n_per_tree.min()} max={n_per_tree.max()} "
            f"médiane={n_per_tree.median():.0f}"
        )
        multi = (n_per_tree >= 2).sum()
        print(f"  Arbres suivis sur >=2 cycles : {multi}")
        if "IdArbreLocal" in ida.columns:
            print("\n=== IdArbre (global + local par dispositif) ===")
            summarize_id_arbre(ida, rep=rep)
        else:
            print(
                "\n  IdArbreLocal absent — relancer run_load.py "
                "(build_id_arbres a ete mis a jour)."
            )

    # Comparaison R (tables racine du dépôt, si présentes)
    r_codes = ROOT / "tables" / "psdrfCodes.Rdata"
    if r_codes.exists():
        try:
            import pyreadr
            rdata = pyreadr.read_r(str(r_codes))
            d_py = codes["Dispositifs"]
            d_r = rdata["Dispositifs"]
            print(f"\n=== Comparaison Dispositifs avec {r_codes.name} ===")
            print(f"  Python: {len(d_py)} lignes | R: {len(d_r)} lignes")
        except ImportError:
            print("\n(pyreadr absent — pas de comparaison R)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rep", type=Path, default=ROOT / "data")
    args = parser.parse_args()
    validate(args.rep.resolve())


if __name__ == "__main__":
    main()
