"""
Garde-fou EssReg — bois mort (OPS-013).

Règle : les tables ``psdrfDispBM_EssReg*`` portent des volumes **par groupe
d'essence** (souvent des moyennes au dispositif). Les additionner sans regroupement
(ex. somme brute de toutes les lignes) gonfle le total (double comptage, ×8–20).

Sources autorisées pour un total dispositif : ``psdrfDispBM_`` (colonne ``VhaBMT``).

Agrégations autorisées sur ``psdrfDispBM_EssRegClasse`` :
- ``groupby("EssReg")`` puis somme des composantes BMP/BMS (composition, parité R) ;
- ``groupby("Classe")`` puis somme sur EssReg (structure par classe, parité R).

Interdit : ``df[volume_cols].sum()`` sur toute la table sans ``groupby``.
"""

from __future__ import annotations

import warnings

import pandas as pd

BM_VOLUME_COMPONENTS = ("BMSinf", "BMSsup", "BMPinf", "BMPsup")
BM_DEVICE_TABLE = "psdrfDispBM_"
BM_CLASSE_TABLE = "psdrfDispBM_Classe"
BM_ESSREG_CLASSE_TABLE = "psdrfDispBM_EssRegClasse"
BM_ESSREG_TABLE = "psdrfDispBM_EssReg"

BM_ESSREG_EXPORT_TABLE_PREFIXES = (
    "psdrfDispBM_EssReg",
    "psdrfPlaBM_EssReg",
)

_EXPORT_NOTICE = (
    "ATTENTION (OPS-013) : ne pas sommer toutes les lignes pour un total dispositif ; "
    "volumes par groupe d'essence — utiliser psdrfDispBM_ ou grouper par EssReg/Classe."
)

_INFLATION_RATIO_WARN = 1.25


def bm_volume_components_present(df: pd.DataFrame) -> tuple[str, ...]:
    return tuple(c for c in BM_VOLUME_COMPONENTS if c in df.columns)


def bm_row_volume(row: pd.Series) -> float:
    if "VhaBMT" in row.index and pd.notna(row.get("VhaBMT")):
        return float(pd.to_numeric(row["VhaBMT"], errors="coerce") or 0.0)
    total = 0.0
    for col in BM_VOLUME_COMPONENTS:
        if col in row.index:
            total += float(pd.to_numeric(row.get(col), errors="coerce") or 0.0)
    return total


def bm_naive_sum_all_rows(df: pd.DataFrame) -> float:
    """Somme interdite (toutes lignes) — sert au contrôle et aux tests."""
    if df.empty:
        return 0.0
    if "VhaBMT" in df.columns:
        return float(pd.to_numeric(df["VhaBMT"], errors="coerce").fillna(0).sum())
    cols = bm_volume_components_present(df)
    if not cols:
        return 0.0
    return float(df[list(cols)].apply(pd.to_numeric, errors="coerce").fillna(0).sum().sum())


def aggregate_essreg_classe_by_essreg(df: pd.DataFrame) -> pd.DataFrame:
    """
    Volume par EssReg (somme des composantes sur les classes de diamètre).

    Parité R : ``CompoBoisMort`` (group_by EssReg, sum BMP/BMS).
    """
    if df.empty or "EssReg" not in df.columns:
        return pd.DataFrame()
    cols = bm_volume_components_present(df)
    if not cols:
        return pd.DataFrame()
    work = df.copy()
    for col in cols:
        work[col] = pd.to_numeric(work[col], errors="coerce").fillna(0.0)
    out = work.groupby("EssReg", as_index=False)[list(cols)].sum()
    out["Vha"] = out[list(cols)].sum(axis=1)
    return out[out["Vha"] > 0].sort_values("Vha", ascending=False)


def aggregate_essreg_classe_by_classe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Volume par Classe (somme des composantes sur les groupes d'essence).

    Parité R : ``HistBMClasse2`` / ``RatioBis`` (group_by Classe).
    """
    if df.empty or "Classe" not in df.columns:
        return pd.DataFrame()
    cols = bm_volume_components_present(df)
    if not cols:
        return pd.DataFrame()
    work = df.copy()
    work["Classe"] = pd.to_numeric(work["Classe"], errors="coerce")
    work = work.dropna(subset=["Classe"])
    for col in cols:
        work[col] = pd.to_numeric(work[col], errors="coerce").fillna(0.0)
    out = work.groupby("Classe", as_index=False)[list(cols)].sum()
    out["BMSinf"] = out.get("BMSinf", 0.0)
    out["BMSsup"] = out.get("BMSsup", 0.0)
    out["BMPinf"] = out.get("BMPinf", 0.0)
    out["BMPsup"] = out.get("BMPsup", 0.0)
    out["VS"] = out["BMSinf"] + out["BMSsup"]
    out["VP"] = out["BMPinf"] + out["BMPsup"]
    out["VhaBMT"] = out["VS"] + out["VP"]
    return out.sort_values("Classe")


def device_vhabmt_from_table(bm_disp: pd.DataFrame) -> float:
    """Volume total dispositif depuis psdrfDispBM_ (référence unique)."""
    if bm_disp.empty:
        return float("nan")
    row = bm_disp.iloc[0]
    if "VhaBMT" in bm_disp.columns:
        return float(pd.to_numeric(row.get("VhaBMT"), errors="coerce"))
    return bm_row_volume(row)


def warn_if_naive_essreg_classe_inflated(
    df: pd.DataFrame,
    reference_vhabmt: float,
    *,
    context: str,
) -> None:
    """Avertit si une somme brute des lignes dépasse nettement le total dispositif."""
    if df.empty or not pd.notna(reference_vhabmt) or reference_vhabmt <= 0:
        return
    naive = bm_naive_sum_all_rows(df)
    if naive <= 0:
        return
    ratio = naive / reference_vhabmt
    if ratio >= _INFLATION_RATIO_WARN:
        warnings.warn(
            f"BM EssReg ({context}) : somme brute des lignes ({naive:.1f} m³/ha) "
            f"≈ {ratio:.1f}× le total dispositif ({reference_vhabmt:.1f} m³/ha). "
            "Ne pas utiliser cette somme comme total ; grouper par EssReg ou Classe.",
            UserWarning,
            stacklevel=3,
        )


def is_bm_essreg_export_table(table_name: str) -> bool:
    return any(table_name.startswith(prefix) for prefix in BM_ESSREG_EXPORT_TABLE_PREFIXES)


def essreg_export_notice() -> str:
    return _EXPORT_NOTICE


def prepend_export_notice(df: pd.DataFrame, notice: str | None = None) -> pd.DataFrame:
    """Ajoute une ligne d'avertissement en tête de feuille Excel."""
    if df.empty:
        return df
    text = notice or _EXPORT_NOTICE
    row = {col: "" for col in df.columns}
    row[df.columns[0]] = text
    return pd.concat([pd.DataFrame([row]), df], ignore_index=True)
