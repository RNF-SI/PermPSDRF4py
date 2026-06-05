"""Utilitaires de palette couleurs pour les graphiques du carnet."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd
from matplotlib.colors import is_color_like


R_TO_MPL_COLORS = {
    # Noms R/X11 frequemment presents dans les codes PSDRF
    "azure2": "#E0EEEE",
    "thistle2": "#EED2EE",
    "dodgerblue4": "#104E8B",
    "lightblue2": "#B2DFEE",
    "green3": "#00CD00",
    "orangered3": "#CD3700",
}


def normalize_r_color(color_name: Any) -> str:
    """Convertit une couleur R (si possible) en couleur matplotlib."""
    c = str(color_name).strip().lower()
    if not c or c in ("nan", "none"):
        return ""
    if c in R_TO_MPL_COLORS:
        return R_TO_MPL_COLORS[c]
    m = re.fullmatch(r"gr[ae]y(\d{1,3})", c)
    if m:
        val = max(0, min(100, int(m.group(1))))
        ch = int(round(255 * val / 100))
        return f"#{ch:02X}{ch:02X}{ch:02X}"
    return c


def build_essreg_palette(codes: dict[str, Any], num_disp: int) -> dict[str, str]:
    """
    Palette stable des EssReg pour le dispositif.

    Priorite:
    1) table EssReg (EssRegPar/Couleur) filtree sur NumDisp
    2) table CodeEssence (EssReg/Couleur)
    """
    palette: dict[str, str] = {}

    essreg_codes = codes.get("EssReg")
    if isinstance(essreg_codes, pd.DataFrame) and not essreg_codes.empty:
        ec = essreg_codes.copy()
        if "NumDisp" in ec.columns:
            ec = ec[ec["NumDisp"] == num_disp]
        if {"EssRegPar", "Couleur"}.issubset(ec.columns):
            ec = ec[["EssRegPar", "Couleur"]].dropna().drop_duplicates()
            for _, row in ec.iterrows():
                key = str(row["EssRegPar"])
                col = normalize_r_color(row["Couleur"])
                if is_color_like(col):
                    palette[key] = col

    if not palette:
        code_ess = codes.get("CodeEssence")
        if isinstance(code_ess, pd.DataFrame) and not code_ess.empty:
            ce = code_ess[["EssReg", "Couleur"]].dropna().drop_duplicates()
            for _, row in ce.iterrows():
                key = str(row["EssReg"])
                col = normalize_r_color(row["Couleur"])
                if is_color_like(col):
                    palette[key] = col

    return palette

