"""Barres d'erreur IC95 (ymin/ymax) alignées sur le sommet des barres empilées."""

from __future__ import annotations

import math
from typing import Sequence

import pandas as pd


def psdrf_ic_95_limits(
    moyenne: Sequence[float] | float,
    er_rel: Sequence[float] | float,
    nbre_placettes: Sequence[float] | float,
) -> tuple[object, object]:
    """Convention PSDRF (psdrf_Carnet_V3.Rnw) : IC à partir de Er_% et NbrePlacettes >= 2."""
    try:
        import numpy as np
    except ModuleNotFoundError:
        return None, None

    m = np.asarray(moyenne, dtype=float)
    er = np.asarray(er_rel, dtype=float)
    n = np.asarray(nbre_placettes, dtype=float)
    ok = np.isfinite(m) & np.isfinite(er) & np.isfinite(n) & (n >= 2)
    delta = np.where(ok, er * m / 100.0, np.nan)
    ymin = np.where(ok, np.maximum(0.0, m - delta), np.nan)
    ymax = np.where(ok, m + delta, np.nan)
    return ymin, ymax


def ic95_ratio_from_numerator_bounds(
    ymin_n: Sequence[float],
    ymax_n: Sequence[float],
    n_mean: Sequence[float],
    denominator: Sequence[float],
    stack_ratio: Sequence[float],
) -> tuple[object, object]:
    """
    Bornes IC sur un ratio N/D (panneau empilé en parts de N/D),
    à partir des bornes IC sur N et d'un dénominateur D fixe par catégorie.
    Décalage pour aligner sur la somme des segments empilés.
    """
    try:
        import numpy as np
    except ModuleNotFoundError:
        return None, None

    den = np.asarray(denominator, dtype=float)
    stack = np.asarray(stack_ratio, dtype=float)
    n_mu = np.asarray(n_mean, dtype=float)
    ylo_n = np.asarray(ymin_n, dtype=float)
    yhi_n = np.asarray(ymax_n, dtype=float)
    valid = (den > 0) & np.isfinite(ylo_n) & np.isfinite(yhi_n)
    ymin_r = np.full_like(den, np.nan, dtype=float)
    ymax_r = np.full_like(den, np.nan, dtype=float)
    if not np.any(valid):
        return ymin_r, ymax_r
    with np.errstate(divide="ignore", invalid="ignore"):
        ymin_r[valid] = ylo_n[valid] / den[valid]
        ymax_r[valid] = yhi_n[valid] / den[valid]
        tot_r = np.divide(n_mu, den, out=np.full_like(n_mu, np.nan), where=valid)
        offset = np.where(valid, stack - tot_r, 0.0)
        ymin_r = ymin_r + offset
        ymax_r = ymax_r + offset
    return ymin_r, ymax_r


def ic95_ymin_ymax(
    stack,
    meta: pd.DataFrame | pd.Series,
    value_col: str,
    *,
    er_col: str | None = None,
    scale: float = 1.0,
) -> tuple[object, object]:
    """
    Calcule ymin/ymax de l'intervalle IC95 décalé pour coïncider avec stack
    lorsque la somme empilée diffère du total porteur des IC (comme en R).
    """
    try:
        import numpy as np
    except ModuleNotFoundError:
        return None, None

    stack_arr = np.asarray(stack, dtype=float)
    if isinstance(meta, pd.Series):
        meta_df = meta.to_frame().T
    else:
        meta_df = meta
    if meta_df.empty or len(stack_arr) != len(meta_df):
        return None, None

    tot_v = pd.to_numeric(meta_df[value_col], errors="coerce").to_numpy(dtype=float) * scale
    ic_inf_col = f"IC95_inf_{value_col}"
    ic_sup_col = f"IC95_sup_{value_col}"

    if ic_inf_col in meta_df.columns and ic_sup_col in meta_df.columns:
        ymin = pd.to_numeric(meta_df[ic_inf_col], errors="coerce").to_numpy(dtype=float) * scale
        ymax = pd.to_numeric(meta_df[ic_sup_col], errors="coerce").to_numpy(dtype=float) * scale
        offset = np.where(np.isfinite(tot_v), stack_arr - tot_v, 0.0)
        ymin = ymin + offset
        ymax = ymax + offset
    elif er_col and er_col in meta_df.columns:
        ref = np.where(np.isfinite(tot_v), tot_v, stack_arr)
        half = (
            pd.to_numeric(meta_df[er_col], errors="coerce").fillna(0.0).to_numpy(dtype=float)
            / 100.0
        ) * ref
        ymin = stack_arr - half
        ymax = stack_arr + half
    else:
        return None, None

    return ymin, ymax


def plot_ic95_interval(
    ax,
    pos,
    ymin,
    ymax,
    *,
    horizontal: bool = False,
    cap: float | None = None,
) -> None:
    """Trace l'intervalle [ymin, ymax] (déjà aligné sur le sommet des barres)."""
    try:
        import numpy as np
    except ModuleNotFoundError:
        return

    pos_arr = np.asarray(pos)
    ymin_arr = np.asarray(ymin, dtype=float)
    ymax_arr = np.asarray(ymax, dtype=float)
    if cap is not None and math.isfinite(cap):
        ymax_arr = np.minimum(ymax_arr, float(cap))

    valid = np.isfinite(ymin_arr) & np.isfinite(ymax_arr) & (ymax_arr >= ymin_arr)
    if not np.any(valid):
        return
    mid = (ymin_arr[valid] + ymax_arr[valid]) / 2.0
    half = (ymax_arr[valid] - ymin_arr[valid]) / 2.0
    p = pos_arr[valid]
    kw = dict(fmt="none", ecolor="black", elinewidth=0.8, capsize=2, zorder=5)
    if horizontal:
        ax.errorbar(y=p, x=mid, xerr=half, **kw)
    else:
        ax.errorbar(x=p, y=mid, yerr=half, **kw)


def plot_ic95_errorbars_aligned(
    ax,
    pos,
    stack,
    meta: pd.DataFrame | pd.Series,
    value_col: str,
    *,
    er_col: str | None = None,
    scale: float = 1.0,
    horizontal: bool = False,
    cap: float | None = None,
) -> None:
    ymin, ymax = ic95_ymin_ymax(stack, meta, value_col, er_col=er_col, scale=scale)
    if ymin is None:
        return
    plot_ic95_interval(ax, pos, ymin, ymax, horizontal=horizontal, cap=cap)
