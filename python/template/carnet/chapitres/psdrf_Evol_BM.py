"""Chapitre Bois mort — partie Evolution (comparaison entre cycles)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from python.template.carnet.context import CarnetContext
from python.template.carnet.latex_util import includegraphics_if_exists
from python.template.carnet.colors import build_essreg_palette
from python.template.carnet.ic_errorbars import plot_ic95_errorbars_aligned
from python.template.carnet.chapitres.psdrf_BV import _bv_quote_group
from python.template.carnet.chapitres.psdrf_Evol_BV import (
    _draw_compo_polar_cycle,
    _essreg_sort_order,
    _evol_bv_light_grid,
    _x_breaks,
)
from python.template.carnet.chapitres.psdrf_Evol_common import (
    PALETTE_CYCLES,
    _filter_cycles,
    build_evol_bm_metrics_table,
    evol_all_cycles,
    evol_figures_dir,
    evol_label_suffix,
    evol_table_to_latex,
    resolve_evol_bm_data,
    resolve_evol_bm_summary,
)

_BM_VARS = ["BMPinf", "BMPsup", "BMSinf", "BMSsup", "VhaBMT"]
_BM_LABELS = {
    "BMPinf": "Volume sur pied < 30 cm de diam",
    "BMPsup": "Volume sur pied > 30 cm de diam",
    "BMSinf": "Volume au sol < 30 cm de diam",
    "BMSsup": "Volume au sol > 30 cm de diam",
    "VhaBMT": "Volume total",
}
_BM_TYPES_LONG = {
    "BMSinf": "Bois mort au sol\ninférieur à 30cm",
    "BMSsup": "Bois mort au sol\nsupérieur à 30cm",
    "BMPinf": "Bois mort sur pied\ninférieur à 30cm",
    "BMPsup": "Bois mort sur pied\nsupérieur à 30cm",
}

_FS_TICK = 11
_FS_AXIS = 12
_FS_TITLE = 12
_FS_NOTE = 11
_FS_LEGEND = 11

# Colonnes 3–7 (volumes) : largeurs identiques (parité xtable R EvolBoisMortBis).
_BM_VOLUME_TABLE_COLFMT = (
    "|M{0.6cm}|M{1.6cm}|"
    + "|".join("M{1.15cm}" for _ in range(5))
    + "|M{0.95cm}|"
)


def _fig_path(fig_dir: Path, name: str) -> Path:
    return fig_dir / f"{name}.png"


def _build_evol_bm_figure(
    bm: pd.DataFrame,
    c_prev: int,
    c_last: int,
    fig_dir: Path,
    *,
    stem: str,
) -> Path | None:
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None

    sub = bm.copy() if isinstance(bm, pd.DataFrame) else pd.DataFrame()
    if sub.empty:
        return None

    rows: list[dict[str, object]] = []
    for _, r in sub.iterrows():
        cyc = int(r["Cycle"])
        for var in ("BMSinf", "BMSsup", "BMPinf", "BMPsup"):
            val = pd.to_numeric(r.get(var), errors="coerce")
            er = pd.to_numeric(r.get(f"Er_{var}"), errors="coerce")
            rows.append(
                {
                    "Cycle": cyc,
                    "variable": _BM_TYPES_LONG[var],
                    "value": val,
                    "ic_low": val - er * val / 100 if pd.notna(val) and pd.notna(er) else np.nan,
                    "ic_high": val + er * val / 100 if pd.notna(val) and pd.notna(er) else np.nan,
                }
            )
    t = pd.DataFrame(rows).dropna(subset=["value"])
    if t.empty:
        return None

    cycles = sorted(t["Cycle"].astype(int).unique().tolist())
    variables = list(_BM_TYPES_LONG.values())
    x = np.arange(len(variables), dtype=float)
    ncy = max(1, len(cycles))
    w = min(0.72 / ncy, 0.24)
    fig, ax = plt.subplots(figsize=(11.5, 5.2))
    inter_colors = ["#2AA198", "#2C7FB8", "#41B6C4", "#1D91C0", "#66C2A4"]
    for i, cyc in enumerate(cycles):
        s = t[t["Cycle"] == cyc]
        vals = [
            float(s[s["variable"] == v]["value"].iloc[0])
            if len(s[s["variable"] == v])
            else 0.0
            for v in variables
        ]
        lows = [
            float(s[s["variable"] == v]["ic_low"].iloc[0])
            if len(s[s["variable"] == v])
            else np.nan
            for v in variables
        ]
        highs = [
            float(s[s["variable"] == v]["ic_high"].iloc[0])
            if len(s[s["variable"] == v])
            else np.nan
            for v in variables
        ]
        if cyc == c_prev:
            color = PALETTE_CYCLES["prev"]
        elif cyc == c_last:
            color = PALETTE_CYCLES["last"]
        else:
            color = inter_colors[(i - 1) % len(inter_colors)]
        pos = x + (i - (ncy - 1) / 2.0) * w
        ax.bar(
            pos,
            vals,
            w,
            color=color,
            edgecolor="#333333",
            linewidth=0.4,
            label=f"Cycle {cyc}",
        )
        yerr = np.vstack(
            [np.array(vals) - np.array(lows), np.array(highs) - np.array(vals)]
        )
        ax.errorbar(
            pos, vals, yerr=yerr, fmt="none", ecolor="black", capsize=3, linewidth=1.0
        )

    ic_max = float(t["ic_high"].max()) if t["ic_high"].notna().any() else float(t["value"].max())
    vha_max = ic_max if ic_max > 0 else float(t["value"].max())
    y_top = vha_max * 1.35 if vha_max > 0 else 1.0

    note_lines: list[str] = []
    for cyc in cycles:
        row = sub[sub["Cycle"].astype(int) == cyc]
        if row.empty:
            continue
        vtot = pd.to_numeric(row.iloc[0].get("VhaBMT"), errors="coerce")
        if pd.notna(vtot):
            note_lines.append(
                f"Volume bois mort total cycle {cyc} = {float(vtot):.1f} m3/ha"
            )
    for i, txt in enumerate(note_lines):
        ax.text(
            0.98,
            0.97 - i * 0.09,
            txt,
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=_FS_NOTE,
            bbox=dict(
                boxstyle="round,pad=0.35",
                facecolor="white",
                edgecolor="#cccccc",
                alpha=0.92,
            ),
        )

    ax.set_xticks(x)
    ax.set_xticklabels(variables, fontsize=_FS_TICK, rotation=45, ha="right")
    ax.set_ylabel("Volume (m3/ha)", fontsize=_FS_AXIS)
    ax.tick_params(labelsize=_FS_TICK)
    ax.legend(
        title="Cycle d'inventaire",
        fontsize=_FS_LEGEND,
        title_fontsize=_FS_LEGEND,
        loc="upper left",
    )
    ax.set_ylim(0, y_top)
    _evol_bv_light_grid(ax)
    fig.subplots_adjust(bottom=0.28, left=0.10, right=0.96, top=0.94)
    out = _fig_path(fig_dir, stem)
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_taux_bm_figure(
    bm_cl: pd.DataFrame,
    c_prev: int,
    c_last: int,
    fig_dir: Path,
    *,
    stem: str,
) -> Path | None:
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        from matplotlib.ticker import PercentFormatter
    except ModuleNotFoundError:
        return None

    if bm_cl.empty or "Classe" not in bm_cl.columns:
        return None
    d = bm_cl.copy()
    d["Classe"] = pd.to_numeric(d["Classe"], errors="coerce")
    d["VhaBMT"] = pd.to_numeric(d.get("VhaBMT", 0), errors="coerce")
    piv = d.pivot_table(index="Classe", columns="Cycle", values="VhaBMT", aggfunc="sum")
    piv = piv.sort_index(axis=1)
    cyc_cols = [int(c) for c in piv.columns.tolist()]
    if len(cyc_cols) < 2:
        return None
    ratio_cols: list[tuple[str, pd.Series]] = []
    for i in range(1, len(cyc_cols)):
        a, b = cyc_cols[i - 1], cyc_cols[i]
        prev_v = piv[a].replace(0, pd.NA)
        taux = (piv[b] / prev_v).replace([float("inf")], pd.NA)
        ratio_cols.append((f"{a}->{b}", taux))
    if not ratio_cols:
        return None

    classe_max = float(piv.index.max())
    x_breaks = [0.0] + [b for b in _x_breaks(classe_max) if b >= 10]
    y_max = max(float(s.max(skipna=True)) for _, s in ratio_cols)

    fig, ax = plt.subplots(figsize=(9.0, 3.2))
    colors = ["#1E90FF", "#228B22", "#8B5500", "#7f7f7f", "#7A3E9D", "#C0504D"]
    for i, (lab, serie) in enumerate(ratio_cols):
        sub = serie.dropna()
        if sub.empty:
            continue
        col = colors[i % len(colors)]
        ax.scatter(
            sub.index,
            sub.values,
            s=55,
            facecolors="none",
            edgecolors=col,
            linewidths=1.2,
            zorder=3,
            label=f"Taux cycle {lab}",
        )
        ax.scatter(
            sub.index,
            sub.values,
            s=22,
            color=col,
            zorder=4,
        )
    ax.axhline(1.0, color="gray", linestyle="--", linewidth=0.9, zorder=1)
    ax.text(
        5,
        min(1.15, y_max + 0.08),
        "100 %",
        fontsize=_FS_TICK,
        color="gray",
        ha="left",
    )
    ax.set_xlim(0, classe_max + 5)
    ax.set_xticks(x_breaks)
    ax.set_ylim(0, max(1.05, y_max + 0.1))
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.set_xlabel("Classes de diamètre", fontsize=_FS_AXIS)
    ax.set_ylabel("Taux (vol passé/vol courant)", fontsize=_FS_AXIS)
    ax.tick_params(labelsize=_FS_TICK)
    ax.legend(loc="upper right", fontsize=8, frameon=False, title="Légende")
    _evol_bv_light_grid(ax)
    fig.tight_layout()
    out = _fig_path(fig_dir, stem)
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _draw_bm_classe_stack(
    ax,
    tab: pd.DataFrame,
    bm_cl: pd.DataFrame,
    cyc: int,
    ess_order: list[str],
    colors: dict[str, str],
    cmap,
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
            s.groupby("Classe")["VhaBMT"]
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

    ic = bm_cl[bm_cl["Cycle"].astype(int) == cyc].copy()
    if not ic.empty and {"Classe", "VhaBMT"}.issubset(ic.columns):
        ic["Classe"] = pd.to_numeric(ic["Classe"], errors="coerce")
        ic = ic.set_index("Classe").reindex(classes).reset_index()
        plot_ic95_errorbars_aligned(
            ax, x, bottom, ic, "VhaBMT", er_col="Er_VhaBMT"
        )

    classe_max = float(max(classes)) if classes else 40.0
    x_breaks = _x_breaks(classe_max)
    y_top = max(float(np.nanmax(bottom)) + 10, 10) if len(bottom) else 10
    step = max(int(np.floor(y_top / 5 / 10 + 0.5) * 10), 10)
    ax.set_xlim(0, max(x_breaks) if x_breaks else classe_max + 10)
    ax.set_xticks([b for b in x_breaks if b >= 0])
    ic_high_max = 0.0
    if not ic.empty and {"VhaBMT", "Er_VhaBMT"}.issubset(ic.columns):
        v = pd.to_numeric(ic["VhaBMT"], errors="coerce")
        er = pd.to_numeric(ic["Er_VhaBMT"], errors="coerce")
        sup = v + (v * er / 100.0)
        if sup.notna().any():
            ic_high_max = float(sup.max())
    y_top = max(y_top, ic_high_max, float(np.nanmax(bottom)) if len(bottom) else 0.0, 1.0)
    ax.set_ylim(0, y_top)
    ax.set_yticks(list(range(0, int(y_top) + 1, step)))
    ax.set_xlabel("Classes de diamètre", fontsize=_FS_TICK)
    ax.set_ylabel("V (m3/ha)", fontsize=_FS_TICK)
    ax.set_title(f"Cycle {cyc}", fontsize=_FS_TITLE, color="steelblue", fontweight="bold")
    ax.tick_params(labelsize=_FS_TICK - 1)
    _evol_bv_light_grid(ax)


def _build_evol_compo_bm_figure(
    bm_ess: pd.DataFrame,
    bm_ess_cl: pd.DataFrame,
    bm_cl: pd.DataFrame,
    ctx: CarnetContext,
    c_prev: int,
    c_last: int,
    fig_dir: Path,
    *,
    stem: str,
) -> Path | None:
    try:
        import matplotlib.pyplot as plt
        from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec
    except ModuleNotFoundError:
        return None

    if bm_ess.empty or bm_ess_cl.empty:
        return None

    ess = _essreg_sort_order(
        sorted(bm_ess["EssReg"].astype(str).unique()), ctx
    )
    colors = build_essreg_palette(ctx.codes, ctx.num_disp)
    cmap = plt.get_cmap("tab20")
    cycles = sorted(bm_ess["Cycle"].astype(int).unique().tolist())

    fig = plt.figure(figsize=(11.0, 6.5))
    outer = GridSpec(1, 2, figure=fig, width_ratios=[0.38, 0.62], wspace=0.25)

    left_gs = GridSpecFromSubplotSpec(len(cycles), 1, subplot_spec=outer[0, 0], hspace=0.45)
    for j, cyc in enumerate(cycles):
        ax_p = fig.add_subplot(left_gs[j, 0])
        sub_c = bm_ess[bm_ess["Cycle"].astype(int) == cyc]
        _draw_compo_polar_cycle(
            ax_p, sub_c, ess, colors, cmap, "VhaBMT", min_pct=0.08
        )
        for t in ax_p.texts:
            t.set_fontsize(9)
        ax_p.text(
            0.5,
            1.08,
            f"Cycle {cyc}",
            transform=ax_p.transAxes,
            ha="center",
            fontsize=_FS_TITLE,
            color="steelblue",
            fontweight="bold",
        )
        if j == 0:
            ax_p.text(
                0.5,
                1.22,
                "Volume",
                transform=ax_p.transAxes,
                ha="center",
                fontsize=_FS_AXIS,
                fontweight="bold",
            )

    right_gs = GridSpecFromSubplotSpec(len(cycles), 1, subplot_spec=outer[0, 1], hspace=0.4)
    for j, cyc in enumerate(cycles):
        ax_b = fig.add_subplot(right_gs[j, 0])
        _draw_bm_classe_stack(ax_b, bm_ess_cl, bm_cl, int(cyc), ess, colors, cmap)

    handles = [
        plt.Rectangle((0, 0), 1, 1, fc=colors.get(e, cmap(i % 20)), ec="none")
        for i, e in enumerate(ess)
    ]
    fig.legend(
        handles,
        ess,
        title="Essences regroupées :",
        loc="lower center",
        ncol=min(6, len(ess)),
        fontsize=_FS_LEGEND - 1,
        title_fontsize=_FS_LEGEND,
        frameon=False,
        bbox_to_anchor=(0.55, 0.0),
    )
    fig.subplots_adjust(bottom=0.14, top=0.96, left=0.06, right=0.98)

    out = _fig_path(fig_dir, stem)
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_compo_bm_evol_table(
    bm_ess: pd.DataFrame, c_prev: int, c_last: int
) -> pd.DataFrame:
    if bm_ess.empty or "EssReg" not in bm_ess.columns:
        return pd.DataFrame()
    d = bm_ess.copy()
    d["Vha"] = pd.to_numeric(d.get("VhaBMT", 0), errors="coerce").fillna(0)
    rows: list[dict[str, object]] = []
    for cyc in sorted(d["Cycle"].astype(int).unique()):
        sub = d[d["Cycle"].astype(int) == cyc]
        v_tot = float(sub["Vha"].sum())
        for _, r in sub.iterrows():
            v = float(r["Vha"])
            if v <= 0:
                continue
            rows.append(
                {
                    "Cycle": int(cyc),
                    "Groupes d'essence": r["EssReg"],
                    "V": round(v, 1),
                    "V relatif (%)": round(v / v_tot * 100, 1) if v_tot else 0,
                }
            )
    return pd.DataFrame(rows)


_ACCTD_BM_POP_BMP = "Bois mort\nsur pied"
_ACCTD_BM_POP_BMS = "Bois mort au sol\nsupérieur à 30cm\n(Diam)"
_ACCTD_BM_POP_ORDER = (_ACCTD_BM_POP_BMP, _ACCTD_BM_POP_BMS)
_ACCTD_BM_COLORS = {
    _ACCTD_BM_POP_BMP: "darkviolet",
    _ACCTD_BM_POP_BMS: "#DAA520",  # goldenrod1
}


def _eval_acct_d_bm(ctx: CarnetContext, c_last: int) -> bool:
    """Parité Eval_AccD (acct_bmp + acct_bms au cycle courant)."""
    brutes = ctx.tables_brutes
    vals: list[float] = []
    for key in ("acct_bmp", "acct_bms"):
        acct = brutes.get(key)
        if acct is None or acct.empty:
            continue
        sub = acct[
            (acct["NumDisp"] == ctx.num_disp)
            & (acct["Cycle"].astype(int) == int(c_last))
        ]
        if "AcctD" not in sub.columns:
            continue
        vals.extend(
            pd.to_numeric(sub["AcctD"], errors="coerce").dropna().tolist()
        )
    return len(vals) > 0


def _prepare_acct_d_bm_dataset(ctx: CarnetContext, c_last: int) -> pd.DataFrame:
    """BMP + BMSsup30 au dernier cycle, joints acct_bmp / acct_bms (Fig_AccD_BM)."""
    brutes = ctx.tables_brutes
    acct_bmp = brutes.get("acct_bmp")
    acct_bms = brutes.get("acct_bms")
    parts: list[pd.DataFrame] = []

    if acct_bmp is not None and not acct_bmp.empty:
        bmp = brutes.get("BMP", pd.DataFrame())
        if not bmp.empty:
            t1 = bmp[
                (bmp["NumDisp"] == ctx.num_disp)
                & (bmp["Cycle"].astype(int) == int(c_last))
            ].copy()
            keys = ["IdArbre", "NumDisp", "NumPlac", "NumArbre", "Cycle"]
            acct_keys = [c for c in keys if c in acct_bmp.columns]
            acct_sub = acct_bmp[acct_keys + ["AcctD"]].drop_duplicates(subset=acct_keys)
            cols = [
                c
                for c in (
                    "NumDisp",
                    "NumPlac",
                    "NumArbre",
                    "IdArbre",
                    "Essence",
                    "EssReg",
                    "Cycle",
                    "Diam1",
                    "Diam2",
                    "Diam",
                    "Classe",
                )
                if c in t1.columns
            ]
            m = t1[cols].merge(acct_sub, on=acct_keys, how="left")
            m["Population"] = _ACCTD_BM_POP_BMP
            parts.append(m)

    if acct_bms is not None and not acct_bms.empty:
        bms = brutes.get("BMSsup30", pd.DataFrame())
        if not bms.empty:
            t2 = bms[
                (bms["NumDisp"] == ctx.num_disp)
                & (bms["Cycle"].astype(int) == int(c_last))
            ].copy()
            keys = ["Id", "NumDisp", "NumPlac", "Cycle"]
            acct_keys = [c for c in keys if c in acct_bms.columns]
            acct_sub = acct_bms[acct_keys + ["AcctD"]].drop_duplicates(subset=acct_keys)
            cols = [
                c
                for c in (
                    "NumDisp",
                    "NumPlac",
                    "Id",
                    "Essence",
                    "EssReg",
                    "Cycle",
                    "DiamIni",
                    "DiamMed",
                    "DiamFin",
                    "Classe",
                )
                if c in t2.columns
            ]
            m = t2[cols].merge(acct_sub, on=acct_keys, how="left")
            m["Diam"] = pd.to_numeric(m.get("DiamMed"), errors="coerce")
            m["NumArbre"] = m["Id"]
            m["Population"] = _ACCTD_BM_POP_BMS
            parts.append(m)

    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, ignore_index=True)
    out["Classe"] = pd.to_numeric(out["Classe"], errors="coerce")
    out["Diam"] = pd.to_numeric(out["Diam"], errors="coerce")
    out["AcctD"] = pd.to_numeric(out["AcctD"], errors="coerce")
    return out.dropna(subset=["Diam", "AcctD", "Classe"])


def _build_fig_acct_d_bm(
    df: pd.DataFrame, fig_dir: Path, *, stem: str
) -> Path | None:
    if df.empty:
        return None
    try:
        import matplotlib.pyplot as plt
        from matplotlib.ticker import MaxNLocator
    except ModuleNotFoundError:
        return None

    xlim, xbreaks = _acct_d_x_scale(df)
    ymin = float(df["AcctD"].min()) - 0.5
    ymax = float(df["AcctD"].max()) + 0.5

    fig, ax = plt.subplots(figsize=(8.5, 3.2))
    for pop in _ACCTD_BM_POP_ORDER:
        sub = df[df["Population"] == pop]
        if sub.empty:
            continue
        ax.scatter(
            sub["Diam"],
            sub["AcctD"],
            c=_ACCTD_BM_COLORS[pop],
            s=16,
            alpha=0.75,
            linewidths=0,
            label=pop.replace("\n", " "),
        )
    ax.set_xlim(xlim)
    ax.set_xticks(xbreaks)
    ax.set_ylim(ymin, ymax)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, min_n_ticks=4))
    ax.set_xlabel("Classes de diamètre", fontsize=_FS_AXIS)
    ax.set_ylabel("AcctD (cm/an)", fontsize=_FS_AXIS)
    ax.tick_params(labelsize=_FS_TICK)
    _evol_bv_light_grid(ax)
    ax.legend(
        title="Population",
        loc="upper center",
        bbox_to_anchor=(0.5, -0.20),
        ncol=1,
        fontsize=_FS_LEGEND - 1,
        title_fontsize=_FS_LEGEND,
        frameon=False,
    )
    fig.subplots_adjust(bottom=0.32)
    out = _fig_path(fig_dir, stem)
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _acct_d_x_scale(df: pd.DataFrame) -> tuple[tuple[float, float], list[float]]:
    import numpy as np

    classe_max = float(df["Classe"].max())
    xmax = int(np.floor(classe_max / 20 + 0.5) * 20)
    breaks = list(range(10, xmax + 1, 20))
    return (10.0, float(xmax)), breaks


def build_evol_bm_section_tex(ctx: CarnetContext) -> str:
    cycles = evol_all_cycles(ctx)
    if len(cycles) < 2:
        return ""
    c_prev, c_last = cycles[0], cycles[-1]
    suffix = evol_label_suffix(ctx)
    fig_dir = evol_figures_dir(ctx)
    bm = resolve_evol_bm_summary(ctx, cycles)
    bm_cl, bm_ess, bm_ess_cl = resolve_evol_bm_data(ctx, cycles)

    fig_evol = _build_evol_bm_figure(bm, c_prev, c_last, fig_dir, stem=f"EvolBM{suffix}")
    fig_taux = _build_taux_bm_figure(
        bm_cl, c_prev, c_last, fig_dir, stem=f"Taux_BM{suffix}"
    )
    fig_compo = _build_evol_compo_bm_figure(
        bm_ess, bm_ess_cl, bm_cl, ctx, c_prev, c_last, fig_dir, stem=f"EvolCompo_BM{suffix}"
    )

    tab_bm = build_evol_bm_metrics_table(
        bm, var_cols=_BM_VARS, var_labels=_BM_LABELS
    )
    tab_compo = _build_compo_bm_evol_table(bm_ess, c_prev, c_last)

    cap_bm = (
        "Volume de bois mort (total et selon la taille et la position)"
        "\\\\ \\vspace{0.2cm}\\footnotesize{Les volumes sont en m\\up{3}/ha}"
    )

    def _table_tex_split_by_cycles(
        df: pd.DataFrame,
        *,
        caption: str,
        label: str,
        max_cycles_per_table: int = 2,
        **kwargs,
    ) -> str:
        if df.empty:
            return ""
        cyc_vals = sorted(pd.to_numeric(df["Cycle"], errors="coerce").dropna().astype(int).unique().tolist())
        if len(cyc_vals) <= max_cycles_per_table:
            return evol_table_to_latex(df, caption=caption, label=label, **kwargs)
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
                    **kwargs,
                )
            )
        return "\n".join(chunks)

    tab_bm_tex = _table_tex_split_by_cycles(
        tab_bm,
        caption=cap_bm,
        label=f"EvolBoisMortBis{suffix}",
        stat_cline_from_col=2,
        column_format=_BM_VOLUME_TABLE_COLFMT,
    )
    tab_compo_tex = _table_tex_split_by_cycles(
        tab_compo,
        caption=(
            "Répartition absolue et relative des différentes essences relevées "
            "sur le bois mort - en en volume."
        ),
        label=f"TabCompoBis_BM_Evol{suffix}",
    )

    return (
        "\\section{A l'échelle du dispositif}\n"
        "\\subsection{Structure}\n"
        f"La figure~\\ref{{fig:EvolBM{suffix}}} représente l'évolution des volumes des différents types "
        f"de bois mort sur les différents cycles disponibles (cycles {c_prev} à {c_last}). "
        f"Elle est complétée par le tableau~\\ref{{EvolBoisMortBis{suffix}}}. "
        "L'interprétation de ces résultats doit tenir compte des erreurs relatives d'échantillonnage "
        "tributaires de la taille souvent réduite des échantillons de ces populations.\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig_evol, width='0.95\\linewidth')}\n"
        "\\caption[Evolution du bois mort]{Evolution du bois mort}\n"
        f"\\label{{fig:EvolBM{suffix}}}\n"
        "\\end{figure}\n\n"
        + tab_bm_tex
        + "\\FloatBarrier\n\n"
        f"La figure~\\ref{{fig:Taux_BM{suffix}}} est une représentation de l'évolution de la quantité "
        "de bois mort. Elle représente le rapport entre le volume présent au cycle précédent et le volume "
        "présent au cycle courant. Cela permet de dessiner des tendances quant au taux de fonctionnement "
        "(accumulation et disparition/dégradation) de ce volume.\\\\\n"
        "En effet, si le taux de fonctionnement du volume de bois mort est supérieur à 100\\%, "
        "cela signifie que le volume de bois mort tend a augmenter. A l'inverse, si le taux est inférieur "
        "à 100\\% cela démontre une tendance à la diminution du volume de bois mort.\\\\\n"
        "Il est important de nuancer ces tendances à l'aide des erreurs relatives constatées "
        "sur les résultats d'analyse. Ainsi le tableau~\\ref{Tab_Taux"
        f"{suffix}}} rappelle les erreurs relatives sur le volume de bois mort inventorié.\\\\ "
        "A la lecture de ce tableau, il n'est correct d'affirmer une perte ou une accumulation "
        "du volume de bois mort que si les intervalles de confiance ne se chevauchent pas.\\\\\n"
        "On trouve également dans le tableau~\\ref{Tab_Taux"
        f"{suffix}}} des valeurs d'accroissement sur le volume. En remarque préliminaire du "
        f"commentaire de la figure~\\ref{{fig:Fig_AccD_BM{suffix}}}, il est important de préciser "
        "que, si l'accroissement en volume du bois mort sur pied porte sur toutes les catégories de "
        "bois de cette population, l'accroissement en volume du bois mort au sol en revanche ne "
        "tient compte que des billons de plus grandes dimensions.\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig_taux, width='0.95\\linewidth')}\n"
        "\\caption[Taux de fonctionnement du volume du bois mort réparti par classes de diamètre]"
        "{Taux de fonctionnement du volume du bois mort réparti par classes de diamètre}\n"
        f"\\label{{fig:Taux_BM{suffix}}}\n"
        "\\end{figure}\n\\FloatBarrier\n\n"
        "\\subsection{Composition}\n"
        f"La figure~\\ref{{fig:EvolCompo_BM{suffix}}} présente un aperçu de l'évolution de la composition "
        f"du bois mort (tous types confondus) sur les différents cycles disponibles (cycles {c_prev} à {c_last}). "
        f"Son interprétation est complétée par le tableau~\\ref{{TabCompoBis_BM_Evol{suffix}}} "
        "qui présente la répartion (en absolu et en relatif) du volume de bois mort par essences.\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig_compo, width='0.95\\linewidth')}\n"
        "\\caption[Répartition sur le volume des différentes essences relevées sur le bois mort]"
        "{Répartition sur le volume des différentes essences relevées sur le bois mort.}\n"
        f"\\label{{fig:EvolCompo_BM{suffix}}}\n"
        "\\end{figure}\n"
        + (
            tab_compo_tex
            if not tab_compo.empty
            else ""
        )
        + "\n\\FloatBarrier\n\n"
        + _build_acct_d_bm_section_tex(ctx, c_prev, c_last, suffix, fig_dir)
    )




def _build_acct_d_bm_section_tex(
    ctx: CarnetContext,
    c_prev: int,
    c_last: int,
    suffix: str,
    fig_dir: Path,
) -> str:
    if not _eval_acct_d_bm(ctx, c_last):
        return ""
    acct_d = _prepare_acct_d_bm_dataset(ctx, c_last)
    fig_acctd = _build_fig_acct_d_bm(
        acct_d, fig_dir, stem=f"Fig_AccD_BM{suffix}"
    )
    if fig_acctd is None:
        return ""

    return (
        "\\subsection{Accroissements en diamètre}\n"
        f"La figure~\\ref{{fig:Fig_AccD_BM{suffix}}} représente les différents d'accroissements "
        "sur le bois mort constaté sur les cycles disponibles.\\\\\n"
        "Il est à noter que pour le bois mort sur pied, certains valeurs d'accroissement sont "
        "positives. Ces valeurs correspondent à des arbres morts qui, d'un type arbre ou chandelle, "
        "sont passés au type souche, ce qui signifie que le diamètre aura été pris à une hauteur "
        "inférieure à 1,30~m au stade souche. Cela explique que l'accroissement en diamètre de ces "
        "arbres morts apparaisse comme positif.\\\\\n"
        "Les valeurs d'accroissement pour le bois mort au sol sont uniquement tirées de l'inventaire "
        "des billons de bois mort supérieur à 30~cm de diamètre. En effet, seuls ces billons de "
        "grande dimension peuvent être suivis individuellement (azimut, distance) et de manière "
        "fiable dans le temps. Ce n'est pas le cas par exemple des éléments de bois mort inventoriés "
        "sur les transects, qui sont susceptibles de disparaître d'un inventaire à l'autre pour des "
        "raisons autres que leur simple décomposition (déplacement de la pièce de bois, ...).\\\\\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig_acctd, width='0.95\\linewidth')}\n"
        "\\caption{Valeurs d'accroissements en diamètre}\n"
        f"\\label{{fig:Fig_AccD_BM{suffix}}}\n"
        "\\end{figure}\n"
        "\\FloatBarrier\n\n"
        f"En comparant les valeurs d'accroissement sur le diamètre de la figure~\\ref{{fig:Fig_AccD_BM{suffix}}} "
        f"et les valeurs d'accroissement sur le volume du tableau~\\ref{{Tab_Taux{suffix}}}, "
        "on constate que malgré des valeurs d'accroissement en diamètre strictement négatives, "
        "on obtient des valeurs d'accroissement en volume positives.\\\\\n"
        "Il est important d'identifier les éléments présentés dans ces analyses pour expliquer ce constat :\n"
        "\\begin{itemize}\n"
        "\\item les valeurs d'accroissement négatives constatées sur les diamètres du bois mort au sol "
        "illustrent uniquement la décomposition des pièces de bois (par les micro-organismes, "
        "les insectes saproxyliques, ...).\n"
        "\\item les valeurs d'accroissement en volume de ces mêmes billons illustrent, à l'échelle de "
        f"chaque placette (et plus généralement pour {_bv_quote_group()}) non seulement la décomposition des "
        "pièces de bois, mais aussi l'apparition de nouveaux éléments à inventorier (chablis, volis, "
        "exploitation forestière).\n"
        "\\end{itemize}\n"
        "\\FloatBarrier\n\n"
    )
