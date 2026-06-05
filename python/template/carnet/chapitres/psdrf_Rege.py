"""Chapitre Régénération (Rege) pour le carnet PSDRF."""

from __future__ import annotations

from pathlib import Path
import math

import pandas as pd

from python.template.carnet.context import CarnetContext
from python.template.carnet.carnet_group_utils import (
    latex_group_data_insufficient_notice,
    subset_group_tables as _subset_group_tables_impl,
)
from python.template.carnet.carnet_utils import pick_cycle as _pick_cycle, safe_slug as _safe_slug
from python.template.carnet.latex_util import includegraphics_if_exists
from python.template.carnet.carnet_texts import (
    CAPTION_REGE_ABROUT,
    CAPTION_REGE_STADES,
    REGE_ABROUT_FIG_REF,
    REGE_LEGEND_ESSREG,
    REGE_STADES_FIG_REF,
    REGE_XLABEL_DENSITY,
    REGE_XLABEL_PART,
    format_label,
)
from python.template.carnet.colors import build_essreg_palette
from python.template.carnet.ic_errorbars import plot_ic95_errorbars_aligned

MIN_GROUP_PLOTS = 2


def _latex_escape_min(text: object) -> str:
    s = str(text)
    return (
        s.replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("_", r"\_")
        .replace("#", r"\#")
        .replace("{", r"\{")
        .replace("}", r"\}")
    )


def _load_rege_tables(ctx: CarnetContext) -> dict:
    te = ctx.tables_elab
    return te.get("Tableaux", {}) if isinstance(te, dict) else {}


_REGE_GROUP_TABLE_BASES = [
    "psdrfDispRege_",
    "psdrfDispRege_EssReg",
    "psdrfDispRege_EssRegPar",
    "psdrfDispRege_Essence",
]


def _group_plot_ids(ctx: CarnetContext, group_col: str, group_val: str) -> list[str]:
    plac = ctx.donnees.get("Placettes")
    if not isinstance(plac, pd.DataFrame) or plac.empty or group_col not in plac.columns:
        return []
    d = plac[plac["NumDisp"] == ctx.num_disp].copy()
    if "Cycle" in d.columns:
        d = d[d["Cycle"] == ctx.bilan_cycle]
    d = d[d[group_col].astype(str) == str(group_val)]
    if "NumPlac" not in d.columns:
        return []
    return d["NumPlac"].astype(str).dropna().unique().tolist()


def _ic_bounds(mean_val: float, er_percent: float) -> tuple[float, float] | None:
    if not math.isfinite(mean_val) or not math.isfinite(er_percent):
        return None
    d = abs(float(mean_val) * float(er_percent) / 100.0)
    return max(0.0, float(mean_val) - d), float(mean_val) + d


def _build_stades_figure(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> Path | None:
    essreg = _pick_cycle(tableaux.get("psdrfDispRege_EssReg", pd.DataFrame()), ctx.bilan_cycle)
    rege = _pick_cycle(tableaux.get("psdrfDispRege_", pd.DataFrame()), ctx.bilan_cycle)
    if essreg.empty:
        return None
    need = {"EssReg", "Recouv", "Classe1Ha", "Classe2Ha", "Classe3Ha"}
    if not need.issubset(essreg.columns):
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None

    t = essreg.copy()
    t = t[(t["EssReg"].notna()) & (t["EssReg"].astype(str) != "0")]
    if t.empty:
        return None
    for c in ("Recouv", "Classe1Ha", "Classe2Ha", "Classe3Ha"):
        t[c] = pd.to_numeric(t.get(c, 0), errors="coerce").fillna(0.0)
    t["Recouvrement"] = t["Recouv"] * 50.0
    t["Classe 1"] = t["Classe1Ha"]
    t["Classe 2"] = t["Classe2Ha"]
    t["Classe 3"] = t["Classe3Ha"]

    long = t.melt(
        id_vars=["EssReg"],
        value_vars=["Recouvrement", "Classe 1", "Classe 2", "Classe 3"],
        var_name="variable",
        value_name="value",
    )
    pivot = (
        long.pivot_table(index="variable", columns="EssReg", values="value", aggfunc="sum")
        .fillna(0.0)
        .reindex(["Recouvrement", "Classe 1", "Classe 2", "Classe 3"])
    )
    if pivot.empty:
        return None
    rel = pivot.div(pivot.sum(axis=1).replace(0, pd.NA), axis=0).fillna(0.0) * 100.0

    ess_labels = pivot.columns.tolist()
    colors_map = build_essreg_palette(ctx.codes, ctx.num_disp)
    cmap = plt.get_cmap("tab20")
    colors = [colors_map.get(lbl, cmap(i % 20)) for i, lbl in enumerate(ess_labels)]

    variables = pivot.index.tolist()
    y = np.arange(len(variables))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.9), sharey=True)

    left_abs = np.zeros(len(variables), dtype=float)
    left_rel = np.zeros(len(variables), dtype=float)
    for i, ess in enumerate(ess_labels):
        v_abs = pivot[ess].to_numpy(dtype=float)
        v_rel = rel[ess].to_numpy(dtype=float)
        ax1.barh(y, v_abs, left=left_abs, color=colors[i], edgecolor="white", linewidth=0.4, label=str(ess))
        ax2.barh(y, v_rel, left=left_rel, color=colors[i], edgecolor="white", linewidth=0.4)
        left_abs += v_abs
        left_rel += v_rel

    # IC95 alignés sur le sommet des barres empilées (EssReg vs total Rege).
    if not rege.empty:
        r = rege.iloc[0]
        er_cols = {
            "Recouv": "Er_Recouv",
            "Classe1Ha": "Er_Classe1Ha",
            "Classe2Ha": "Er_Classe2Ha",
            "Classe3Ha": "Er_Classe3Ha",
        }
        metric_scale = {"Recouv": 50.0, "Classe1Ha": 1.0, "Classe2Ha": 1.0, "Classe3Ha": 1.0}
        for i, key in enumerate(["Recouv", "Classe1Ha", "Classe2Ha", "Classe3Ha"]):
            plot_ic95_errorbars_aligned(
                ax1,
                [y[i]],
                [left_abs[i]],
                r,
                key,
                er_col=er_cols[key],
                scale=metric_scale[key],
                horizontal=True,
            )

    ax1.set_yticks(y)
    ax1.set_yticklabels(variables)
    ax1.invert_yaxis()
    ax1.set_xlabel(REGE_XLABEL_DENSITY)
    ax1.grid(axis="x", linestyle=":", alpha=0.3)
    ax1.set_xlim(left=0)

    ax2.set_xlabel(REGE_XLABEL_PART)
    ax2.set_xlim(0, 100)
    ax2.grid(axis="x", linestyle=":", alpha=0.3)
    ax2.set_yticks(y)
    ax2.set_yticklabels(variables)

    fig.legend(
        loc="lower center",
        ncol=2 if len(ess_labels) > 10 else max(1, len(ess_labels)),
        frameon=False,
        bbox_to_anchor=(0.5, -0.03),
        title=REGE_LEGEND_ESSREG,
        fontsize=8,
        title_fontsize=9,
    )
    fig.tight_layout(rect=[0, 0.08, 1, 1])
    out = ctx.figures_dir / f"Rege1_{suffix}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_abroutissement_figure(
    ctx: CarnetContext, *, suffix: str, plot_ids: list[str] | None
) -> Path | None:
    reges = ctx.tables_brutes.get("Reges", pd.DataFrame())
    if not isinstance(reges, pd.DataFrame) or reges.empty:
        return None
    need = {"NumDisp", "Cycle", "NumPlac", "Abroutis", "Recouv", "Class1"}
    if not need.issubset(reges.columns):
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None

    d = reges[(reges["NumDisp"] == ctx.num_disp) & (reges["Cycle"] == ctx.bilan_cycle)].copy()
    if plot_ids:
        d = d[d["NumPlac"].astype(str).isin([str(x) for x in plot_ids])]
    if d.empty:
        return None

    d["AbroutisYN"] = d["Abroutis"].map(lambda v: "oui" if str(v).strip().lower() == "t" else "non")
    if not (d["AbroutisYN"] == "oui").any():
        return None
    d["Recouv"] = pd.to_numeric(d["Recouv"], errors="coerce").fillna(0.0)
    d["Class1"] = pd.to_numeric(d["Class1"], errors="coerce").fillna(0.0)

    agg = d.groupby("AbroutisYN", as_index=False)[["Recouv", "Class1"]].sum()
    for lbl in ("oui", "non"):
        if lbl not in agg["AbroutisYN"].astype(str).tolist():
            agg = pd.concat([agg, pd.DataFrame([{"AbroutisYN": lbl, "Recouv": 0.0, "Class1": 0.0}])], ignore_index=True)
    agg = agg.sort_values("AbroutisYN")
    if float(agg["Recouv"].sum()) > 0:
        agg["Recouv"] = agg["Recouv"] / float(agg["Recouv"].sum())
    if float(agg["Class1"].sum()) > 0:
        agg["Class1"] = agg["Class1"] / float(agg["Class1"].sum())
    yes = agg[agg["AbroutisYN"] == "oui"]
    if yes.empty:
        return None

    yvals = [float(yes["Recouv"].iloc[0]), float(yes["Class1"].iloc[0])]
    labels = ["Recouvrement", "Classe 1\n(50 cm < H < 1,50 m)"]

    # IC sur la part "oui" au niveau placette, si calculable (n>=2).
    ic_low = [None, None]
    ic_high = [None, None]
    plac = (
        d[d["AbroutisYN"] == "oui"]
        .groupby("NumPlac", as_index=False)[["Recouv", "Class1"]]
        .sum()
    )
    plac["tot"] = plac["Recouv"] + plac["Class1"]
    plac = plac[plac["tot"] > 0]
    if len(plac) >= 2:
        p_rec = plac["Recouv"] / plac["tot"]
        p_cl1 = plac["Class1"] / plac["tot"]
        for i, series in enumerate((p_rec, p_cl1)):
            m = float(series.mean())
            sd = float(series.std(ddof=1))
            if m > 0 and math.isfinite(sd):
                # Approximation robuste (z=1.96) sans dépendance SciPy.
                er = 1.96 * sd / m * 100.0 / math.sqrt(len(series))
                b = _ic_bounds(m, er)
                if b is not None:
                    ic_low[i] = b[0]
                    ic_high[i] = b[1]

    fig, ax = plt.subplots(figsize=(4.4, 2.1))
    x = np.arange(2)
    bars = ax.bar(x, yvals, width=0.5, color="#c8c8c8", edgecolor="black", linewidth=0.6)
    for i, b in enumerate(bars):
        v = yvals[i]
        ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v * 100:.1f} %", ha="center", va="bottom", fontsize=7)
    for i in range(2):
        if ic_low[i] is None or ic_high[i] is None:
            continue
        m = yvals[i]
        ax.errorbar(
            x=[x[i]],
            y=[m],
            yerr=[[max(0.0, m - ic_low[i])], [max(0.0, ic_high[i] - m)]],
            fmt="none",
            ecolor="black",
            elinewidth=0.8,
            capsize=2,
            zorder=4,
        )
    ax.axvline(0.5, linestyle="--", linewidth=0.8, color="#666666")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylim(0, min(1.0, max(yvals + [0.15]) * 1.25))
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.grid(axis="y", linestyle=":", alpha=0.3)
    fig.tight_layout()
    out = ctx.figures_dir / f"Abroutissement_{suffix}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _render_rege_core(
    ctx: CarnetContext,
    tableaux: dict,
    *,
    suffix: str,
    label_suffix: str,
    plot_ids: list[str] | None = None,
) -> str:
    rege_essreg = _pick_cycle(tableaux.get("psdrfDispRege_EssReg", pd.DataFrame()), ctx.bilan_cycle)
    if rege_essreg.empty:
        return "\\begin{center}\\textit{Pas de données renseignées.}\\end{center}\n\n"

    fig_stades = includegraphics_if_exists(
        _build_stades_figure(tableaux, ctx, suffix=suffix), width="0.96\\linewidth"
    )
    fig_ab = includegraphics_if_exists(
        _build_abroutissement_figure(ctx, suffix=suffix, plot_ids=plot_ids), width="0.55\\linewidth"
    )

    stades_block = (
        "\\subsection{Stades de développement}\n"
        + format_label(REGE_STADES_FIG_REF, label_suffix)
        + "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_stades}\n"
        + f"\\caption{{{CAPTION_REGE_STADES}}}\n"
        + f"\\label{{fig:Rege1{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
    )
    abr_block = (
        "\\subsection{Abroutissement}\n"
        + format_label(REGE_ABROUT_FIG_REF, label_suffix)
        + "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_ab}\n"
        + f"\\caption{{{CAPTION_REGE_ABROUT}}}\n"
        + f"\\label{{fig:Abroutissement{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
        if fig_ab and "Donnée non disponible" not in fig_ab
        else "\\subsection{Abroutissement}\n\\begin{center}\\textit{Sortie abroutissement indisponible (données absentes ou non calculables).}\\end{center}\n\n"
    )
    return stades_block + abr_block


def _build_group_blocks(ctx: CarnetContext, tableaux: dict) -> str:
    if not tuple(getattr(ctx, "group_columns", None) or ()):
        return ""

    plac = ctx.donnees.get("Placettes")
    if not isinstance(plac, pd.DataFrame) or plac.empty:
        return ""
    need = {"NumDisp", "NumPlac", "Cycle"}
    if not need.issubset(plac.columns):
        return ""
    sub = plac[plac["NumDisp"] == ctx.num_disp].copy()
    if "Cycle" in sub.columns:
        sub = sub[sub["Cycle"] == ctx.bilan_cycle]
    if sub.empty:
        return ""

    parts: list[str] = []
    for col in list(ctx.group_columns):
        if col not in sub.columns:
            continue
        vals = sub[[col, "NumPlac"]].dropna(subset=[col]).drop_duplicates()
        if vals.empty:
            continue
        vals["_val_txt"] = vals[col].astype(str)
        for val_txt in sorted(vals["_val_txt"].unique().tolist()):
            n_plac = vals[vals["_val_txt"] == val_txt]["NumPlac"].nunique()
            title = f"{col} : {_latex_escape_min(val_txt)}"
            parts.append(f"\\subsection{{{title}}}\n")
            if n_plac < MIN_GROUP_PLOTS:
                parts.append("Nombre insuffisant de placettes dans ce regroupement.\n\n")
                continue
            gt, insufficient = _subset_group_tables_impl(
                tableaux, col, val_txt, _REGE_GROUP_TABLE_BASES
            )
            if insufficient:
                parts.append(latex_group_data_insufficient_notice())
                continue
            gp = _group_plot_ids(ctx, col, val_txt)
            suffix = f"{col}_{_safe_slug(val_txt)}_c{ctx.bilan_cycle}"
            label_suffix = _safe_slug(suffix)
            parts.append(
                _render_rege_core(
                    ctx,
                    gt,
                    suffix=suffix,
                    label_suffix=f"_{label_suffix}",
                    plot_ids=gp,
                )
            )
    if not parts:
        return ""
    return "\\section{Analyse par regroupement de placettes}\n" + "".join(parts)


def build_rege_chapter_tex(ctx: CarnetContext) -> str:
    lid = f"c{ctx.bilan_cycle}"
    tableaux = _load_rege_tables(ctx)
    suffix = f"disp{ctx.num_disp}_c{ctx.bilan_cycle}"
    body = _render_rege_core(
        ctx,
        tableaux,
        suffix=suffix,
        label_suffix=f"Disp_{lid}",
        plot_ids=None,
    )
    groups = _build_group_blocks(ctx, tableaux)
    return (
        "\\chapter{Régénération}\n"
        f"\\label{{chap:Rege-{lid}}}\n\n"
        + "\\section{Analyse du dispositif entier}\n"
        + body
        + groups
    )
