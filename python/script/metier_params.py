"""
Paramètres métier PSDRF — source unique et traçabilité.

- **PsdrfListes.xlsx** (import → ``psdrfCodes.pkl`` via ``psdrf_codes.py``) :
  tables de codes et seuils de catégories de diamètre par dispositif (onglet ``Cat``),
  référentiels (``CodeEssence``, ``CodeEcologie``, ``CodeDurete``, ``CodeEcorce``,
  ``CodeTypoArbres``, ``Tarifs``, ``EssReg``, …).
- **Classeur Excel du dispositif** (feuille ``Cycles`` → ``psdrfDonneesBrutes.pkl``) :
  ``DiamLim``, ``Coeff`` par placette / cycle — **bois vivant uniquement**.
- **Protocole PSDRF** (non stocké dans les listes) :
  diamètre minimal perche (7,5 cm), seuil **bois mort** debout / au sol (30 cm, indépendant de
  ``DiamLim``), rayons d'échantillonnage, etc.
"""

from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence, Union

import numpy as np
import pandas as pd

# --- Libellés catégories (protocole) ---
CAT_LABELS: tuple[str, ...] = ("PER", "PB", "BM", "GB", "TGB")

# --- Seuils par défaut si onglet Cat absent ou incomplet (valeurs nationales R) ---
_DEFAULT_THRESHOLDS: dict[str, float] = {
    "PB": 17.5,
    "BM": 27.5,
    "GB": 47.5,
    "TGB": 67.5,
}

# --- Protocole (non lus depuis Excel listes / dispositif) ---
DIAM_PERCHE_MIN = 7.5  # cercle plein : Nha si Diam1 >= 7,5 et Dist <= Rayon
DIAM_BM_SPLIT = 30.0  # bois mort (BMP/BMS) : toujours 30 cm, sans DiamLim
DEFAULT_LIVING_PRECOMPTABLE_LIMIT = 30.0  # si DiamLim et Coeff absents (bois vivant)
COEFF_TO_DIAM_LIM_FACTOR = 10.0  # repli vivant : Coeff × 10
RAYON_ARBRE_DEFAULT = 10.0
RAYON_BMP_LARGE = 20.0
RAYON_PFA_BMS = 13.8
CAT_UPPER_ARBRES = 200.0
CAT_UPPER_BMS = 500.0

# Rétrocompatibilité imports existants
DEFAULT_CAT_BREAKS: list[float] = [0.0, *_DEFAULT_THRESHOLDS.values(), CAT_UPPER_ARBRES]

# Registre documentaire (récap utilisateur)
PARAM_SOURCES: dict[str, str] = {
    "Cat.PB|BM|GB|TGB": "PsdrfListes.xlsx → onglet Cat → psdrfCodes.pkl",
    "CodeEssence": "PsdrfListes.xlsx → CodeEssence",
    "CodeEcologie": "PsdrfListes.xlsx → CodeEcologie",
    "CodeDurete": "PsdrfListes.xlsx → CodeDurete",
    "CodeEcorce": "PsdrfListes.xlsx → CodeEcorce",
    "CodeTypoArbres": "PsdrfListes.xlsx → CodeTypoArbres",
    "Tarifs": "PsdrfListes.xlsx → Tarifs",
    "EssReg": "PsdrfListes.xlsx → EssReg",
    "DiamLim": "dispositif → Cycles (bois vivant : seuil précomptage si renseigné)",
    "Coeff": "dispositif → Cycles (bois vivant : repli seuil = Coeff×10 si DiamLim vide)",
    "DEFAULT_LIVING_PRECOMPTABLE_LIMIT": "protocole — 30 cm si DiamLim et Coeff vides (vivant)",
    "DIAM_PERCHE_MIN": "protocole PSDRF (7,5 cm — code R fixe)",
    "DIAM_BM_SPLIT": "protocole PSDRF (30 cm — bois mort uniquement)",
    "RAYON_*": "protocole PSDRF (prep_df / BMS — code R fixe)",
}


CodesLike = Optional[Mapping[str, Any]]


def get_cat_thresholds(
    codes: CodesLike = None,
    num_disp: Optional[int] = None,
) -> dict[str, float]:
    """Seuils PB, BM, GB, TGB pour un dispositif (onglet Cat des listes)."""
    out = dict(_DEFAULT_THRESHOLDS)
    if codes is None or num_disp is None:
        return out
    cat = codes.get("Cat")
    if not isinstance(cat, pd.DataFrame) or cat.empty:
        return out
    if "NumDisp" not in cat.columns:
        return out
    row = cat[cat["NumDisp"].astype(int) == int(num_disp)]
    if row.empty:
        return out
    row = row.iloc[0]
    for key in ("PB", "BM", "GB", "TGB"):
        if key in row.index and pd.notna(row[key]):
            out[key] = float(row[key])
    return out


def get_cat_breaks(
    codes: CodesLike = None,
    num_disp: Optional[int] = None,
    *,
    upper: float = CAT_UPPER_ARBRES,
) -> list[float]:
    """Bornes pd.cut : [0, PB, BM, GB, TGB, upper]."""
    th = get_cat_thresholds(codes, num_disp)
    return [0.0, th["PB"], th["BM"], th["GB"], th["TGB"], float(upper)]


def classify_diameter(
    diam: Union[pd.Series, np.ndarray, float],
    codes: CodesLike = None,
    num_disp: Optional[int] = None,
    *,
    upper: float = CAT_UPPER_ARBRES,
) -> pd.Series:
    breaks = get_cat_breaks(codes, num_disp, upper=upper)
    s = pd.Series(diam) if not isinstance(diam, pd.Series) else diam
    return pd.cut(
        s,
        bins=breaks,
        labels=list(CAT_LABELS),
        include_lowest=True,
        right=False,
    ).astype(str)


def assign_cat_column(
    df: pd.DataFrame,
    *,
    diam_col: str = "Diam1",
    codes: CodesLike = None,
    upper: float = CAT_UPPER_ARBRES,
) -> pd.Series:
    """Affecte Cat ligne à ligne si plusieurs NumDisp dans le jeu."""
    if df.empty or diam_col not in df.columns:
        return pd.Series(dtype=str)
    if codes is None or "NumDisp" not in df.columns:
        return classify_diameter(df[diam_col], codes=None, num_disp=None, upper=upper)
    parts: list[pd.Series] = []
    for nd, grp in df.groupby("NumDisp", sort=False):
        parts.append(
            classify_diameter(grp[diam_col], codes=codes, num_disp=int(nd), upper=upper)
        )
    return pd.concat(parts).reindex(df.index)


def living_wood_precomptable_threshold_series(df: pd.DataFrame) -> pd.Series:
    """
    Seuil perches / précomptables — bois vivant uniquement (ligne à ligne).

    1. DiamLim renseigné → DiamLim
    2. sinon Coeff renseigné → Coeff × 10
    3. sinon → 30 cm (DEFAULT_LIVING_PRECOMPTABLE_LIMIT)

    Ne pas utiliser pour le bois mort (BMP, BMS) : voir DIAM_BM_SPLIT.
    """
    if df.empty:
        return pd.Series(dtype=float)
    diam_lim = (
        pd.to_numeric(df["DiamLim"], errors="coerce")
        if "DiamLim" in df.columns
        else pd.Series(np.nan, index=df.index)
    )
    coeff = (
        pd.to_numeric(df["Coeff"], errors="coerce")
        if "Coeff" in df.columns
        else pd.Series(np.nan, index=df.index)
    )
    out = pd.Series(np.nan, index=df.index, dtype=float)
    has_lim = diam_lim.notna()
    out.loc[has_lim] = diam_lim.loc[has_lim]
    need_coeff = ~has_lim & coeff.notna()
    out.loc[need_coeff] = coeff.loc[need_coeff] * COEFF_TO_DIAM_LIM_FACTOR
    out.loc[out.isna()] = DEFAULT_LIVING_PRECOMPTABLE_LIMIT
    return out


def precomptable_threshold_series(
    df: pd.DataFrame,
    codes: CodesLike = None,
) -> pd.Series:
    """Alias : seuil vivant (``codes`` ignoré, conservé pour compatibilité d'appel)."""
    del codes
    return living_wood_precomptable_threshold_series(df)


def mask_perches(df: pd.DataFrame, codes: CodesLike = None) -> pd.Series:
    lim = living_wood_precomptable_threshold_series(df)
    diam = pd.to_numeric(df["Diam1"], errors="coerce")
    typ = df["Type"] if "Type" in df.columns else pd.Series(np.nan, index=df.index)
    return (diam < lim) & typ.isna()


def mask_precomptables(df: pd.DataFrame, codes: CodesLike = None) -> pd.Series:
    lim = living_wood_precomptable_threshold_series(df)
    diam = pd.to_numeric(df["Diam1"], errors="coerce")
    typ = df["Type"] if "Type" in df.columns else pd.Series(np.nan, index=df.index)
    return (diam >= lim) & typ.isna()


def format_cat_footnote(
    codes: CodesLike = None,
    num_disp: Optional[int] = None,
) -> str:
    """Légende catégories de diamètre à partir des seuils Cat (listes)."""
    th = get_cat_thresholds(codes, num_disp)
    pb, bm, gb, tgb = th["PB"], th["BM"], th["GB"], th["TGB"]
    return (
        f"PER (Perches) = diamètre compris entre {DIAM_PERCHE_MIN:g} cm et {pb:g} cm\\\\"
        f"PB (Petits Bois) = diamètre compris entre {pb:g} cm et {bm:g} cm\\\\"
        f"BM (Bois Moyens) = diamètre compris entre {bm:g} cm et {gb:g} cm\\\\"
        f"GB (Gros Bois) = diamètre compris entre {gb:g} cm et {tgb:g} cm\\\\"
        f"TGB (Très Gros Bois) = diamètre supérieur à {tgb:g} cm."
    )


def _first_num_disp(df: pd.DataFrame) -> Optional[int]:
    if "NumDisp" not in df.columns or df.empty:
        return None
    v = df["NumDisp"].dropna()
    if v.empty:
        return None
    return int(v.iloc[0])
