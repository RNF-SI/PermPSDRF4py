"""
Découpe et éclatement des CodeEcolo composites (DMH).

Règle métier (duplication pleine, parité R) : voir
``docs/regle_metier_dmh_codeecolo.md``.

Technique : un code composite devient plusieurs lignes, chaque ligne reprenant
les mesures de l'origine. L'éclatement est idempotent (pas de re-découpe).
"""

from __future__ import annotations

import re
import warnings

import pandas as pd

CODEECOLO_REFS = frozenset({"prosilva", "engref", "afi", "efi", "irstea", "2018"})
_COMPOSITE_SEP_RE = re.compile(r"[-+/;|]+")


def split_codeecolo_units(value: object) -> list[str]:
    """
    Découpe un CodeEcolo potentiellement composite en unités.

    Exemples:
    - « efi EP11-EP21 » -> [« efi EP11 », « efi EP21 »]
    - « EP11-EP21 » -> [« EP11 », « EP21 »]
    - « efi EP11 » -> [« efi EP11 »]  (inchangé si déjà unitaire)
    """
    if pd.isna(value):
        return []
    raw = str(value).strip()
    if raw == "":
        return []

    parts = raw.split(maxsplit=1)
    ref = ""
    body = raw
    if len(parts) == 2 and parts[0].strip().lower() in CODEECOLO_REFS:
        ref = parts[0].strip()
        body = parts[1].strip()

    units = [u.strip() for u in _COMPOSITE_SEP_RE.split(body) if u and u.strip()]
    if not units:
        units = [body] if body else []
    if ref:
        return [f"{ref} {u}".strip() for u in units]
    return units


def is_composite_codeecolo(value: object) -> bool:
    """Vrai si le code contient plusieurs unités après découpe."""
    return len(split_codeecolo_units(value)) > 1


def explode_codeecolo_dataframe(
    df: pd.DataFrame,
    column: str = "CodeEcolo",
    *,
    warn_if_expanded: bool = True,
) -> pd.DataFrame:
    """
    Duplique les lignes pour obtenir des CodeEcolo unitaires.

    Idempotent : ré-appliquer sur un jeu déjà éclaté ne change pas le nombre de lignes.
    """
    if df.empty or column not in df.columns:
        return df

    out = df.copy()
    split_lists = out[column].map(split_codeecolo_units)
    if split_lists.map(len).max() <= 1:
        return out

    n_before = len(out)
    out[column] = split_lists
    out = out.explode(column, ignore_index=False)
    out[column] = out[column].astype(str).str.strip()
    out = out[out[column].notna() & (out[column] != "")]
    out = out.reset_index(drop=True)

    if warn_if_expanded and len(out) > n_before:
        n_composite = int(split_lists.map(len).gt(1).sum())
        if n_composite:
            warnings.warn(
                f"CodeEcolo: {n_composite} ligne(s) composite(s) éclatée(s) "
                f"({n_before} -> {len(out)} lignes).",
                stacklevel=2,
            )
    return out
