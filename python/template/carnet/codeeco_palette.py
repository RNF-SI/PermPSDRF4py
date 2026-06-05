"""Palette stable des dendromicrohabitats (Codification + Code)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from python.template.carnet.colors import normalize_r_color

# Priorité pour résoudre un CodeEcolo inventorié sans codification explicite.
CODIFICATION_PRIORITY: tuple[str, ...] = ("2018", "efi", "prosilva", "engref", "irstea")

DEFAULT_PALETTE_PATH = Path(__file__).resolve().parent / "data" / "codeeco_palette.json"

FALLBACK_COLOR = "#9e9e9e"

# Couleurs de secours si Couleur absente ou invalide à la génération du fichier.
_FALLBACK_SWATCHES: tuple[str, ...] = (
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#d62728",
    "#9467bd",
    "#8c564b",
    "#e377c2",
    "#7f7f7f",
    "#bcbd22",
    "#17becf",
    "#aec7e8",
    "#ffbb78",
    "#98df8a",
    "#ff9896",
    "#c5b0d5",
    "#c49c94",
    "#f7b6d2",
    "#c7c7c7",
    "#dbdb8d",
    "#9edae5",
    "#393b79",
    "#637939",
    "#8c6d31",
    "#843c39",
    "#7b4173",
    "#5254a3",
    "#6b6ecf",
    "#9c9ede",
    "#cedb9c",
    "#e7ba52",
    "#ad494a",
)


def palette_key(codification: object, code: object) -> str:
    cod = str(codification).strip().lower()
    c = str(code).strip().upper()
    return f"{cod}|{c}"


@lru_cache(maxsize=1)
def load_codeeco_palette(path: str | Path | None = None) -> dict[str, str]:
    """Charge la palette depuis le fichier JSON (mise en cache processus)."""
    p = Path(path) if path is not None else DEFAULT_PALETTE_PATH
    if not p.is_file():
        return {}
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if isinstance(raw, dict) and "entries" in raw:
        entries = raw["entries"]
    elif isinstance(raw, dict):
        entries = raw
    else:
        return {}
    out: dict[str, str] = {}
    for k, v in entries.items():
        col = normalize_r_color(v)
        if col:
            out[str(k)] = col
    return out


def build_palette_from_codeecologie(
    code_ecologie: pd.DataFrame,
    *,
    existing: dict[str, str] | None = None,
) -> dict[str, str]:
    """
    Construit la palette à partir de la table CodeEcologie (PsdrfListes).
    Une entrée par couple Codification + Code ; réutilise Couleur si valide.
    """
    from matplotlib.colors import is_color_like

    if not isinstance(code_ecologie, pd.DataFrame) or code_ecologie.empty:
        return dict(existing or {})

    ce = code_ecologie.copy()
    need = {"Codification", "Code"}
    if not need.issubset(ce.columns):
        return dict(existing or {})

    ce["Codification"] = ce["Codification"].astype(str).str.strip().str.lower()
    ce["Code"] = ce["Code"].astype(str).str.strip().str.upper()
    ce = ce.drop_duplicates(["Codification", "Code"], keep="first")
    ce = ce.sort_values(["Codification", "Code"]).reset_index(drop=True)

    palette: dict[str, str] = dict(existing or {})
    fallback_i = 0
    for _, row in ce.iterrows():
        key = palette_key(row["Codification"], row["Code"])
        if key in palette:
            continue
        couleur = ""
        if "Couleur" in ce.columns:
            couleur = normalize_r_color(row.get("Couleur"))
        if couleur and is_color_like(couleur):
            palette[key] = couleur
        else:
            palette[key] = _FALLBACK_SWATCHES[fallback_i % len(_FALLBACK_SWATCHES)]
            fallback_i += 1
    return palette


def save_codeeco_palette(palette: dict[str, str], path: str | Path | None = None) -> Path:
    p = Path(path) if path is not None else DEFAULT_PALETTE_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    ordered = dict(sorted(palette.items(), key=lambda kv: kv[0]))
    payload = {
        "version": 1,
        "description": "Couleurs DMH par Codification|Code (ne pas recalculer à l'exécution du carnet).",
        "entries": ordered,
    }
    p.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    load_codeeco_palette.cache_clear()
    return p


def resolve_codeeco_color(
    palette: dict[str, str],
    code: object,
    *,
    codification: str | None = None,
) -> str:
    """Couleur pour un code inventorié (éventuellement sans codification dans les données)."""
    c = str(code).strip().upper()
    if not c or c in ("NAN", "NA", "NONE"):
        return FALLBACK_COLOR

    if codification:
        key = palette_key(codification, c)
        if key in palette:
            return palette[key]

    for cod in CODIFICATION_PRIORITY:
        key = palette_key(cod, c)
        if key in palette:
            return palette[key]

    suffix = f"|{c}"
    for key, col in palette.items():
        if key.endswith(suffix):
            return col
    return FALLBACK_COLOR


def note_to_code_map(
    d: pd.DataFrame,
    *,
    note_col: str = "Note",
    code_col: str = "CodeEcolo",
) -> dict[str, str]:
    """Premier CodeEcolo rencontré pour chaque libellé Note."""
    if d.empty or code_col not in d.columns or note_col not in d.columns:
        return {}
    out: dict[str, str] = {}
    for _, row in d[[note_col, code_col]].drop_duplicates(subset=[note_col]).iterrows():
        out[str(row[note_col])] = str(row[code_col]).strip().upper()
    return out


def colors_for_notes(
    notes: list[str],
    palette: dict[str, str],
    note_to_code: dict[str, str],
) -> dict[str, str]:
    """Associe chaque libellé Note (légende) à une couleur stable."""
    out: dict[str, str] = {}
    for note in notes:
        code = note_to_code.get(str(note), "")
        out[str(note)] = resolve_codeeco_color(palette, code) if code else FALLBACK_COLOR
    return out


def get_codeeco_palette(codes: dict[str, Any] | None = None) -> dict[str, str]:
    """
    Palette pour le carnet : fichier JSON + complément uniquement pour
    les couples Codification|Code absents du fichier (nouveaux codes).
    """
    palette = load_codeeco_palette()
    if not codes:
        return palette
    ce = codes.get("CodeEcologie")
    if not isinstance(ce, pd.DataFrame) or ce.empty:
        return palette
    missing = build_palette_from_codeecologie(ce, existing=palette)
    new_keys = set(missing) - set(palette)
    if new_keys:
        palette = missing
    return palette
