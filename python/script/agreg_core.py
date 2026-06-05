"""
Agrégation placette — miroir de psdrf_AgregArbres.R (Agreg01, populations).
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd
import re

from .annexes import clean_names
from .codeecolo_split import explode_codeecolo_dataframe
from .metier_params import DIAM_BM_SPLIT

BV_COLS = [
    "NumDisp",
    "NumPlac",
    "NumArbre",
    "Cycle",
    "Essence",
    "EssReg",
    "EssRegPar",
    "Classe",
    "Cat",
    "CodeEcolo",
    "CodeSanit",
    "Nha",
    "Gha",
    "Vha",
    "VhaIFN",
    "AcctV",
    "AcctVper",
    "AcctG",
    "AcctGper",
    "Coupe",
]

DIM_COLS = ["s", "t", "u", "v", "w", "x", "y", "z"]

POP_MAP = {
    "Tot": "tTot",
    "Fpied": "tFpied",
    "Per": "tPer",
    "Taillis": "tTaillis",
    "Den": "tDen",
    "PFutaie": "tPFutaie",
    "Exploit": "tExploit",
    "Codes": "tCodes",
    "BMS": "tBMS",
    "BMP": "tBMP",
    "BM": "tBM",
    "Rege": "tRege",
}


def _normalize_coupe_for_agreg(df: pd.DataFrame, group_var: Iterable[str]) -> pd.DataFrame:
    """R regroupe Coupe vide/NA ; en Py NA et '' etaient des groupes distincts."""
    if "Coupe" not in group_var or "Coupe" not in df.columns:
        return df
    out = df.copy()
    out["Coupe"] = out["Coupe"].astype(object)
    c = out["Coupe"]
    empty = c.isna() | (c.astype(str).str.strip() == "")
    out.loc[empty, "Coupe"] = ""
    return out


def agreg01(df: pd.DataFrame, vars_: Iterable[str], group_var: Iterable[str]) -> pd.DataFrame:
    """Somme par placette (équivalent Agreg01 en R)."""
    group_var = [c for c in group_var if c]
    vars_ = [c for c in vars_ if c]
    if df.empty:
        return pd.DataFrame(columns=list(dict.fromkeys(list(group_var) + list(vars_))))
    g = [c for c in group_var if c in df.columns]
    v = [c for c in vars_ if c in df.columns]
    if not g or not v:
        return pd.DataFrame(columns=g + v)
    # sum() ignore les NA comme summarise(..., na.rm = TRUE) en R
    return df.groupby(g, dropna=False)[v].sum().reset_index()


def _select_existing(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    use = [c for c in cols if c in df.columns]
    return df[use].copy() if use else pd.DataFrame()


def _explode_codes_table(df: pd.DataFrame) -> pd.DataFrame:
    """
    Garde-fou pour tCodes: force des CodeEcolo unitaires (éclatement idempotent).
    La pondération reste celle du R historique (duplication pleine).
    """
    return explode_codeecolo_dataframe(df, "CodeEcolo")


def _vars_bv(last_cycle: int) -> list[str]:
    if last_cycle > 1:
        return [
            "Nha",
            "Gha",
            "Vha",
            "VhaIFN",
            "AcctG",
            "AcctGper",
            "AcctV",
            "AcctVper",
        ]
    return ["Nha", "Gha", "Vha", "VhaIFN"]


def _build_t_bm(
    bms_inf: pd.DataFrame,
    bms_sup: pd.DataFrame,
    bmp_inf: pd.DataFrame,
    bmp_sup: pd.DataFrame,
) -> pd.DataFrame:
    """Table bois mort agrégée + spread Type (BMSinf, BMSsup, BMPinf, BMPsup)."""
    parts = []
    for label, src in [
        ("BMSinf", bms_inf),
        ("BMSsup", bms_sup),
        ("BMPinf", bmp_inf),
        ("BMPsup", bmp_sup),
    ]:
        if src is None or src.empty:
            continue
        d = src.copy()
        d["Type"] = label
        if label.startswith("BMP"):
            for c in ("Gha", "AcctGper"):
                if c in d.columns:
                    d[c] = np.nan
        d = d.drop(columns=["Coupe"], errors="ignore")
        parts.append(
            _select_existing(
                d,
                [
                    "NumDisp",
                    "NumPlac",
                    "Cycle",
                    "Essence",
                    "EssReg",
                    "EssRegPar",
                    "StadeD",
                    "StadeE",
                    "Classe",
                    "Cat",
                    "Type",
                    "Vha",
                ],
            )
        )
    if not parts:
        return pd.DataFrame()

    bm_long = pd.concat(parts, ignore_index=True)
    keys = [
        "NumDisp",
        "NumPlac",
        "Cycle",
        "Essence",
        "EssReg",
        "EssRegPar",
        "StadeD",
        "StadeE",
        "Classe",
        "Cat",
        "Type",
    ]
    gkeys = [k for k in keys if k in bm_long.columns]
    t_bm = (
        bm_long.groupby(gkeys, dropna=False)["Vha"].sum().reset_index()
    )
    idx_keys = [k for k in gkeys if k != "Type"]
    alibi_cols = [
        c
        for c in ("NumDisp", "NumPlac", "Cycle", "Essence", "EssReg", "EssRegPar", "Classe")
        if c in t_bm.columns
    ]
    alibi = t_bm[alibi_cols].drop_duplicates()
    for typ in ("BMSinf", "BMSsup", "BMPinf", "BMPsup"):
        a = alibi.copy()
        a["Type"] = typ
        t_bm = pd.concat([t_bm, a], ignore_index=True)
    t_bm = (
        t_bm.groupby(gkeys, dropna=False)["Vha"].sum().reset_index()
    )
    wide = t_bm.pivot(index=idx_keys, columns="Type", values="Vha").reset_index()
    for col in ("BMSinf", "BMSsup", "BMPinf", "BMPsup"):
        if col not in wide.columns:
            wide[col] = 0.0
        else:
            wide[col] = wide[col].fillna(0)
    wide["VhaBMT"] = wide["BMSinf"] + wide["BMSsup"] + wide["BMPinf"] + wide["BMPsup"]
    return wide


def prepare_population_tables(
    tables: dict[str, pd.DataFrame], last_cycle: int
) -> dict[str, pd.DataFrame]:
    """Construit les tables t* et métadonnées _v* (vecteurs de variables)."""
    arbres = tables.get("Arbres", pd.DataFrame())
    perches = tables.get("Perches", pd.DataFrame())
    taillis = tables.get("Taillis", pd.DataFrame())
    codes = tables.get("Codes", pd.DataFrame())
    bms_sup30 = tables.get("BMSsup30", pd.DataFrame())
    bms_lineaires = tables.get("BMSLineaires", pd.DataFrame())
    bmp = tables.get("BMP", pd.DataFrame())
    reges = tables.get("Reges", pd.DataFrame())

    var_bv = _vars_bv(last_cycle)
    out: dict[str, pd.DataFrame] = {}

    t_bois = pd.concat([arbres, perches, taillis], ignore_index=True)
    out["tTot"] = _select_existing(t_bois, BV_COLS)
    t = _select_existing(pd.concat([arbres, perches], ignore_index=True), BV_COLS)
    if not t.empty and "NumDisp" in t.columns:
        t = t[t["NumDisp"].notna()]

    t_taillis = _select_existing(taillis, BV_COLS)
    if not t_taillis.empty:
        t_taillis = t_taillis.drop(
            columns=[c for c in ("HautV", "CodeSanit") if c in t_taillis.columns]
        )
    out["tTaillis"] = t_taillis
    out["t"] = t

    if not t.empty and "Coupe" in t.columns:
        t_pf = t[t["Coupe"].isin(["PF/E", "PF"])].copy()
        if not t_pf.empty:
            t_pf["Coupe"] = np.where(t_pf["Coupe"] == "PF/E", "PF", t_pf["Coupe"])
        out["tPFutaie"] = t_pf
        t_ex = t[t["Coupe"].isin(["PF/E", "E", "C"])].copy()
        if not t_ex.empty:
            t_ex["Coupe"] = np.where(t_ex["Coupe"] == "PF/E", "E", t_ex["Coupe"])
        out["tExploit"] = t_ex
    else:
        out["tPFutaie"] = pd.DataFrame()
        out["tExploit"] = pd.DataFrame()

    out["tFpied"] = t.copy()
    out["tDen"] = (
        t[t["Cat"] != "PER"].copy() if not t.empty and "Cat" in t.columns else t.copy()
    )
    out["tPer"] = (
        t[t["Cat"] == "PER"].copy() if not t.empty and "Cat" in t.columns else pd.DataFrame()
    )

    code_cols = [
        "NumDisp",
        "NumPlac",
        "NumArbre",
        "Cycle",
        "Essence",
        "EssReg",
        "EssRegPar",
        "Classe",
        "Cat",
        "CodeEcolo",
        "CodeSanit",
        "Nha",
        "Gha",
        "Vha",
        "VhaIFN",
    ]
    out["tCodes"] = _explode_codes_table(_select_existing(codes, code_cols))

    bms_cols = [
        "NumDisp",
        "NumPlac",
        "Cycle",
        "Essence",
        "EssReg",
        "EssRegPar",
        "StadeD",
        "StadeE",
        "Classe",
        "Cat",
        "Vha",
        "AcctVper",
        "Coupe",
    ]
    bms_sup = _select_existing(bms_sup30, bms_cols)
    if last_cycle == 1 and not bms_sup.empty and "Coupe" in bms_sup.columns:
        bms_sup = bms_sup.copy()
        bms_sup["Coupe"] = np.nan
    bms_inf = _select_existing(bms_lineaires, bms_cols)
    if not bms_inf.empty:
        bms_inf = bms_inf.copy()
        if last_cycle > 1:
            bms_inf["AcctVper"] = np.nan
        bms_inf["Coupe"] = "BMSinf30"
    out["tBMS"] = pd.concat([bms_inf, bms_sup], ignore_index=True)

    bmp_cols = [
        "NumDisp",
        "NumPlac",
        "Cycle",
        "Type",
        "Essence",
        "EssReg",
        "EssRegPar",
        "StadeD",
        "StadeE",
        "Classe",
        "Cat",
        "Vha",
        "Gha",
        "AcctVper",
        "AcctGper",
        "Coupe",
        "Diam",
    ]
    t_bmp = _select_existing(bmp, bmp_cols)
    bmp_inf = pd.DataFrame()
    bmp_sup = pd.DataFrame()
    if not t_bmp.empty and "Diam" in t_bmp.columns:
        # Frontière : Diam < 30 -> BMPinf ; Diam >= 30 -> BMPsup (R historique excluait Diam==30).
        bmp_inf = t_bmp[t_bmp["Diam"] < DIAM_BM_SPLIT].copy()
        bmp_sup = t_bmp[t_bmp["Diam"] >= DIAM_BM_SPLIT].copy()
        t_bmp = t_bmp.drop(columns=["Diam"])
        bmp_inf = bmp_inf.drop(columns=["Diam"], errors="ignore")
        bmp_sup = bmp_sup.drop(columns=["Diam"], errors="ignore")
        if last_cycle == 1:
            t_bmp["Coupe"] = np.nan
    out["tBMP"] = t_bmp
    out["tBM"] = _build_t_bm(bms_inf, bms_sup, bmp_inf, bmp_sup)
    out["tRege"] = reges.copy()

    out["_vTot"] = var_bv
    out["_vFpied"] = var_bv
    out["_vDen"] = var_bv
    out["_vPer"] = var_bv
    out["_vTaillis"] = var_bv
    out["_vPFutaie"] = var_bv
    out["_vExploit"] = var_bv
    out["_vCodes"] = ["Nha", "Gha", "Vha", "VhaIFN"]
    out["_vBMS"] = ["Vha", "AcctVper"] if last_cycle > 1 else ["Vha"]
    out["_vBMP"] = (
        ["Gha", "Vha", "AcctVper", "AcctGper"] if last_cycle > 1 else ["Gha", "Vha"]
    )
    out["_vBM"] = ["BMSinf", "BMSsup", "BMPinf", "BMPsup", "VhaBMT"]
    out["_vRege"] = ["Recouv", "Classe1Ha", "Classe2Ha", "Classe3Ha"]

    return out


def build_tab_pla(
    populations: dict[str, pd.DataFrame],
    results_by_plot: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """Section 3 de psdrf_AgregArbres — dictionnaire de tables agrégées."""
    tab_pla: dict[str, pd.DataFrame] = {}

    for pop in results_by_plot["data"].dropna().unique():
        temp = results_by_plot[results_by_plot["data"] == pop]
        t_key = POP_MAP.get(str(pop))
        if not t_key:
            continue
        src = populations.get(t_key, pd.DataFrame())
        vars_pop = populations.get(f"_v{pop}", ["Vha"])
        if not isinstance(vars_pop, list):
            vars_pop = list(vars_pop)

        for _, row in temp.iterrows():
            if any(f"Var{i}" in temp.columns for i in range(1, 9)):
                caract = [
                    row[f"Var{i}"]
                    for i in range(1, 9)
                    if f"Var{i}" in row.index and pd.notna(row[f"Var{i}"])
                ]
            else:
                caract = [
                    row[c]
                    for c in DIM_COLS
                    if c in row.index and pd.notna(row[c])
                ]
            group_var = ["NumDisp", "NumPlac", "Cycle"] + [str(c) for c in caract]
            src_agg = _normalize_coupe_for_agreg(src, group_var)
            agg = agreg01(src_agg, vars_pop, group_var)
            suffix = "".join(str(c) for c in caract)
            name = clean_names(f"psdrfPla{pop}_{suffix}")
            tab_pla[name] = agg

    return tab_pla
