"""
Annexes du carnet PSDRF (partie Annexe A–C, contenu miroir psdrf_Carnet_V3.Rnw).

- Adéquation échantillon / protocole (figure DiamDist)
- Tarifs de cubage
- Regroupements d'essence
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from matplotlib.lines import Line2D

from python.template.carnet.context import CarnetContext
from python.script.metier_params import (
    DIAM_BM_SPLIT,
    DIAM_PERCHE_MIN,
    living_wood_precomptable_threshold_series,
)
from python.template.carnet.latex_util import includegraphics_if_exists, latex_escape

# Ordre et couleurs de la figure DiamDist (miroir psdrf_Carnet_V3.Rnw, BMP en marron clair).
_DIAM_DIST_TYPES = (
    "Précomptables\nde franc-pied",
    "Perches de\nfranc-pied",
    "Taillis",
    "Bois mort\nsur pied",
)
_DIAM_DIST_COLORS = {
    "Précomptables\nde franc-pied": "#228B22",
    "Perches de\nfranc-pied": "#104E8B",
    "Taillis": "#DAA520",
    "Bois mort\nsur pied": "#C4A484",
}


def _table_to_latex(
    df: pd.DataFrame,
    *,
    caption: str,
    label: str,
    column_format: str | None = None,
    caption_below: bool = False,
) -> str:
    if df.empty:
        return r"\begin{center}\textit{Pas de données disponibles.}\end{center}" + "\n"
    ncols = df.shape[1]
    if column_format is None:
        column_format = "l" + "|c" * (ncols - 1)
    tex = (
        df.fillna("")
        .astype(str)
        .to_latex(
            index=False,
            escape=True,
            caption=caption,
            label=label,
            column_format=column_format,
        )
        .replace(r"\toprule", r"\hline")
        .replace(r"\midrule", r"\hline")
        .replace(r"\bottomrule", r"\hline")
    )
    tex = tex.replace(r"\begin{table}", r"\begin{table}[H]")
    tex = tex.replace(
        r"\begin{table}[H]",
        "\\begin{table}[H]\n\\centering\n\\footnotesize",
    )
    if caption_below:
        lines = tex.splitlines()
        cap_i = next(
            (i for i, line in enumerate(lines) if line.startswith(r"\caption{")), None
        )
        lab_i = next(
            (i for i, line in enumerate(lines) if line.startswith(r"\label{")), None
        )
        end_i = next(
            (i for i, line in enumerate(lines) if line.startswith(r"\end{tabular}")),
            None,
        )
        if cap_i is not None and lab_i is not None and end_i is not None and cap_i < end_i:
            cap_line = lines.pop(cap_i)
            if lab_i > cap_i:
                lab_i -= 1
            lab_line = lines.pop(lab_i)
            end_i = next(
                (i for i, line in enumerate(lines) if line.startswith(r"\end{tabular}")),
                None,
            )
            if end_i is not None:
                lines.insert(end_i + 1, lab_line)
                lines.insert(end_i + 1, cap_line)
                tex = "\n".join(lines) + "\n"
    return tex


def _cycle_coeff(ctx: CarnetContext) -> float:
    cycles = ctx.donnees.get("Cycles")
    if not isinstance(cycles, pd.DataFrame) or cycles.empty:
        return 3.0
    sub = cycles[
        (cycles["NumDisp"] == ctx.num_disp) & (cycles["Cycle"] == ctx.last_cycle)
    ]
    if sub.empty or "Coeff" not in sub.columns:
        return 3.0
    vals = pd.to_numeric(sub["Coeff"], errors="coerce").dropna()
    return float(vals.iloc[0]) if not vals.empty else 3.0


def _diam_dist_points(ctx: CarnetContext) -> pd.DataFrame:
    """Points pour la figure DiamDist (dernier cycle, miroir chunk R)."""
    num = ctx.num_disp
    cyc = ctx.last_cycle
    angle = _cycle_coeff(ctx)
    records: list[dict[str, Any]] = []

    def _add(df: pd.DataFrame | None, typ: str, dist_lim: float, diam_rule: bool) -> None:
        if not isinstance(df, pd.DataFrame) or df.empty:
            return
        need = {"NumDisp", "Cycle", "Dist", "Diam1", "Diam"}
        if not need.issubset(df.columns):
            return
        sub = df[(df["NumDisp"] == num) & (df["Cycle"] == cyc) & df["Dist"].notna()].copy()
        if sub.empty:
            return
        for _, r in sub.iterrows():
            dist = float(r["Dist"])
            diam1 = float(r["Diam1"]) if pd.notna(r["Diam1"]) else np.nan
            diam = float(r["Diam"]) if pd.notna(r["Diam"]) else np.nan
            err = 0
            if diam_rule and pd.notna(diam1) and dist > dist_lim and diam1 < angle * dist:
                err = 1
            elif not diam_rule and dist > dist_lim:
                err = 1
            records.append(
                {
                    "Dist": dist,
                    "Diam1": diam1,
                    "Diam": diam,
                    "Type": typ,
                    "Error": err,
                }
            )

    tb = ctx.tables_brutes
    arb = tb.get("Arbres")
    if isinstance(arb, pd.DataFrame) and not arb.empty:
        sub = arb[(arb["NumDisp"] == num) & (arb["Cycle"] == cyc) & arb["Dist"].notna()].copy()
        lims = living_wood_precomptable_threshold_series(sub)
        for i, (_, r) in enumerate(sub.iterrows()):
            dist = float(r["Dist"])
            diam1 = float(r["Diam1"]) if pd.notna(r["Diam1"]) else np.nan
            diam = float(r["Diam"]) if pd.notna(r["Diam"]) else np.nan
            lim = float(lims.iloc[i])
            typ = (
                "Perches de\nfranc-pied"
                if pd.notna(diam) and diam < lim
                else "Précomptables\nde franc-pied"
            )
            err = (
                1
                if pd.notna(diam1) and dist > 10 and diam1 < angle * dist
                else 0
            )
            records.append(
                {"Dist": dist, "Diam1": diam1, "Diam": diam, "Type": typ, "Error": err}
            )
    # Perches : table dédiée après calculs (Diam1 < 17,5), absente de Arbres.
    _add(tb.get("Perches"), "Perches de\nfranc-pied", 10.0, True)
    _add(tb.get("Taillis"), "Taillis", 10.0, True)
    _add(tb.get("BMP"), "Bois mort\nsur pied", 20.0, False)
    if not records:
        return pd.DataFrame()
    out = pd.DataFrame(records)
    out["Type"] = pd.Categorical(out["Type"], categories=_DIAM_DIST_TYPES, ordered=True)
    return out.sort_values(["Type", "Dist"])


def _build_diam_dist_figure(ctx: CarnetContext) -> Path | None:
    t2 = _diam_dist_points(ctx)
    if t2.empty:
        return None
    angle = _cycle_coeff(ctx)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for typ in _DIAM_DIST_TYPES:
        sub = t2[t2["Type"] == typ]
        if sub.empty:
            continue
        ax.scatter(
            sub["Dist"],
            sub["Diam1"],
            c=_DIAM_DIST_COLORS.get(typ, "gray"),
            alpha=0.5,
            s=12,
        )
        err = sub[sub["Error"] == 1]
        if not err.empty:
            ax.scatter(
                err["Dist"],
                err["Diam1"],
                facecolors="none",
                edgecolors="red",
                s=50,
                linewidths=1.2,
            )
    ymax = float(np.nanmax(t2["Diam1"].values)) + 10 if t2["Diam1"].notna().any() else 50
    xmax = float(np.nanmax(t2["Dist"].values)) + 5 if t2["Dist"].notna().any() else 25
    cyc_tab = ctx.donnees.get("Cycles")
    if isinstance(cyc_tab, pd.DataFrame) and not cyc_tab.empty:
        csub = cyc_tab[
            (cyc_tab["NumDisp"] == ctx.num_disp) & (cyc_tab["Cycle"] == ctx.bilan_cycle)
        ]
        lim_vivant = float(living_wood_precomptable_threshold_series(csub).median())
    else:
        lim_vivant = 30.0
    ax.axhline(DIAM_PERCHE_MIN, color="blue", linestyle="--", linewidth=0.5)
    ax.axhline(lim_vivant, color="blue", linestyle="--", linewidth=0.5)
    ax.axhline(DIAM_BM_SPLIT, color="blue", linestyle="--", linewidth=0.5)
    ax.plot([0, xmax], [0, angle * xmax], color="blue", linewidth=0.8)
    ax.axvline(10, color="blue", linestyle="--", linewidth=0.5)
    ax.axvline(20, color="blue", linestyle="--", linewidth=0.5)
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.set_xlabel("Distance (m)")
    ax.set_ylabel("Diamètre (cm)")
    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="w",
            markerfacecolor=_DIAM_DIST_COLORS[typ],
            markersize=6,
            alpha=0.5,
            label=typ.replace("\n", " "),
        )
        for typ in _DIAM_DIST_TYPES
    ]
    ax.legend(handles=legend_handles, loc="best", fontsize=7)
    fig.tight_layout()
    out = ctx.figures_dir / f"DiamDist_disp{ctx.num_disp}_c{ctx.last_cycle}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_tarifs_table(ctx: CarnetContext) -> pd.DataFrame:
    tarifs = ctx.codes.get("Tarifs")
    code_ess = ctx.codes.get("CodeEssence")
    if not isinstance(tarifs, pd.DataFrame) or tarifs.empty:
        return pd.DataFrame()
    sub = tarifs[tarifs["NumDisp"] == ctx.num_disp].copy()
    if sub.empty:
        return pd.DataFrame()
    cols = ["TypeTarif", "NumTarif"]
    if isinstance(code_ess, pd.DataFrame) and "Nom" in code_ess.columns and "Essence" in code_ess.columns:
        sub = sub.merge(code_ess[["Essence", "Nom"]], on="Essence", how="left")
        out_cols = ["Nom", "TypeTarif", "NumTarif"]
    else:
        out_cols = ["Essence", "TypeTarif", "NumTarif"]
    for c in out_cols:
        if c not in sub.columns:
            sub[c] = ""
    tab = sub[out_cols].sort_values(["TypeTarif", "NumTarif", out_cols[0]])
    tab = tab.rename(columns={"TypeTarif": "Type de tarif", "NumTarif": "Numéro"})
    return tab.reset_index(drop=True)


def _tarifs_table_latex(df: pd.DataFrame) -> str:
    """Tableau tarifs avec multirow et séparateurs entre blocs de tarif (comme le R)."""
    if df.empty:
        return r"\begin{center}\textit{Pas de données disponibles.}\end{center}" + "\n"
    rows: list[str] = []
    groups: list[tuple[tuple[str, str], pd.DataFrame]] = []
    for (tt, nt), g in df.groupby(["Type de tarif", "Numéro"], sort=False):
        groups.append(((str(tt), str(nt)), g))
    for gi, ((tt, nt), g) in enumerate(groups):
        n = len(g)
        first = True
        for _, r in g.iterrows():
            nom = latex_escape(str(r.iloc[0]))
            if first:
                rows.append(
                    f"{nom} & \\multirow{{{n}}}{{*}}{{\\parbox{{1.5cm}}{{\\centering {latex_escape(tt)}}}}} "
                    f"& \\multirow{{{n}}}{{*}}{{\\parbox{{1.5cm}}{{\\centering {latex_escape(nt)}}}}} \\\\"
                )
                first = False
            else:
                rows.append(f"{nom} & & \\\\")
        if gi < len(groups) - 1:
            rows.append("\\hline")
    body = "\n".join(rows)
    return (
        "\\begin{table}[H]\n\\centering\n\\footnotesize\n"
        "\\begin{tabular}{l|c|c}\n\\hline\n"
        "Nom & Type de tarif & Numéro \\\\\n\\hline\n"
        + body
        + "\n\\hline\n\\end{tabular}\n"
        "\\caption{Tarifs de cubage retenus par le gestionnaire.}\n"
        "\\label{Tarifs}\n\\end{table}\n"
    )


def _build_essreg_table(ctx: CarnetContext) -> pd.DataFrame:
    tb = ctx.tables_brutes
    parts: list[pd.DataFrame] = []
    for name in ("Arbres", "Taillis", "Reges", "BMSLineaires", "BMSsup30"):
        df = tb.get(name)
        if isinstance(df, pd.DataFrame) and {"NumDisp", "Essence", "EssReg"}.issubset(df.columns):
            parts.append(
                df[df["NumDisp"] == ctx.num_disp][["Essence", "EssReg"]].drop_duplicates()
            )
    if not parts:
        return pd.DataFrame()
    t = pd.concat(parts, ignore_index=True).drop_duplicates()
    code_ess = ctx.codes.get("CodeEssence")
    if isinstance(code_ess, pd.DataFrame) and {"Nom", "Essence"}.issubset(code_ess.columns):
        t = t.merge(code_ess[["Essence", "Nom"]], on="Essence", how="left")
    else:
        t["Nom"] = t["Essence"].astype(str)
    t = t[["Nom", "EssReg"]].dropna(subset=["Nom"]).sort_values("EssReg")
    t = t.rename(columns={"EssReg": "Essences regroupées"})
    return t.reset_index(drop=True)


def _essreg_table_latex(df: pd.DataFrame) -> str:
    """Tableau EssReg avec séparateurs entre blocs d'essences regroupées (comme le R)."""
    if df.empty:
        return r"\begin{center}\textit{Pas de données disponibles.}\end{center}" + "\n"
    rows: list[str] = []
    groups = list(df.groupby("Essences regroupées", sort=False))
    for gi, (reg, g) in enumerate(groups):
        n = len(g)
        first = True
        for _, r in g.iterrows():
            nom = latex_escape(str(r["Nom"]))
            if first:
                rows.append(
                    f"{nom} & \\multirow{{{n}}}{{*}}{{{latex_escape(str(reg))}}} \\\\"
                )
                first = False
            else:
                rows.append(f"{nom} & \\\\")
        if gi < len(groups) - 1:
            rows.append("\\hline")
    return (
        "\\begin{table}[H]\n\\centering\n\\footnotesize\n"
        "\\begin{tabular}{l|c}\n\\hline\n"
        "Nom & Essences regroupées \\\\\n\\hline\n"
        + "\n".join(rows)
        + "\n\\hline\n\\end{tabular}\n"
        "\\caption{Regroupements d'essence}\n"
        "\\label{EssReg}\n\\end{table}\n"
    )


def build_annexes_tex(ctx: CarnetContext) -> str:
    """Partie \\part{Annexes} et chapitres A–C (échantillon, tarifs, regroupements)."""
    fig_path = _build_diam_dist_figure(ctx)
    fig_latex = includegraphics_if_exists(fig_path, width="0.85\\linewidth")
    tarifs_df = _build_tarifs_table(ctx)
    tarifs_tex = (
        _tarifs_table_latex(tarifs_df)
        if not tarifs_df.empty
        else r"\begin{center}\textit{Pas de tarifs renseignés pour ce dispositif.}\end{center}" + "\n"
    )
    essreg_df = _build_essreg_table(ctx)
    essreg_tex = (
        _essreg_table_latex(essreg_df)
        if not essreg_df.empty
        else r"\begin{center}\textit{Pas de regroupements d'essence disponibles.}\end{center}" + "\n"
    )
    footnote_arbres_limites = (
        "\\footnote{Les arbres limites sont les individus relevés en dehors de la zone "
        "d'échantillonnage. Ils sont soit relevés par erreur, soit relevés dans la perspective "
        "des campagnes d'échantillonnage à venir. Ils ne sont néanmoins jamais pris en compte "
        "dans les calculs.}"
    )
    return (
        "\\part{Annexes}\n\n"
        "\\chapter{Adéquation échantillon/protocole}\\label{AnnexeEchantillon}\n"
        "La figure~\\ref{fig:DiamDist} permet de vérifier la cohérence du jeu de données "
        "avec les règles métiers précisées dans le protocole "
        "\\underline{au cours du dernier inventaire} "
        f"(inventaire {ctx.last_cycle}). Elle permet notamment de détecter les "
        f"arbres limites{footnote_arbres_limites}.\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{fig_latex}\n"
        "\\caption{Vérification de l'échantillon.}\n"
        "\\label{fig:DiamDist}\n"
        "\\end{figure}\n"
        "\\FloatBarrier\n\n"
        "\\chapter{Tarifs de cubage retenus par l'opérateur}\\label{AnnexeTarifs}\n"
        "Le tableau~\\ref{Tarifs} liste les tarifs de cubage par essence retenus par le gestionnaire.\n\n"
        + tarifs_tex
        + "\n"
        "\\chapter{Regroupements d'essence}\\label{Regroupement}\n"
        "Le tableau~\\ref{EssReg} liste les regroupements d'essence.\n\n"
        + essreg_tex
        + "\n"
    )
