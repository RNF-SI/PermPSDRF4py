"""
Identifiants permanents IdArbre — alignement avec psdrf_Xls2Rdata.R / exports R.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from .io_paths import RDATA_TABLES_BRUTES, reference_tables_dir
from .io_rdata import load_rdata
from .psdrf_xls2data import ID_ARBRE_COLS

TREE_KEYS = ["NumDisp", "NumPlac", "NumArbre", "Cycle"]


def _harmonize_keys(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "NumPlac" in out.columns:
        out["NumPlac"] = out["NumPlac"].astype(str)
    for c in ("NumArbre", "Cycle", "NumDisp"):
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce")
    for c in ("Azimut", "Dist"):
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce").round(6)
    if "Essence" in out.columns:
        out["Essence"] = out["Essence"].astype(str).str.strip()
    return out


def compare_id_arbre_to_reference(
    id_arbres: pd.DataFrame,
    num_disp: int,
    rep: Path | None = None,
) -> dict[str, int | float | bool]:
    """
    Compare IdArbreLocal au IdArbre des tables R de reference (meme dispositif seul).
    """
    if rep is not None:
        folder = Path(rep) / "tables" / f"{num_disp}-tables"
    else:
        folder = reference_tables_dir(num_disp)
    r_path = folder / RDATA_TABLES_BRUTES
    out: dict[str, int | float | bool] = {
        "reference_found": r_path.exists(),
        "n_python": 0,
        "n_merged": 0,
        "id_match": 0,
        "ok": False,
    }
    if not r_path.exists() or "IdArbreLocal" not in id_arbres.columns:
        return out

    r_all = load_rdata(r_path)
    r_arb = r_all.get("Arbres")
    if not isinstance(r_arb, pd.DataFrame) or r_arb.empty:
        return out

    py = id_arbres[id_arbres["NumDisp"] == num_disp][ID_ARBRE_COLS + ["IdArbreLocal"]].copy()
    py = _harmonize_keys(py)
    r_map = (
        _harmonize_keys(r_arb)[ID_ARBRE_COLS + ["IdArbre"]]
        .drop_duplicates(subset=ID_ARBRE_COLS)
        .rename(columns={"IdArbre": "IdArbre_r"})
    )
    m = py.merge(r_map, on=ID_ARBRE_COLS, how="inner")
    out["n_python"] = len(py)
    out["n_merged"] = len(m)
    if len(m):
        out["id_match"] = int((m["IdArbreLocal"] == m["IdArbre_r"]).sum())
        out["ok"] = out["id_match"] == len(m)
    return out


def summarize_id_arbre(
    id_arbres: pd.DataFrame,
    disps: Iterable[int] | None = None,
    rep: Path | None = None,
) -> None:
    """Affiche IdArbre global vs local et la concordance avec les .Rdata de test."""
    if id_arbres.empty:
        print("  IdArbres : vide")
        return
    disps = list(disps) if disps else sorted(id_arbres["NumDisp"].dropna().unique())
    for d in disps:
        sub = id_arbres[id_arbres["NumDisp"] == d]
        g0, g1 = sub["IdArbre"].min(), sub["IdArbre"].max()
        l0, l1 = sub["IdArbreLocal"].min(), sub["IdArbreLocal"].max()
        print(
            f"  Disp {int(d)}: {len(sub)} identites | "
            f"IdArbre global {int(g0)}-{int(g1)} | IdArbreLocal {int(l0)}-{int(l1)}"
        )
        cmp = compare_id_arbre_to_reference(id_arbres, int(d), rep=rep)
        if cmp["reference_found"]:
            print(
                f"    vs R reference: {cmp['id_match']}/{cmp['n_merged']} "
                f"IdArbreLocal = IdArbre R"
                + (" OK" if cmp["ok"] else " ECART")
            )
