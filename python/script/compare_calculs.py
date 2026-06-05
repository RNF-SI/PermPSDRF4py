#!/usr/bin/env python
"""Compare psdrfTablesBrutes Python vs reference R (205 / 23)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.io_paths import reference_tables_dir
from python.script.io_storage import load_psdrf_tables_brutes

try:
    import pyreadr
except ImportError:
    pyreadr = None


def _metrics(name: str, py_df: pd.DataFrame, r_df: pd.DataFrame) -> None:
    print(f"\n  {name}:")
    print(f"    Python: {len(py_df)} lignes | R: {len(r_df)} lignes")
    if len(py_df) == 0 and len(r_df) == 0:
        return
    if "NumDisp" in py_df.columns and len(py_df):
        print(f"    Python NumDisp: {sorted(py_df['NumDisp'].dropna().unique().tolist())}")
    for col in ("Nha", "Gha", "Vha"):
        if col in py_df.columns and col in r_df.columns and len(py_df) and len(r_df):
            sp = py_df[col].sum()
            sr = r_df[col].sum()
            diff = abs(sp - sr) / max(abs(sr), 1e-9) * 100
            print(f"    sum({col}) Py={sp:.4f} R={sr:.4f} ecart rel. {diff:.2f}%")


def compare_disp(rep: Path, num_disp: int) -> None:
    py_all = load_psdrf_tables_brutes(rep)
    r_path = reference_tables_dir(num_disp) / "psdrfTablesBrutes.Rdata"
    if not r_path.exists():
        print(f"Reference R absente: {r_path}")
        return
    if pyreadr is None:
        print("pyreadr requis")
        return
    r_all = pyreadr.read_r(str(r_path))
    print(f"\n{'='*50}\nDispositif {num_disp}\n{'='*50}")
    for key in (
        "Arbres", "Perches", "BMP", "BMSsup30", "BMSLineaires", "Reges", "Codes", "acct_bv",
    ):
        if key not in py_all or key not in r_all:
            continue
        py_df = py_all[key]
        r_df = r_all[key]
        if isinstance(py_df, pd.DataFrame) and isinstance(r_df, pd.DataFrame):
            if "NumDisp" in py_df.columns:
                py_df = py_df[py_df["NumDisp"] == num_disp]
            if "NumDisp" in r_df.columns:
                r_df = r_df[r_df["NumDisp"] == num_disp]
            _metrics(key, py_df, r_df)
            if key == "Codes" and len(py_df) and len(r_df):
                _compare_codes(py_df, r_df)
            if key == "acct_bv" and len(py_df) and len(r_df):
                _compare_acct_id_arbre(py_df, r_df)


def _harmonize_tree_keys(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["NumPlac"] = out["NumPlac"].astype(str)
    out["NumArbre"] = pd.to_numeric(out["NumArbre"], errors="coerce")
    out["Cycle"] = pd.to_numeric(out["Cycle"], errors="coerce")
    return out


def _compare_codes(py_df: pd.DataFrame, r_df: pd.DataFrame) -> None:
    keys = ["NumDisp", "NumPlac", "NumArbre", "Cycle", "CodeEcolo"]
    py = _harmonize_tree_keys(py_df)
    r = _harmonize_tree_keys(r_df)
    m = py.merge(r, on=keys, how="outer", indicator=True)
    n_uniq_py = len(py.drop_duplicates(subset=keys))
    n_uniq_r = len(r.drop_duplicates(subset=keys))
    print(f"    cles uniques: Py {n_uniq_py} | R {n_uniq_r}")
    inn = py.merge(r, on=keys, suffixes=("_py", "_r"))
    print(f"    jointure sur cles: {len(inn)} lignes (doublons symetriques possibles)")
    vha_ok = True
    if len(inn) and "Vha_py" in inn.columns and "Vha_r" in inn.columns:
        d = (inn["Vha_py"] - inn["Vha_r"]).abs()
        ok = (d < 1e-4) | (inn["Vha_py"].isna() & inn["Vha_r"].isna())
        vha_ok = int(ok.sum()) == len(inn)
        print(f"    Vha match: {int(ok.sum())} / {len(inn)}")
    only_py = int((m["_merge"] == "left_only").sum())
    only_r = int((m["_merge"] == "right_only").sum())
    if only_py or only_r:
        print(f"    ecarts: Py seul {only_py} | R seul {only_r}")
    elif not only_py and not only_r and vha_ok:
        print("    parite Codes OK")


def _compare_acct_id_arbre(py_df: pd.DataFrame, r_df: pd.DataFrame) -> None:
    """IdArbre exporte = IdArbreLocal (aligne reference R dispositif isole)."""
    keys = ["NumDisp", "NumPlac", "NumArbre", "Cycle"]
    py = py_df.copy()
    r = r_df.copy()
    for df in (py, r):
        df["NumPlac"] = df["NumPlac"].astype(str)
        df["NumArbre"] = pd.to_numeric(df["NumArbre"], errors="coerce")
        df["Cycle"] = pd.to_numeric(df["Cycle"], errors="coerce")
    m = py.merge(r[keys + ["IdArbre"]], on=keys, suffixes=("_py", "_r"), how="inner")
    if len(m) == 0:
        print("    IdArbre: fusion impossible (types / cles)")
        return
    ok = (m["IdArbre_py"] == m["IdArbre_r"]) | (
        m["IdArbre_py"].isna() & m["IdArbre_r"].isna()
    )
    print(f"    IdArbre (export) match {int(ok.sum())} / {len(m)}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--rep", type=Path, default=ROOT / "data")
    p.add_argument("--disp", nargs="*", type=int, default=[205, 23])
    args = p.parse_args()
    for d in args.disp:
        compare_disp(args.rep.resolve(), d)


if __name__ == "__main__":
    main()
