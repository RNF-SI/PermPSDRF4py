"""Préparation des tables arbres (miroir chunk Initialisation du Rnw)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import re

from matplotlib.colors import is_color_like

from python.template.carnet.colors import R_TO_MPL_COLORS, normalize_r_color
from python.template.plans_arbres.context import PlansArbresContext

_EXTRA_R_COLORS = {
    **R_TO_MPL_COLORS,
    "cyan4": "#008B8B",
    "cyan3": "#00CDCD",
    "cyan2": "#00EEEE",
    "cyan1": "#00FFFF",
    "gold": "#FFD700",
    "darkgreen": "#006400",
    "forestgreen": "#228B22",
    "orange": "#FFA500",
    "orangered": "#FF4500",
    "purple": "#800080",
    "red": "#FF0000",
    "blue": "#0000FF",
    "brown": "#A52A2A",
    "tan": "#D2B48C",
    "pink": "#FFC0CB",
}


def resolve_plot_color(color_name: Any) -> str:
    """Couleur utilisable par matplotlib (noms R / hex / gris)."""
    c = normalize_r_color(color_name)
    if is_color_like(c):
        return c
    key = str(color_name).strip().lower()
    if key in _EXTRA_R_COLORS:
        return _EXTRA_R_COLORS[key]
    m = re.fullmatch(r"([a-z]+)(\d)", key)
    if m:
        base, level = m.group(1), int(m.group(2))
        if base in _EXTRA_R_COLORS:
            return _EXTRA_R_COLORS[base]
    return "#888888"


def _type_to_shape(value: Any) -> int:
    if pd.isna(value):
        return 21
    if isinstance(value, (int, float)) and not pd.isna(value):
        v = int(value)
        if v == 1:
            return 22
        if v == 2:
            return 24
        if v in (3, 4, 5):
            return 25
        if v in (21, 22, 24, 25):
            return v
    s = str(value).strip().lower()
    mapping = {
        "vivant": 21,
        "mort": 22,
        "volis": 24,
        "souche": 25,
        "a": 22,
        "v": 24,
        "s": 25,
    }
    return mapping.get(s, 21)


def build_arbres_table(ctx: PlansArbresContext) -> pd.DataFrame:
    """Joint IdArbres / ValArbres, dernier cycle, typage population."""
    ida = ctx.donnees.get("IdArbres")
    val = ctx.donnees.get("ValArbres")
    if not isinstance(ida, pd.DataFrame) or not isinstance(val, pd.DataFrame):
        raise ValueError("IdArbres et ValArbres requis dans psdrfDonneesBrutes")

    arbres = ida.merge(val, on="IdArbre", how="inner")
    dup = [c for c in arbres.columns if c.endswith("_x") or c.endswith("_y")]
    if dup:
        arbres = arbres.drop(columns=dup, errors="ignore")

    sub = arbres[arbres["NumDisp"].astype(int) == ctx.num_disp].copy()
    if sub.empty:
        raise ValueError(f"Aucun arbre pour NumDisp={ctx.num_disp}")
    last_c = int(sub["Cycle"].max())
    sub = sub[sub["Cycle"].astype(int) == last_c]
    sub["Azimut"] = pd.to_numeric(sub["Azimut"], errors="coerce")
    sub["Dist"] = pd.to_numeric(sub["Dist"], errors="coerce")
    sub["Diam1"] = pd.to_numeric(sub["Diam1"], errors="coerce")
    sub["Type"] = sub["Type"].map(_type_to_shape).astype(int)
    return sub.sort_values(["NumPlac", "Azimut"], kind="mergesort").reset_index(
        drop=True
    )


def build_pdf_essence_palette(
    arbres: pd.DataFrame,
    output_dir: Path,
) -> dict[str, str]:
    """Palette contrastée, stable sur tout le PDF (voir essence_palette.py)."""
    from python.template.plans_arbres.essence_palette import (
        build_distinct_essence_palette,
        load_essence_overrides,
        palette_path_for_output,
        save_essence_palette,
    )

    override = palette_path_for_output(output_dir)
    palette = build_distinct_essence_palette(
        arbres["Essence"].tolist(),
        override_path=override if override.is_file() else None,
    )
    num_disp = int(arbres["NumDisp"].iloc[0]) if "NumDisp" in arbres.columns else None
    save_essence_palette(palette, override, num_disp=num_disp)
    return load_essence_overrides(override) or palette


def reperes_for_placette(
    ctx: PlansArbresContext, plac: int | float
) -> pd.DataFrame:
    rep = ctx.donnees.get("Reperes")
    if not isinstance(rep, pd.DataFrame) or rep.empty:
        return pd.DataFrame()
    sub = rep[
        (rep["NumDisp"].astype(int) == ctx.num_disp)
        & (rep["NumPlac"].astype(int) == int(plac))
    ].copy()
    sub["Azimut"] = pd.to_numeric(sub["Azimut"], errors="coerce")
    sub["Dist"] = pd.to_numeric(sub["Dist"], errors="coerce")
    return sub.dropna(subset=["Azimut", "Dist"])


def reference_trees(
    p: pd.DataFrame,
    reperes: pd.DataFrame,
) -> pd.DataFrame:
    """Arbres repères (Diam1 > 30 cm), fusion optionnelle avec Reperes."""
    p_repere = p[p["Diam1"] > 30].copy()
    if reperes.empty:
        return p_repere
    merged = p_repere.merge(reperes, on=["Azimut", "Dist"], how="outer")
    merged = merged[merged["Azimut"].notna() & merged["Dist"].notna()]
    return merged


TTGB_DIAM_CM = 90.0
# Surface matplotlib (s) : PER (7,5 cm) → SIZE_PER ; TTGB (90 cm) → RATIO × PER.
SIZE_PER_POINTS2 = 22.0
RATIO_TTGB_PER = 18.0
# Exposant > 1 : les gros diamètres « explosent » visuellement (contraste renforcé).
DIAM_SIZE_EXPONENT = 2.4
# Au-delà de 90 cm, pente supplémentaire (tiges exceptionnelles).
EXTRA_ABOVE_TTGB_FACTOR = 2.0
# Double la taille affichée de tous les symboles (PER → TTGB).
DIAM_SIZE_VISUAL_FACTOR = 2.0


def per_diam_ref_cm() -> float:
    from python.script.metier_params import DIAM_PERCHE_MIN

    return float(DIAM_PERCHE_MIN)


def ttgb_diam_ref_cm() -> float:
    return float(TTGB_DIAM_CM)


def diam_class_legend_entries(
    codes: dict[str, Any],
    num_disp: int,
) -> list[tuple[str, int]]:
    """
    Légende tailles : classes PER, PB, BM, GB, TGB (seuils dispositif) + TTGB > 90 cm.
    """
    from python.script.metier_params import DIAM_PERCHE_MIN, get_cat_thresholds

    th = get_cat_thresholds(codes, num_disp)
    per_cm = int(round((float(DIAM_PERCHE_MIN) + th["PB"]) / 2.0))
    return [
        ("PER", per_cm),
        ("PB", int(round(th["PB"]))),
        ("BM", int(round(th["BM"]))),
        ("GB", int(round(th["GB"]))),
        ("TGB", int(round(th["TGB"]))),
        ("TTGB", int(TTGB_DIAM_CM)),
    ]


def diam_class_legend_label(name: str, diam_cm: int) -> str:
    if name == "TTGB":
        return f"TTGB (>{int(TTGB_DIAM_CM)})"
    return f"{name} ({diam_cm})"


def diam_cm_to_point_size(diam: np.ndarray) -> np.ndarray:
    """
    Taille des marqueurs (s, points²) en fonction du Diam1 (cm).

    Ancrage PER (7,5 cm) → ``SIZE_PER_POINTS2`` ; TTGB (90 cm) → ``RATIO_TTGB_PER`` × PER.
    Entre les deux : loi puissance (``DIAM_SIZE_EXPONENT``) pour accentuer les écarts.
    """
    d = np.asarray(diam, dtype=float)
    per_ref = per_diam_ref_cm()
    ttgb_ref = ttgb_diam_ref_cm()
    s_per = SIZE_PER_POINTS2
    s_ttgb = s_per * RATIO_TTGB_PER
    delta = s_ttgb - s_per
    span = ttgb_ref - per_ref
    if span <= 0:
        return np.full_like(d, s_per, dtype=float)

    norm = (d - per_ref) / span
    valid = np.isfinite(d) & np.isfinite(norm)
    sizes = np.full_like(d, s_per, dtype=float)
    in_range = valid & (norm >= 0.0) & (norm <= 1.0)
    above = valid & (norm > 1.0)
    below = valid & (norm < 0.0)

    n_clip = np.clip(norm[in_range], 0.0, 1.0)
    sizes[in_range] = s_per + (n_clip**DIAM_SIZE_EXPONENT) * delta
    sizes[above] = s_ttgb + (norm[above] - 1.0) * delta * EXTRA_ABOVE_TTGB_FACTOR
    sizes[below] = s_per
    return sizes * DIAM_SIZE_VISUAL_FACTOR


def scatter_size_to_markersize(s_points2: float) -> float:
    """Conversion s (scatter) → markersize (légende Line2D)."""
    return max(2.5, min(22.0, math.sqrt(float(s_points2)) / 1.85))


def skip_placette_plot(p_slice: pd.DataFrame) -> bool:
    """Miroir R : pas de graph si un seul Diam1 distinct sur la placette."""
    diam = p_slice["Diam1"].unique()
    return len(diam) <= 1


def warn_empty_diam_placette(p_slice: pd.DataFrame) -> bool:
    diam = p_slice["Diam1"].unique()
    return len(diam) == 1 and pd.isna(diam[0])
