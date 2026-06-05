"""
Palette d'essences pour les plans d'arbres — étalement maximal des teintes.

Priorité d'affectation :
  1. ``out/…/remesures/plans_arbres/essence_palette.json`` (vos overrides)
  2. ``data/essence_color_hints.json`` (recommandations métier)
  3. Attribution gloutonne sur roue chromatique (distance de teinte maximale)
"""

from __future__ import annotations

import colorsys
import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import matplotlib.colors as mcolors
import pandas as pd
from matplotlib.colors import is_color_like

from python.template.carnet.colors import normalize_r_color

DEFAULT_SWATCH_PATH = Path(__file__).resolve().parent / "data" / "essence_swatch.json"
DEFAULT_HINTS_PATH = Path(__file__).resolve().parent / "data" / "essence_color_hints.json"
FALLBACK_COLOR = "#888888"


def is_valid_essence(value: Any) -> bool:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return False
    s = str(value).strip()
    return bool(s) and s.lower() not in ("nan", "none", "")


def _max_spread_swatches() -> tuple[str, ...]:
    """
    Nuancier : teintes réparties sur 360° (vert, bleu, violet, jaune, rouge…),
    pas de dégradé rose–orange–marron uniquement.
    """
    out: list[str] = ["#1a1a1a", "#4a4a4a"]
    # 15 teintes espacées de 24° ; saturation / luminosité alternées.
    for i, hue_deg in enumerate(range(0, 360, 24)):
        h = hue_deg / 360.0
        for s, v in ((0.92, 0.88), (0.72, 0.96)):
            r, g, b = colorsys.hsv_to_rgb(h, s, v)
            out.append(mcolors.to_hex((r, g, b)))
    # Compléments (décalage 12°) pour les grands dispositifs.
    for hue_deg in range(12, 360, 24):
        h = hue_deg / 360.0
        r, g, b = colorsys.hsv_to_rgb(h, 0.85, 0.78)
        out.append(mcolors.to_hex((r, g, b)))
    # Déduplication en gardant l'ordre.
    seen: set[str] = set()
    unique: list[str] = []
    for c in out:
        if c not in seen:
            seen.add(c)
            unique.append(c)
    return tuple(unique)


@lru_cache(maxsize=1)
def load_essence_swatch(path: str | None = None) -> tuple[str, ...]:
    """Charge le nuancier ; par défaut roue chromatique à étalement maximal."""
    built_in = _max_spread_swatches()
    p = Path(path) if path else DEFAULT_SWATCH_PATH
    if not p.is_file():
        return built_in
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return built_in
    if isinstance(raw, dict) and raw.get("use_hue_wheel", True):
        return built_in
    sw = raw.get("swatches") if isinstance(raw, dict) else raw
    if not isinstance(sw, list) or not sw:
        return built_in
    out = []
    for c in sw:
        col = normalize_r_color(c)
        if is_color_like(col):
            out.append(col)
    return tuple(out) if out else built_in


@lru_cache(maxsize=1)
def load_essence_hints(path: str | None = None) -> dict[str, str]:
    p = Path(path) if path else DEFAULT_HINTS_PATH
    if not p.is_file():
        return {}
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    entries = raw.get("entries", raw) if isinstance(raw, dict) else {}
    if not isinstance(entries, dict):
        return {}
    out: dict[str, str] = {}
    for ess, col in entries.items():
        if not is_valid_essence(ess):
            continue
        c = normalize_r_color(col)
        if is_color_like(col):
            out[str(ess).strip()] = c
    return out


def load_essence_overrides(path: Path | str | None) -> dict[str, str]:
    if path is None:
        return {}
    p = Path(path)
    if not p.is_file():
        return {}
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    entries = raw.get("entries", raw) if isinstance(raw, dict) else {}
    if not isinstance(entries, dict):
        return {}
    out: dict[str, str] = {}
    for ess, col in entries.items():
        if not is_valid_essence(ess):
            continue
        c = normalize_r_color(col)
        if is_color_like(c):
            out[str(ess).strip()] = c
    return out


def _hsv_tuple(hex_color: str) -> tuple[float, float, float]:
    return colorsys.rgb_to_hsv(*mcolors.to_rgb(hex_color))


def _hue_distance(c1: str, c2: str) -> float:
    """Distance circulaire sur la teinte (0–1)."""
    h1 = _hsv_tuple(c1)[0]
    h2 = _hsv_tuple(c2)[0]
    d = abs(h1 - h2)
    return min(d, 1.0 - d)


def _rgb_dist(c1: str, c2: str) -> float:
    r1, g1, b1 = mcolors.to_rgb(c1)
    r2, g2, b2 = mcolors.to_rgb(c2)
    return ((r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2) ** 0.5


def _separation_score(cand: str, used: list[str]) -> float:
    if not used:
        return 1.0
    hue_scores = [_hue_distance(cand, u) for u in used]
    rgb_scores = [_rgb_dist(cand, u) for u in used]
    return 3.0 * min(hue_scores) + min(rgb_scores)


def _greedy_assign(
    ess_list: list[str],
    swatches: tuple[str, ...],
    preset: dict[str, str],
) -> dict[str, str]:
    """Maximise l'écart de teinte entre essences (priorité à la roue chromatique)."""
    palette: dict[str, str] = {}
    used: list[str] = []
    pool = list(swatches)

    for ess in ess_list:
        if ess in preset:
            palette[ess] = preset[ess]
            used.append(preset[ess])
            continue

        unused = [c for c in pool if c not in used]
        candidates = unused if unused else list(pool)
        best_c = candidates[0]
        best_score = -1.0
        for cand in candidates:
            score = _separation_score(cand, used)
            if score > best_score:
                best_score = score
                best_c = cand
        palette[ess] = best_c
        used.append(best_c)

    return palette


def build_distinct_essence_palette(
    essences: Iterable[Any],
    *,
    swatch_path: Path | str | None = None,
    hints_path: Path | str | None = None,
    override_path: Path | str | None = None,
) -> dict[str, str]:
    ess_list = sorted(
        {str(e).strip() for e in essences if is_valid_essence(e)},
        key=str.casefold,
    )
    swatches = load_essence_swatch(str(swatch_path) if swatch_path else None)
    hints = load_essence_hints(str(hints_path) if hints_path else None)
    overrides = load_essence_overrides(override_path)

    preset: dict[str, str] = {}
    for ess in ess_list:
        if ess in overrides:
            preset[ess] = overrides[ess]
        elif ess in hints:
            preset[ess] = hints[ess]

    return _greedy_assign(ess_list, swatches, preset)


def save_essence_palette(
    palette: dict[str, str],
    path: Path | str,
    *,
    num_disp: int | None = None,
) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    merged = dict(palette)
    merged.update(load_essence_overrides(path))
    payload = {
        "description": "Affectation essence → couleur. Overrides ici ; sinon "
        "essence_color_hints.json et roue chromatique automatique.",
        "num_disp": num_disp,
        "entries": dict(sorted(merged.items(), key=lambda x: x[0].casefold())),
    }
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path


def palette_path_for_output(output_dir: Path) -> Path:
    return Path(output_dir) / "essence_palette.json"
