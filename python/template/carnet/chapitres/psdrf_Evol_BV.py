"""Chapitre Bois vivant — partie Evolution (comparaison entre cycles)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from python.template.carnet.context import CarnetContext
from python.template.carnet.latex_util import includegraphics_if_exists
from python.template.carnet.colors import build_essreg_palette
from python.template.carnet.ic_errorbars import plot_ic95_errorbars_aligned
from python.template.carnet.chapitres.psdrf_BV import _bv_quote_group
from python.template.carnet.chapitres.psdrf_Evol_common import (
    CAT_ORDER,
    PALETTE_CAT,
    PALETTE_CYCLES,
    _filter_cycles,
    _load_tableaux,
    build_evol_metrics_table,
    evol_all_cycles,
    evol_figures_dir,
    evol_label_suffix,
    evol_table_to_latex,
    prepare_bv_evol_sources,
    prepare_essreg_evol_sources,
    prepare_structure_evol_sources,
    resolve_evol_bv_classe_data,
    resolve_evol_compo_data,
)


def _fig_path(fig_dir: Path, name: str) -> Path:
    return fig_dir / f"{name}.png"


def _evol_bv_light_grid(ax) -> None:
    """Quadrillage gris très clair sous les barres / points (lecture des valeurs)."""
    ax.set_axisbelow(True)
    ax.grid(
        True,
        which="major",
        color="#E6E6E6",
        linestyle="-",
        linewidth=0.55,
        alpha=1.0,
        zorder=0,
    )


def _stacked_classe_long(
    fp: pd.DataFrame, ta: pd.DataFrame
) -> pd.DataFrame:
    """Données empilées franc-pied / taillis par cycle et classe (comme R ClasseEvol)."""
    parts: list[pd.DataFrame] = []
    if not fp.empty:
        d = fp.copy()
        d["Population"] = "Tiges de franc-pied"
        parts.append(d)
    if not ta.empty:
        d = ta.copy()
        d["Population"] = "Tiges de taillis"
        parts.append(d)
    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    out["Classe"] = pd.to_numeric(out["Classe"], errors="coerce")
    out["Nha"] = pd.to_numeric(out.get("Nha", 0), errors="coerce").fillna(0.0)
    out["Vha"] = pd.to_numeric(out.get("Vha", 0), errors="coerce").fillna(0.0)
    out["Titre"] = "Cycle " + out["Cycle"].astype(int).astype(str)
    return out.dropna(subset=["Classe"])


def _x_breaks(classe_max: float) -> list[float]:
    import numpy as np

    xmax = float(classe_max)
    if xmax <= 0:
        return [0, 20, 40]
    top = int(np.floor(xmax / 20 + 0.5) * 20)
    return list(range(0, top + 1, 20))


def _build_classe_evol_figure(
    fp: pd.DataFrame,
    ta: pd.DataFrame,
    tot: pd.DataFrame,
    c_prev: int,
    c_last: int,
    fig_dir: Path,
    *,
    stem: str,
) -> Path | None:
    """
    Parité psdrf_Evol_BV.Rnw chunk ClasseEvol :
    volume et Nha par classe, facettes cycle, barres empilées fp/taillis + IC95.
    """
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        from matplotlib.gridspec import GridSpec
    except ModuleNotFoundError:
        return None

    tab = _stacked_classe_long(fp, ta)
    if tab.empty:
        return None

    cycles = sorted(tab["Cycle"].astype(int).unique())
    classe_max = float(tab["Classe"].max())
    x_breaks = _x_breaks(classe_max)
    x_lim = (0, max(x_breaks) + 10 if x_breaks else classe_max + 10)

    vha_labels: dict[int, str] = {}
    for cyc in cycles:
        som = round(float(tab.loc[tab["Cycle"].astype(int) == cyc, "Vha"].sum()), 0)
        vha_labels[cyc] = f"Vha = {som} m3"

    has_nc_ic = False
    if not tot.empty:
        for col in ("Er_Vha", "Er_Nha"):
            if col in tot.columns and tot[col].isna().any():
                has_nc_ic = True
    ic_legend = (
        "Barres : IC 95 % entre placettes ; NC : non calculable"
        if has_nc_ic
        else "Barres : IC 95 % entre placettes"
    )

    pop_colors = {"Tiges de franc-pied": "#cccccc", "Tiges de taillis": "#666666"}
    pop_order = ["Tiges de franc-pied", "Tiges de taillis"]
    pop_legend = {"Tiges de franc-pied": "Franc-pied", "Tiges de taillis": "Taillis"}

    fs_title = 12
    fs_axis = 11
    fs_tick = 10
    fs_note = 10
    fs_legend = 10

    n_panels = len(cycles) * 2
    fig_h = max(4.8 * len(cycles), 8.0)
    fig = plt.figure(figsize=(9.5, fig_h))
    height_ratios = [1.0] * n_panels + [0.14, 0.05]
    gs = GridSpec(
        n_panels + 2,
        1,
        figure=fig,
        height_ratios=height_ratios,
        hspace=0.55,
    )

    def _plot_classe_panel(
        ax,
        cyc: int,
        var: str,
        *,
        show_cycle_title: bool,
        show_xlabel: bool,
        ylab: str,
    ) -> None:
        sub = tab[tab["Cycle"].astype(int) == cyc]
        classes = sorted(sub["Classe"].unique().tolist())
        if not classes:
            return
        x = np.array(classes, dtype=float)
        bottom = np.zeros(len(classes), dtype=float)
        for pop in pop_order:
            pop_sub = sub[sub["Population"] == pop]
            if pop_sub.empty:
                continue
            vals = (
                pop_sub.set_index("Classe")[var]
                .reindex(classes, fill_value=0.0)
                .to_numpy(dtype=float)
            )
            ax.bar(
                x,
                vals,
                width=4.0,
                bottom=bottom,
                color=pop_colors[pop],
                label=pop if cyc == cycles[0] and var == "Vha" else None,
                edgecolor="none",
            )
            bottom += vals

        stack = bottom.copy()
        if not tot.empty:
            tc = tot[tot["Cycle"].astype(int) == cyc].copy()
            if not tc.empty:
                tc = tc.set_index("Classe").reindex(classes).reset_index()
                plot_ic95_errorbars_aligned(
                    ax, x, stack, tc, var, er_col=f"Er_{var}"
                )

        y_max = float(np.nanmax(stack)) if len(stack) else 0.0
        if not tot.empty and f"IC95_sup_{var}" in tot.columns:
            ic_sup = pd.to_numeric(
                tot.loc[tot["Cycle"].astype(int) == cyc, f"IC95_sup_{var}"],
                errors="coerce",
            )
            if ic_sup.notna().any():
                y_max = max(y_max, float(ic_sup.max()))
        y_pad = max(12.0, y_max * 0.12)
        ax.set_ylim(0, y_max + y_pad)
        ax.set_xlim(x_lim)
        ax.set_xticks(x_breaks)
        ax.tick_params(axis="both", labelsize=fs_tick)
        if show_xlabel:
            ax.set_xlabel("Classes de diamètre", fontsize=fs_axis, labelpad=6)
        else:
            ax.set_xlabel("")
            ax.tick_params(axis="x", labelbottom=True)
        ax.set_ylabel(ylab, fontsize=fs_axis, labelpad=4)
        if show_cycle_title:
            ax.set_title(
                f"Cycle {cyc}",
                fontsize=fs_title,
                color="steelblue",
                fontweight="bold",
                pad=10,
            )
        if var == "Vha":
            ax.text(
                0.98,
                0.96,
                vha_labels.get(cyc, ""),
                transform=ax.transAxes,
                fontsize=fs_note,
                ha="right",
                va="top",
                bbox=dict(
                    boxstyle="round,pad=0.35",
                    facecolor="white",
                    edgecolor="#cccccc",
                    alpha=0.92,
                ),
            )
        _evol_bv_light_grid(ax)

    last_cyc = cycles[-1]
    for i, cyc in enumerate(cycles):
        ax_v = fig.add_subplot(gs[2 * i, 0])
        _plot_classe_panel(
            ax_v,
            cyc,
            "Vha",
            show_cycle_title=True,
            show_xlabel=False,
            ylab="Volume (m3/ha)",
        )
        ax_n = fig.add_subplot(gs[2 * i + 1, 0])
        _plot_classe_panel(
            ax_n,
            cyc,
            "Nha",
            show_cycle_title=False,
            show_xlabel=(cyc == last_cyc),
            ylab="N (tiges/ha)",
        )

    leg_ax = fig.add_subplot(gs[n_panels, 0])
    leg_ax.axis("off")
    pops_present = tab["Population"].unique().tolist()
    handles = [
        plt.Rectangle((0, 0), 1, 1, fc=pop_colors[p], ec="none")
        for p in pop_order
        if p in pops_present
    ]
    pop_labels = [pop_legend.get(p, p) for p in pop_order if p in pops_present]
    leg_ax.legend(
        handles,
        pop_labels,
        title="Origine végétative",
        loc="center",
        ncol=len(pop_labels),
        fontsize=fs_legend,
        title_fontsize=fs_legend,
        frameon=False,
    )

    cap_ax = fig.add_subplot(gs[n_panels + 1, 0])
    cap_ax.axis("off")
    cap_ax.text(0.5, 0.5, ic_legend, ha="center", va="center", fontsize=9, style="italic")

    fig.subplots_adjust(left=0.09, right=0.97, top=0.98, bottom=0.04)

    out = _fig_path(fig_dir, stem)
    fig.savefig(out, dpi=240, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return out


def _cat_melt_long(tot_cat: pd.DataFrame) -> pd.DataFrame:
    """Format long pour barres 100 % par catégorie de bois (EvolCat, panneaux gauche)."""
    import numpy as np

    if tot_cat.empty or "Cat" not in tot_cat.columns:
        return pd.DataFrame()
    d = tot_cat.copy()
    d["Cat"] = pd.Categorical(d["Cat"].astype(str), categories=CAT_ORDER, ordered=True)
    rows: list[dict[str, object]] = []
    for _, r in d.iterrows():
        cyc = int(r["Cycle"])
        titre = f"Cycle {cyc}"
        for var, vname in (("Vha", "Vha"), ("Nha", "Nha")):
            val = pd.to_numeric(r.get(var), errors="coerce")
            if pd.isna(val):
                continue
            rows.append(
                {
                    "Cycle": cyc,
                    "Titre": titre,
                    "variable": vname,
                    "Cat": str(r["Cat"]),
                    "value": float(val),
                }
            )
    long = pd.DataFrame(rows)
    if long.empty:
        return long
    long = long.sort_values(["Cycle", "variable", "Cat"])
    long["Tot"] = long.groupby(["Cycle", "variable"])["value"].transform("sum")
    long["Ratio"] = long["value"] / long["Tot"].replace(0, np.nan)
    long["RatioCum"] = long.groupby(["Cycle", "variable"])["Ratio"].cumsum()
    return long


def _line_classe_combined(fp: pd.DataFrame, ta: pd.DataFrame) -> pd.DataFrame:
    """Somme fp + taillis par cycle et classe (EvolCat, panneaux droite)."""
    parts = [df for df in (fp, ta) if not df.empty]
    if not parts:
        return pd.DataFrame()
    d = pd.concat(parts, ignore_index=True)
    return (
        d.groupby(["Cycle", "Classe"], as_index=False)[["Nha", "Vha"]]
        .sum()
        .sort_values(["Cycle", "Classe"])
    )


def _build_evol_cat_figure(
    tot_cat: pd.DataFrame,
    fp: pd.DataFrame,
    ta: pd.DataFrame,
    c_prev: int,
    c_last: int,
    fig_dir: Path,
    *,
    stem: str,
) -> Path | None:
    """
    Parité psdrf_Evol_BV.Rnw chunk EvolCat :
    gauche = répartition relative V/N par catégorie de bois ;
    droite = courbes V/N par classe de diamètre.
    """
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec
    except ModuleNotFoundError:
        return None

    if tot_cat.empty:
        return None

    long_cat = _cat_melt_long(tot_cat)
    line_df = _line_classe_combined(fp, ta)
    if long_cat.empty and line_df.empty:
        return None

    cycles = sorted(long_cat["Cycle"].astype(int).unique()) if not long_cat.empty else sorted(
        line_df["Cycle"].astype(int).unique()
    )
    cycle_colors = {
        int(c_prev): PALETTE_CYCLES["prev"],
        int(c_last): PALETTE_CYCLES["last"],
    }
    cat_fill_order = list(reversed(CAT_ORDER))

    fig = plt.figure(figsize=(11.0, 3.8))
    outer = GridSpec(1, 2, figure=fig, width_ratios=[1, 1], wspace=0.22)

    # --- Colonne gauche : barres 100 % Vha (haut) et Nha (bas)
    if not long_cat.empty:
        left_gs = GridSpecFromSubplotSpec(2, 1, subplot_spec=outer[0, 0], hspace=0.35)
        for row_i, var in enumerate(("Vha", "Nha")):
            ax = fig.add_subplot(left_gs[row_i, 0])
            sub_var = long_cat[long_cat["variable"] == var]
            y_positions = np.arange(len(cycles))
            for yi, cyc in enumerate(cycles):
                block = sub_var[sub_var["Cycle"].astype(int) == cyc].sort_values("Cat")
                left = 0.0
                for cat in cat_fill_order:
                    row = block[block["Cat"] == cat]
                    if row.empty:
                        continue
                    ratio = float(row["Ratio"].iloc[0])
                    if ratio <= 0:
                        continue
                    ax.barh(
                        yi,
                        ratio,
                        left=left,
                        height=0.55,
                        color=PALETTE_CAT.get(cat, "#888"),
                        edgecolor="white",
                        linewidth=0.3,
                    )
                    if ratio >= 0.08:
                        ax.text(
                            left + ratio / 2,
                            yi,
                            cat,
                            ha="center",
                            va="center",
                            fontsize=6,
                            color="black",
                        )
                    left += ratio
            ylab = (
                "Répartition relative du volume par catégories de bois"
                if var == "Vha"
                else "Répartition relative de la densité de tiges par catégories de bois"
            )
            ax.set_yticks(y_positions)
            ax.set_yticklabels([f"Cycle {c}" for c in cycles], fontsize=7, color="steelblue")
            ax.set_xlim(0, 1)
            ax.set_xlabel(ylab, fontsize=7)
            ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
            ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=6)
            _evol_bv_light_grid(ax)

        # Légende catégories sous la colonne gauche
        leg_handles = [
            plt.Rectangle((0, 0), 1, 1, fc=PALETTE_CAT[c], ec="none") for c in CAT_ORDER
        ]
        fig.legend(
            leg_handles,
            CAT_ORDER,
            title="Catégories de bois :",
            loc="lower left",
            bbox_to_anchor=(0.02, -0.02),
            ncol=5,
            fontsize=6,
            title_fontsize=7,
            frameon=False,
        )

    # --- Colonne droite : courbes par classe
    if not line_df.empty:
        right_gs = GridSpecFromSubplotSpec(2, 1, subplot_spec=outer[0, 1], hspace=0.35)
        classe_max = float(line_df["Classe"].max())
        x_breaks = _x_breaks(classe_max)
        x_lim = (10, max(x_breaks) if x_breaks else classe_max + 10)

        for row_i, (var, ylab) in enumerate(
            (("Vha", "V (m3/ha)"), ("Nha", "N (tiges/ha)"))
        ):
            ax = fig.add_subplot(right_gs[row_i, 0])
            y_max = 0.0
            for cyc in cycles:
                s = line_df[line_df["Cycle"].astype(int) == cyc].sort_values("Classe")
                if s.empty:
                    continue
                y_max = max(y_max, float(s[var].max()))
                ax.plot(
                    s["Classe"],
                    s[var],
                    "o-",
                    color=cycle_colors.get(int(cyc), "#333"),
                    label=f"Cycle {cyc}",
                    markersize=3,
                    linewidth=1.0,
                )
            y_top = y_max + 10 if y_max > 0 else 10
            step = max(int(np.floor(y_top / 5 / 10 + 0.5) * 10), 10)
            ax.set_xlim(x_lim)
            ax.set_xticks([b for b in x_breaks if x_lim[0] <= b <= x_lim[1]])
            ax.set_ylim(0, y_top)
            ax.set_yticks(list(range(0, int(y_top) + 1, step)))
            ax.set_xlabel("Classes de diamètre", fontsize=7)
            ax.set_ylabel(ylab, fontsize=7)
            ax.grid(True, linestyle=":", alpha=0.25)
            if row_i == 0:
                ax.legend(
                    title="Cycles d'inventaire",
                    fontsize=6,
                    title_fontsize=7,
                    loc="upper right",
                )

    fig.subplots_adjust(bottom=0.14, top=0.95, left=0.08, right=0.98)
    out = _fig_path(fig_dir, stem)
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _essreg_sort_order(essregs: list[str], ctx: CarnetContext) -> list[str]:
    codes = ctx.codes if isinstance(ctx.codes, dict) else {}
    niveaux = codes.get("Niveaux_EssReg2") or codes.get("Niveaux_EssReg")
    if isinstance(niveaux, (list, tuple)):
        ordered = [str(e) for e in niveaux if str(e) in essregs]
        for e in sorted(essregs):
            if e not in ordered:
                ordered.append(e)
        return ordered
    return sorted(essregs)


def _draw_compo_polar_cycle(
    ax,
    sub: pd.DataFrame,
    ess_order: list[str],
    colors: dict[str, str],
    cmap,
    var: str,
    *,
    min_pct: float = 0.10,
) -> None:
    import numpy as np

    vals = []
    for e in ess_order:
        s = sub[sub["EssReg"].astype(str) == e]
        vals.append(float(s[var].sum()) if not s.empty else 0.0)
    tot = sum(vals) or 1.0
    ratios = [v / tot for v in vals]
    cols = [colors.get(e, cmap(i % 20)) for i, e in enumerate(ess_order)]
    wedges, _ = ax.pie(
        ratios,
        colors=cols,
        startangle=90,
        counterclock=False,
        wedgeprops=dict(width=0.48, edgecolor="white", linewidth=0.35),
    )
    for w, r in zip(wedges, ratios):
        if r < min_pct:
            continue
        ang = (w.theta1 + w.theta2) / 2.0
        x = 0.72 * np.cos(np.deg2rad(ang))
        y = 0.72 * np.sin(np.deg2rad(ang))
        ax.text(x, y, f"{r * 100:.0f}%", ha="center", va="center", fontsize=6)
    ax.set_aspect("equal")
    ax.axis("off")


def _draw_compo_classe_stack(
    ax,
    tab: pd.DataFrame,
    tot: pd.DataFrame,
    cyc: int,
    ess_order: list[str],
    colors: dict[str, str],
    cmap,
    var: str,
    ylab: str,
) -> None:
    import numpy as np

    sub = tab[tab["Cycle"].astype(int) == cyc].copy()
    if sub.empty:
        return
    sub["Classe"] = pd.to_numeric(sub["Classe"], errors="coerce")
    sub = sub.dropna(subset=["Classe"])
    classes = sorted(sub["Classe"].unique().tolist())
    x = np.array(classes, dtype=float)
    bottom = np.zeros(len(classes), dtype=float)
    for ess in ess_order:
        s = sub[sub["EssReg"].astype(str) == ess]
        vals = (
            s.groupby("Classe")[var]
            .sum()
            .reindex(classes, fill_value=0.0)
            .to_numpy(dtype=float)
        )
        ax.bar(
            x,
            vals,
            width=4.0,
            bottom=bottom,
            color=colors.get(ess, "#888"),
            edgecolor="none",
        )
        bottom += vals
    if not tot.empty:
        tc = tot[tot["Cycle"].astype(int) == cyc].copy()
        if not tc.empty:
            tc = tc.set_index("Classe").reindex(classes).reset_index()
            plot_ic95_errorbars_aligned(
                ax, x, bottom, tc, var, er_col=f"Er_{var}"
            )
    y_max = float(np.nanmax(bottom)) if len(bottom) else 0.0
    if not tot.empty and f"IC95_sup_{var}" in tot.columns:
        ic_sup = pd.to_numeric(
            tot.loc[tot["Cycle"].astype(int) == cyc, f"IC95_sup_{var}"],
            errors="coerce",
        )
        if ic_sup.notna().any():
            y_max = max(y_max, float(ic_sup.max()))
    classe_max = float(max(classes)) if classes else 40.0
    x_breaks = _x_breaks(classe_max)
    y_top = max(y_max + 10, 10)
    step = max(int(np.floor(y_top / 5 / 10 + 0.5) * 10), 10)
    ax.set_xlim(0, max(x_breaks) if x_breaks else classe_max + 10)
    ax.set_xticks([b for b in x_breaks if b >= 0])
    ax.set_ylim(0, y_top)
    ax.set_yticks(list(range(0, int(y_top) + 1, step)))
    ax.set_xlabel("Classes de diamètre", fontsize=7)
    ax.set_ylabel(ylab, fontsize=7)
    ax.set_title(f"Cycle {cyc}", fontsize=7, color="steelblue", fontweight="bold")
    _evol_bv_light_grid(ax)


def _build_evol_compo_figure(
    ctx: CarnetContext,
    cycles: list[int],
    fig_dir: Path,
    *,
    stem: str,
) -> Path | None:
    """
    Parité psdrf_Evol_BV.Rnw chunk EvolCompo :
    gauche = parts relatives V et N (donuts par cycle) ;
    droite = répartition absolue par classe de diamètre (V et N).
    """
    try:
        import matplotlib.pyplot as plt
        from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec
    except ModuleNotFoundError:
        return None

    essreg, ess_cl, tot_cl = resolve_evol_compo_data(ctx, cycles)
    if essreg.empty or ess_cl.empty:
        return None

    er = essreg.copy()
    er["Nha"] = pd.to_numeric(er.get("Nha", 0), errors="coerce").fillna(0)
    er["Vha"] = pd.to_numeric(er.get("Vha", 0), errors="coerce").fillna(0)
    ec = ess_cl.copy()
    ec["Nha"] = pd.to_numeric(ec.get("Nha", 0), errors="coerce").fillna(0)
    ec["Vha"] = pd.to_numeric(ec.get("Vha", 0), errors="coerce").fillna(0)
    ec["Classe"] = pd.to_numeric(ec["Classe"], errors="coerce")

    cycles = sorted(er["Cycle"].astype(int).unique())
    ess_order = _essreg_sort_order(
        sorted(er["EssReg"].astype(str).unique()), ctx
    )
    colors = build_essreg_palette(ctx.codes, ctx.num_disp)
    cmap = plt.get_cmap("tab20")

    has_nc_ic = False
    if not tot_cl.empty:
        for col in ("Er_Vha", "Er_Nha"):
            if col in tot_cl.columns and tot_cl[col].isna().any():
                has_nc_ic = True
    ic_legend = (
        "Barres : IC 95 % entre placettes ; NC : non calculable"
        if has_nc_ic
        else "Barres : IC 95 % entre placettes"
    )

    fig = plt.figure(figsize=(11.5, 7.5))
    outer = GridSpec(2, 2, figure=fig, width_ratios=[0.38, 0.62], hspace=0.32, wspace=0.22)

    for row_i, (var, polar_title, bar_ylab) in enumerate(
        (
            ("Vha", "Volume", "V (m3/ha)"),
            ("Nha", "Nb de tiges", "N (tiges/ha)"),
        )
    ):
        left_gs = GridSpecFromSubplotSpec(
            len(cycles), 1, subplot_spec=outer[row_i, 0], hspace=0.45
        )
        for j, cyc in enumerate(cycles):
            ax_p = fig.add_subplot(left_gs[j, 0])
            sub_c = er[er["Cycle"].astype(int) == cyc]
            _draw_compo_polar_cycle(ax_p, sub_c, ess_order, colors, cmap, var)
            ax_p.text(
                0.5,
                1.08,
                f"Cycle {cyc}",
                transform=ax_p.transAxes,
                ha="center",
                fontsize=7,
                color="steelblue",
                fontweight="bold",
            )
            if j == 0:
                ax_p.text(
                    0.5,
                    1.22,
                    polar_title,
                    transform=ax_p.transAxes,
                    ha="center",
                    fontsize=8,
                    fontweight="bold",
                )

        right_gs = GridSpecFromSubplotSpec(
            len(cycles), 1, subplot_spec=outer[row_i, 1], hspace=0.35
        )
        for j, cyc in enumerate(cycles):
            ax_b = fig.add_subplot(right_gs[j, 0])
            _draw_compo_classe_stack(
                ax_b, ec, tot_cl, int(cyc), ess_order, colors, cmap, var, bar_ylab
            )

    handles = [
        plt.Rectangle((0, 0), 1, 1, fc=colors.get(e, cmap(i % 20)), ec="none")
        for i, e in enumerate(ess_order)
    ]
    fig.legend(
        handles,
        ess_order,
        title="Essences regroupées :",
        loc="lower center",
        ncol=min(6, len(ess_order)),
        fontsize=7,
        title_fontsize=8,
        frameon=False,
        bbox_to_anchor=(0.5, 0.0),
    )
    fig.text(0.62, 0.01, ic_legend, ha="center", fontsize=6.5, style="italic")
    fig.subplots_adjust(bottom=0.10, top=0.96, left=0.06, right=0.98)

    out = _fig_path(fig_dir, stem)
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


_ACCTD_POP_FP = "Bois vivant\nde franc-pied"
_ACCTD_POP_TA = "Taillis"
_ACCTD_POP_ORDER = (_ACCTD_POP_FP, _ACCTD_POP_TA)
_ACCTD_POP_COLORS = {
    _ACCTD_POP_FP: "forestgreen",  # R scale_colour_manual
    _ACCTD_POP_TA: "navy",  # R navyblue
}


def _prepare_acct_d_dataset(ctx: CarnetContext, c_last: int) -> pd.DataFrame:
    """Arbres + taillis au dernier cycle, joints à acct_bv (parité Fig_AccD Rnw)."""
    brutes = ctx.tables_brutes
    acct = brutes.get("acct_bv")
    if acct is None or acct.empty:
        return pd.DataFrame()
    acct = acct[acct["NumDisp"] == ctx.num_disp].copy()
    tree_cols = [
        "NumDisp",
        "NumPlac",
        "NumArbre",
        "IdArbre",
        "Essence",
        "EssReg",
        "Azimut",
        "Dist",
        "Cycle",
        "Diam1",
        "Diam2",
        "Diam",
        "Classe",
    ]
    join_keys = ["IdArbre", "NumDisp", "NumPlac", "NumArbre", "Cycle"]
    acct_keys = [c for c in join_keys if c in acct.columns]
    acct_sub = acct[[*acct_keys, "AcctD"]].drop_duplicates(subset=acct_keys)

    parts: list[pd.DataFrame] = []
    arb = brutes.get("Arbres", pd.DataFrame())
    if not arb.empty:
        t1 = arb[
            (arb["NumDisp"] == ctx.num_disp)
            & (arb["Cycle"].astype(int) == int(c_last))
        ].copy()
        cols = [c for c in tree_cols if c in t1.columns]
        m = t1[cols].merge(acct_sub, on=acct_keys, how="left")
        m["Population"] = _ACCTD_POP_FP
        parts.append(m)

    tai = brutes.get("Taillis")
    if tai is not None and not tai.empty:
        t2 = tai[
            (tai["NumDisp"] == ctx.num_disp)
            & (tai["Cycle"].astype(int) == int(c_last))
        ].copy()
        cols = [c for c in tree_cols if c in t2.columns]
        m = t2[cols].merge(acct_sub, on=acct_keys, how="left")
        m["Population"] = _ACCTD_POP_TA
        parts.append(m)

    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    out["Classe"] = pd.to_numeric(out["Classe"], errors="coerce")
    out["Diam"] = pd.to_numeric(out["Diam"], errors="coerce")
    out["AcctD"] = pd.to_numeric(out["AcctD"], errors="coerce")
    out = out.dropna(subset=["Diam", "AcctD", "Classe"])
    # dropna ne retire pas les ±Inf : ils rendraient les bornes d'axe invalides.
    # Ils ne devraient plus exister (cf. _inter_sans_zero dans calculs_core) mais
    # une donnée ancienne ou un pickle déjà calculé peut encore en contenir.
    import numpy as np

    return out[
        np.isfinite(out["Diam"])
        & np.isfinite(out["AcctD"])
        & np.isfinite(out["Classe"])
    ]


def _acct_d_x_scale(df: pd.DataFrame) -> tuple[tuple[float, float], list[float]]:
    import numpy as np

    classe_max = float(df["Classe"].max())
    xmax = int(np.floor(classe_max / 20 + 0.5) * 20)
    breaks = list(range(10, xmax + 1, 20))
    return (10.0, float(xmax)), breaks


def _build_fig_acct_d_population(
    df: pd.DataFrame, fig_dir: Path, *, stem: str
) -> Path | None:
    if df.empty:
        return None
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    import numpy as np

    xlim, xbreaks = _acct_d_x_scale(df)
    ymin = float(df["AcctD"].min()) - 0.5
    ymax = float(df["AcctD"].max()) + 0.5
    # Dernier filet : mieux vaut un carnet sans cette figure qu'un carnet qui
    # échoue entièrement sur un ValueError de matplotlib.
    if not (np.isfinite(ymin) and np.isfinite(ymax)):
        return None

    fig, ax = plt.subplots(figsize=(7.5, 2.8))
    for pop in _ACCTD_POP_ORDER:
        sub = df[df["Population"] == pop]
        if sub.empty:
            continue
        ax.scatter(
            sub["Diam"],
            sub["AcctD"],
            c=_ACCTD_POP_COLORS[pop],
            s=14,
            alpha=0.75,
            linewidths=0,
            label=pop.replace("\n", " "),
        )
    ax.set_xlim(xlim)
    ax.set_xticks(xbreaks)
    ax.set_xlabel("Classes de diamètre", fontsize=10)
    ax.set_ylim(ymin, ymax)
    ax.set_ylabel("AcctD (cm/an)", fontsize=10)
    ax.tick_params(labelsize=9)
    _evol_bv_light_grid(ax)
    ax.legend(
        title="Population",
        loc="upper center",
        bbox_to_anchor=(0.5, -0.22),
        ncol=2,
        fontsize=9,
        title_fontsize=9,
        frameon=False,
    )
    fig.subplots_adjust(bottom=0.28)
    out = _fig_path(fig_dir, stem)
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_fig_acct_d_essence(
    ctx: CarnetContext, df: pd.DataFrame, fig_dir: Path, *, stem: str
) -> Path | None:
    if df.empty:
        return None
    try:
        import matplotlib.pyplot as plt
        from matplotlib.gridspec import GridSpec
    except ImportError:
        return None

    xlim, xbreaks = _acct_d_x_scale(df)
    ess_order = sorted(df["EssReg"].dropna().astype(str).unique())
    palette = build_essreg_palette(ctx.codes, ctx.num_disp)

    fig = plt.figure(figsize=(7.5, 5.5))
    gs = GridSpec(2, 1, figure=fig, hspace=0.42)
    for i, pop in enumerate(_ACCTD_POP_ORDER):
        ax = fig.add_subplot(gs[i, 0])
        sub = df[df["Population"] == pop]
        if sub.empty:
            ax.set_visible(False)
            continue
        for ess in ess_order:
            pts = sub[sub["EssReg"].astype(str) == ess]
            if pts.empty:
                continue
            ax.scatter(
                pts["Diam"],
                pts["AcctD"],
                c=palette.get(ess, "#888888"),
                s=14,
                alpha=0.75,
                linewidths=0,
                label=ess,
            )
        ax.set_xlim(xlim)
        ax.set_xticks(xbreaks)
        ax.set_xlabel("Classes de diamètre", fontsize=10)
        ax.set_ylabel("AcctD (cm/an)", fontsize=10)
        ax.tick_params(labelsize=9)
        ax.set_title(pop.replace("\n", " "), fontsize=10, fontweight="bold", pad=6)
        _evol_bv_light_grid(ax)

    handles = [
        plt.Line2D(
            [0],
            [0],
            marker="o",
            linestyle="",
            markersize=6,
            color=palette.get(ess, "#888888"),
            label=ess,
        )
        for ess in ess_order
    ]
    fig.legend(
        handles=handles,
        labels=ess_order,
        title="Essences",
        loc="lower center",
        bbox_to_anchor=(0.5, -0.04),
        ncol=min(6, max(1, len(ess_order))),
        fontsize=8,
        title_fontsize=9,
        frameon=False,
    )
    fig.subplots_adjust(bottom=0.20, top=0.96, hspace=0.45)
    out = _fig_path(fig_dir, stem)
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def build_evol_bv_section_tex(ctx: CarnetContext) -> str:
    cycles = evol_all_cycles(ctx)
    if len(cycles) < 2:
        return ""
    c_prev, c_last = cycles[0], cycles[-1]
    suffix = evol_label_suffix(ctx)
    fig_dir = evol_figures_dir(ctx)
    tableaux = _load_tableaux(ctx)
    fp_cl, ta_cl, tot_cl, tot_cat = resolve_evol_bv_classe_data(ctx, cycles)

    fig_classe = _build_classe_evol_figure(
        fp_cl, ta_cl, tot_cl, c_prev, c_last, fig_dir, stem=f"ClasseEvol{suffix}"
    )
    fig_evol_cat = _build_evol_cat_figure(
        tot_cat, fp_cl, ta_cl, c_prev, c_last, fig_dir, stem=f"EvolCat{suffix}"
    )
    fig_compo = _build_evol_compo_figure(
        ctx, cycles, fig_dir, stem=f"EvolCompo{suffix}"
    )
    acct_d = _prepare_acct_d_dataset(ctx, c_last)
    fig_acctd = _build_fig_acct_d_population(
        acct_d, fig_dir, stem=f"Fig_AccD{suffix}"
    )
    fig_acctd_ess = _build_fig_acct_d_essence(
        ctx, acct_d, fig_dir, stem=f"Fig_AccD_Essence{suffix}"
    )

    dendro_tab = build_evol_metrics_table(
        prepare_bv_evol_sources(ctx, tableaux, cycles)
    )
    struct_tab = build_evol_metrics_table(
        prepare_structure_evol_sources(tableaux, cycles),
        population_col="Population",
    )
    essreg_tab = build_evol_metrics_table(
        prepare_essreg_evol_sources(ctx, tableaux, cycles),
        population_col="Essence",
    )

    cap_dendro = (
        "Principales caractéristiques dendrométriques pour les arbres vivants"
        "\\\\\\footnotesize{N = densité de tiges (/ha)\\\\G = surface terrière (m\\up{2}/ha)"
        "\\\\V = volume (m\\up{3}/ha)\\\\Acct G = accroissement en surface terrière (m\\up{2}/ha/an)"
        "\\\\Acct V = accroissement en volume (m\\up{3}/ha/an)}"
    )
    cap_struct = (
        "Structure du peuplement par catégories de bois (toutes tiges confondues)"
        "\\\\ \\vspace{0.2cm}\\footnotesize{PER (Perches) = diamètre compris entre 7, 5 cm et 17, 5 cm"
        "\\\\PB (Petits Bois) = diamètre compris entre 17, 5 cm et 27, 5 cm"
        "\\\\BM (Bois Moyens) = diamètre compris entre 27, 5 cm et 47, 5 cm"
        "\\\\GB (Gros Bois) = diamètre compris entre 47, 5 cm et 67, 5 cm"
        "\\\\TGB (Très Gros Bois) = diamètre supérieur à 67, 5 cm.}"
    )

    evol_cat_foot = (
        "\\footnotesize{PER (perches) = diamètre compris entre 7, 5 cm et 17, 5 cm\\\\"
        "PB (petits bois) = diamètre compris entre 17, 5 cm et 27, 5 cm\\\\"
        "BM (bois moyens) = diamètre compris entre 27, 5 cm et 47, 5 cm; "
        "GB (gros bois) = diamètre compris entre 47, 5 cm et 67, 5 cm\\\\"
        "TGB (Très Gros Bois) = diamètre supérieur à 67, 5 cm}"
    )

    def _table_tex_split_by_cycles(
        df: pd.DataFrame,
        *,
        caption: str,
        label: str,
        population_col: str = "Population",
        max_cycles_per_table: int = 2,
    ) -> str:
        if df.empty:
            return ""
        cyc_vals = sorted(pd.to_numeric(df["Cycle"], errors="coerce").dropna().astype(int).unique().tolist())
        if len(cyc_vals) <= max_cycles_per_table:
            return evol_table_to_latex(df, caption=caption, label=label)
        chunks: list[str] = []
        for i in range(0, len(cyc_vals), max_cycles_per_table):
            sub_cycles = cyc_vals[i : i + max_cycles_per_table]
            sub = df[pd.to_numeric(df["Cycle"], errors="coerce").isin(sub_cycles)].copy()
            part_no = i // max_cycles_per_table + 1
            chunks.append(
                evol_table_to_latex(
                    sub,
                    caption=f"{caption} (partie {part_no})",
                    label=f"{label}_part{part_no}",
                )
            )
        return "\n".join(chunks)

    dendro_tex = _table_tex_split_by_cycles(
        dendro_tab, caption=cap_dendro, label=f"DendroBis_Evol{suffix}"
    )
    struct_tex = _table_tex_split_by_cycles(
        struct_tab, caption=cap_struct, label=f"StructureBis_Evol{suffix}"
    )
    essreg_tex = _table_tex_split_by_cycles(
        essreg_tab, caption=cap_dendro, label=f"DendroBis_EvolEssence{suffix}"
    )

    quote_group = _bv_quote_group()
    return (
        "\\section{A l'échelle du dispositif}\n"
        "\\subsection{Structure}\n"
        "\\subsubsection{Analyse de la structure}\n"
        f"La figure~\\ref{{fig:ClasseEvol{suffix}}} illustre la répartition des tiges et des volumes "
        f"par classe de diamètre sur les différents inventaires disponibles (cycles {c_prev} à {c_last}) "
        f"réalisés sur {quote_group}. On tient compte ici de l'ensemble des tiges "
        "(tiges de franc-pied et taillis).\\\\\n"
        f"Les résultats d'analyse des principales grandeurs dendrométriques pour le bois vivant "
        f"sont détaillées dans le tableau~\\ref{{DendroBis_Evol{suffix}}}.\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig_classe, width='0.95\\linewidth')}\n"
        "\\caption{Répartition du volume et du nombre de tiges par classes de diamètre (arbres vivants).}\n"
        f"\\label{{fig:ClasseEvol{suffix}}}\n"
        "\\end{figure}\n\n"
        + dendro_tex
        + "\\FloatBarrier\n\n"
        f"La figure~\\ref{{fig:EvolCat{suffix}}} permet de comparer l'évolution (en volume et en densité de tiges) "
        f"des différentes classes de diamètre.\\\\\n"
        f"Elle est complétée par le tableau~\\ref{{StructureBis_Evol{suffix}}} qui rappelle en détail "
        "les résultats d'analyse des différentes catégories de bois vivant.\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig_evol_cat, width='0.98\\linewidth')}\n"
        f"\\caption{{Répartition du volume et du nombre de tiges par classes de diamètre (arbres vivants).\\\\{evol_cat_foot}}}\n"
        f"\\label{{fig:EvolCat{suffix}}}\n"
        "\\end{figure}\n\n"
        + struct_tex
        + "\\FloatBarrier\n\n"
        "\\subsection{Composition}\n"
        f"La figure~\\ref{{fig:EvolCompo{suffix}}} présente un aperçu de l'évolution de la composition "
        "entre les différents inventaires disponibles. La partie gauche du graphique illustre la composition "
        "du peuplement de manière relative. La partie droite du graphique représente en absolu "
        "la répartition de la composition en essences à travers les différentes classes de diamètre.\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig_compo, width='0.95\\linewidth')}\n"
        "\\caption{Répartition des différentes essences relevées en nombre de tiges et en volume.}\n"
        f"\\label{{fig:EvolCompo{suffix}}}\n"
        "\\end{figure}\n"
        + (
            essreg_tex
            if not essreg_tab.empty
            else ""
        )
        + "\n\\FloatBarrier\n\n"
        "\\subsection{Accroissements en diamètre}\n"
        "Grâce au suivi individualisé des arbres, il est possible de mesurer pour chaque arbre "
        "l'accroissement de son diamètre entre les deux instants séparant chaque inventaire.//\n"
        f"La figure~\\ref{{fig:Fig_AccD{suffix}}} représente les différents d'accroissements "
        "sur le bois vivant (diamètre suppérieur à 17,5~cm) constaté entre les deux derniers "
        f"passages en inventaire (cycles {c_prev} et {c_last}).\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig_acctd, width='0.95\\linewidth')}\n"
        "\\caption{Valeurs d'accroissements en diamètre}\n"
        f"\\label{{fig:Fig_AccD{suffix}}}\n"
        "\\end{figure}\n"
        "\\FloatBarrier\n\n"
        f"La figure~\\ref{{fig:Fig_AccD_Essence{suffix}}} représente les accroissements "
        "en diamètre par essences.\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig_acctd_ess, width='0.95\\linewidth')}\n"
        "\\caption{Valeurs d'accroissements en diamètre}\n"
        f"\\label{{fig:Fig_AccD_Essence{suffix}}}\n"
        "\\end{figure}\n"
        "\\FloatBarrier\n\n"
    )


