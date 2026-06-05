#!/usr/bin/env python
"""
Diagnostic Nha taillis — compare tiges, TabPla et Tableaux (un dispositif / cycle / classe).

Exemple :
  py -3 scripts/PermPSDRF2_py/diagnose_taillis_nha.py --rep D:\\mon_rep --disp 35 --cycle 1 --classe 10
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.io_storage import load_psdrf_tables_brutes, load_pickle
from python.script.io_paths import RDATA_TABLES_ELAB_PLAC, RDATA_TABLES_ELAB, tables_dir
from python.script.psdrf_agreg_arbres import load_psdrf_tables_elab_plac
from python.script.psdrf_agreg_placettes import load_psdrf_tables_elab


def _filt(df: pd.DataFrame, disp: int, cycle: int | None, classe: int | None) -> pd.DataFrame:
    out = df.copy()
    if "NumDisp" in out.columns:
        out = out[out["NumDisp"] == disp]
    if cycle is not None and "Cycle" in out.columns:
        out = out[pd.to_numeric(out["Cycle"], errors="coerce") == cycle]
    if classe is not None and "Classe" in out.columns:
        out = out[pd.to_numeric(out["Classe"], errors="coerce") == classe]
    return out


def _stem_summary(df: pd.DataFrame, label: str) -> None:
    print(f"\n--- {label} : tiges (table Taillis) ---")
    if df.empty:
        print("  (vide)")
        return
    nha = pd.to_numeric(df.get("Nha"), errors="coerce")
    print(f"  lignes: {len(df)}")
    print(f"  sum(Nha): {nha.sum():.4f}")
    print(f"  mean(Nha): {nha.mean():.4f}  median: {nha.median():.4f}")
    if "Limite" in df.columns:
        lim = pd.to_numeric(df["Limite"], errors="coerce")
        print(f"  Limite==1: {(lim == 1).sum()}  Limite NA: {lim.isna().sum()}  Nha=0: {(nha == 0).sum()}")
    for col in ("Diam1", "Dist", "Rayon", "Coeff", "DiamLim"):
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce")
            print(f"  {col}: min={s.min():.3g} max={s.max():.3g} NA={s.isna().sum()}")
    if "PoidsPlacette" not in df.columns and {"NumDisp", "NumPlac", "Cycle"}.issubset(df.columns):
        print("  (PoidsPlacette : voir table Placettes)")


def _tabpla_summary(df: pd.DataFrame, label: str) -> None:
    print(f"\n--- {label} : placettes (psdrfPlaTaillis_Classe) ---")
    if df.empty:
        print("  (vide)")
        return
    nha = pd.to_numeric(df.get("Nha"), errors="coerce")
    print(f"  placettes: {len(df)}")
    print(f"  sum(Nha) toutes placettes: {nha.sum():.4f}")
    print(f"  mean(Nha) entre placettes: {nha.mean():.4f}")
    print(df[["NumPlac", "Nha"]].head(10).to_string(index=False))


def _disp_summary(df: pd.DataFrame, label: str) -> None:
    print(f"\n--- {label} : dispositif (psdrfDispTaillis_Classe) ---")
    if df.empty:
        print("  (vide)")
        return
    print(df.to_string(index=False))


def main() -> None:
    p = argparse.ArgumentParser(description="Diagnostic Nha taillis")
    p.add_argument("--rep", type=Path, required=True)
    p.add_argument("--disp", type=int, required=True)
    p.add_argument("--cycle", type=int, default=1)
    p.add_argument("--classe", type=int, default=10)
    args = p.parse_args()

    brutes = load_psdrf_tables_brutes(args.rep)
    taillis = brutes.get("Taillis", pd.DataFrame())
    cycles = brutes.get("Cycles", pd.DataFrame())

    _stem_summary(_filt(taillis, args.disp, args.cycle, args.classe), "Python brut")

    # Nha théorique cercle 10 m (référence)
    print("\n--- Référence théorique ---")
    print(f"  Nha cercle R=10 m: {10000 / np.pi / 10**2:.4f}")
    print(f"  Nha cercle R=13,8 m: {10000 / np.pi / 13.8**2:.4f}")

    if not cycles.empty:
        c = cycles[(cycles["NumDisp"] == args.disp)]
        if "Cycle" in c.columns:
            c = c[pd.to_numeric(c["Cycle"], errors="coerce") == args.cycle]
        cols = [x for x in ("NumPlac", "Cycle", "Coeff", "DiamLim", "Rayon") if x in c.columns]
        if cols:
            print("\n--- Cycles (échantillonnage par placette) ---")
            print(c[cols].drop_duplicates().head(15).to_string(index=False))

    tab_pla = load_psdrf_tables_elab_plac(args.rep)
    pla = tab_pla.get("psdrfPlaTaillis_Classe", pd.DataFrame())
    _tabpla_summary(_filt(pla, args.disp, args.cycle, args.classe), "TabPla")

    tab_disp = load_psdrf_tables_elab(args.rep)
    disp_df = tab_disp.get("psdrfDispTaillis_Classe", pd.DataFrame())
    _disp_summary(_filt(disp_df, args.disp, args.cycle, None), "Tableaux")


if __name__ == "__main__":
    main()
