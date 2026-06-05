"""Utilitaires communs — analyses par regroupement de placettes (carnet)."""

from __future__ import annotations

import warnings

import pandas as pd


def latex_group_data_insufficient_notice() -> str:
    """Bloc LaTeX affiché quand les tables élaborées ne portent pas la colonne de groupe."""
    return (
        "\\begin{center}\\textit{Jeux de données insuffisants pour réaliser les calculs.}"
        "\\end{center}\n\n"
    )


def subset_group_tables(
    tableaux: dict,
    group_col: str,
    group_val: str,
    base_names: list[str],
) -> tuple[dict[str, pd.DataFrame], bool]:
    """
    Sous-ensemble des tables psdrfDisp* pour un regroupement (Strate, Groupe, …).

    Retourne (tables, données_insuffisantes).
    données_insuffisantes vaut True si au moins une table non vide n'a pas la colonne
    de regroupement (repli sur les valeurs globales du dispositif).
    """
    out: dict[str, pd.DataFrame] = {}
    insufficient = False
    for base in base_names:
        name = base.replace("psdrfDisp", f"psdrfDisp{group_col}")
        df = tableaux.get(name, pd.DataFrame())
        if not isinstance(df, pd.DataFrame) or df.empty:
            out[base] = pd.DataFrame()
            continue
        if group_col in df.columns:
            out[base] = df[df[group_col].astype(str) == str(group_val)].copy()
        else:
            insufficient = True
            out[base] = df.copy()
    if insufficient:
        warnings.warn(
            f"Carnet: jeux de données insuffisants pour le regroupement "
            f"« {group_col} = {group_val} » (colonne absente des tables élaborées).",
            stacklevel=2,
        )
    return out, insufficient
