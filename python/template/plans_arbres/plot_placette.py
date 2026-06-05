"""Graphique polaire d'une placette (miroir ggplot coord_polar du Rnw)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from python.template.plans_arbres.context import PlansArbresContext
from python.template.plans_arbres.essence_palette import FALLBACK_COLOR, is_valid_essence
from python.template.plans_arbres.prepare_data import (
    diam_class_legend_entries,
    diam_class_legend_label,
    diam_cm_to_point_size,
    reference_trees,
    reperes_for_placette,
    scatter_size_to_markersize,
)

_SHAPE_MARKERS = {21: "o", 22: "s", 24: "v", 25: "^"}
_SHAPE_LABELS = {21: "Vivant", 22: "Mort", 24: "Volis", 25: "Souche"}
_POP_ORDER = [21, 22, 24, 25]

# Libellés de distance : au nord (0 gr en haut).
_LABEL_THETA = 0.0
# Graduations azimut affichées (sans 400 gr).
_AZIMUT_TICK_GRADS = (0, 100, 200, 300)
_AZIMUT_LINE_GRADS = (0, 100, 200, 300, 400)
_GRID_COLOR_LIGHT = "#ebebeb"
_GRID_COLOR_MAIN = "#5a5a5a"
_GRID_COLOR_RADIAL = "#8c8c8c"


def _repere_label(row: pd.Series) -> str | None:
    """Numéro d'arbre repère affiché (entier, sans « nan »)."""
    for col in ("NumArbre", "Repere"):
        if col not in row.index:
            continue
        val = row[col]
        if pd.isna(val):
            continue
        if isinstance(val, (int, np.integer)):
            return str(int(val))
        if isinstance(val, float) and float(val).is_integer():
            return str(int(val))
        s = str(val).strip()
        if s.lower() in ("nan", "none", ""):
            continue
        if s.endswith(".0") and s[:-2].isdigit():
            return s[:-2]
        return s
    return None


def _grad_to_rad(azimut: np.ndarray) -> np.ndarray:
    return np.asarray(azimut, dtype=float) * (2.0 * math.pi / 400.0)


def configure_polar_axes(ax) -> None:
    """0 gr en haut, rotation horaire (sens terrain PSDRF)."""
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)


def _add_polar_grid(ax, max_dist: float) -> None:
    configure_polar_axes(ax)
    theta = np.linspace(0, 2 * np.pi, 200)
    radii_main = [r for r in np.arange(5, max_dist + 0.1, 5)]
    radii_light = [r for r in np.arange(2.5, max_dist + 0.1, 5)]

    for r in radii_light:
        ax.plot(
            theta,
            np.full_like(theta, r),
            color=_GRID_COLOR_LIGHT,
            ls=":",
            lw=0.55,
            zorder=0,
        )
    for r in radii_main:
        ax.plot(
            theta,
            np.full_like(theta, r),
            color=_GRID_COLOR_MAIN,
            ls="-",
            lw=1.15,
            zorder=0,
        )
    for g in _AZIMUT_LINE_GRADS:
        th = _grad_to_rad(np.array([g]))
        ax.plot(
            [th[0], th[0]],
            [0, max_dist],
            color=_GRID_COLOR_RADIAL,
            ls="--",
            lw=0.65,
            zorder=0,
        )

    for r in radii_main:
        ax.text(
            _LABEL_THETA,
            r,
            f"{int(r)} m",
            fontsize=8,
            color=_GRID_COLOR_MAIN,
            fontweight="bold",
            ha="center",
            va="bottom",
            rotation=0,
            rotation_mode="anchor",
            zorder=1,
        )

    ax.set_ylim(0, max_dist)
    # thetamin/max en degrés (pas en radians) : 360 = cercle complet.
    ax.set_thetamin(0)
    ax.set_thetamax(360)
    ax.set_xticks(_grad_to_rad(np.array(_AZIMUT_TICK_GRADS)))
    ax.set_xticklabels([f"{g} gr" for g in _AZIMUT_TICK_GRADS])
    ax.tick_params(axis="x", colors="steelblue", labelsize=9)
    ax.tick_params(axis="y", left=False, labelleft=False)


def draw_placette_plan(
    fig,
    ax,
    p: pd.DataFrame,
    ctx: PlansArbresContext,
    plac: int | float,
    palette: dict[str, str],
) -> bool:
    """
    Dessine le plan sur un axes polaire.

    Retourne False si la placette est ignorée (Diam1 constant / vide).
    """
    if len(p["Diam1"].unique()) <= 1:
        return False

    p = p.copy()
    p["Azimut"] = pd.to_numeric(p["Azimut"], errors="coerce")
    p["Dist"] = pd.to_numeric(p["Dist"], errors="coerce")

    max_dist = float(p["Dist"].max(skipna=True))
    if not np.isfinite(max_dist) or max_dist < 20:
        max_dist = 20.0

    reperes = reperes_for_placette(ctx, plac)
    p_repere = reference_trees(p, reperes)

    configure_polar_axes(ax)
    _add_polar_grid(ax, max_dist)

    present_shapes = sorted(set(int(x) for x in p["Type"].dropna().unique()))
    for shape_code in present_shapes:
        sub = p[p["Type"] == shape_code]
        if sub.empty:
            continue
        theta = _grad_to_rad(sub["Azimut"].to_numpy())
        r = sub["Dist"].to_numpy()
        sizes = diam_cm_to_point_size(sub["Diam1"].to_numpy())
        colors = [
            palette.get(str(e).strip(), FALLBACK_COLOR)
            if is_valid_essence(e)
            else FALLBACK_COLOR
            for e in sub["Essence"]
        ]
        marker = _SHAPE_MARKERS.get(shape_code, "o")
        ax.scatter(
            theta,
            r,
            s=sizes,
            marker=marker,
            facecolors=colors,
            edgecolors=colors,
            linewidths=0.6,
            alpha=0.6,
            zorder=3,
            label=_SHAPE_LABELS.get(shape_code, str(shape_code)),
        )

    if not p_repere.empty:
        rep_theta = _grad_to_rad(p_repere["Azimut"].to_numpy())
        rep_r = p_repere["Dist"].to_numpy()
        for th, dist, (_, row) in zip(rep_theta, rep_r, p_repere.iterrows()):
            label = _repere_label(row)
            if not label:
                continue
            ax.text(
                th,
                dist,
                label,
                fontsize=8,
                color="navy",
                fontweight="bold",
                ha="center",
                va="bottom",
                zorder=6,
            )

    ax.set_title(
        f"{ctx.disp_nom} - Placette {plac}",
        fontsize=12,
        fontweight="bold",
        pad=16,
    )
    _add_legends(fig, ax, p, palette, present_shapes, ctx)
    return True


def _add_legends(
    fig,
    ax,
    p: pd.DataFrame,
    palette: dict[str, str],
    present_shapes: list[int],
    ctx: PlansArbresContext,
) -> None:
    from matplotlib.lines import Line2D

    ess_present = sorted(
        {str(e).strip() for e in p["Essence"] if is_valid_essence(e)},
        key=str.casefold,
    )
    ess_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="w",
            markerfacecolor=palette.get(e, FALLBACK_COLOR),
            markeredgecolor=palette.get(e, FALLBACK_COLOR),
            markersize=8,
            label=e,
        )
        for e in ess_present
    ]
    shape_handles = [
        Line2D(
            [0],
            [0],
            marker=_SHAPE_MARKERS.get(s, "o"),
            color="0.3",
            markerfacecolor="0.5",
            markeredgecolor="0.5",
            markersize=8,
            linestyle="None",
            label=_SHAPE_LABELS.get(s, str(s)),
        )
        for s in _POP_ORDER
        if s in present_shapes
    ]
    class_entries = diam_class_legend_entries(ctx.codes, ctx.num_disp)
    size_handles = []
    for i, (name, diam_cm) in enumerate(class_entries):
        pt = float(diam_cm_to_point_size(np.array([diam_cm]))[0])
        ms = scatter_size_to_markersize(pt)
        size_handles.append(
            Line2D(
                [0],
                [0],
                marker="o",
                color="0.4",
                markersize=ms,
                linestyle="None",
                label=diam_class_legend_label(name, diam_cm),
            )
        )

    leg_ess = fig.legend(
        handles=ess_handles,
        title="Essence",
        loc="lower center",
        bbox_to_anchor=(0.5, 0.02),
        ncol=min(4, max(1, len(ess_handles))),
        frameon=True,
        fontsize=7,
    )
    leg_shape = fig.legend(
        handles=shape_handles,
        title="Population",
        loc="lower left",
        bbox_to_anchor=(0.02, 0.08),
        frameon=True,
        fontsize=7,
    )
    leg_size = fig.legend(
        handles=size_handles,
        title="Classes de Diam1 (cm)",
        loc="lower right",
        bbox_to_anchor=(0.98, 0.08),
        frameon=True,
        fontsize=7,
    )
    ax.add_artist(leg_ess)
    ax.add_artist(leg_shape)
    ax.add_artist(leg_size)
