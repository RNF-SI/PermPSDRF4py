"""Chapitre Flux — partie Evolution (flux entre compartiments, mortalité, décomposition BMP)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import numpy as np
import pandas as pd

from python.template.carnet.context import CarnetContext
from python.template.carnet.latex_util import includegraphics_if_exists
from python.template.carnet.chapitres.psdrf_Evol_BV import _evol_bv_light_grid
from python.template.carnet.chapitres.psdrf_Evol_common import (
    CAT_ORDER,
    evol_cycle_pairs,
    evol_cycles,
    evol_figures_dir,
    evol_label_suffix,
    latex_evol_data_insufficient_notice,
    resolve_evol_flux_inventory,
)

_FS_TICK = 11
_FS_AXIS = 12
_FS_LABEL = 10
_FS_NOTE = 9

_EVOL_BV = (
    "Non retrouvé",
    "Exploité",
    "Bois mort au sol",
    "Bois mort debout",
    "Vivant",
)
_EVOL_BMS = ("Non retrouvé", "Retrouvé")

_CAT_FOOTNOTE = (
    "\\footnotesize{PER (Perches) = diamètre compris entre 7, 5 cm et 17, 5 cm\\\\"
    "PB (Petits Bois) = diamètre compris entre 17, 5 cm et 27, 5 cm\\\\"
    "BM (Bois Moyens) = diamètre compris entre 27, 5 cm et 47, 5 cm\\\\"
    "GB (Gros Bois) = diamètre compris entre 47, 5 cm et 67, 5 cm\\\\"
    "TGB (Très Gros Bois) = diamètre supérieur à 67, 5 cm.}"
)

# Textes carnet et légendes de figures (parité psdrf_Evol_flux.Rnw)
_CAP_FLUX_INDIV = "Flux des individus depuis le cycle précédent, en proportion. "
_CAP_FLUX_VOL = "Flux des volumes depuis le cycle précédent, en proportion"
_CAP_MORT_IND = (
    "Répartition des individus morts entre deux cycles, en fonction de l'essence "
    "et de la catégorie de diamètre .Les valeurs dans les cases représentent la moyenne "
    "du nombre d'individus par hectare  qui est passé de vivant à mort entre les deux cycles. "
    "La valeur entre parenthèse et la couleur de la case représentent la proportion "
    "d'individus  par hectare mort à ce cycle par rapport au nombre d'individus vivant au "
    "cycle précédent, dans la case concernée. Cette proportion a été obtenue en faisant la "
    f"moyenne des proportions par placettes.\\\\{_CAT_FOOTNOTE}"
)
_CAP_MORT_VOL = (
    "Répartition de la biomasse (m3) morte entre deux cycles, en fonction de l'essence "
    "et de la catégorie de diamètre. Les valeurs dans les cases représentent la moyenne "
    "du volume par hectare qui est passé de vivant à mort entre les deux cycles, en m3. "
    "La valeur entre parenthèse et la couleur de la case représentent la proportion du "
    "volume par hectare mort à ce cycle par rapport au volume vivant au cycle précédent, "
    "dans la case concernée. Cette proportion a été obtenue en faisant la moyenne des "
    f"proportions par placettes.\\\\{_CAT_FOOTNOTE}"
)
_CAP_MORT_HIST_IND = (
    "Proportion d'individus morts depuis le cycle précédent, soit  selon leur essence, "
    f"soit selon leur catégorie de diamètre.\\\\{_CAT_FOOTNOTE}"
)
_CAP_MORT_HIST_VOL = (
    "Proportion du volumede bois morts depuis le cycle précédent, soit  selon leur essence, "
    f"soit selon leur catégorie de diamètre.\\\\{_CAT_FOOTNOTE}"
)
_CAP_DECOMP_BMP = (
    "Evolutions des volumes de chaque type de bois mort debout. "
    "\\\\\\footnotesize{Type 1 : ARBRE. Il correspond aux arbres morts ayant encore des branches."
    "Type 2 : CHANDELLE. Il comprend les bois morts debout de hauteur supérieure à 1,30 m, "
    "ainsi que les arbres ayant perdu la totalité ou la quasi-totalité de leurs branches. "
    "Type 3, 4 et 5 : SOUCHE. Il comprend les bois morts debout (souches) de hauteur inférieure "
    "à 1,30 m non déracinées. On distingue : le type 3 : souche d'origine inconnue,  le type4 : "
    "souches d'origine anthropique issues de la gestion forestière et le type 5 : les souches "
    "d'origine naturelle. NR : Bois mort debout non retrouvé au dernier cycle }"
)
_GRAPH_NOTE_ASTERISK = (
    "* : en fonction de la période de végétation du cycle précédent,\n"
    "il est possible qu'un arbre ait été noté comme mort\n"
    "alors qu'il était encore vivant"
)
_LEGEND_DECOMP_TITLE = "Catégorie"

_FLUX_COMPART_ITEMS = r"""
\begin{itemize}
\item \textbf{Arbre vivant} contient les données de tous les arbres vivants de plus de 7,5cm de diamètre;
\item \textbf{Bois mort debout} contient les données de tous les bois mort debout de plus de 7,5cm de diamètre, y compris les souches (hauteur inférieure à 1,3m) ;
\item \textbf{Bois mort au sol} contient les données de tous les bois mort au sol de plus de 30cm de diamètre car ils sont localisés (azimut-distance), contrairement au petit bois mort au sol.
\end{itemize}
"""

_FLUX_ARROW_ITEMS = r"""
\begin{itemize}
\item \textbf{Arbre vivant} vers \textbf{Arbre vivant} : les arbres vivants du cycle précédent ont été retrouvés et sont vivants;
\item \textbf{Arbre vivant} vers \textbf{Bois mort debout} : les arbres vivants au cycle précédent ont été retrouvés et enregistrés comme \textit{bois mort debout}, \textit{chandelle}, \textit{souche} ou \textit{souche naturelle} au cycle actuel;
\item \textbf{Arbre vivant} vers \textbf{Bois mort au sol} : les arbres vivants au cycle précédent ont été retrouvés et le champ \textit{coupe} a été complété par \textit{chablis} ;
\item \textbf{Arbre vivant} vers \textbf{Exploité} : les arbres vivants au cycle précédent ont été retrouvés et enregistrés comme \textit{souche anthropique} ou le champ \textit{coupe} a été complété par \textit{exploité};
\item \textbf{Arbre vivant} vers \textbf{Non retrouvé} : les arbres vivants au cycle précédent n'ont pas été retrouvés, il n'y a pas d'information complété dans le champ \textit{coupe}.
\item \textbf{Bois mort debout} vers \textbf{Arbre vivant} : les bois morts debouts (sans bourgeons ni feuilles de l'année visibles) du cycle précédent ont été retrouvés et sont vivants;
\item \textbf{Bois mort debout} vers \textbf{Bois mort debout} : les bois morts debouts au cycle précédent ont été retrouvés et enregistrés comme \textit{bois mort debout}, \textit{chandelle}, \textit{souche} ou \textit{souche naturelle} au cycle actuel. Il est possible qu'il soit passé de \textit{bois mort debout} ou \textit{chandelle} à \textit{souche};
\item \textbf{Arbre vivant} vers \textbf{Bois mort au sol} : les bois morts debouts au cycle précédent ont été retrouvés et le champ \textit{coupe} a été complété par \textit{chablis} ;
\item \textbf{Bois mort debout} vers \textbf{Exploité} : les bois morts debouts au cycle précédent ont été retrouvés et enregistrés comme \textit{souche anthropique} ou le champ \textit{coupe} a été complété par \textit{exploité};
\item \textbf{Bois mort debout} vers \textbf{Non retrouvé} : les bois morts debouts au cycle précédent n'ont pas été retrouvés, il n'y a pas d'information complétées dans le champ \textit{coupe} ou ils sont passés sous le diamètre de précontage de leur catégorie (7,5 cm ou 30 cm en fonction de la distance au centre de la placette);
\item \textbf{Bois mort au sol} vers \textbf{Bois mort au sol} : les bois morts au sol au cycle précédent ont été retrouvés;
\item \textbf{Bois mort au sol} vers \textbf{Non retrouvé} : les bois morts au sol au cycle précédent n'ont pas été retrouvés, ou sont passés sous le diamètre 30 cm et ne sont plus comptabilisés;
\end{itemize}
"""


@dataclass
class _FluxPipeline:
    tab_flux_bv: pd.DataFrame
    tab_flux_bmd: pd.DataFrame
    bv_ind: pd.DataFrame
    bv_vol: pd.DataFrame
    bmd_ind: pd.DataFrame
    bmd_vol: pd.DataFrame
    bms_ind: pd.DataFrame
    bms_vol: pd.DataFrame
    tab_mort: pd.DataFrame


def _inventory_column_template(*dfs: pd.DataFrame) -> list[str]:
    for df in dfs:
        if isinstance(df, pd.DataFrame) and not df.empty:
            return list(df.columns)
    return []


def _calcul_plac_remesure(
    arbres: pd.DataFrame,
    bmp: pd.DataFrame,
    perches: pd.DataFrame,
    taillis: pd.DataFrame,
    placettes: pd.DataFrame,
    cycle_num: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    cols = _inventory_column_template(bmp, arbres, perches, taillis)
    if not cols:
        return pd.DataFrame(), pd.DataFrame()

    def _align(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=cols)
        return df[cols]

    parts = [_align(bmp), _align(arbres), _align(perches), _align(taillis)]
    tab_ini = pd.concat(parts, ignore_index=True)
    tab_ini["IdPlac"] = (
        tab_ini["NumDisp"].astype(str) + "_" + tab_ini["NumPlac"].astype(str)
    )
    if tab_ini["EssRegPar"].isna().all():
        tab_ini["EssRegPar"] = tab_ini["EssReg"]

    plac = placettes.copy()
    plac["IdPlac"] = plac["NumDisp"].astype(str) + "_" + plac["NumPlac"].astype(str)
    valid = set(plac["IdPlac"].unique())
    tab_ini = tab_ini[tab_ini["IdPlac"].isin(valid)].copy()

    tab_gere = plac[plac["Gestion"].astype(str) == "Géré"]["IdPlac"]
    tab_non = plac[plac["Gestion"].astype(str) == "Non-géré"]["IdPlac"]
    tab_ini["Gestion"] = pd.Series(pd.NA, index=tab_ini.index, dtype="object")
    tab_ini.loc[tab_ini["IdPlac"].isin(tab_gere), "Gestion"] = "Géré"
    tab_ini.loc[tab_ini["IdPlac"].isin(tab_non), "Gestion"] = "Non-géré"

    plac_cn = tab_ini[tab_ini["Cycle"].astype(int) == int(cycle_num)].copy()
    return tab_ini, plac_cn


def _flux_tab_debout(
    tab_ini: pd.DataFrame,
    plac_cn: pd.DataFrame,
    cycle_num: int,
) -> dict[str, pd.DataFrame]:
    tab = tab_ini.copy()
    nha = pd.to_numeric(tab["Nha"], errors="coerce")
    vha = pd.to_numeric(tab["Vha"], errors="coerce")
    tab["Vol"] = np.where(nha != 0, vha / nha, np.nan)
    tab["Cat"] = pd.Categorical(tab["Cat"], categories=CAT_ORDER, ordered=True)

    id_plac_cn = set(plac_cn["IdPlac"].unique())
    id_arbres = tab.loc[tab["IdPlac"].isin(id_plac_cn), "IdArbre"].unique()
    tab_c12 = tab[tab["IdArbre"].isin(id_arbres)].copy()

    c_prev = int(cycle_num) - 1
    c_last = int(cycle_num)
    arbre_c1 = tab_c12[tab_c12["Cycle"].astype(int) == c_prev].copy()
    arbre_c2 = tab_c12[tab_c12["Cycle"].astype(int) == c_last].copy()

    type_na = arbre_c1["Type"].isna()
    bmp_c1 = arbre_c1[~type_na]
    vivant_c1 = arbre_c1[type_na]
    coupe = arbre_c1["Coupe"].astype(str)
    exploite_c1 = arbre_c1[coupe == "Exploité"]
    bmsc1 = arbre_c1[coupe.isin(["Chablis", "C"])]

    type2 = arbre_c2["Type"]
    type_num = pd.to_numeric(type2, errors="coerce")
    bmp_c2 = arbre_c2[type_num.isin([1, 2, 3, 5])]
    vivant_c2 = arbre_c2[type2.isna()]
    souche_c2 = arbre_c2[
        (type_num == 4) & (arbre_c2["Gestion"].astype(str) == "Géré")
    ]

    return {
        "arbreC1": arbre_c1,
        "BMPC1": bmp_c1,
        "VivantC1": vivant_c1,
        "ExploiteC1": exploite_c1,
        "BMSC1": bmsc1,
        "arbreC2": arbre_c2,
        "VivantC2": vivant_c2,
        "BMPC2": bmp_c2,
        "SoucheC2": souche_c2,
    }


def _flux_debout(
    tab_debout: dict[str, pd.DataFrame],
    *,
    vivant: bool,
) -> pd.DataFrame:
    if vivant:
        tab = tab_debout["VivantC1"].copy()
    else:
        tab = tab_debout["BMPC1"].copy()
        bmp2 = tab_debout["BMPC2"][
            ["IdArbre", "StadeE", "StadeD", "Type", "Vha"]
        ].rename(
            columns={
                "StadeE": "StadeE2",
                "StadeD": "StadeD2",
                "Type": "Type2",
                "Vha": "Vha2",
            }
        )
        tab = tab.merge(bmp2, on="IdArbre", how="left")
        v1 = pd.to_numeric(tab.get("Vha"), errors="coerce")
        v2 = pd.to_numeric(tab.get("Vha2"), errors="coerce")
        tab["DiffVha"] = np.where(v1.notna() & v2.notna(), v1 - v2, np.nan)
        tab["Stade1"] = tab["StadeE"].astype(str) + "-" + tab["StadeD"].astype(str)
        tab["Stade2"] = tab["StadeE2"].astype(str) + "-" + tab["StadeD2"].astype(str)

    ids_viv2 = set(tab_debout["VivantC2"]["IdArbre"])
    ids_bmp2 = set(tab_debout["BMPC2"]["IdArbre"])
    ids_souche = set(tab_debout["SoucheC2"]["IdArbre"])
    ids_exploit = set(tab_debout["ExploiteC1"]["IdArbre"])
    ids_bmsc1 = set(tab_debout["BMSC1"]["IdArbre"])

    def _evol(row: pd.Series) -> str:
        iid = row["IdArbre"]
        if iid in ids_viv2:
            return "Vivant"
        if iid in ids_bmp2:
            return "Bois mort debout"
        if iid in ids_souche:
            return "Exploité"
        if iid in ids_exploit:
            return "Exploité"
        if iid in ids_bmsc1:
            return "Bois mort au sol"
        return "Non retrouvé"

    tab["Evolution"] = tab.apply(_evol, axis=1)
    tab["Evolution"] = pd.Categorical(tab["Evolution"], categories=_EVOL_BV, ordered=True)
    return tab


def _flux_sol(
    bms_sup30: pd.DataFrame,
    plac_cn: pd.DataFrame,
    cycle_num: int,
) -> pd.DataFrame:
    if bms_sup30.empty:
        return pd.DataFrame(columns=["Evolution", "Nha", "Vha", "IdPlac", "IdArbre"])
    bms = bms_sup30.copy()
    bms["Nha"] = 10000.0 / (np.pi * 20.0**2)
    bms["IdArbre"] = (
        bms["NumDisp"].astype(str)
        + "_"
        + bms["NumPlac"].astype(str)
        + "_"
        + bms["Id"].astype(str)
    )
    bms["IdPlac"] = bms["NumDisp"].astype(str) + "_" + bms["NumPlac"].astype(str)

    id_plac_cn = set(plac_cn["IdPlac"].unique())
    id_arbres = bms.loc[bms["IdPlac"].isin(id_plac_cn), "IdArbre"].unique()
    tab_c12 = bms[bms["IdArbre"].isin(id_arbres)].copy()

    c_prev = int(cycle_num) - 1
    c_last = int(cycle_num)
    bmsc1 = tab_c12[tab_c12["Cycle"].astype(int) == c_prev].copy()
    tab = bmsc1.copy()

    azimut = tab["Azimut"] if "Azimut" in tab.columns else pd.Series(np.nan, index=tab.index)
    if azimut.isna().all():
        tab["Evolution"] = "Non retrouvé"
        tab["Evolution"] = pd.Categorical(tab["Evolution"], categories=_EVOL_BMS, ordered=True)
        return tab

    tab = tab[azimut.notna()].copy()
    bmsc2 = tab_c12[tab_c12["Cycle"].astype(int) == c_last]
    ids_c2 = set(bmsc2["IdArbre"])
    tab["Evolution"] = np.where(tab["IdArbre"].isin(ids_c2), "Retrouvé", "Non retrouvé")
    tab["Evolution"] = pd.Categorical(tab["Evolution"], categories=_EVOL_BMS, ordered=True)
    return tab


def _flux_prop(tab: pd.DataFrame, variable: str) -> pd.DataFrame:
    ev_vals = set(tab["Evolution"].astype(str).unique())
    all_evolutions = list(_EVOL_BMS if "Retrouvé" in ev_vals else _EVOL_BV)

    val = pd.to_numeric(tab[variable], errors="coerce").fillna(0.0)
    work = tab.assign(_val=val)
    somme = (
        work.groupby(["IdPlac", "Evolution"], observed=False)["_val"]
        .sum()
        .reset_index(name="somme_Nha")
    )
    placettes = somme["IdPlac"].unique()
    idx = pd.MultiIndex.from_product(
        [placettes, all_evolutions], names=["IdPlac", "Evolution"]
    )
    somme = somme.set_index(["IdPlac", "Evolution"]).reindex(idx, fill_value=0.0).reset_index()

    moyenne = (
        somme.groupby("Evolution", observed=False)["somme_Nha"]
        .mean()
        .reindex(all_evolutions, fill_value=0.0)
        .reset_index()
    )
    moyenne.columns = ["Evolution", "moyenne_Nha"]
    total = float(moyenne["moyenne_Nha"].sum())
    moyenne["Freq"] = np.where(total > 0, moyenne["moyenne_Nha"] / total * 100.0, 0.0)
    moyenne["Freq"] = moyenne["Freq"].round(1)
    return moyenne


def _freq_val(prop: pd.DataFrame, evolution: str) -> float:
    sub = prop[prop["Evolution"].astype(str) == evolution]
    if sub.empty:
        return 0.0
    return float(sub["Freq"].iloc[0])


def _calcul_mortalite(tab_flux_bv: pd.DataFrame) -> pd.DataFrame:
    keep = {"Vivant", "Bois mort debout", "Bois mort au sol"}
    tab = tab_flux_bv[tab_flux_bv["Evolution"].astype(str).isin(keep)].copy()
    tab["vitalite"] = np.where(tab["Evolution"].astype(str) == "Vivant", "Vivant", "Mort")
    return tab


def _run_flux_pipeline(
    tables: dict[str, pd.DataFrame],
    cycle_num: int,
) -> _FluxPipeline | None:
    plac_rem = _calcul_plac_remesure(
        tables["Arbres"],
        tables["BMP"],
        tables["Perches"],
        tables["Taillis"],
        tables["Placettes"],
        cycle_num,
    )
    tab_ini, plac_cn = plac_rem
    if tab_ini.empty or plac_cn.empty:
        return None

    tab_debout = _flux_tab_debout(tab_ini, plac_cn, cycle_num)
    tab_flux_bv = _flux_debout(tab_debout, vivant=True)
    tab_flux_bmd = _flux_debout(tab_debout, vivant=False)
    tab_flux_bms = _flux_sol(tables["BMSsup30"], plac_cn, cycle_num)

    return _FluxPipeline(
        tab_flux_bv=tab_flux_bv,
        tab_flux_bmd=tab_flux_bmd,
        bv_ind=_flux_prop(tab_flux_bv, "Nha"),
        bv_vol=_flux_prop(tab_flux_bv, "Vha"),
        bmd_ind=_flux_prop(tab_flux_bmd, "Nha"),
        bmd_vol=_flux_prop(tab_flux_bmd, "Vha"),
        bms_ind=_flux_prop(tab_flux_bms, "Nha"),
        bms_vol=_flux_prop(tab_flux_bms, "Vha"),
        tab_mort=_calcul_mortalite(tab_flux_bv),
    )


def _circumcenter(
    p1: tuple[float, float],
    p2: tuple[float, float],
    p3: tuple[float, float],
) -> tuple[float, float]:
    """Centre du cercle passant par trois points."""
    ax, ay = p1
    bx, by = p2
    cx, cy = p3
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return ((ax + bx + cx) / 3.0, (ay + by + cy) / 3.0)
    ux = (
        (ax * ax + ay * ay) * (by - cy)
        + (bx * bx + by * by) * (cy - ay)
        + (cx * cx + cy * cy) * (ay - by)
    ) / d
    uy = (
        (ax * ax + ay * ay) * (cx - bx)
        + (bx * bx + by * by) * (ax - cx)
        + (cx * cx + cy * cy) * (bx - ax)
    ) / d
    return (float(ux), float(uy))


def _angle_on_ccw_arc(a0: float, a1: float, a_test: float) -> bool:
    """True si a_test est sur l'arc CCW de a0 vers a1."""
    span = (a1 - a0) % (2.0 * np.pi)
    off = (a_test - a0) % (2.0 * np.pi)
    return off <= span + 1e-9


def _sample_circular_arc(
    start: tuple[float, float],
    end: tuple[float, float],
    bulge: tuple[float, float],
    *,
    n: int = 96,
) -> tuple[np.ndarray, np.ndarray]:
    """Points réguliers sur un arc de cercle (via point de rebond à droite)."""
    ccx, ccy = _circumcenter(start, end, bulge)
    r = float(np.hypot(start[0] - ccx, start[1] - ccy))
    a0 = float(np.arctan2(start[1] - ccy, start[0] - ccx))
    a1 = float(np.arctan2(end[1] - ccy, end[0] - ccx))
    ab = float(np.arctan2(bulge[1] - ccy, bulge[0] - ccx))
    if _angle_on_ccw_arc(a0, a1, ab):
        angles = np.linspace(a0, a0 + ((a1 - a0) % (2.0 * np.pi)), n)
    else:
        angles = np.linspace(a0, a0 - (2.0 * np.pi - ((a1 - a0) % (2.0 * np.pi))), n)
    xs = ccx + r * np.cos(angles)
    ys = ccy + r * np.sin(angles)
    return xs, ys


def _sample_elliptical_arc(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    n: int = 96,
) -> tuple[np.ndarray, np.ndarray]:
    """Arc d'ellipse (rx < ry) passant par le bas du libellé — boucle haute et étroite."""

    def _param_angle(px: float, py: float) -> float:
        return float(np.arctan2((py - cy) / ry, (px - cx) / rx))

    a0 = _param_angle(start[0], start[1])
    a1 = _param_angle(end[0], end[1])
    amid = -np.pi / 2.0
    if _angle_on_ccw_arc(a0, a1, amid):
        angles = np.linspace(a0, a0 + ((a1 - a0) % (2.0 * np.pi)), n)
    else:
        angles = np.linspace(a0, a0 - (2.0 * np.pi - ((a1 - a0) % (2.0 * np.pi))), n)
    xs = cx + rx * np.cos(angles)
    ys = cy + ry * np.sin(angles)
    return xs, ys


_LOOP_CX = 0.35
_LOOP_RX = 0.38
_LOOP_RY = 1.2
_LOOP_START_X = 0.2  # à droite de l'axe des flèches verticales (x=0)
_FLUX_ARROWSTYLE = "-|>"
# Largeur PDF des diagrammes de flux (individus / volume)
_FLUX_DIAGRAM_WIDTH = "1.0\\textwidth"


def _elliptical_loop_cy(y_label: float, x_start: float) -> float:
    """Centre vertical de l'ellipse pour que le départ soit sur le point (x_start, y_label)."""
    t = float(np.sqrt(max(0.0, 1.0 - ((x_start - _LOOP_CX) / _LOOP_RX) ** 2)))
    return float(y_label - _LOOP_RY * t)


def _arrow_lw_prop(freq: float, max_freq: float, *, min_lw: float = 0.35, max_lw: float = 18.0) -> float:
    """Épaisseur linéairement proportionnelle à la valeur affichée (%), réduite de moitié."""
    if max_freq <= 0:
        return min_lw * 0.5
    return 0.5 * (min_lw + (float(freq) / max_freq) * (max_lw - min_lw))


def _build_graph_flux(
    bv: pd.DataFrame,
    bmd: pd.DataFrame,
    bms: pd.DataFrame,
    fig_dir: Path,
    *,
    stem: str,
) -> Path | None:
    try:
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyArrowPatch
        from matplotlib.path import Path as MplPath
    except ModuleNotFoundError:
        return None

    def f(df: pd.DataFrame, ev: str) -> float:
        return _freq_val(df, ev)

    flux_vals = [
        f(bv, "Bois mort debout"),
        f(bv, "Vivant"),
        f(bv, "Exploité"),
        f(bv, "Non retrouvé"),
        f(bv, "Bois mort au sol"),
        f(bmd, "Bois mort debout"),
        f(bmd, "Bois mort au sol"),
        f(bmd, "Exploité"),
        f(bmd, "Non retrouvé"),
        f(bmd, "Vivant"),
        f(bms, "Retrouvé"),
        f(bms, "Non retrouvé"),
    ]
    max_freq = max(max(flux_vals), 1.0)

    fig, ax = plt.subplots(figsize=(11.0, 10.2))
    ax.set_xlim(-3.1, 3.1)
    ax.set_ylim(-3.5, 16.2)
    ax.axis("off")
    ax.set_facecolor("white")

    def _patch_lw(freq: float) -> tuple[float, float]:
        lw = _arrow_lw_prop(freq, max_freq)
        # mutation_scale seul : agrandit la pointe |-|> sans modifier l'épaisseur du trait
        return lw, 40.0 + lw * 0.65

    def _add_line(x0, y0, x1, y1, color: str, freq: float) -> None:
        lw, ms = _patch_lw(freq)
        ax.add_patch(
            FancyArrowPatch(
                (x0, y0),
                (x1, y1),
                arrowstyle=_FLUX_ARROWSTYLE,
                mutation_scale=ms,
                linewidth=lw,
                color=color,
                shrinkA=0,
                shrinkB=0,
            )
        )

    def _add_quad(
        start: tuple[float, float],
        end: tuple[float, float],
        ctrl: tuple[float, float],
        color: str,
        freq: float,
    ) -> None:
        lw, ms = _patch_lw(freq)
        verts = [start, ctrl, end]
        path = MplPath(verts, [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3])
        ax.add_patch(
            FancyArrowPatch(
                path=path,
                arrowstyle=_FLUX_ARROWSTYLE,
                mutation_scale=ms,
                linewidth=lw,
                color=color,
                shrinkA=0,
                shrinkB=0,
            )
        )

    def _add_cubic(
        start: tuple[float, float],
        cp1: tuple[float, float],
        cp2: tuple[float, float],
        end: tuple[float, float],
        color: str,
        freq: float,
    ) -> None:
        """Arc cubique (2 points de contrôle) — courbe plus arrondie que quad."""
        lw, ms = _patch_lw(freq)
        verts = [start, cp1, cp2, end]
        path = MplPath(
            verts,
            [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4],
        )
        ax.add_patch(
            FancyArrowPatch(
                path=path,
                arrowstyle=_FLUX_ARROWSTYLE,
                mutation_scale=ms,
                linewidth=lw,
                color=color,
                shrinkA=0,
                shrinkB=0,
            )
        )

    def _add_elliptical_loop(
        start: tuple[float, float],
        end: tuple[float, float],
        color: str,
        freq: float,
        *,
        y_label: float,
    ) -> None:
        """Boucle elliptique ; départ décalé à droite des flèches verticales (x=0)."""
        lw, ms = _patch_lw(freq)
        cy = _elliptical_loop_cy(y_label, start[0])
        xs, ys = _sample_elliptical_arc(_LOOP_CX, cy, _LOOP_RX, _LOOP_RY, start, end)
        verts = np.column_stack([xs, ys])
        codes = np.full(len(verts), MplPath.LINETO)
        codes[0] = MplPath.MOVETO
        path = MplPath(verts, codes)
        ax.add_patch(
            FancyArrowPatch(
                path=path,
                arrowstyle=_FLUX_ARROWSTYLE,
                mutation_scale=ms,
                linewidth=lw,
                color=color,
                shrinkA=0,
                shrinkB=0,
            )
        )

    arrow_specs: list[tuple[float, str, tuple]] = [
        (0.0, "line", (0, 15, 0, 10.5, "#8AAC3E")),
        (f(bv, "Bois mort debout"), "line", (0, 10, 0, 5.8, "#598979")),
        (f(bmd, "Bois mort au sol"), "line", (0, 5, 0, 0.8, "#8B5500")),
        (f(bv, "Exploité"), "quad", ((-0.05, 10), (-1, 7), (-0.55, 8.9), "#598979")),
        (f(bmd, "Exploité"), "quad", ((-0.05, 5), (-1, 2), (-0.55, 3.4), "#8B5500")),
        (f(bv, "Non retrouvé"), "line", (-0.05, 10, -1.5, 10, "#598979")),
        (f(bmd, "Non retrouvé"), "line", (-0.05, 5, -1.5, 5, "#8B5500")),
        (f(bms, "Non retrouvé"), "line", (-0.05, 0, -1.5, 0, "#5f3b00")),
        (
            f(bmd, "Vivant"),
            "cubic",
            ((0.12, 5), (1.85, 5.4), (2.55, 8.4), (0.6, 10), "#8B5500"),
        ),
        (
            f(bv, "Bois mort au sol"),
            "cubic",
            ((0.12, 10), (2.45, 9.2), (2.75, 1.8), (0.5, 0), "#598979"),
        ),
        # Boucles circulaires : départ bas du libellé, rebond à droite, arrivée côté droit
        (
            f(bv, "Vivant"),
            "ellipse",
            ((_LOOP_START_X, 10), (0.44, 10.02), 10, "#598979"),
        ),
        (
            f(bmd, "Bois mort debout"),
            "ellipse",
            ((_LOOP_START_X, 5), (0.44, 5.02), 5, "#8B5500"),
        ),
        (
            f(bms, "Retrouvé"),
            "ellipse",
            ((_LOOP_START_X, 0), (0.44, 0.02), 0, "#5f3b00"),
        ),
    ]
    arrow_specs.sort(key=lambda item: item[0])
    for freq, kind, args in arrow_specs:
        if kind == "line":
            _add_line(*args, freq=freq)
        elif kind == "ellipse":
            start, end, y_label, color = args
            _add_elliptical_loop(start, end, color, freq, y_label=float(y_label))
        elif kind == "cubic":
            start, cp1, cp2, end, color = args
            _add_cubic(start, cp1, cp2, end, color, freq)
        else:
            start, end, ctrl, color = args
            _add_quad(start, end, ctrl, color, freq)

    texts = [
        (0.1, 6.5, str(f(bv, "Bois mort debout")), "#598979"),
        (0.1, 1.5, str(f(bmd, "Bois mort au sol")), "#8B5500"),
        (0.63, 7.9, str(f(bv, "Vivant")), "#598979"),
        (0.63, 2.9, str(f(bmd, "Bois mort debout")), "#8B5500"),
        (0.63, -2.1, str(f(bms, "Retrouvé")), "#8B5500"),
        (-0.75, 7.0, str(f(bv, "Exploité")), "#598979"),
        (-0.75, 2.0, str(f(bmd, "Exploité")), "#8B5500"),
        (-1.2, 9.5, str(f(bv, "Non retrouvé")), "#598979"),
        (-1.2, 4.5, str(f(bmd, "Non retrouvé")), "#8B5500"),
        (-1.2, -0.6, str(f(bms, "Non retrouvé")), "#5f3b00"),
        (1.8, 8.0, f"{f(bmd, 'Vivant')} *", "#8B5500"),
        (2.2, 5.0, str(f(bv, "Bois mort au sol")), "#598979"),
    ]
    for x, y, lbl, col in texts:
        ax.text(x, y, lbl, fontsize=_FS_TICK, color=col, va="bottom", ha="left")

    labels = [
        (0, 15, "Régénération", "#8AAC3E"),
        (0, 10, "Arbre vivant", "#598979"),
        (0, 5, "Bois mort\ndebout", "#8B5500"),
        (0, 0, "Bois mort\nau sol", "#5f3b00"),
        (-1.42, 7, "Exploité", "#606662"),
        (-1.42, 2, "Exploité", "#606662"),
        (-2.155, 10, "Non retrouvé", "#849187"),
        (-2.155, 5, "Non retrouvé", "#849187"),
        (-2.28, 0, "Non retrouvé\nou décomposé ", "#849187"),
    ]
    for x, y, lbl, col in labels:
        ax.text(
            x,
            y,
            lbl,
            fontsize=_FS_AXIS,
            fontweight="bold",
            color=col,
            ha="center",
            va="center",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="none"),
            zorder=5,
        )

    ax.text(
        2,
        -2,
        _GRAPH_NOTE_ASTERISK,
        fontsize=_FS_NOTE,
        ha="left",
        va="top",
        bbox=dict(facecolor="white", edgecolor="none"),
        zorder=5,
    )

    out = fig_dir / f"{stem}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def _mortalite_heatmap(
    tab_mort: pd.DataFrame,
    value_col: str,
    fig_dir: Path,
    *,
    stem: str,
    cbar_label: str,
) -> Path | None:
    try:
        import matplotlib.pyplot as plt
    except ModuleNotFoundError:
        return None

    val = pd.to_numeric(tab_mort[value_col], errors="coerce").fillna(0.0)
    work = tab_mort.assign(_val=val)
    mort = (
        work.groupby(["EssRegPar", "Cat", "vitalite", "IdPlac"], observed=False)["_val"]
        .sum()
        .reset_index()
    )
    pivot = mort.pivot_table(
        index=["EssRegPar", "Cat", "IdPlac"],
        columns="vitalite",
        values="_val",
        fill_value=0.0,
    ).reset_index()
    for col in ("Mort", "Vivant"):
        if col not in pivot.columns:
            pivot[col] = 0.0
    pivot["freq_mort"] = pivot["Mort"] / (pivot["Mort"] + pivot["Vivant"]).replace(0, np.nan) * 100
    pivot["freq_mort"] = pivot["freq_mort"].fillna(0.0)

    ess_cat = (
        pivot.groupby(["EssRegPar", "Cat"], observed=False)[["Mort", "Vivant", "freq_mort"]]
        .mean()
        .reset_index()
    )
    ess_regs = sorted(ess_cat["EssRegPar"].dropna().unique(), key=str)
    cats = [c for c in CAT_ORDER if c in ess_cat["Cat"].astype(str).values]
    if not cats:
        cats = list(CAT_ORDER)

    mat = np.zeros((len(ess_regs), len(cats)))
    labels = [[""] * len(cats) for _ in ess_regs]
    for i, ess in enumerate(ess_regs):
        for j, cat in enumerate(cats):
            row = ess_cat[(ess_cat["EssRegPar"] == ess) & (ess_cat["Cat"].astype(str) == cat)]
            if row.empty:
                continue
            r0 = row.iloc[0]
            mort_v = float(r0["Mort"])
            freq = float(r0["freq_mort"])
            mat[i, j] = freq
            if mort_v > 0 or float(r0["Vivant"]) > 0:
                labels[i][j] = f"{mort_v:.1f}\n({freq:.1f}%)"

    fig, ax = plt.subplots(figsize=(9.5, max(4.5, len(ess_regs) * 0.45)))
    im = ax.imshow(mat, aspect="auto", cmap="Reds", vmin=0, vmax=100)
    ax.set_xticks(range(len(cats)))
    ax.set_xticklabels(cats, rotation=45, ha="right", fontsize=_FS_TICK)
    ax.set_yticks(range(len(ess_regs)))
    ax.set_yticklabels(ess_regs, fontsize=_FS_TICK)
    for i in range(len(ess_regs)):
        for j in range(len(cats)):
            if labels[i][j]:
                ax.text(j, i, labels[i][j], ha="center", va="center", fontsize=9, color="black")
    ax.set_xlabel("Catégorie de diamètre", fontsize=_FS_AXIS)
    ax.set_ylabel("Essences regroupées", fontsize=_FS_AXIS)
    cbar = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label(cbar_label, fontsize=_FS_TICK)
    cbar.ax.tick_params(labelsize=_FS_TICK)
    fig.tight_layout()
    out = fig_dir / f"{stem}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _mortalite_hist(
    tab_mort: pd.DataFrame,
    value_col: str,
    fig_dir: Path,
    *,
    stem: str,
    ylabel: str,
) -> Path | None:
    try:
        import matplotlib.pyplot as plt
    except ModuleNotFoundError:
        return None

    val = pd.to_numeric(tab_mort[value_col], errors="coerce").fillna(0.0)
    work = tab_mort.assign(_val=val)
    mort = (
        work.groupby(["EssRegPar", "Cat", "vitalite", "IdPlac"], observed=False)["_val"]
        .sum()
        .reset_index()
    )
    pivot = mort.pivot_table(
        index=["EssRegPar", "Cat", "IdPlac"],
        columns="vitalite",
        values="_val",
        fill_value=0.0,
    ).reset_index()
    for col in ("Mort", "Vivant"):
        if col not in pivot.columns:
            pivot[col] = 0.0

    def _group_summary(group_col: str) -> pd.DataFrame:
        g = (
            pivot.groupby(group_col, observed=False)
            .agg(Mort=("Mort", "sum"), Vivant=("Vivant", "sum"), N=(group_col, "count"))
            .reset_index()
        )
        g["Freq"] = g["Mort"] / (g["Mort"] + g["Vivant"]).replace(0, np.nan) * 100
        g["Freq"] = g["Freq"].fillna(0.0)
        p = g["Freq"] / 100.0
        g["SE"] = np.sqrt(p * (1 - p) / g["N"].replace(0, np.nan)) * 100
        g["SE"] = g["SE"].fillna(0.0)
        g["IC_inf"] = (g["Freq"] - 1.96 * g["SE"]).clip(0, 100)
        g["IC_sup"] = (g["Freq"] + 1.96 * g["SE"]).clip(0, 100)
        return g

    ess = _group_summary("EssRegPar")
    cat = _group_summary("Cat")
    cat["Cat"] = pd.Categorical(cat["Cat"], categories=CAT_ORDER, ordered=True)
    cat = cat.sort_values("Cat")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))
    for ax, data, xcol, xlab in (
        (axes[0], ess, "EssRegPar", "Essence regroupée"),
        (axes[1], cat, "Cat", "Catégorie de diamètre"),
    ):
        x = np.arange(len(data))
        ax.bar(x, data["Freq"], color="gray", edgecolor="black", width=0.65, zorder=2)
        yerr = np.vstack([data["Freq"] - data["IC_inf"], data["IC_sup"] - data["Freq"]])
        ax.errorbar(x, data["Freq"], yerr=yerr, fmt="none", ecolor="black", capsize=3)
        for i, v in enumerate(data["Freq"]):
            ax.text(i, float(v) + 2, f"{float(v):.2f}", ha="center", fontsize=_FS_TICK)
        ax.set_xticks(x)
        ax.set_xticklabels(data[xcol].astype(str), rotation=30, ha="right", fontsize=_FS_TICK)
        ax.set_ylim(0, 100)
        ax.set_ylabel(ylabel, fontsize=_FS_AXIS)
        ax.set_xlabel(xlab, fontsize=_FS_AXIS)
        _evol_bv_light_grid(ax)
    fig.tight_layout()
    out = fig_dir / f"{stem}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_decomposition_bmp_vol(
    tab_flux_bmd: pd.DataFrame,
    fig_dir: Path,
    *,
    stem: str,
) -> Path | None:
    try:
        import matplotlib.pyplot as plt
    except ModuleNotFoundError:
        return None

    if tab_flux_bmd.empty or "Type" not in tab_flux_bmd.columns:
        return None

    df = tab_flux_bmd.copy()
    vha = pd.to_numeric(df.get("Vha"), errors="coerce")
    vha2 = pd.to_numeric(df.get("Vha2"), errors="coerce")
    diff = pd.to_numeric(df.get("DiffVha"), errors="coerce")
    evol = df["Evolution"].astype(str)
    df = df.assign(
        Vol_BMP_NR=np.where(evol == "Non retrouvé", vha, 0.0),
        Vol_retrouve=np.where(evol != "Non retrouvé", vha2, 0.0),
        Vol_decompo=np.where(evol != "Non retrouvé", diff, 0.0),
    )
    type_num = pd.to_numeric(df["Type"], errors="coerce")
    agg = (
        df.groupby(type_num, observed=False)[["Vol_BMP_NR", "Vol_retrouve", "Vol_decompo"]]
        .sum()
        .reindex(range(1, 6), fill_value=0.0)
        .reset_index()
    )
    agg.columns = ["Type", "Vol_BMP_NR", "Vol_retrouve", "Vol_decompo"]
    total = agg[["Vol_BMP_NR", "Vol_retrouve", "Vol_decompo"]].sum(axis=1)
    for col, out in (
        ("Vol_BMP_NR", "Prop_BMP_NR"),
        ("Vol_retrouve", "Prop_retrouve"),
        ("Vol_decompo", "Prop_decompo"),
    ):
        agg[out] = np.where(total > 0, agg[col] / total, 0.0)

    cats = [
        ("Prop_BMP_NR", "Volume des individus non retrouvés"),
        ("Prop_decompo", "Volume décomposé"),
        ("Prop_retrouve", "Volume toujours sur pied"),
    ]
    colors = ["#B3B3B3", "#808080", "#4D4D4D"]
    fig, ax = plt.subplots(figsize=(9.0, 4.5))
    x = np.arange(len(agg))
    bottom = np.zeros(len(agg))
    for (col, label), color in zip(cats, colors):
        vals = agg[col].to_numpy(dtype=float)
        ax.bar(x, vals, bottom=bottom, label=label, color=color, width=0.7)
        bottom += vals
    ax.set_xticks(x)
    ax.set_xticklabels([str(int(t)) for t in agg["Type"]], fontsize=_FS_TICK)
    ax.set_ylim(0, 1.05)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
    ax.set_xlabel("Type de bois mort sur pied au cycle 1", fontsize=_FS_AXIS)
    ax.set_ylabel("Proportion (%)", fontsize=_FS_AXIS)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.12),
        ncol=1,
        fontsize=_FS_TICK,
        title=_LEGEND_DECOMP_TITLE,
        title_fontsize=_FS_TICK,
    )
    ax.tick_params(axis="y", labelsize=_FS_TICK)
    fig.tight_layout()
    out = fig_dir / f"{stem}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _fig_block(fig: Path | None, *, label: str, cap_short: str, cap_long: str, width: str) -> str:
    if fig is None:
        return ""
    return (
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig, width=width)}\n"
        f"\\caption[{cap_short}]{{{cap_long}}}\n"
        f"\\label{{{label}}}\n"
        "\\end{figure}\n\n"
    )


def _build_evol_flux_section_tex_pair(
    ctx: CarnetContext,
    c_prev: int,
    c_last: int,
    *,
    pair_suffix: str,
    include_section: bool,
    title_level: str,
) -> str:
    suffix = f"{evol_label_suffix(ctx)}_{pair_suffix}"
    fig_dir = evol_figures_dir(ctx)

    tables, flux_report = resolve_evol_flux_inventory(ctx, c_prev, c_last)
    if not tables:
        missing = flux_report.get("missing_required", [])
        if missing:
            return latex_evol_data_insufficient_notice("Flux", missing)
        return ""

    partial_note = ""
    missing_opt = flux_report.get("missing_optional", [])
    if missing_opt:
        partial_note = (
            "\\footnotesize{Données Flux partielles (tables absentes ou vides : "
            + ", ".join(missing_opt)
            + ").}\n\n"
        )

    pipe = _run_flux_pipeline(tables, c_last)
    if pipe is None:
        return ""

    fig_flux_ind = _build_graph_flux(
        pipe.bv_ind, pipe.bmd_ind, pipe.bms_ind, fig_dir, stem=f"Flux_indiv{suffix}"
    )
    fig_flux_vol = _build_graph_flux(
        pipe.bv_vol, pipe.bmd_vol, pipe.bms_vol, fig_dir, stem=f"Flux_vol{suffix}"
    )
    fig_mort_ind = _mortalite_heatmap(
        pipe.tab_mort,
        "Nha",
        fig_dir,
        stem=f"MortaliteIndividus{suffix}",
        cbar_label="Proportion d'individus/ha \nmorts (%)",
    )
    fig_mort_ind_hist = _mortalite_hist(
        pipe.tab_mort,
        "Nha",
        fig_dir,
        stem=f"MortaliteIndividus_hist{suffix}",
        ylabel="Proportion d'individus morts (%)",
    )
    fig_mort_vol = _mortalite_heatmap(
        pipe.tab_mort,
        "Vha",
        fig_dir,
        stem=f"MortaliteVolume{suffix}",
        cbar_label="Proportion de volume/ha \nd'individus morts (%)",
    )
    fig_mort_vol_hist = _mortalite_hist(
        pipe.tab_mort,
        "Vha",
        fig_dir,
        stem=f"MortaliteVolumes_hist{suffix}",
        ylabel="Proportion d'individus morts (%)",
    )
    fig_decomp = _build_decomposition_bmp_vol(
        pipe.tab_flux_bmd, fig_dir, stem=f"DecompositionBMP_vol{suffix}"
    )

    if not any(
        (
            fig_flux_ind,
            fig_flux_vol,
            fig_mort_ind,
            fig_mort_ind_hist,
            fig_mort_vol,
            fig_mort_vol_hist,
            fig_decomp,
        )
    ):
        return ""

    intro = (
        "\\section{A l'échelle du dispositif}\n"
        if include_section
        else ""
    )
    intro += f"\\{title_level}{{Evolution entre les cycles {c_prev} et {c_last}}}\n"
    intro += partial_note

    return (
        intro
        +
        "\\subsection{Individus}\n"
        "\\subsubsection{Flux d'individus entre les compartiments : arbres vivants, "
        "bois morts debout et bois morts au sol}\n"
        "Le suivi individuel des arbres et bois mort permet de connaitre l'évolution de chaque "
        "individu depuis le dernier cycle. En les regroupant par compartiment (vivant, morts debout "
        "et morts au sol), il est ainsi possible de calculer les proportions d'individus  étant "
        "toujours dans le même compartiment, ou bien ayant évolué (mortalité, chablis, exploitation, "
        "décomposition ..) \\\\\n\n"
        f"La figure~\\ref{{fig:Flux_indiv{suffix}}}  représente les flux d'individus entre les "
        f"différents compartiments entre les cycles {c_prev} et {c_last}. \n\n"
        + _fig_block(
            fig_flux_ind,
            label=f"fig:Flux_indiv{suffix}",
            cap_short=_CAP_FLUX_INDIV,
            cap_long=_CAP_FLUX_INDIV,
            width=_FLUX_DIAGRAM_WIDTH,
        )
        + "Les compartiments contiennent les éléments suivant: \n"
        + _FLUX_COMPART_ITEMS
        + f"\nLes flèches symbolisent ce que sont devenus les éléments des compartiments entre les cycles {c_prev} et {c_last}: \n"
        + _FLUX_ARROW_ITEMS
        + "\n\\subsubsection {Mortalité des individus}\n"
        f"La figure~\\ref{{fig:MortaliteIndividus{suffix}}} rassemble, par essence et par catégorie "
        "de diamètre, les nombres d'individus vivants au cycle précédent et qui sont morts (debout ou "
        "au sol) à ce cycle. \\\\\n"
        "Pour calculer les proportions, seuls les individus vivants, morts debout et morts au sol "
        "sont pris en compte dans les calculs. Autrement dit, les arbres non retrouvés ou exploités "
        "ne sont pas pris en compte dans les calculs.\n\n"
        + _fig_block(
            fig_mort_ind,
            label=f"fig:MortaliteIndividus{suffix}",
            cap_short=_CAP_MORT_IND,
            cap_long=_CAP_MORT_IND,
            width="0.95\\linewidth",
        )
        + f"La figure~\\ref{{fig:MortaliteIndividus_hist{suffix}}} synthétise la mortalité par essence "
        "d'une part et par catégorie de diamètre d'autre part. La proportion est calculée pour une "
        "catégorie, ou une essence donnée. Par exemple, la proportion qui est affichée pour les perches "
        f"représente le nombre de perche morte entre les cycles {c_prev} et {c_last}, par rapport au nombre de perche "
        "vivant au précédent.\n\n"
        + _fig_block(
            fig_mort_ind_hist,
            label=f"fig:MortaliteIndividus_hist{suffix}",
            cap_short=_CAP_MORT_HIST_IND,
            cap_long=_CAP_MORT_HIST_IND,
            width="0.95\\linewidth",
        )
        + "\\subsection{Volumes}\n"
        "\\subsubsection{Flux de volumes entre les compartiments : arbres vivants, bois morts debout "
        "et bois morts au sol}\n"
        "Le suivi individuel des arbres et bois mort permet de connaitre l'évolution de chaque "
        "individu depuis le dernier cycle. En les regroupant par compartiment (vivant, morts debout "
        "et morts au sol), il est ainsi possible de calculer les proportions d'individus  et de volumes "
        "de bois étant toujours dans le même compartiment, ou bien ayant évolué (mortalité, chablis, "
        "exploitation, décomposition ..) \\\\\n"
        f"La figure~\\ref{{fig:Flux_vol{suffix}}}  représente les flux de volumes de bois entre les "
        f"différents compartiments entre les cycles {c_prev} et {c_last}.\\\\\n\n"
        + _fig_block(
            fig_flux_vol,
            label=f"fig:Flux_vol{suffix}",
            cap_short=_CAP_FLUX_VOL,
            cap_long=_CAP_FLUX_VOL,
            width=_FLUX_DIAGRAM_WIDTH,
        )
        + "Les compartiments contiennent les éléments suivant: \n"
        + _FLUX_COMPART_ITEMS
        + f"\nLes flèches symbolisent ce que sont devenus les éléments des compartiments entre les cycles {c_prev} et {c_last}: \n"
        + _FLUX_ARROW_ITEMS
        + "\n\\subsubsection {Mortalité }\n"
        f"La figure~\\ref{{fig:MortaliteVolume{suffix}}} rassemble, par essence et par catégorie "
        "de diamètre, les volumes d'arbres vivants au cycle précédent et qui sont morts (debout ou "
        "au sol) à ce cycle. \\\\\n"
        "Pour calculer les proportions, seuls les individus vivants, morts debout et morts au sol "
        "sont pris en compte dans les calculs. Autrement dit, les arbres non retrouvés ou exploités "
        "ne sont pas pris en compte dans les calculs de volume.\n\n"
        + _fig_block(
            fig_mort_vol,
            label=f"fig:MortaliteVolume{suffix}",
            cap_short=_CAP_MORT_VOL,
            cap_long=_CAP_MORT_VOL,
            width="0.95\\linewidth",
        )
        + f"La figure~\\ref{{fig:MortaliteVolumes_hist{suffix}}} synthétise la mortalité par essence "
        "d'une part et par catégorie de diamètre d'autre part. La proportion est calculée pour une "
        "catégorie, ou une essence donnée. Par exemple, la proportion qui est affichée pour les perches "
        f"représente le nombre de perche morte entre les cycles {c_prev} et {c_last}, par rapport au nombre de perche "
        "vivant au précédent.\n\n"
        + _fig_block(
            fig_mort_vol_hist,
            label=f"fig:MortaliteVolumes_hist{suffix}",
            cap_short=_CAP_MORT_HIST_VOL,
            cap_long=_CAP_MORT_HIST_VOL,
            width="0.95\\linewidth",
        )
        + "\n\\subsubsection {Décomposition des bois morts debout}\n"
        f"La figure~\\ref{{fig:DecompositionBMP_vol{suffix}}} montre l'évolution des volumes de bois "
        f"mort debout. Le tableau~\\ref{{tab_DecompoBMP_vol{suffix}}}   donne le détail des valeurs de volume\n\n"
        + _fig_block(
            fig_decomp,
            label=f"fig:DecompositionBMP_vol{suffix}",
            cap_short=_CAP_DECOMP_BMP,
            cap_long=_CAP_DECOMP_BMP,
            width="0.95\\linewidth",
        )
        + "\\FloatBarrier\n\n"
    )


def build_evol_flux_section_tex(ctx: CarnetContext) -> str:
    pairs = evol_cycle_pairs(ctx)
    if not pairs:
        return ""
    blocks: list[str] = []
    for i, (c_prev, c_last) in enumerate(pairs):
        block = _build_evol_flux_section_tex_pair(
            ctx,
            c_prev,
            c_last,
            pair_suffix=f"C{c_prev}_{c_last}",
            include_section=(i == 0),
            title_level="subsection",
        )
        if not block:
            continue
        blocks.append(block)
    return "".join(blocks)
