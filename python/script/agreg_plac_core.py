"""
Agrégation par ensemble — miroir de psdrf_AgregPlacettes.R / psdrf_AgregMoySdEr.
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd
import warnings
from scipy import stats

RESULTS_VARS = [
    "Nha",
    "Gha",
    "Vha",
    "VhaIFN",
    "VcHa",
    "VpHa",
    "AcctD",
    "AcctV",
    "AcctVper",
    "AcctG",
    "AcctGper",
    "TauxV",
    "TauxPU",
    "Taux",
    "BMSinf",
    "BMSsup",
    "BMPinf",
    "BMPsup",
    "VhaBMT",
    "Recouv",
    "Classe1Ha",
    "Classe2Ha",
    "Classe3Ha",
]

TAB_DATA_POP = [
    ("PFutaie", "PFutaie"),
    ("Exploit", "Exploit"),
    ("Fpied", "Fpied"),
    ("Taillis", "Taillis"),
    ("Den", "Den"),
    ("Per", "Per"),
    ("Codes", "Codes"),
    ("Rege", "Rege"),
    ("BMP", "BMP"),
    ("BMS", "BMS"),
    ("BM", "BM"),
    ("Tot", "Tot"),
]

TAB_DATA_DONNEES = {
    "Tot": "Dendro",
    "Fpied": "Dendro",
    "Den": "Dendro",
    "PFutaie": "Dendro",
    "Exploit": "Dendro",
    "Per": "Per",
    "Taillis": "Taillis",
    "Codes": "Codes",
    "Rege": "Rege",
    "BM": "BM",
    "BMS": "BMS",
    "BMP": "BMP",
}


def tabpla_pop_and_suffix(table_name: str) -> tuple[str, str]:
    """Extrait population et suffixe depuis psdrfPlaTot_Essence."""
    if not table_name.startswith("psdrfPla"):
        return "", ""
    rest = table_name[8:]
    if "_" not in rest:
        return rest, ""
    pop_part, suffix = rest.split("_", 1)
    return pop_part, suffix


def tableau_output_name(regroup: Iterable[str], tabpla_name: str) -> str:
    reg = "".join(str(r) for r in regroup)
    pop, suffix = tabpla_pop_and_suffix(tabpla_name)
    return f"psdrf{reg}{pop}_{suffix}"


def build_ponderation_df(
    placettes: pd.DataFrame,
    regroup: str | list[str],
    last_cycle: int,
    *,
    join_disp: bool = False,
    dispositifs: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Table de pondération placettes (ponderation_DF en R)."""
    reg_cols = [regroup] if isinstance(regroup, str) else [c for c in regroup if c]
    pla = placettes.copy()
    if join_disp and dispositifs is not None and "Disp" not in pla.columns:
        pla = pla.merge(
            dispositifs[["NumDisp", "Nom"]], on="NumDisp", how="left"
        ).rename(columns={"Nom": "Disp"})
        if "Disp" not in reg_cols:
            reg_cols = reg_cols + ["Disp"]

    use_cols = ["NumDisp", "NumPlac", "Cycle", "PoidsPlacette"] + [
        c for c in reg_cols if c in pla.columns
    ]
    base = pla[use_cols].drop_duplicates().copy()
    base["NumPlac"] = base["NumPlac"].astype(str)
    base = base.rename(columns={"PoidsPlacette": "Poids"})
    base["Nbre"] = 1.0

    rows: list[dict] = []
    for num_disp, g in base.groupby("NumDisp", dropna=False):
        cycles = sorted(g["Cycle"].dropna().unique())
        plac_meta = g.drop_duplicates(subset=["NumPlac"] + reg_cols)
        for _, pm in plac_meta.iterrows():
            for cy in cycles:
                rec = {c: pm[c] for c in ["NumDisp", "NumPlac"] + reg_cols if c in pm.index}
                rec["Cycle"] = cy
                hit = g[(g["NumPlac"] == pm["NumPlac"]) & (g["Cycle"] == cy)]
                if len(hit):
                    rec["Poids"] = float(hit["Poids"].iloc[0])
                    rec["Nbre"] = 1.0
                else:
                    rec["Poids"] = np.nan
                    rec["Nbre"] = np.nan
                rows.append(rec)

    gcols = ["NumDisp", "Cycle"] + reg_cols
    if not rows:
        return pd.DataFrame(columns=gcols + ["Poids", "Nbre", "PoidsAcct", "NbreAcct"])

    df = pd.DataFrame(rows)
    df = df[df["Nbre"].notna()].copy()
    df = df.sort_values(["NumDisp", "NumPlac", "Cycle"])

    df["lag_Poids"] = df.groupby(["NumDisp", "NumPlac"], dropna=False)["Poids"].shift(1)
    df["lead_Poids"] = df.groupby(["NumDisp", "NumPlac"], dropna=False)["Poids"].shift(-1)
    df["lag_Nbre"] = df.groupby(["NumDisp", "NumPlac"], dropna=False)["Nbre"].shift(1)
    df["lead_Nbre"] = df.groupby(["NumDisp", "NumPlac"], dropna=False)["Nbre"].shift(-1)

    df["PoidsAcct"] = np.where(
        df["Cycle"] > 1,
        (df["Poids"] + df["lag_Poids"]) / 2,
        (df["Poids"] + df["lead_Poids"]) / 2,
    )
    df["NbreAcct"] = np.where(
        df["Cycle"] > 1,
        (df["Nbre"] + df["lag_Nbre"]) / 2,
        (df["Nbre"] + df["lead_Nbre"]) / 2,
    )
    if last_cycle <= 1:
        df["PoidsAcct"] = df["Poids"]
        df["NbreAcct"] = df["Nbre"]

    out = (
        df.groupby(gcols, dropna=False)[["Poids", "Nbre", "PoidsAcct", "NbreAcct"]]
        .sum()
        .reset_index()
    )
    return out


def agreg_moy_sd_er(
    data_table: pd.DataFrame,
    regroup: str | list[str],
    donnees: str,
    table_ponderation: pd.DataFrame,
    plot_table: pd.DataFrame,
) -> pd.DataFrame:
    """
    Moyennes / CV / Er — parité psdrf_AgregMoySdEr (R).

    Moy = sum(PoidsPlacette * valeur) / Poids_dispositif
    (dénominateur = poids total du dispositif, pas seulement les placettes de la strate/classe).

    Extension Python (non R) : IC95_inf_<var>, IC95_sup_<var> à partir de Sd et Nbre placettes.
    """
    del donnees
    reg_cols = [regroup] if isinstance(regroup, str) else [c for c in regroup if c]

    if data_table.empty:
        return pd.DataFrame()

    join_keys = ["NumDisp", "NumPlac", "Cycle"]
    plot_cols = join_keys + ["PoidsPlacette"] + [
        c for c in reg_cols if c in plot_table.columns
    ]
    pt = plot_table[plot_cols].drop_duplicates()
    data_table = data_table.copy()
    for frame in (pt, data_table):
        if "NumPlac" in frame.columns:
            frame["NumPlac"] = frame["NumPlac"].astype(str)
        if "NumDisp" in frame.columns:
            frame["NumDisp"] = pd.to_numeric(frame["NumDisp"], errors="coerce")
        if "Cycle" in frame.columns:
            frame["Cycle"] = pd.to_numeric(frame["Cycle"], errors="coerce")
    df = pt.merge(data_table, on=join_keys, how="right")
    if df.empty:
        return pd.DataFrame()

    vars_ = [c for c in RESULTS_VARS if c in df.columns]
    if not vars_:
        return pd.DataFrame()

    group_var = [
        c
        for c in df.columns
        if c not in vars_ and c not in ("NumPlac", "PoidsPlacette")
    ]
    melt_ids = list(dict.fromkeys(group_var + ["Cycle", "PoidsPlacette"]))
    long = df.melt(id_vars=melt_ids, value_vars=vars_, var_name="var", value_name="value")
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long["PoidsPlacette"] = pd.to_numeric(long["PoidsPlacette"], errors="coerce")
    long = long[long["PoidsPlacette"].notna()].copy()
    if long.empty:
        return pd.DataFrame()

    long["value1"] = long["PoidsPlacette"] * long["value"]
    long["value2"] = long["PoidsPlacette"] * long["value"] ** 2
    gcols = list(dict.fromkeys(group_var + ["Cycle", "var"]))
    agg = (
        long.groupby(gcols, dropna=False)[["value1", "value2"]]
        .sum(min_count=1)
        .reset_index()
    )

    pond_merge = ["NumDisp", "Cycle"] + reg_cols
    pond_cols = pond_merge + ["Poids", "Nbre", "PoidsAcct", "NbreAcct"]
    pond_cols = [c for c in pond_cols if c in table_ponderation.columns]
    agg = agg.merge(table_ponderation[pond_cols], on=pond_merge, how="left")

    is_acct = agg["var"].astype(str).str.contains(r"Acct|Gain", regex=True, na=False)
    poids = np.where(is_acct, agg["PoidsAcct"], agg["Poids"])
    nbre = np.where(is_acct, agg["NbreAcct"], agg["Nbre"])
    poids = pd.to_numeric(poids, errors="coerce")
    nbre = pd.to_numeric(nbre, errors="coerce")

    agg["Moy"] = agg["value1"] / poids
    sd_inner = (poids * agg["value2"] - agg["value1"] ** 2) / poids / (poids - 1)
    agg["Sd"] = np.sqrt(np.maximum(sd_inner, 0))
    agg["CV"] = np.where(
        agg["Moy"].notna() & (agg["Moy"] != 0),
        agg["Sd"] / agg["Moy"] * 100,
        np.nan,
    )
    df_t = np.maximum(nbre, 1)
    tcrit = stats.t.ppf(0.975, df_t)
    agg["Er"] = tcrit * agg["CV"] / np.sqrt(df_t)
    se = np.where(df_t > 0, agg["Sd"] / np.sqrt(df_t), np.nan)
    half = tcrit * se
    agg["IC95_inf"] = agg["Moy"] - half
    agg["IC95_sup"] = agg["Moy"] + half

    base_cols = list(dict.fromkeys(group_var + ["Cycle"]))
    wide = agg.pivot(
        index=base_cols,
        columns="var",
        values=["Moy", "CV", "Er", "IC95_inf", "IC95_sup"],
    )
    wide.columns = [
        str(var)
        if stat == "Moy"
        else f"{stat}_{var}"
        for stat, var in wide.columns.to_flat_index()
    ]
    value_cols = [c for c in wide.columns if c not in base_cols]
    wide[value_cols] = wide[value_cols].fillna(0)
    out = wide.reset_index()

    pond = table_ponderation.rename(
        columns={
            "Poids": "PoidsPlacettes",
            "Nbre": "NbrePlacettes",
            "PoidsAcct": "PoidsPlacettes_Acct",
            "NbreAcct": "NbrePlacettes_Acct",
        }
    )
    out = out.merge(pond, on=pond_merge, how="left")
    return out.reset_index(drop=True)


def _placettes_with_disp(
    placettes: pd.DataFrame, dispositifs: pd.DataFrame | None
) -> pd.DataFrame:
    pla = placettes.copy()
    if "Disp" not in pla.columns and dispositifs is not None and not dispositifs.empty:
        pla = pla.merge(
            dispositifs[["NumDisp", "Nom"]], on="NumDisp", how="left"
        ).rename(columns={"Nom": "Disp"})
    return pla


def build_tableaux(
    tab_pla: dict[str, pd.DataFrame],
    placettes: pd.DataFrame,
    results_by_group: pd.DataFrame,
    last_cycle: int,
    dispositifs: pd.DataFrame | None = None,
) -> dict[str, pd.DataFrame]:
    """Boucle principale de psdrf_AgregPlacettes."""
    tableaux: dict[str, pd.DataFrame] = {}
    placettes = _placettes_with_disp(placettes, dispositifs)

    for i in range(len(results_by_group)):
        row = results_by_group.iloc[i]
        regroup = [
            str(v)
            for v in row.tolist()
            if pd.notna(v) and str(v).strip() != ""
        ]
        if not regroup:
            continue
        # Le carnet R consomme des regroupements simples.
        # On conserve Disp + une seule variable (pas de croisement).
        if len(regroup) > 1:
            non_disp = [r for r in regroup if r != "Disp"]
            if len(non_disp) > 1:
                kept = non_disp[0]
                warnings.warn(
                    "Regroupement multiple détecté (croisement non supporté, parité carnet R). "
                    f"Demandé={regroup} -> conservé=['Disp', '{kept}'].",
                    stacklevel=2,
                )
                regroup = ["Disp", non_disp[0]]

        ponderation = build_ponderation_df(
            placettes,
            regroup,
            last_cycle,
            join_disp=False,
            dispositifs=dispositifs,
        )

        for tab_name, tab_df in tab_pla.items():
            out_name = tableau_output_name(regroup, tab_name)
            tableaux[out_name] = agreg_moy_sd_er(
                tab_df,
                regroup,
                TAB_DATA_DONNEES.get(tabpla_pop_and_suffix(tab_name)[0], "Dendro"),
                ponderation,
                placettes,
            )

    return tableaux
