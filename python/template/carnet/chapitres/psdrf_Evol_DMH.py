"""Chapitre Dendromicrohabitats — partie Evolution (diversités alpha, bêta, gamma)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from python.template.carnet.context import CarnetContext
from python.template.carnet.latex_util import includegraphics_if_exists
from python.template.carnet.chapitres.psdrf_Evol_common import (
    _placettes_disp,
    evol_all_cycles,
    evol_figures_dir,
    evol_label_suffix,
)

_FS_TICK = 11
_FS_AXIS = 12
_FS_TITLE = 12

_PALETTE_ALPHA = ("#B3CDE0", "#6497B1")
_PALETTE_BETA = ("#FFDAB9", "#FFB07C")
_PALETTE_GAMMA = ("#C1E1C1", "#77B28C")


@dataclass(frozen=True)
class _DivDmhResult:
    div_alpha: float
    ci_alpha: tuple[float, float]
    div_gamma: float
    ci_gamma: tuple[float, float]
    div_beta: float
    ci_beta: tuple[float, float]


def _resolve_evol_dmh_data(
    ctx: CarnetContext,
    cycles: list[int],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Placettes_SUB et Codes pour tous les cycles d'évolution demandés."""
    plac = _placettes_disp(ctx)
    if plac.empty:
        return pd.DataFrame(), pd.DataFrame()

    cyc = {int(c) for c in cycles}
    plac = plac[plac["Cycle"].astype(int).isin(cyc)].copy()
    if plac.empty:
        return pd.DataFrame(), pd.DataFrame()

    group_plots = plac["NumPlac"].astype(str).unique()
    codes = ctx.donnees.get("Codes")
    if not isinstance(codes, pd.DataFrame) or codes.empty:
        brutes = ctx.tables_brutes if isinstance(ctx.tables_brutes, dict) else {}
        codes = brutes.get("Codes", pd.DataFrame())
    if not isinstance(codes, pd.DataFrame) or codes.empty:
        return plac, pd.DataFrame()

    codes = codes[codes["NumDisp"] == ctx.num_disp].copy()
    codes = codes[codes["Cycle"].astype(int).isin(cyc)]
    codes = codes[codes["NumPlac"].astype(str).isin(group_plots)]
    if "CodeEcolo" not in codes.columns or "IdArbre" not in codes.columns:
        return plac, pd.DataFrame()
    return plac, codes


def _div_dmh(
    placettes: pd.DataFrame,
    codes: pd.DataFrame,
    cycle_num: int,
) -> _DivDmhResult | None:
    """
    Diversités alpha, bêta, gamma des DMH (parité divDMH dans psdrf_Evol_DMH.Rnw).
    """
    try:
        import numpy as np
        from scipy import stats
    except ModuleNotFoundError:
        return None

    if placettes.empty or codes.empty:
        return None

    plac = placettes.copy()
    plac["IdPlac"] = (
        plac["NumDisp"].astype(str)
        + "_"
        + plac["NumPlac"].astype(str)
        + "_"
        + plac["Cycle"].astype(str)
    )
    c = codes.copy()
    c["IdPlac"] = (
        c["NumDisp"].astype(str)
        + "_"
        + c["NumPlac"].astype(str)
        + "_"
        + c["Cycle"].astype(str)
    )
    valid_ids = set(plac["IdPlac"].unique())
    c = c[c["IdPlac"].isin(valid_ids) & (c["Cycle"].astype(int) == int(cycle_num))]
    if c.empty:
        return None

    alpha = c.groupby("IdArbre", dropna=False)["CodeEcolo"].nunique()
    if len(alpha) < 2:
        return None
    mean_alpha = float(alpha.mean())
    sd_alpha = float(alpha.std(ddof=1))
    n_alpha = int(len(alpha))
    se_alpha = sd_alpha / np.sqrt(n_alpha)
    t_alpha = float(stats.t.ppf(0.975, n_alpha - 1))
    ci_alpha = (
        mean_alpha - t_alpha * se_alpha,
        mean_alpha + t_alpha * se_alpha,
    )

    gamma = c.groupby("NumPlac", dropna=False)["CodeEcolo"].nunique()
    if len(gamma) < 2:
        return None
    mean_gamma = float(gamma.mean())
    sd_gamma = float(gamma.std(ddof=1))
    n_gamma = int(len(gamma))
    se_gamma = sd_gamma / np.sqrt(n_gamma)
    t_gamma = float(stats.t.ppf(0.975, n_gamma - 1))
    ci_gamma = (
        mean_gamma - t_gamma * se_gamma,
        mean_gamma + t_gamma * se_gamma,
    )

    if mean_alpha == 0:
        return None
    beta_div = mean_gamma / mean_alpha
    se_beta = float(
        np.sqrt((se_gamma / mean_alpha) ** 2 + ((mean_gamma * se_alpha) / (mean_alpha**2)) ** 2)
    )
    df_beta = min(n_alpha, n_gamma) - 1
    t_beta = float(stats.t.ppf(0.975, df_beta))
    ci_beta = (beta_div - t_beta * se_beta, beta_div + t_beta * se_beta)

    return _DivDmhResult(
        div_alpha=mean_alpha,
        ci_alpha=ci_alpha,
        div_gamma=mean_gamma,
        ci_gamma=ci_gamma,
        div_beta=beta_div,
        ci_beta=ci_beta,
    )


def _plot_diversite_panel(
    ax,
    *,
    vals: list[float],
    cis: list[tuple[float, float]],
    cycles: list[int],
    titre: str,
    couleurs: tuple[str, str] | None = None,
) -> None:
    """Un panneau barres + IC95 (parité plot_diversite)."""
    import numpy as np

    x = np.arange(len(vals))
    lows = [ci[0] for ci in cis]
    highs = [ci[1] for ci in cis]
    if couleurs is None:
        colors = ["#B3CDE0" if i % 2 == 0 else "#6497B1" for i in range(len(vals))]
    else:
        colors = [couleurs[i % len(couleurs)] for i in range(len(vals))]
    ax.bar(x, vals, color=colors, width=0.65, zorder=2)
    yerr = np.vstack(
        [np.array(vals) - np.array(lows), np.array(highs) - np.array(vals)]
    )
    ax.errorbar(x, vals, yerr=yerr, fmt="none", ecolor="black", capsize=4, linewidth=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels([str(c) for c in cycles], fontsize=_FS_TICK)
    ax.set_ylabel("DMH", fontsize=_FS_AXIS)
    ax.set_title(titre, fontsize=_FS_TITLE)
    ax.tick_params(axis="y", labelsize=_FS_TICK)
    ax.set_axisbelow(True)
    ax.grid(True, which="major", color="#E6E6E6", linestyle="-", linewidth=0.55, alpha=1.0)


def _build_div_dmh_figure(
    div_by_cycle: dict[int, _DivDmhResult],
    cycles: list[int],
    fig_dir: Path,
    *,
    stem: str,
) -> Path | None:
    try:
        import matplotlib.pyplot as plt
    except ModuleNotFoundError:
        return None

    fig, axes = plt.subplots(1, 3, figsize=(11.5, 4.0))
    panels = (
        ("Diversité Alpha", _PALETTE_ALPHA, "div_alpha", "ci_alpha"),
        ("Diversité Beta", _PALETTE_BETA, "div_beta", "ci_beta"),
        ("Diversité Gamma", _PALETTE_GAMMA, "div_gamma", "ci_gamma"),
    )
    for ax, (titre, pal, v_attr, ci_attr) in zip(axes, panels):
        vals = [float(getattr(div_by_cycle[c], v_attr)) for c in cycles]
        cis = [tuple(getattr(div_by_cycle[c], ci_attr)) for c in cycles]
        _plot_diversite_panel(
            ax,
            vals=vals,
            cis=cis,
            cycles=cycles,
            titre=titre,
            couleurs=pal,
        )
    fig.tight_layout()
    out = fig_dir / f"{stem}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _dmh_variation_text(
    label: str,
    v_prev: float,
    v_last: float,
    c_prev: int,
    c_last: int,
) -> str:
    """Paragraphes Sexpr du Rnw (formulation « a augmenté » même si baisse)."""
    delta = round(v_last - v_prev, 2)
    pct = round(((v_last - v_prev) / v_prev) * 100, 2) if v_prev else 0.0
    return (
        f"La {label} des dendromicrohabitats "
        f"{_dmh_metric_description(label)}"
        f"Elle a augmenté de  {delta} DMH entre le cycle {c_prev} et le cycle {c_last}, "
        f"soit  {pct}\\%.\n\n"
    )


def _dmh_metric_description(label: str) -> str:
    if "alpha" in label.lower():
        return (
            "correspond au nombre moyen de dendromicrohabitats portés par arbre. "
        )
    if "bêta" in label.lower() or "beta" in label.lower():
        return (
            "mesure la variation de la diversité des DMH entre les différentes placettes. "
            "Elle permet de se représenter à quel point les communautés biologiques "
            "diffèrent d'un endroit à un autre. "
        )
    return "correspond au nombre moyen de dendromicrohabitats portés par placette. "


def build_evol_dmh_section_tex(ctx: CarnetContext) -> str:
    cycles = evol_all_cycles(ctx)
    if len(cycles) < 2:
        return ""
    c_prev, c_last = cycles[0], cycles[-1]
    suffix = evol_label_suffix(ctx)
    fig_dir = evol_figures_dir(ctx)

    plac, codes = _resolve_evol_dmh_data(ctx, cycles)
    if plac.empty or codes.empty:
        return ""

    div_by_cycle: dict[int, _DivDmhResult] = {}
    for cyc in cycles:
        d = _div_dmh(plac, codes, cyc)
        if d is not None:
            div_by_cycle[int(cyc)] = d
    cycles_ok = [c for c in cycles if c in div_by_cycle]
    if len(cycles_ok) < 2:
        return ""

    fig = _build_div_dmh_figure(
        div_by_cycle,
        cycles_ok,
        fig_dir,
        stem=f"DivDMH{suffix}",
    )
    if fig is None:
        return ""

    cap = (
        " Evolution des diversités alpha, bêta et gamma des dendromicrohabitats "
        "entre les deux cycles"
    )

    body = (
        "\\section{A l'échelle du dispositif}\n"
        "\\subsection{Diversités des Dendromicrohabitats}\n\n"
        f"La figure~\\ref{{fig:DivDMH{suffix}}} illustre l'évolution des diversités alpha, "
        "bêta et gamma des dendromicrohabitats entre deux cycles.\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{includegraphics_if_exists(fig, width='0.95\\linewidth')}\n"
        f"\\caption[{cap.strip()}]{{{cap.strip()}}}\n"
        f"\\label{{fig:DivDMH{suffix}}}\n"
        "\\end{figure}\n\n"
        + _dmh_variation_text(
            "diversité alpha",
            div_by_cycle[c_prev].div_alpha,
            div_by_cycle[c_last].div_alpha,
            c_prev,
            c_last,
        )
        + _dmh_variation_text(
            "diversité bêta",
            div_by_cycle[c_prev].div_beta,
            div_by_cycle[c_last].div_beta,
            c_prev,
            c_last,
        )
        + _dmh_variation_text(
            "diversité gamma",
            div_by_cycle[c_prev].div_gamma,
            div_by_cycle[c_last].div_gamma,
            c_prev,
            c_last,
        )
        + "\\textbf{ATTENTION} : Si les typologies de dendromicrohabitats diffèrent entre "
        "les cycles, cela peut avoir une influence significative sur les diversités calculées. "
        "Dans ce cas, les évolutions des valeurs doivent être interprétées avec prudence.\n\n"
        "\\FloatBarrier\n\n"
    )
    return body


