"""Libellés et découpage des noms de tables — miroir psdrf_Tables2Xls.R (get_labels, split_table_name)."""

from __future__ import annotations

import re
import textwrap
from typing import Iterable

import pandas as pd

GROUPES = (
    "Pla",
    "Disp",
    "Strate",
    "Habitat",
    "Station",
    "Typologie",
    "Groupe",
    "Groupe1",
    "Groupe2",
    "Gestion",
    "Date_Intervention",
)

POPULATIONS = (
    "Tot",
    "Fpied",
    "Rege",
    "Taillis",
    "Den",
    "Per",
    "Codes",
    "BM",
    "BMS",
    "BMP",
    "Exploit",
    "PFutaie",
)

NOMENCLATURE: list[tuple[str, str]] = [
    ("", "sans caractéristiques"),
    ("Essence", "par essences"),
    ("EssReg", "par regroupements d'essences"),
    ("EssRegPar", "par regroupements d'essences particulières"),
    ("Cat", "par catégories de bois"),
    ("Classe", "par classes de diamètre"),
    ("StadeD", "par stades de pourriture"),
    ("StadeE", "par stades d'écorce"),
    ("Type", "par types de bois mort sur pied"),
    ("Coupe", "par statut 'Exploité/Disparu ou Passage à la futaie/Apparu'"),
    ("CodeEcolo", "par dendomicrohabitats"),
    ("CodeSanit", "par état sanitaire"),
    ("Tot", "toutes tiges confondues"),
    ("Fpied", "des tiges de franc-pied"),
    ("Den", "de précomptables de franc-pied"),
    ("Per", "de perches de franc-pied"),
    ("Exploit", "d'arbres exploités"),
    ("Taillis", "de taillis"),
    ("Rege", "de régénération"),
    ("Codes", "nombre de microhabitats"),
    ("BM", "de bois mort total"),
    ("BMS", "de bois mort au sol"),
    ("BMP", "de bois mort sur pied"),
    ("Pla", "par placettes"),
    ("Disp", "par dispositifs"),
    ("Strate", "par strates"),
    ("Habitat", "par habitats"),
    ("Station", "par stations"),
    ("Typologie", "par typologies"),
    ("Groupe", "par groupes"),
    ("Groupe1", "par groupes 1"),
    ("Groupe2", "par groupes 2"),
    ("Gestion", "par statuts de gestion"),
    ("Date_Intervention", "par dates de dernière intervention"),
]

_PATTERN_TO_PRINT = dict(NOMENCLATURE)

# Catégories du sommaire R (ordre des sections)
SUMMARY_CATEGORIES: list[tuple[str, str | None]] = [
    ("Toutes tiges confondues", "toutes tiges confondues"),
    ("Tiges de franc-pied", "tiges de franc-pied"),
    ("Précomptables de franc-pied", "précomptables"),
    ("Perches de franc-pied", "perches"),
    ("Taillis", "taillis"),
    ("Régénération", "régénération"),
    ("Bois mort total", "bois mort total"),
    ("Bois mort au sol", "bois mort au sol"),
    ("Bois mort sur pied", "bois mort sur pied"),
    ("Résultats par placettes", None),
]

_PLOT_LABEL = "Résultats par placettes"

_NAME_NORMALIZE = (
    ("EssReg", "Essreg"),
    ("StadeD", "Staded"),
    ("StadeE", "Stadee"),
    ("CodeEcolo", "Codeecolo"),
    ("PFutaie", "Pfutaie"),
    ("BMS", "Bms"),
    ("BMP", "Bmp"),
    ("BM", "Bm"),
)

_NAME_DENORMALIZE_GROUP = (
    ("Bms", "BMS"),
    ("Bmp", "BMP"),
    ("Bm", "BM"),
    ("Pfutaie", "PFutaie"),
)

_NAME_DENORMALIZE_CARACT = (
    ("Essreg", "EssReg"),
    ("Staded", "StadeD"),
    ("Stadee", "StadeE"),
    ("Codeecolo", "CodeEcolo"),
)

_CAMEL_SPLIT = re.compile(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def clean_names(string: str) -> str:
    """Miroir annexes.R::clean_names."""
    repl = {
        " ": "_",
        "'": "",
        ",": "_",
        "ê": "e",
        "â": "a",
        "é": "e",
        "è": "e",
        "û": "u",
        "î": "i",
        "ô": "o",
    }
    out = string
    for old, new in repl.items():
        out = out.replace(old, new)
    return out


def _split_camel_words(token: str) -> list[str]:
    spaced = _CAMEL_SPLIT.sub(" ", token)
    return [w for w in spaced.split() if w]


def split_table_name(
    name: str,
    pop_vect: Iterable[str] = POPULATIONS,
    group_vect: Iterable[str] = GROUPES,
) -> tuple[list[str], list[str], list[str]]:
    """Découpe un nom psdrf* en population, groupe d'agrégation, caractéristiques."""
    name_str = name.replace("psdrf", "", 1)
    for src, dst in _NAME_NORMALIZE:
        name_str = name_str.replace(src, dst)

    parts = name_str.split("_")
    group_token = parts[0] if parts else ""
    caract_tokens: list[str] = []
    if len(parts) > 1:
        caract_tokens = _split_camel_words(parts[1])

    group_str = group_token
    for src, dst in _NAME_DENORMALIZE_GROUP:
        group_str = group_str.replace(src, dst)

    caract_str: list[str] = []
    for tok in caract_tokens:
        t = tok
        for src, dst in _NAME_DENORMALIZE_CARACT:
            t = t.replace(src, dst)
        if t:
            caract_str.append(t)

    group_words = _split_camel_words(group_str)
    pop_str = [p for p in pop_vect if p in group_words]
    group_out = [g for g in group_vect if g in group_words]
    return pop_str, group_out, caract_str


def wrap_string(string_list: list[str]) -> str:
    if len(string_list) > 1:
        return (
            ", ".join(string_list[:-1])
            + " et "
            + string_list[-1]
        )
    return string_list[0] if string_list else ""


def _print_labels(patterns: list[str]) -> list[str]:
    out: list[str] = []
    for pat in patterns:
        if pat in _PATTERN_TO_PRINT:
            out.append(_PATTERN_TO_PRINT[pat])
        elif pat:
            out.append(pat)
    return out


def build_result_label(name: str) -> str:
    pop_str, group_str, caract_str = split_table_name(name)
    caract = wrap_string(_print_labels(caract_str))
    pop = wrap_string(_print_labels(pop_str))
    group = wrap_string(_print_labels(group_str))
    return (
        f"Résultats {group} des données {pop} agrégées {caract}"
    )


def get_labels(
    results_by_plots: dict[str, pd.DataFrame],
    results_by_groups: dict[str, pd.DataFrame],
) -> tuple[list[str], list[str], dict[str, pd.DataFrame]]:
    """
    Retourne (noms_tables, libellés, dictionnaire fusionné non vide).
    Seules les tables avec au moins une ligne sont retenues (comme en R).
    """
    results_tables: dict[str, pd.DataFrame] = {
        **results_by_groups,
        **results_by_plots,
    }
    tables: list[str] = []
    labels: list[str] = []

    for name, df in results_tables.items():
        if not isinstance(df, pd.DataFrame) or df.empty:
            continue
        tables.append(name)
        labels.append(build_result_label(name))

    # largeur 100 comme str_wrap(labels, width = 100) en R
    labels = [
        "\n".join(textwrap.wrap(lbl, width=100, break_long_words=False))
        for lbl in labels
    ]
    kept = {k: results_tables[k] for k in tables}
    return tables, labels, kept


def group_tables_for_summary(
    tables: list[str],
    labels: list[str],
) -> dict[str, list[str]]:
    """
    Regroupe les noms de tables par section du sommaire (logique des checkbox R).
    """
    label_by_table = dict(zip(tables, labels))
    grouped: dict[str, list[str]] = {}

    for section_title, needle in SUMMARY_CATEGORIES:
        selected: list[str] = []
        for name, lbl in label_by_table.items():
            low = lbl.lower()
            if needle is None:
                if _PLOT_LABEL.lower() in low:
                    selected.append(name)
            elif needle in low and _PLOT_LABEL.lower() not in low:
                if section_title == "Tiges de franc-pied":
                    if "précomptables" in low or "perches" in low:
                        continue
                selected.append(name)
        if selected:
            grouped[section_title] = selected

    return grouped


def tables_selected_flat(grouped: dict[str, list[str]]) -> list[str]:
    out: list[str] = []
    for names in grouped.values():
        out.extend(names)
    return out
