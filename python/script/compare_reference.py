#!/usr/bin/env python
"""
Résumé des archives R de référence (data/tables/205-tables, 23-tables).

Usage :
  python scripts/PermPSDRF2_py/compare_reference.py
  python scripts/PermPSDRF2_py/compare_reference.py --disp 205
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

# Permet l'exécution directe du script
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from python.script.io_paths import (  # noqa: E402
    OBJECTS_TABLES_BRUTES,
    reference_tables_dir,
)
from python.script.io_rdata import load_reference_tables  # noqa: E402


def _summarize_df(name: str, df: pd.DataFrame) -> str:
    parts = [f"  {name}: {len(df)} x {len(df.columns)}"]
    if "NumDisp" in df.columns:
        parts.append(f" NumDisp={df['NumDisp'].dropna().unique().tolist()}")
    if "Cycle" in df.columns and len(df) > 0:
        parts.append(f" cycles={sorted(df['Cycle'].dropna().unique().tolist())}")
    if "Nha" in df.columns and df["Nha"].notna().any():
        parts.append(f" Nha[0:3]={df['Nha'].dropna().head(3).tolist()}")
    return "".join(parts)


def _summarize_list(name: str, obj: object) -> str:
    if isinstance(obj, dict):
        keys = list(obj.keys())[:8]
        extra = f" ... (+{len(obj) - 8})" if len(obj) > 8 else ""
        return f"  {name}: dict({len(obj)}) ex. {keys}{extra}"
    return f"  {name}: {type(obj).__name__}"


def summarize_disp(num_disp: int | str) -> None:
    folder = reference_tables_dir(num_disp)
    print(f"\n{'=' * 60}")
    print(f"Dispositif {num_disp} — {folder}")
    print("=" * 60)

    if not folder.is_dir():
        print("  (dossier absent)")
        return

    for label, which in (
        ("Tables brutes", "brutes"),
        ("Tables élaborées placette", "elab_plac"),
        ("Tables élaborées groupes", "elab"),
    ):
        print(f"\n--- {label} ---")
        try:
            data = load_reference_tables(num_disp, which=which)
        except FileNotFoundError as err:
            print(f"  {err}")
            continue
        except ImportError as err:
            print(err)
            return

        for name, obj in sorted(data.items()):
            if isinstance(obj, pd.DataFrame):
                print(_summarize_df(name, obj))
            else:
                print(_summarize_list(name, obj))

    # Indices attendus pour les tests (connus via R)
    hints = {
        "205": {
            "Arbres": 137,
            "acct_bv": 0,
            "TabPla": 97,
        },
        "23": {
            "Arbres": 5741,
            "acct_bv": 10857,
        },
    }
    if str(num_disp) in hints:
        print("\n--- Cibles de test (sorties R connues) ---")
        for k, v in hints[str(num_disp)].items():
            print(f"  {k}: {v}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspecter les .Rdata de référence PSDRF")
    parser.add_argument(
        "--disp",
        nargs="*",
        default=["205", "23"],
        help="Numéros de dispositif (dossiers data/tables/{disp}-tables/)",
    )
    args = parser.parse_args()

    print("Objets attendus dans psdrfTablesBrutes.Rdata :")
    print(" ", ", ".join(OBJECTS_TABLES_BRUTES))

    for disp in args.disp:
        summarize_disp(disp)


if __name__ == "__main__":
    main()
