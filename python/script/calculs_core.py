"""
Fonctions de calcul dendrométrique — miroir de psdrf_Calculs.R (partie calculs).
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from .codeecolo_split import explode_codeecolo_dataframe
from .metier_params import (
    CAT_LABELS,
    CAT_UPPER_ARBRES,
    CAT_UPPER_BMS,
    DEFAULT_CAT_BREAKS,
    DIAM_BM_SPLIT,
    DIAM_PERCHE_MIN,
    RAYON_ARBRE_DEFAULT,
    RAYON_BMP_LARGE,
    RAYON_PFA_BMS,
    assign_cat_column,
    get_cat_breaks,
    living_wood_precomptable_threshold_series,
)

# Rétrocompatibilité (seuils nationaux si onglet Cat absent)
CAT_BREAKS = DEFAULT_CAT_BREAKS


def _inter_sans_zero(inter: pd.Series) -> pd.Series:
    """Neutralise les intervalles inter-cycles nuls.

    ``Inter`` est l'écart en années entre deux passages. Quand deux relevés
    d'une même placette portent la même année, il vaut 0 et les accroissements
    (``Acct_Diam``, ``AcctGper``, ``AcctVper``), qui divisent par lui, valent
    ±Inf. Ces Inf se propagent ensuite dans AcctD/AcctV/AcctG, faussent les
    tableaux agrégés et font échouer le tracé des figures du carnet
    (« Axis limits cannot be NaN or Inf »).

    Un intervalle nul est traité comme un intervalle inconnu : la division rend
    NaN, valeur que ``_impute_acct_d`` remplace ensuite par la moyenne du
    groupe, comme pour tout accroissement manquant.
    """
    return inter.replace(0, np.nan)


def set_up_calcul_tables(
    df: pd.DataFrame,
    code_essence: pd.DataFrame,
    ess_reg: pd.DataFrame,
    cycles_inv: Optional[pd.DataFrame] = None,
    cycles_admin: Optional[pd.DataFrame] = None,
    tarifs: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.merge(
        code_essence[["Essence", "EssReg"]].rename(columns={"EssReg": "EssReg_ref"}),
        on="Essence",
        how="left",
    )
    out = out.merge(ess_reg, on=["NumDisp", "Essence"], how="left")
    if "EssRegPar" in out.columns:
        out["EssReg"] = np.where(
            out["EssRegPar"].notna(),
            out["EssRegPar"],
            out["EssReg_ref"] if "EssReg_ref" in out.columns else out["EssReg"],
        )
    elif "EssReg_ref" in out.columns:
        out["EssReg"] = out["EssReg_ref"]
    if tarifs is not None:
        out = out.merge(tarifs, on=["NumDisp", "Essence"], how="left")
    if cycles_inv is not None:
        cols = [c for c in ["NumDisp", "NumPlac", "Cycle", "Coeff", "DiamLim", "Annee"] if c in cycles_inv.columns]
        out = out.merge(cycles_inv[cols], on=["NumDisp", "NumPlac", "Cycle"], how="left")
    if cycles_admin is not None:
        cols = [c for c in ["NumDisp", "Cycle", "Monitor"] if c in cycles_admin.columns]
        out = out.merge(cycles_admin[cols], on=["NumDisp", "Cycle"], how="left")
    return out


def prep_df(
    df: pd.DataFrame,
    echant_change: bool = False,
    codes: Optional[dict] = None,
) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    for col in ("NumArbre", "Cycle", "Dist", "Azimut", "Diam1", "Diam2", "Haut", "StadeD", "StadeE"):
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    out["Limite"] = 1
    out["Diam1"] = out["Diam1"].fillna(out["Diam2"])
    out["Diam2"] = out["Diam2"].fillna(out["Diam1"])
    out.loc[out["Diam1"] == 0, "Diam1"] = out.loc[out["Diam1"] == 0, "Diam2"]
    out.loc[out["Diam2"] == 0, "Diam2"] = out.loc[out["Diam2"] == 0, "Diam1"]
    out["Diam"] = (out["Diam1"] + out["Diam2"]) / 2
    out["Classe"] = np.floor(out["Diam"] / 5 + 0.5) * 5
    out["Cat"] = assign_cat_column(out, diam_col="Diam1", codes=codes, upper=CAT_UPPER_ARBRES)
    out["Coupe"] = out["Coupe"].astype(str)
    if "EssRegPar" in out.columns:
        out["EssReg"] = np.where(out["EssRegPar"].notna(), out["EssRegPar"], out["EssReg"])
    out = out[out["Essence"].notna() & out["Azimut"].notna() & out["Dist"].notna()]
    out = out.sort_values(["NumDisp", "NumPlac", "NumArbre", "Cycle"])
    out = out[out["Diam1"].notna() | out["Diam2"].notna() | (out["Diam1"] == 0) | (out["Diam2"] == 0)]
    if not echant_change:
        is_bmp = out["Type"].notna()
        out["Rayon"] = np.where(
            ~is_bmp,
            RAYON_ARBRE_DEFAULT,
            np.where(out["Diam1"] < DIAM_BM_SPLIT, RAYON_ARBRE_DEFAULT, RAYON_BMP_LARGE),
        ).astype(float)
        if "Monitor" in out.columns:
            out.loc[out["Monitor"] == "PFA", "Rayon"] = RAYON_PFA_BMS
    return out


def calculs_nha(df: pd.DataFrame) -> pd.DataFrame:
    """Reproduction ligne à ligne de calculs_Nha (R)."""
    out = df.copy().reset_index(drop=True)
    n = len(out)
    nha = np.full(n, np.nan)
    limite = out["Limite"].to_numpy(dtype=float).copy()
    rayon = out["Rayon"].to_numpy(dtype=float)
    diam1 = out["Diam1"].to_numpy(dtype=float)
    dist = out["Dist"].to_numpy(dtype=float)
    eff_lim = living_wood_precomptable_threshold_series(out).to_numpy(dtype=float)
    coeff = out["Coeff"].to_numpy(dtype=float) if "Coeff" in out.columns else np.full(n, np.nan)
    is_type = out["Type"].notna().to_numpy()

    def _ix(*conditions):
        m = conditions[0]
        for c in conditions[1:]:
            m = m & c
        return np.where(m)[0]

    # cercle
    idx = _ix(np.isnan(nha), diam1 >= DIAM_PERCHE_MIN, dist <= rayon)
    if len(idx):
        nha[idx] = 10000 / np.pi / rayon[idx] ** 2
        limite[idx] = np.nan

    # angle fixe — préparation Coeff
    coeff_work = coeff.copy()
    idx = _ix((diam1 < eff_lim) | is_type)
    if len(idx):
        coeff_work[idx] = np.nan

    idx = _ix(diam1 >= eff_lim, ~is_type)
    if len(idx):
        nha[idx] = np.nan
        limite[idx] = 1

    idx = _ix(~np.isnan(coeff_work), diam1 >= dist * coeff_work)
    if len(idx):
        nha[idx] = 1e4 * coeff_work[idx] ** 2 / np.pi / diam1[idx] ** 2
        limite[idx] = np.nan

    idx = _ix(~np.isnan(coeff_work), diam1 < dist * coeff_work)
    if len(idx):
        nha[idx] = np.nan
        limite[idx] = 1

    idx = _ix(limite == 1)
    if len(idx):
        nha[idx] = 0

    out["Nha"] = nha
    out["Limite"] = limite
    if "Coeff" in out.columns:
        out["Coeff"] = coeff_work
    return out


def _apply_tarif_vol(
    out: pd.DataFrame, vha_col: str, type_col: str, num_col: str, diam_col: str
) -> pd.DataFrame:
    v = out[vha_col]
    tt = out[type_col] if type_col in out.columns else pd.Series("", index=out.index)
    nt = pd.to_numeric(out[num_col], errors="coerce") if num_col in out.columns else 0
    d = out[diam_col]
    nha = out["Nha"]
    v = np.where(
        tt == "SchR",
        5 / 70000 * (8 + nt) * (d - 5) * (d - 10) * nha,
        v,
    )
    v = np.where(
        tt == "SchI",
        5 / 80000 * (8 + nt) * (d - 2.5) * (d - DIAM_PERCHE_MIN) * nha,
        v,
    )
    v = np.where(
        tt == "SchL",
        5 / 90000 * (8 + nt) * (d - 5) * d * nha,
        v,
    )
    v = np.where(
        tt == "SchTL",
        5 / 101250 * (8 + nt) * d * d * nha,
        v,
    )
    out[vha_col] = np.where(v < 0, 0, v)
    return out


def calculs_vol(df: pd.DataFrame, ifn: bool = False, sup: bool = False) -> pd.DataFrame:
    out = df.copy()
    suffix = "IFN" if ifn else ("Sup" if sup else "")
    tarif_suffix = "IFN" if ifn else ""
    vha_col = f"Vha{suffix}"
    type_col = f"TypeTarif{tarif_suffix}"
    num_col = f"NumTarif{tarif_suffix}"
    diam_col = "DiamSup" if sup else "Diam"
    out[vha_col] = np.nan
    out = _apply_tarif_vol(out, vha_col, type_col, num_col, diam_col)
    return out


def calculs_arbres(
    df: pd.DataFrame, echant_change: bool = False, codes: Optional[dict] = None
) -> pd.DataFrame:
    out = prep_df(df, echant_change, codes=codes)
    out = calculs_nha(out)
    out["Gha"] = np.pi * out["Diam1"] ** 2 / 40000 * out["Nha"]
    out = calculs_vol(out)
    out = calculs_vol(out, ifn=True)
    out["DiamSup"] = out["Diam"] + 5
    out["ClasseSup"] = out["Classe"] + 5
    out = calculs_vol(out, sup=True)
    out["TauxV"] = np.where(out["Vha"] > 0, np.log(out["VhaSup"] / out["Vha"]) / 5, 0)
    keep_vha = (out["Type"] == 1) | out["Type"].isna()
    out["Vha"] = np.where(
        keep_vha,
        out["Vha"],
        np.where(
            out["Haut"].isna(),
            8 * out["Gha"],
            (np.pi / 40000 * (out["Diam"] - (out["Haut"] / 2 - 1.30)) ** 2 * out["Haut"]) * out["Nha"],
        ),
    )
    cols = [
        "NumDisp", "NumPlac", "NumArbre", "IdArbre", "IdArbreLocal", "Cycle",
        "Essence", "EssReg", "EssRegPar", "Azimut", "Dist",
        "Diam1", "Diam2", "Diam", "Classe", "Cat", "DiamSup", "ClasseSup", "VhaSup", "TauxV",
        "Nha", "Gha", "Vha", "VhaIFN",
        "CodeSanit", "Taillis", "Coupe", "Limite", "CodeEcolo", "Ref_CodeEcolo",
        "Haut", "HautV", "Type", "StadeD", "StadeE", "Observation",
    ]
    if not echant_change:
        cols += ["AcctD", "AcctGper", "AcctVper"]
    else:
        out["echant_ID"] = np.nan
        cols += ["echant_ID"]
    cols = [c for c in cols if c in out.columns]
    return out[cols]


def _normalize_coupe(series: pd.Series) -> pd.Series:
    s = series.astype(object).copy()
    s = s.replace({"nan": np.nan, "None": np.nan, "NaN": np.nan})
    for old, new in [
        (["E", "e", "1", "Exploite", "exploite", "exploité", "O", "o"], "Exploité"),
        (["C", "c", "chablis"], "Chablis"),
        (["0", "N"], np.nan),
    ]:
        s = s.where(~s.isin(old), new)
    return s


def _impute_acct_d(acct: pd.DataFrame, id_col: str = "IdArbre") -> pd.DataFrame:
    """Attribue AcctD à partir de Acct_Diam (moyennes hiérarchiques)."""
    d = acct.copy()
    d["AcctD"] = d["Acct_Diam"]
    for keys in [("NumDisp", "Essence", "Classe"), ("NumDisp", "Essence"), ("NumDisp",)]:
        if not all(k in d.columns for k in keys):
            continue
        means = d.groupby(list(keys), dropna=False)["Acct_Diam"].transform("mean")
        d["AcctD"] = d["AcctD"].fillna(means)
    if id_col == "Id":
        grp = ["NumDisp", "NumPlac", id_col]
    else:
        grp = ["NumDisp", "NumPlac", "NumArbre"]
    d = d.sort_values(grp + ["Cycle"])
    lead = d.groupby(grp, dropna=False)["AcctD"].shift(-1)
    d["AcctD"] = np.where(
        (d["Cycle"] == 1) & (~d["Coupe"].isin(["Exploité", "Chablis"])),
        lead,
        d["AcctD"],
    )
    if id_col == "Id":
        key_cols = ["NumDisp", "NumPlac", "Id", "Cycle", "AcctD"]
    else:
        key_cols = ["IdArbre", "NumDisp", "NumPlac", "NumArbre", "Cycle", "AcctD"]
    return d[[c for c in key_cols if c in d.columns]].drop_duplicates()


_ACCT_DUPLICATE_BASE = ("NumDisp", "NumPlac", "Cycle", "Azimut", "Dist")
_ACCT_DUPLICATE_EXTRA = ("NumArbre", "Essence")


def _acct_duplicate_subset(df: pd.DataFrame) -> list[str]:
    """Colonnes de détection des doublons d'accroissement (identité arbre, pas seule la position)."""
    cols = [c for c in (*_ACCT_DUPLICATE_BASE, *_ACCT_DUPLICATE_EXTRA) if c in df.columns]
    if not all(c in cols for c in _ACCT_DUPLICATE_BASE):
        return []
    return cols


def _warn_acct_duplicates(
    work: pd.DataFrame,
    *,
    label: str,
    rep_psdrf: Optional[Path] = None,
    exclude_taillis: bool = False,
) -> None:
    subset = _acct_duplicate_subset(work)
    if not subset:
        return
    dup_mask = work.duplicated(subset=subset, keep=False)
    if exclude_taillis and "Taillis" in work.columns:
        dup_mask = dup_mask & (work["Taillis"] != "t")
    if not dup_mask.any():
        return
    key_label = "/".join(subset)
    warnings.warn(
        f"{dup_mask.sum()} doublons {label} ({key_label}).",
        stacklevel=2,
    )
    if rep_psdrf:
        export_cols = [
            c
            for c in (
                "NumDisp",
                "NumPlac",
                "Cycle",
                "NumArbre",
                "Essence",
                "Azimut",
                "Dist",
                "Diam1",
            )
            if c in work.columns
        ]
        work.loc[dup_mask, export_cols].to_excel(rep_psdrf / "Doublons.xlsx", index=False)


def calculs_acct_bv(
    df: pd.DataFrame,
    cycle_num: int,
    cycles_inv: pd.DataFrame,
    echant_change: bool = False,
    rep_psdrf: Optional[Path] = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Accroissements bois vivants. Retourne (df enrichi, table acct_bv export)."""
    if cycle_num <= 1:
        out = df.copy()
        out["AcctD"] = np.nan
        out["AcctGper"] = np.nan
        out["AcctVper"] = np.nan
        return out, pd.DataFrame()

    work = df.sort_values(["NumDisp", "NumPlac", "Cycle", "Azimut", "Dist"]).copy()
    # Parité R historique : R teste Azimut/Dist seuls ; on inclut NumArbre/Essence (identité arbre).
    _warn_acct_duplicates(
        work,
        label="bois vivant (hors taillis)",
        rep_psdrf=rep_psdrf,
        exclude_taillis=True,
    )

    tlaps = (
        work[["NumDisp", "NumPlac", "NumArbre", "IdArbre"]]
        .drop_duplicates()
        .merge(
            cycles_inv[["NumDisp", "NumPlac", "Cycle", "Annee"]],
            on=["NumDisp", "NumPlac"],
            how="outer",
        )
        .sort_values(["NumDisp", "NumPlac", "NumArbre", "IdArbre", "Cycle"])
    )
    tlaps["Inter"] = tlaps.groupby(
        ["NumDisp", "NumPlac", "NumArbre", "IdArbre"], dropna=False
    )["Annee"].diff()
    tlaps["Inter"] = _inter_sans_zero(tlaps["Inter"])
    id_geo = work[["NumDisp", "IdArbre", "Essence", "EssReg", "Azimut", "Dist"]].drop_duplicates()
    tlaps = tlaps.merge(id_geo, on=["NumDisp", "IdArbre"], how="left")
    tlaps = tlaps[
        [
            "NumDisp", "NumPlac", "NumArbre", "Cycle", "IdArbre",
            "Essence", "EssReg", "Azimut", "Dist", "Inter",
        ]
    ]

    acct = work.merge(
        tlaps,
        on=["NumDisp", "NumPlac", "NumArbre", "Cycle", "IdArbre", "Essence", "EssReg", "Azimut", "Dist"],
        how="left",
    )
    acct = acct.sort_values(["NumDisp", "NumPlac", "NumArbre", "Cycle"])
    g = acct.groupby(["NumDisp", "NumPlac", "NumArbre"], group_keys=False)
    acct["Coupe"] = _normalize_coupe(acct["Coupe"])
    acct["Coupe"] = g["Coupe"].transform(
        lambda s: np.where(
            (acct.loc[s.index, "Cycle"] == cycle_num - 1)
            & acct.loc[s.index, "Type"].isna()
            & acct.loc[s.index, "Coupe"].shift(-1).notna(),
            acct.loc[s.index, "Coupe"].shift(-1),
            s,
        )
    )
    acct = acct[
        ~(
            (acct["Cycle"] == cycle_num)
            & acct["Type"].isna()
            & acct["Coupe"].isin(["Exploité", "Chablis"])
        )
    ]
    g = acct.groupby(["NumDisp", "NumPlac", "NumArbre"], group_keys=False)
    lead_type = g["Type"].shift(-1)
    acct["Coupe"] = np.where(
        (acct["Cycle"] < cycle_num) & acct["Type"].isna() & lead_type.isin([1, 2]),
        "BMD",
        acct["Coupe"],
    )
    acct["Coupe"] = np.where(
        (acct["Cycle"] < cycle_num) & acct["Type"].isna() & lead_type.isin([3, 5]),
        "Souche",
        acct["Coupe"],
    )
    acct["Coupe"] = np.where(
        (acct["Cycle"] < cycle_num) & acct["Type"].isna() & lead_type.isin([4]),
        "Exploité",
        acct["Coupe"],
    )
    lead_nha = g["Nha"].shift(-1)
    acct["Coupe"] = np.where(
        (acct["Cycle"] < cycle_num) & lead_nha.isna() & acct["Coupe"].isna(),
        "NR",
        acct["Coupe"],
    )
    acct["Coupe"] = np.where(acct["Limite"].isna(), acct["Coupe"], np.nan)
    acct["Acct_Diam"] = g["Diam"].transform(
        lambda x: np.round((x - x.shift(1)) / acct.loc[x.index, "Inter"], 10)
    )
    acct["AcctGper"] = g["Gha"].transform(
        lambda x: np.round((x - x.shift(1).fillna(0)) / acct.loc[x.index, "Inter"], 10)
    )
    acct["AcctVper"] = g["Vha"].transform(
        lambda x: np.round((x - x.shift(1).fillna(0)) / acct.loc[x.index, "Inter"], 10)
    )

    acct_d = _impute_acct_d(
        acct[["IdArbre", "NumDisp", "NumPlac", "NumArbre", "Cycle", "Essence", "Classe", "Acct_Diam", "Coupe"]],
        "IdArbre",
    )
    out = acct.merge(
        acct_d,
        on=["IdArbre", "NumDisp", "NumPlac", "NumArbre", "Cycle"],
        how="left",
    )
    sel = [
        "NumDisp", "NumPlac", "NumArbre", "IdArbre", "IdArbreLocal", "Cycle",
        "Essence", "EssReg", "EssRegPar", "Azimut", "Dist",
        "Diam1", "Diam2", "Diam", "Classe", "Cat", "DiamSup", "ClasseSup", "VhaSup", "TauxV",
        "Nha", "Gha", "Vha", "VhaIFN", "CodeSanit", "Taillis", "Coupe", "Limite",
        "CodeEcolo", "Ref_CodeEcolo", "Haut", "HautV", "Type", "StadeD", "StadeE", "Observation",
        "AcctD", "AcctGper", "AcctVper",
    ]
    if echant_change:
        out["echant_ID"] = np.nan
        sel.append("echant_ID")
    sel = [c for c in sel if c in out.columns]
    return out[sel], acct


def calculs_acct_bmp(
    df: pd.DataFrame,
    cycle_num: int,
    cycles_inv: pd.DataFrame,
    echant_change: bool = False,
    rep_psdrf: Optional[Path] = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Accroissements BMP — psdrf_Calculs.R calculs_acct_bmp (Coupe Vha, pas logique BV)."""
    if cycle_num <= 1:
        out = df.copy()
        out["AcctD"] = np.nan
        out["AcctGper"] = np.nan
        out["AcctVper"] = np.nan
        return out, pd.DataFrame()

    work = df.sort_values(["NumDisp", "NumPlac", "Cycle", "Azimut", "Dist"]).copy()
    _warn_acct_duplicates(work, label="BMP", rep_psdrf=rep_psdrf)

    tlaps = (
        work[["NumDisp", "NumPlac", "NumArbre", "IdArbre"]]
        .drop_duplicates()
        .merge(
            cycles_inv[["NumDisp", "NumPlac", "Cycle", "Annee"]],
            on=["NumDisp", "NumPlac"],
            how="outer",
        )
        .sort_values(["NumDisp", "NumPlac", "NumArbre", "IdArbre", "Cycle"])
    )
    tlaps["Inter"] = tlaps.groupby(
        ["NumDisp", "NumPlac", "NumArbre", "IdArbre"], dropna=False
    )["Annee"].diff()
    tlaps["Inter"] = _inter_sans_zero(tlaps["Inter"])
    id_geo = work[["NumDisp", "IdArbre", "Essence", "EssReg", "Azimut", "Dist"]].drop_duplicates()
    tlaps = tlaps.merge(id_geo, on=["NumDisp", "IdArbre"], how="left")
    tlaps = tlaps[
        [
            "NumDisp", "NumPlac", "NumArbre", "Cycle", "IdArbre",
            "Essence", "EssReg", "Azimut", "Dist", "Inter",
        ]
    ]

    acct = work.merge(
        tlaps,
        on=["NumDisp", "NumPlac", "NumArbre", "Cycle", "IdArbre", "Essence", "EssReg", "Azimut", "Dist"],
        how="left",
    )
    acct = acct.sort_values(["NumDisp", "NumPlac", "NumArbre", "Cycle"])
    g = acct.groupby(["NumDisp", "NumPlac", "NumArbre"], group_keys=False)
    acct["Coupe"] = _normalize_coupe(acct["Coupe"])
    lag_vha = g["Vha"].shift(1)
    acct["Coupe"] = np.where(
        lag_vha.isna() & acct["Vha"].notna() & (acct["Cycle"] > 1) & acct["Coupe"].isna(),
        "Apparu en BMP",
        acct["Coupe"],
    )
    lead_vha = g["Vha"].shift(-1)
    acct["Coupe"] = np.where(
        (acct["Cycle"] < cycle_num) & lead_vha.isna() & acct["Coupe"].isna(),
        "NR",
        acct["Coupe"],
    )
    acct["Acct_Diam"] = g["Diam"].transform(
        lambda x: np.round((x - x.shift(1)) / acct.loc[x.index, "Inter"], 10)
    )
    acct["AcctGper"] = g["Gha"].transform(
        lambda x: np.round((x - x.shift(1).fillna(0)) / acct.loc[x.index, "Inter"], 10)
    )
    acct["AcctVper"] = g["Vha"].transform(
        lambda x: np.round((x - x.shift(1).fillna(0)) / acct.loc[x.index, "Inter"], 10)
    )

    acct_d = _impute_acct_d(
        acct[["IdArbre", "NumDisp", "NumPlac", "NumArbre", "Cycle", "Essence", "Classe", "Acct_Diam", "Coupe"]],
        "IdArbre",
    )
    out = acct.merge(
        acct_d,
        on=["IdArbre", "NumDisp", "NumPlac", "NumArbre", "Cycle"],
        how="left",
    )
    sel = [
        "NumDisp", "NumPlac", "NumArbre", "IdArbre", "IdArbreLocal", "Cycle",
        "Essence", "EssReg", "EssRegPar", "Azimut", "Dist",
        "Diam1", "Diam2", "Diam", "Classe", "Cat", "DiamSup", "ClasseSup", "VhaSup", "TauxV",
        "Nha", "Gha", "Vha", "VhaIFN", "CodeSanit", "Taillis", "Coupe", "Limite",
        "CodeEcolo", "Ref_CodeEcolo", "Haut", "HautV", "Type", "StadeD", "StadeE", "Observation",
        "AcctD", "AcctGper", "AcctVper",
    ]
    if echant_change:
        out["echant_ID"] = np.nan
        sel.append("echant_ID")
    sel = [c for c in sel if c in out.columns]
    return out[sel], acct


def calculs_pcqm(
    pcqm: pd.DataFrame,
    placettes: pd.DataFrame,
    codes: Optional[dict] = None,
) -> pd.DataFrame:
    cols = [
        "NumDisp", "NumPlac", "Cycle", "Quart", "Essence", "EssReg",
        "Diam", "Classe", "Nha", "Gha", "Vha",
    ]
    if pcqm.empty:
        return pd.DataFrame(columns=cols)
    coeffts = pd.DataFrame({"Vides": range(5), "Coeffts": [1, 0.58159, 0.33930, 0.15351, 0]})
    populations = ["VivantInf20", "VivantSup20", "VivantSup40", "MortSup20D", "MortInf20D"]
    merged = pcqm.merge(
        placettes[["NumDisp", "NumPlac", "Cycle", "Strate"]],
        on=["NumDisp", "NumPlac", "Cycle"],
        how="left",
    )
    parts = []
    for pop in populations:
        if "Population" not in merged.columns:
            break
        df0 = merged[(merged["Population"] == pop) & merged["Diam"].notna()]
        if df0.empty:
            continue
        corr = (
            df0.groupby(["NumDisp", "NumPlac"])
            .size()
            .reset_index(name="Nbre")
        )
        corr["Vides"] = 4 - corr["Nbre"]
        corr = corr.merge(coeffts, on="Vides", how="left")
        df1 = df0[df0["Dist"] <= 20].copy()
        df1["Nha"] = df1.groupby(["NumDisp", "NumPlac", "Cycle"])["Dist"].transform(
            lambda x: 10000 * 3 / np.pi / (x ** 2).sum()
        )
        df1 = df1.merge(corr[["NumDisp", "NumPlac", "Coeffts"]], on=["NumDisp", "NumPlac"], how="left")
        df1["Nha"] = df1["Nha"] * df1["Coeffts"]
        df1["Gha"] = np.pi / 40000 * df1["Diam"] ** 2 * df1["Nha"]
        df1["Classe"] = np.floor(df1["Diam"] / 5 + 0.5) * 5
        df1["Cat"] = assign_cat_column(df1, diam_col="Diam", codes=codes, upper=CAT_UPPER_ARBRES)
        if "EssRegPar" in df1.columns:
            df1["EssReg"] = np.where(df1["EssRegPar"].notna(), df1["EssRegPar"], df1["EssReg"])
        df1["Vha"] = df1["Gha"] * 7
        parts.append(df1[[c for c in cols + ["EssRegPar"] if c in df1.columns]])
    if not parts:
        return pd.DataFrame(columns=cols)
    return pd.concat(parts, ignore_index=True)


def calculs_bms_lineaire(df: pd.DataFrame, codes: Optional[dict] = None) -> pd.DataFrame:
    out = df.copy()
    out["Angle"] = out["Angle"].fillna(0)
    out["Classe"] = np.floor(out["Diam"] / 5 + 0.5) * 5
    out["Cat"] = assign_cat_column(out, diam_col="Diam", codes=codes, upper=CAT_UPPER_ARBRES)
    out["Vha"] = np.pi ** 2 / 8 / 60 * out["Diam"] ** 2 / np.cos(out["Angle"] / 180 * np.pi)
    if "EssRegPar" in out.columns:
        out["EssReg"] = np.where(out["EssRegPar"].notna(), out["EssRegPar"], out["EssReg"])
    return out[
        [
            "NumDisp", "Cycle", "NumPlac", "Transect", "Essence", "EssReg", "EssRegPar",
            "Diam", "Classe", "Cat", "StadeD", "StadeE", "Vha",
        ]
    ]


def calculs_bms_sup30(
    df: pd.DataFrame, echant_change: bool = False, codes: Optional[dict] = None
) -> pd.DataFrame:
    out = df.copy()
    for c in ("DiamIni", "DiamMed", "DiamFin"):
        out[c] = out[c].fillna(0)
    rayon = out["Rayon"] if "Rayon" in out.columns else 20
    out["Vha"] = 0.0
    out["Classe"] = 0.0
    huber = (out["DiamIni"] + out["DiamFin"]) == 0
    out.loc[huber, "Vha"] = np.pi / 40000 * out.loc[huber, "DiamMed"] ** 2 * out.loc[huber, "Longueur"] * 10000 / np.pi / rayon.loc[huber] ** 2
    out.loc[huber, "Classe"] = np.floor(out.loc[huber, "DiamMed"] / 5 + 0.5) * 5
    smalian = (out["DiamIni"] + out["DiamFin"] != 0) & (out["DiamMed"] == 0)
    out.loc[smalian, "Vha"] = (
        np.pi / 80000 * (out.loc[smalian, "DiamIni"] ** 2 + out.loc[smalian, "DiamFin"] ** 2)
        * out.loc[smalian, "Longueur"] * 10000 / np.pi / rayon.loc[smalian] ** 2
    )
    out.loc[smalian, "Classe"] = np.floor(
        (out.loc[smalian, "DiamIni"] + out.loc[smalian, "DiamFin"]) / 2 / 5 + 0.5
    ) * 5
    newton = (out["DiamIni"] + out["DiamFin"] != 0) & (out["DiamMed"] != 0)
    out.loc[newton, "Vha"] = (
        np.pi / 240000
        * (out.loc[newton, "DiamIni"] ** 2 + out.loc[newton, "DiamFin"] ** 2 + 4 * out.loc[newton, "DiamMed"] ** 2)
        * out.loc[newton, "Longueur"] * 10000 / (np.pi * rayon.loc[newton] ** 2)
    )
    out.loc[newton, "Classe"] = np.floor(
        (out.loc[newton, "DiamIni"] + out.loc[newton, "DiamFin"] + out.loc[newton, "DiamMed"]) / 3 / 5 + 0.5
    ) * 5
    nd = int(out["NumDisp"].iloc[0]) if "NumDisp" in out.columns and len(out) else None
    bms_breaks = get_cat_breaks(codes, nd, upper=CAT_UPPER_BMS)
    out["Cat"] = pd.cut(
        out["Classe"],
        bins=bms_breaks,
        labels=list(CAT_LABELS),
        include_lowest=True,
        right=False,
    ).astype(str)
    if "EssRegPar" in out.columns:
        out["EssReg"] = np.where(out["EssRegPar"].notna(), out["EssRegPar"], out["EssReg"])
    out["Coupe"] = np.nan
    cols = [
        "NumDisp", "NumPlac", "Id", "Cycle", "Essence", "EssReg", "EssRegPar",
        "Classe", "Cat", "DiamIni", "DiamMed", "DiamFin", "StadeD", "StadeE", "Vha", "Coupe",
    ]
    if echant_change:
        out["echant_ID"] = np.nan
        cols.append("echant_ID")
    return out[cols]


def calculs_acct_bms(
    df: pd.DataFrame, cycle_num: int, cycles_inv: pd.DataFrame, echant_change: bool = False, rep_psdrf: Optional[Path] = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if cycle_num <= 1:
        out = df.copy()
        out["AcctD"] = np.nan
        out["AcctVper"] = np.nan
        return out, pd.DataFrame()

    work = df.sort_values(["NumDisp", "NumPlac", "Id", "Cycle"]).copy()
    dup = work.duplicated(subset=["NumDisp", "NumPlac", "Id", "Cycle"], keep=False)
    if dup.any():
        warnings.warn(
            f"{dup.sum()} doublons BMSsup30 (NumDisp/NumPlac/Id/Cycle).",
            stacklevel=2,
        )
        if rep_psdrf:
            work.loc[dup].to_excel(rep_psdrf / "Doublons_BMSsup30.xlsx", index=False)

    tlaps = (
        work[["NumDisp", "NumPlac", "Id"]]
        .drop_duplicates()
        .merge(cycles_inv[["NumDisp", "NumPlac", "Cycle", "Annee"]], on=["NumDisp", "NumPlac"], how="outer")
        .sort_values(["NumDisp", "NumPlac", "Id", "Cycle"])
    )
    tlaps["Inter"] = tlaps.groupby(["NumDisp", "NumPlac", "Id"], dropna=False)["Annee"].diff()
    tlaps["Inter"] = _inter_sans_zero(tlaps["Inter"])
    id_ess = work[["NumDisp", "NumPlac", "Id", "Cycle", "Essence", "EssReg"]].drop_duplicates()
    tlaps = tlaps.merge(id_ess, on=["NumDisp", "NumPlac", "Id", "Cycle"], how="left")
    tlaps = tlaps[["NumDisp", "NumPlac", "Id", "Cycle", "Essence", "EssReg", "Inter"]]
    acct = work.merge(
        tlaps, on=["NumDisp", "NumPlac", "Id", "Cycle", "Essence", "EssReg"], how="left"
    ).sort_values(["NumDisp", "NumPlac", "Id", "Cycle"])
    g = acct.groupby(["NumDisp", "NumPlac", "Id"], group_keys=False)
    acct["Coupe"] = _normalize_coupe(acct["Coupe"])
    lead_vha = g["Vha"].shift(-1)
    acct["Coupe"] = np.where(
        lead_vha.isna() & acct["Vha"].notna() & (acct["Cycle"] > 1) & acct["Coupe"].isna(),
        "PF",
        acct["Coupe"],
    )
    acct["Coupe"] = np.where(
        acct["Vha"].notna() & lead_vha.isna() & (acct["Cycle"] < cycle_num) & acct["Coupe"].isna(),
        "E",
        acct["Coupe"],
    )
    acct["Coupe"] = np.where(
        acct["Vha"].notna() & lead_vha.isna() & (acct["Cycle"] < cycle_num) & (acct["Coupe"] == "PF"),
        "PF/E",
        acct["Coupe"],
    )
    acct["Acct_Diam"] = g["DiamMed"].transform(
        lambda x: np.round((x - x.shift(1)) / acct.loc[x.index, "Inter"], 10)
    )
    acct["AcctVper"] = g["Vha"].transform(
        lambda x: np.round((x - x.shift(1).fillna(0)) / acct.loc[x.index, "Inter"], 10)
    )
    acct_d = _impute_acct_d(
        acct[["NumDisp", "NumPlac", "Id", "Cycle", "Essence", "Classe", "Acct_Diam", "Coupe"]],
        "Id",
    )
    out = acct.merge(acct_d, on=["NumDisp", "NumPlac", "Id", "Cycle"], how="left")
    cols = [
        "NumDisp", "NumPlac", "Id", "Cycle", "Essence", "EssReg", "EssRegPar",
        "DiamIni", "DiamMed", "DiamFin", "Classe", "Cat", "Vha", "StadeD", "StadeE",
        "AcctVper", "AcctD", "Coupe",
    ]
    if echant_change:
        out["echant_ID"] = np.nan
        cols.append("echant_ID")
    return out[[c for c in cols if c in out.columns]], acct


def calculs_reges(df: pd.DataFrame) -> pd.DataFrame:
    out = df[df["Essence"].notna()].copy()
    out = out.sort_values(["NumDisp", "Cycle", "NumPlac", "SsPlac"])
    if "EssRegPar" in out.columns:
        out["EssReg"] = np.where(out["EssRegPar"].notna(), out["EssRegPar"], out["EssReg"])
    for c in ("Recouv", "Class1", "Class2", "Class3", "Taillis", "Abroutis"):
        if c in out.columns:
            out[c] = out[c].fillna(0)
    monitor = out["Monitor"] if "Monitor" in out.columns else "MA"
    plac_nb = np.where(monitor == "PFA", 2, 3)
    out["Recouv"] = out["Recouv"] / plac_nb
    out["Classe1Ha"] = out["Class1"] * 10000 / (np.pi * 1.5 ** 2) / plac_nb
    out["Classe2Ha"] = out["Class2"] * 10000 / (np.pi * 1.5 ** 2) / plac_nb
    out["Classe3Ha"] = out["Class3"] * 10000 / (np.pi * 1.5 ** 2) / plac_nb
    return out


def dmh_split(df0: pd.DataFrame, codes_list: list) -> pd.DataFrame:
    rows = []
    for i, codes in enumerate(codes_list):
        if not codes:
            continue
        row = df0.iloc[i]
        for code in codes:
            rows.append({
                "NumDisp": row["NumDisp"],
                "NumPlac": row["NumPlac"],
                "NumArbre": row["NumArbre"],
                "CodeEcolo": code,
            })
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    base = df0.drop(columns=["CodeEcolo"], errors="ignore")
    return df.merge(base, on=["NumDisp", "NumPlac", "NumArbre"], how="left")


def _dmh_extract_niveaux(code: str, niveaux: list[str]) -> list[str]:
    """Equivalent R : str_extract(CodeEcolo[i], niveaux) puis suppression des NA."""
    found = []
    for n in niveaux:
        if not n:
            continue
        m = re.search(re.escape(str(n)), code)
        if m:
            found.append(m.group(0))
    return found


def calculs_dmh(df: pd.DataFrame, dmh_df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    parts = []
    ref = df["Ref_CodeEcolo"].astype(str).str.lower()
    blocks: list[tuple] = [
        (lambda r: r == "prosilva", "words", None),
        (lambda r: r.isin(["engref", "afi"]), "levels", "engref"),
        (lambda r: r == "efi", "words", None),
        (lambda r: r == "irstea", "levels", "IRSTEA"),
        (lambda r: r == "2018", "words", None),
    ]
    for mask_fn, mode, codif in blocks:
        sub = df[mask_fn(ref)].copy()
        if sub.empty:
            continue
        codes_list = []
        if mode == "words":
            for val in sub["CodeEcolo"].fillna(""):
                codes_list.append(re.findall(r"\w+", str(val)))
        else:
            niveaux = (
                dmh_df.loc[dmh_df["Codification"] == codif, "Code"]
                .astype(str)
                .tolist()
            )
            for val in sub["CodeEcolo"].fillna("").astype(str).str.replace("0", "", regex=False):
                codes_list.append(_dmh_extract_niveaux(val, niveaux))
        parts.append(dmh_split(sub, codes_list))
    if not parts:
        return pd.DataFrame()
    codes = pd.concat(parts, ignore_index=True)
    # R : paste(Ref_CodeEcolo, CodeEcolo) -> separateur espace par defaut
    codes["CodeEcolo"] = (
        codes["Ref_CodeEcolo"].astype(str).str.strip()
        + " "
        + codes["CodeEcolo"].astype(str).str.strip()
    )
    return explode_codeecolo_dataframe(codes, "CodeEcolo")


def check_protocol(table: pd.DataFrame) -> dict[str, pd.DataFrame]:
    t = table.copy()
    t = t.sort_values(["NumDisp", "Monitor", "Coeff", "DiamLim", "Rayon", "NumPlac"])
    t["id_protocol"] = t.groupby(["Monitor", "Coeff", "DiamLim", "Rayon"], dropna=False).ngroup()
    t = t.sort_values(["NumDisp", "NumPlac", "Cycle"])
    t["nb_protocol"] = t.groupby(["NumDisp", "NumPlac"])["id_protocol"].transform("nunique")
    return {
        "unstable_protocol": t[t["nb_protocol"] > 1].copy(),
        "steady_protocol": t[t["nb_protocol"] == 1].copy(),
    }


def build_acct_export_tables(
    acct_bv: pd.DataFrame,
    acct_bmp: pd.DataFrame,
    acct_bms: pd.DataFrame,
    last_cycle: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    empty = pd.DataFrame(columns=[
        "IdArbre", "NumDisp", "NumPlac", "NumArbre", "Cycle", "Essence", "EssReg",
        "Classe", "Cat", "Taillis", "AcctD", "AcctGper", "AcctVper", "Population",
    ])
    if last_cycle < 2:
        return empty.copy(), empty.copy(), empty.copy()

    def _export_bv(acct: pd.DataFrame, pop: str) -> pd.DataFrame:
        if acct.empty:
            return pd.DataFrame()
        d = acct.copy()
        if "Acct_Diam" in d.columns:
            d["AcctD"] = d["Acct_Diam"]
        d["Population"] = pop
        # IdArbre R (export dispositif isole) = IdArbreLocal Python
        if "IdArbreLocal" in d.columns:
            d["IdArbre"] = d["IdArbreLocal"]
        cols = [
            "IdArbre", "NumDisp", "NumPlac", "NumArbre", "Cycle", "Essence", "EssReg",
            "Classe", "Cat", "Taillis", "AcctD", "AcctGper", "AcctVper", "Population",
        ]
        for c in cols:
            if c not in d.columns:
                d[c] = np.nan
        return d[cols]

    exp_bv = _export_bv(acct_bv, "BV")
    exp_bmp = _export_bv(acct_bmp, "BMP")
    if acct_bms.empty:
        exp_bms = pd.DataFrame()
    else:
        d = acct_bms.copy()
        if "Acct_Diam" in d.columns:
            d["AcctD"] = d["Acct_Diam"]
        d["Population"] = "BMSsup30"
        exp_bms = d[
            ["Id", "NumDisp", "NumPlac", "Cycle", "Essence", "EssReg",
             "Classe", "Cat", "AcctD", "AcctVper", "Population"]
        ]
    return exp_bv, exp_bmp, exp_bms
