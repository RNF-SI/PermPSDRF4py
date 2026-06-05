"""Utilitaires partagés des chapitres carnet."""

from __future__ import annotations

import pandas as pd


def pick_cycle(df: pd.DataFrame, cycle: int) -> pd.DataFrame:
    """Filtre une table au cycle demandé (copie défensive)."""
    if not isinstance(df, pd.DataFrame) or df.empty:
        return pd.DataFrame()
    if "Cycle" not in df.columns:
        return df.copy()
    cyc = pd.to_numeric(df["Cycle"], errors="coerce")
    return df[cyc == int(cycle)].copy()


def safe_slug(v: object) -> str:
    """Slug sûr pour labels LaTeX / noms de fichiers."""
    s = str(v)
    out = []
    for ch in s:
        if ch.isalnum():
            out.append(ch)
        elif ch in (" ", "-", "_", "."):
            out.append("_")
    return "".join(out).strip("_") or "groupe"
