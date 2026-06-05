"""Export des tables agrégées (TabPla / Tableaux) vers Excel."""

from __future__ import annotations

import os
import re
import tempfile
import textwrap
import warnings
from copy import copy
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional, Union

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils.dataframe import dataframe_to_rows

from python.template.carnet.bm_essreg_guard import (
    essreg_export_notice,
    is_bm_essreg_export_table,
    prepend_export_notice,
)

from .io_paths import PROJECT_ROOT
from .io_storage import codes_pickle_path, load_pickle
from .psdrf_agreg_arbres import load_psdrf_tables_elab_plac
from .psdrf_agreg_placettes import load_psdrf_tables_elab
from .psdrf_dispositif import (
    filter_tables_by_disp,
    get_last_cycle,
    parse_disp_nums,
)
from .agreg_plac_core import tableau_output_name
from .tables2xls_labels import (
    GROUPES,
    clean_names,
    get_labels,
    group_tables_for_summary,
    split_table_name,
    tables_selected_flat,
)

# Regroupements « par groupe » exportables (hors Disp / Pla seuls)
_EXPORT_GROUP_LEVELS: tuple[str, ...] = tuple(
    g for g in GROUPES if g not in ("Pla", "Disp")
)

PathLike = Union[Path, str]

# Limite Excel : 255 onglets par classeur
EXCEL_MAX_SHEETS = 255
DEFAULT_CHUNK_SHEETS = 200

_INVALID_SHEET_CHARS = re.compile(r"[\[\]\:\*\?\/\\]")

# Indicateurs dendrométriques (bloc après catégories, avant CV / Er / IC95)
_EXPORT_PRIMARY_METRICS: tuple[str, ...] = (
    "Nha",
    "Gha",
    "Vha",
    "VhaIFN",
    "AcctG",
    "AcctGper",
    "AcctV",
    "AcctVper",
)
_PRIMARY_METRIC_SET = frozenset(_EXPORT_PRIMARY_METRICS)

# Colonnes de précision / agrégation placettes (en fin de tableau)
_EXPORT_META_COLUMNS: frozenset[str] = frozenset(
    {
        "PoidsPlacettes",
        "NbrePlacettes",
        "PoidsPlacettes_Acct",
        "NbrePlacettes_Acct",
    }
)

_STAT_PREFIXES: tuple[str, ...] = ("CV_", "Er_", "IC95_inf_", "IC95_sup_")


def _is_stat_column(name: str) -> bool:
    return any(name.startswith(prefix) for prefix in _STAT_PREFIXES)


def reorder_columns_for_export(df: pd.DataFrame) -> pd.DataFrame:
    """
    Ordre à l'export Excel :
    1. Catégories et autres descripteurs (NumDisp, Cycle, Disp, Essence, Classe,
       BMPinf, VhaBMT, …) — ordre relatif initial ;
    2. Nha, Gha, Vha, VhaIFN, AcctG, AcctGper, AcctV, AcctVper ;
    3. CV_*, Er_*, IC95_* ;
    4. Poids / effectifs placettes.
    """
    primary = [c for c in _EXPORT_PRIMARY_METRICS if c in df.columns]
    if not primary and not any(_is_stat_column(c) for c in df.columns):
        return df

    descriptors: list[str] = []
    stats: list[str] = []
    meta: list[str] = []

    for col in df.columns:
        if col in _PRIMARY_METRIC_SET:
            continue
        if col in _EXPORT_META_COLUMNS:
            meta.append(col)
        elif _is_stat_column(col):
            stats.append(col)
        else:
            descriptors.append(col)

    ordered = descriptors + primary + stats + meta
    if ordered == list(df.columns):
        return df
    return df[ordered]


def _excel_sheet_name(raw: str, used: set[str]) -> str:
    """Nom d'onglet valide (<= 31 caractères), unique dans le classeur."""
    base = _INVALID_SHEET_CHARS.sub("_", str(raw)).strip() or "Sheet"
    base = base[:31]
    name = base
    n = 1
    while name in used:
        suffix = f"_{n}"
        name = f"{base[: 31 - len(suffix)]}{suffix}"
        n += 1
    used.add(name)
    return name


def _discover_regroups_in_tables(available: Iterable[str]) -> list[list[str]]:
    """Regroupements présents dans les noms psdrfDisp* (ex. ['Disp','Strate'])."""
    regroups: set[tuple[str, ...]] = set()
    for name in available:
        if not str(name).startswith("psdrfDisp"):
            continue
        _, grp, _ = split_table_name(str(name))
        if len(grp) >= 2:
            regroups.add(tuple(grp))
    return [list(r) for r in sorted(regroups)]


def _regroups_for_include_groups(
    include_groups: list[str],
    available: Iterable[str],
) -> list[list[str]]:
    """Construit les préfixes ['Disp', Strate], … à partir de --include-groups."""
    if len(include_groups) == 1 and include_groups[0].lower() == "all":
        return _discover_regroups_in_tables(available)

    regroups: list[list[str]] = []
    unknown: list[str] = []
    for g in include_groups:
        key = g.strip()
        if not key:
            continue
        if key not in _EXPORT_GROUP_LEVELS:
            unknown.append(key)
            continue
        regroups.append(["Disp", key])
    if unknown:
        print(
            "Groupes inconnus (ignorés): "
            + ", ".join(unknown)
            + f". Valeurs possibles: {', '.join(_EXPORT_GROUP_LEVELS)}, all"
        )
    return regroups


def expand_selection_with_groups(
    pla_names: list[str],
    include_groups: list[str],
    available: set[str] | Iterable[str],
) -> list[str]:
    """
    Étend une sélection psdrfPla* avec psdrfDisp* et psdrfDisp<Groupe>* correspondants.
    """
    avail = set(available)
    regroups = _regroups_for_include_groups(include_groups, avail)
    if not regroups:
        raise ValueError(
            "Aucun regroupement valide dans --include-groups. "
            f"Exemples: Strate Habitat all ({', '.join(_EXPORT_GROUP_LEVELS)})"
        )

    ordered: list[str] = []
    seen: set[str] = set()

    def add(name: str) -> None:
        if name in avail and name not in seen:
            seen.add(name)
            ordered.append(name)

    for pla in pla_names:
        if not pla.startswith("psdrfPla"):
            continue
        add(pla)
        add(tableau_output_name(["Disp"], pla))
        for reg in regroups:
            add(tableau_output_name(reg, pla))

    return ordered


def load_table_names_file(path: PathLike) -> list[str]:
    """Lit un nom de table par ligne (lignes vides et # commentaires ignorés)."""
    text = Path(path).read_text(encoding="utf-8")
    names: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        names.append(line)
    if not names:
        raise ValueError(f"Aucun nom de table dans {path}")
    return names


def filter_tables_by_names(
    tables: dict[str, pd.DataFrame],
    names: list[str],
    *,
    source: str,
) -> dict[str, pd.DataFrame]:
    """
    Ne conserve que les tables listées.
    Pour source='pla' : noms psdrfPla* attendus (correspondance exacte).
    Pour source='disp' : si la liste contient des psdrfPla*, conversion en psdrfDisp*.
    """
    source = source.lower().strip()
    if source == "pla":
        keys_wanted = names
    elif source == "disp":
        keys_wanted = [
            n if n.startswith("psdrfDisp") else n.replace("psdrfPla", "psdrfDisp", 1)
            for n in names
        ]
    else:
        raise ValueError("source doit être 'pla' ou 'disp'")

    out: dict[str, pd.DataFrame] = {}
    missing: list[str] = []
    for key in keys_wanted:
        if key in tables:
            out[key] = tables[key]
        else:
            missing.append(key)

    if missing:
        print(
            "Tables absentes du pickle (ignorees): "
            + ", ".join(missing[:15])
            + (f" ... (+{len(missing) - 15})" if len(missing) > 15 else "")
        )
    if not out:
        raise ValueError("Aucune des tables demandees n'est presente dans les donnees.")
    return out


def _filter_by_disp(
    df: pd.DataFrame, disp_list: Optional[list[int]]
) -> pd.DataFrame:
    if not disp_list or df.empty or "NumDisp" not in df.columns:
        return df
    nums = set(parse_disp_nums(disp_list))
    out = df.copy()
    out["NumDisp"] = pd.to_numeric(out["NumDisp"], errors="coerce")
    return out[out["NumDisp"].isin(nums)]


def export_tables_dict_to_excel(
    tables: dict[str, pd.DataFrame],
    out_path: Path,
    *,
    disp_list: Optional[Iterable[int]] = None,
    max_sheets_per_file: int = DEFAULT_CHUNK_SHEETS,
    sheet_prefix: str = "",
) -> list[Path]:
    """
    Écrit un dictionnaire de tables dans un ou plusieurs fichiers Excel.
    Retourne la liste des fichiers créés.
    """
    if max_sheets_per_file < 1 or max_sheets_per_file > EXCEL_MAX_SHEETS:
        raise ValueError(
            f"max_sheets_per_file doit être entre 1 et {EXCEL_MAX_SHEETS}"
        )

    disp_nums = list(parse_disp_nums(disp_list)) if disp_list is not None else None
    items = sorted(tables.items(), key=lambda x: x[0])
    if not items:
        raise ValueError("Aucune table à exporter.")

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    stem = out_path.stem
    suffix = out_path.suffix or ".xlsx"

    written: list[Path] = []
    chunk_idx = 1
    start = 0

    while start < len(items):
        chunk = items[start : start + max_sheets_per_file]
        if len(items) <= max_sheets_per_file:
            path = out_path
        else:
            path = out_path.parent / f"{stem}_part{chunk_idx:03d}{suffix}"

        used_names: set[str] = set()
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            for table_name, df in chunk:
                if not isinstance(df, pd.DataFrame):
                    continue
                sheet = _excel_sheet_name(f"{sheet_prefix}{table_name}", used_names)
                out_df = _filter_by_disp(df, disp_nums)
                if is_bm_essreg_export_table(table_name):
                    warnings.warn(
                        f"Export {table_name} : {essreg_export_notice()}",
                        UserWarning,
                        stacklevel=2,
                    )
                    out_df = prepend_export_notice(out_df)
                out_df = reorder_columns_for_export(out_df)
                out_df.to_excel(writer, sheet_name=sheet, index=False)

        print(f"Export Excel -> {path} ({len(chunk)} onglets)")
        written.append(path)
        start += max_sheets_per_file
        chunk_idx += 1

    return written


def _load_tables(
    rep_psdrf: Path, source: str
) -> tuple[dict[str, pd.DataFrame], str]:
    source = source.lower().strip()
    if source == "pla":
        return load_psdrf_tables_elab_plac(rep_psdrf), "TabPla"
    if source == "disp":
        return load_psdrf_tables_elab(rep_psdrf), "Tableaux"
    raise ValueError("source doit être 'pla' ou 'disp' (ou utiliser export_both).")


def psdrf_tables2xls(
    rep_psdrf: PathLike,
    out_path: Optional[PathLike] = None,
    *,
    source: str = "disp",
    disp_list: Optional[Iterable[int]] = None,
    table_names: Optional[list[str]] = None,
    max_sheets_per_file: int = DEFAULT_CHUNK_SHEETS,
) -> list[Path]:
    """
    Exporte les tables agrégées vers Excel.

    source:
      - 'disp' : psdrfTablesElaborees.pkl (Tableaux, psdrfDisp*)
      - 'pla'  : psdrfTablesElaboreesPlac.pkl (TabPla, psdrfPla*)
    """
    rep = Path(rep_psdrf)
    tables, label = _load_tables(rep, source)

    if not tables:
        raise FileNotFoundError(
            f"Aucune table {label} dans {rep / 'tables'}. "
            f"Lancer run_agreg_arbres (pla) ou run_agreg_placettes (disp)."
        )

    if table_names is not None:
        tables = filter_tables_by_names(tables, table_names, source=source)
        print(f"Export filtre: {len(tables)} table(s) selectionnee(s)")

    if out_path is None:
        fname = "Tableaux_agreges.xlsx" if source == "disp" else "TabPla_agreges.xlsx"
        out_path = rep / "tables" / fname
    else:
        out_path = Path(out_path)

    return export_tables_dict_to_excel(
        tables,
        out_path,
        disp_list=disp_list,
        max_sheets_per_file=max_sheets_per_file,
    )


def psdrf_tables2xls_both(
    rep_psdrf: PathLike,
    out_dir: Optional[PathLike] = None,
    *,
    disp_list: Optional[Iterable[int]] = None,
    table_names: Optional[list[str]] = None,
    max_sheets_per_file: int = DEFAULT_CHUNK_SHEETS,
) -> list[Path]:
    """Exporte TabPla et Tableaux dans deux fichiers Excel."""
    rep = Path(rep_psdrf)
    out_dir = Path(out_dir or (rep / "tables"))
    paths: list[Path] = []
    paths.extend(
        psdrf_tables2xls(
            rep,
            out_dir / "TabPla_agreges.xlsx",
            source="pla",
            disp_list=disp_list,
            table_names=table_names,
            max_sheets_per_file=max_sheets_per_file,
        )
    )
    paths.extend(
        psdrf_tables2xls(
            rep,
            out_dir / "Tableaux_agreges.xlsx",
            source="disp",
            disp_list=disp_list,
            table_names=table_names,
            max_sheets_per_file=max_sheets_per_file,
        )
    )
    return paths


def _load_filtered_results_tables(
    rep_psdrf: Path,
    disp_list: Iterable[int],
    last_cycle: Optional[int] = None,
) -> dict[str, pd.DataFrame]:
    """Charge TabPla + Tableaux et applique filter_by_disp (miroir psdrf_Tables2Xls.R)."""
    tab_pla = load_psdrf_tables_elab_plac(rep_psdrf)
    tableaux = load_psdrf_tables_elab(rep_psdrf)
    if not tab_pla and not tableaux:
        raise FileNotFoundError(
            f"Aucune table agrégée dans {rep_psdrf / 'tables'}. "
            "Lancer run_agreg_arbres puis run_agreg_placettes."
        )

    nums = parse_disp_nums(disp_list)
    if last_cycle is None:
        from .io_storage import load_psdrf_donnees_brutes

        brutes = load_psdrf_donnees_brutes(rep_psdrf)
        last_cycle = get_last_cycle(brutes, nums)

    payload = {"TabPla": dict(tab_pla), "Tableaux": dict(tableaux)}
    filter_tables_by_disp(payload, ("TabPla", "Tableaux"), nums, last_cycle)
    return {**payload["Tableaux"], **payload["TabPla"]}


def _disp_display_names(rep_psdrf: Path, disp_nums: list[int]) -> dict[int, str]:
    codes_path = codes_pickle_path(rep_psdrf)
    if not codes_path.is_file():
        return {n: str(n) for n in disp_nums}
    codes = load_pickle(codes_path)
    dispositifs = codes.get("Dispositifs")
    if not isinstance(dispositifs, pd.DataFrame) or "NumDisp" not in dispositifs.columns:
        return {n: str(n) for n in disp_nums}
    out: dict[int, str] = {}
    for n in disp_nums:
        rows = dispositifs.loc[dispositifs["NumDisp"] == n, "Nom"]
        nom = str(rows.iloc[0]) if len(rows) else str(n)
        out[n] = clean_names(nom)
    return out


def _excel_styles() -> tuple:
    thin = Side(style="thin", color="000000")
    border = Border(top=thin, bottom=thin, left=thin, right=thin)
    style_title = {
        "font": Font(name="Arial", bold=True, color="000000"),
        "fill": PatternFill("solid", fgColor="D9D9D9"),
        "alignment": Alignment(horizontal="center", vertical="center", wrap_text=False),
        "border": border,
    }
    style_header = {
        "font": Font(name="Arial", bold=True),
        "fill": PatternFill("solid", fgColor="66CDAA"),
        "alignment": Alignment(horizontal="center", vertical="center", wrap_text=True),
        "border": border,
    }
    style_body = {
        "font": Font(name="Arial"),
        "alignment": Alignment(horizontal="center", vertical="center", wrap_text=True),
        "border": border,
    }
    style_subtitle = {
        "font": Font(name="Arial", bold=True, color="27408B"),
        "alignment": Alignment(horizontal="center", vertical="center", wrap_text=False),
    }
    return style_title, style_header, style_body, style_subtitle


def _apply_style(cell, style_dict) -> None:
    for key, val in style_dict.items():
        setattr(cell, key, copy(val) if hasattr(val, "copy") else val)


def _create_summary_sheet(
    wb: Workbook,
    tables_selected: dict[str, list[str]],
    summary_rows: pd.DataFrame,
) -> None:
    """Feuille Sommaire — miroir create_summary() en R."""
    style_title, style_header, style_body, style_subtitle = _excel_styles()
    ws = wb.create_sheet("Sommaire", 0)
    ws["B1"] = "Sommaire des agrégations contenues dans le classeur"
    _apply_style(ws["B1"], style_title)

    count = 6
    row_subtitle: list[int] = []
    row_header: list[int] = []
    row_body: list[int] = []

    for section_name, table_names in tables_selected.items():
        if not table_names:
            continue
        ws.cell(row=count, column=2, value=section_name)
        row_subtitle.append(count)

        sub = summary_rows[summary_rows["table"].isin(table_names)].copy()
        headers = ["table", "labels", "feuille"]
        for col_idx, col_name in enumerate(headers, start=1):
            ws.cell(row=count + 1, column=col_idx, value=col_name)
        row_header.append(count + 1)

        for r_off, row in enumerate(sub.itertuples(index=False), start=count + 2):
            for col_idx, val in enumerate(row, start=1):
                ws.cell(row=r_off, column=col_idx, value=val)
            row_body.append(r_off)

        count = count + 1 + len(table_names) + 2

    for r in row_header:
        for c in range(1, 4):
            _apply_style(ws.cell(row=r, column=c), style_header)
    for r in row_body:
        for c in range(1, 4):
            _apply_style(ws.cell(row=r, column=c), style_body)
        ws.row_dimensions[r].height = 90
    for r in row_subtitle:
        _apply_style(ws.cell(row=r, column=2), style_subtitle)

    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 60
    ws.column_dimensions["C"].width = 20


def _save_workbook(wb: Workbook, out_path: Path) -> Path:
    """
    Enregistre le classeur (écriture temporaire puis remplacement atomique).

    Si le fichier cible est verrouillé (souvent : ouvert dans Excel sur un partage
    réseau), enregistre sous un nom horodaté dans le même dossier.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fd, tmp_name = tempfile.mkstemp(suffix=".xlsx", dir=out_path.parent)
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        wb.save(tmp_path)
    except OSError as exc:
        tmp_path.unlink(missing_ok=True)
        raise PermissionError(
            f"Impossible d'écrire dans {out_path.parent} : {exc}. "
            "Vérifiez les droits sur le partage ou utilisez --out vers un dossier local."
        ) from exc

    try:
        os.replace(tmp_path, out_path)
        return out_path
    except PermissionError:
        fallback = out_path.with_stem(
            f"{out_path.stem}_{datetime.now():%Y%m%d_%H%M%S}"
        )
        try:
            os.replace(tmp_path, fallback)
        except PermissionError as exc:
            tmp_path.unlink(missing_ok=True)
            raise PermissionError(
                f"Impossible d'écraser {out_path} (fichier probablement ouvert dans Excel "
                f"ou verrouillé sur le réseau). Fermez le classeur puis relancez, ou "
                f"indiquez --out vers un autre emplacement. Détail : {exc}"
            ) from exc
        warnings.warn(
            f"Le fichier {out_path.name} est verrouillé ; export enregistré sous "
            f"{fallback.name}. Fermez l'ancien classeur dans Excel avant de le remplacer.",
            UserWarning,
            stacklevel=2,
        )
        return fallback


def _write_data_sheet(
    wb: Workbook,
    sheet_name: str,
    table_name: str,
    df: pd.DataFrame,
) -> None:
    ws = wb.create_sheet(sheet_name)
    ws.cell(row=1, column=1, value=table_name)
    for r_idx, row in enumerate(
        dataframe_to_rows(df, index=False, header=True), start=3
    ):
        for c_idx, value in enumerate(row, start=1):
            ws.cell(row=r_idx, column=c_idx, value=value)


def export_results_workbook_r(
    results_tables: dict[str, pd.DataFrame],
    tables_selected: dict[str, list[str]],
    labels_by_table: dict[str, str],
    out_path: Path,
    *,
    disp_nums: Optional[list[int]] = None,
) -> Path:
    """
    Classeur Excel type psdrf_Tables2Xls.R : Sommaire + Feuil1..n.
    """
    flat = tables_selected_flat(tables_selected)
    if not flat:
        raise ValueError("Aucune table sélectionnée pour l'export.")
    if len(flat) > EXCEL_MAX_SHEETS - 1:
        raise ValueError(
            f"{len(flat)} tables demandées ; Excel autorise au plus "
            f"{EXCEL_MAX_SHEETS - 1} feuilles de données (+ Sommaire). "
            "Réduire la sélection (--tables-file)."
        )

    summary_df = pd.DataFrame(
        {
            "table": flat,
            "labels": [
                textwrap.fill(labels_by_table[t], width=100)
                for t in flat
            ],
            "feuille": [f"Feuil{i}" for i in range(1, len(flat) + 1)],
        }
    )

    wb = Workbook()
    wb.remove(wb.active)
    _create_summary_sheet(wb, tables_selected, summary_df)

    disp_nums = parse_disp_nums(disp_nums) if disp_nums else None
    for i, table_name in enumerate(flat, start=1):
        df = results_tables.get(table_name)
        if df is None:
            raise KeyError(f"Table absente : {table_name}")
        out_df = _filter_by_disp(df, disp_nums)
        if is_bm_essreg_export_table(table_name):
            warnings.warn(
                f"Export {table_name} : {essreg_export_notice()}",
                UserWarning,
                stacklevel=2,
            )
            out_df = prepend_export_notice(out_df)
        out_df = reorder_columns_for_export(out_df)
        _write_data_sheet(wb, f"Feuil{i}", table_name, out_df)

    saved = _save_workbook(wb, Path(out_path))
    print(f"Export Excel (style R) -> {saved} ({len(flat)} feuilles)")
    return saved


def psdrf_tables2xls_r(
    rep_psdrf: PathLike,
    out_path: Optional[PathLike] = None,
    *,
    disp_list: Optional[Iterable[int]] = None,
    table_names: Optional[list[str]] = None,
    all_nonempty: bool = False,
    include_groups: Optional[list[str]] = None,
    combine_dispositifs: bool = True,
) -> list[Path]:
    """
    Export livrable « tableur de résultats » (équivalent psdrf_Tables2Xls.R).

    - Fusionne TabPla (placettes) et Tableaux (totaux / groupes).
    - Sommaire par population + feuilles Feuil1, Feuil2, …
    - Par défaut : tables listées dans data/reference_r/tabpla_names_r_selection.txt
      (+ équivalents psdrfDisp*).
    - include_groups : ex. Strate, Habitat, ou all pour les agrégations par groupe.
    - all_nonempty=True : tout exporter (ignore include_groups).
    """
    rep = Path(rep_psdrf)
    results = _load_filtered_results_tables(rep, disp_list or _infer_disp_from_tables(rep))

    by_pla = {k: v for k, v in results.items() if k.startswith("psdrfPla")}
    by_disp = {k: v for k, v in results.items() if k.startswith("psdrfDisp")}
    table_list, labels, results_nonempty = get_labels(by_pla, by_disp)
    label_by_table = dict(zip(table_list, labels))

    avail_keys = set(results_nonempty.keys())

    if all_nonempty:
        selected_names = table_list
    elif table_names is not None:
        pla_from_file = [n for n in table_names if n.startswith("psdrfPla")]
        if include_groups and pla_from_file:
            selected_names = expand_selection_with_groups(
                pla_from_file, include_groups, avail_keys
            )
            extra = [n for n in table_names if not n.startswith("psdrfPla")]
            for n in extra:
                if n in avail_keys and n not in selected_names:
                    selected_names.append(n)
        else:
            expanded: list[str] = []
            for n in table_names:
                expanded.append(n)
                if n.startswith("psdrfPla"):
                    d = n.replace("psdrfPla", "psdrfDisp", 1)
                    if d not in expanded:
                        expanded.append(d)
            selected_names = [n for n in expanded if n in avail_keys]
        missing = set(table_names) - set(selected_names)
        if missing:
            print(
                "Tables absentes ou vides (ignorees): "
                + ", ".join(sorted(missing)[:15])
                + (
                    f" ... (+{len(missing) - 15})"
                    if len(missing) > 15
                    else ""
                )
            )
    else:
        default_file = (
            PROJECT_ROOT / "data" / "reference_r" / "tabpla_names_r_selection.txt"
        )
        pla_names = load_table_names_file(default_file)
        if include_groups:
            selected_names = expand_selection_with_groups(
                pla_names, include_groups, avail_keys
            )
            print(
                f"Sélection étendue (--include-groups {', '.join(include_groups)}): "
                f"{len(selected_names)} tables"
            )
        else:
            disp_names = [
                n if n.startswith("psdrfDisp") else n.replace("psdrfPla", "psdrfDisp", 1)
                for n in pla_names
            ]
            selected_names = [
                n
                for n in pla_names + disp_names
                if n in avail_keys
            ]

    if not selected_names:
        raise ValueError("Aucune table à exporter après filtrage.")

    selected_set = set(selected_names)
    sel_tables = [n for n in table_list if n in selected_set]
    sel_labels = [label_by_table[n] for n in sel_tables]
    grouped = group_tables_for_summary(sel_tables, sel_labels)
    grouped = {
        title: [n for n in names if n in selected_set]
        for title, names in grouped.items()
        if any(n in selected_set for n in names)
    }

    nums = parse_disp_nums(disp_list) if disp_list else _infer_disp_from_tables(rep)
    names = _disp_display_names(rep, nums)

    written: list[Path] = []
    targets: list[tuple[list[int], Path, str]]

    if combine_dispositifs or len(nums) <= 1:
        if out_path is None:
            if len(nums) == 1:
                n = nums[0]
                fname = f"{names.get(n, n)}_tables.xlsx"
                out_dir = rep / "excel_results"
            else:
                fname = "Resultats_BasePSDRF_tables.xlsx"
                out_dir = rep / "excel_results"
            out_p = out_dir / fname
        else:
            out_p = Path(out_path)
        targets = [(nums, out_p, "combined")]
    else:
        targets = []
        for n in nums:
            if out_path is None:
                out_p = rep / "excel_results" / f"{names.get(n, n)}_tables.xlsx"
            else:
                out_p = Path(out_path).parent / f"{names.get(n, n)}_tables.xlsx"
            targets.append(([n], out_p, str(n)))

    for disp_nums, path, _ in targets:
        written.append(
            export_results_workbook_r(
                results_nonempty,
                grouped,
                label_by_table,
                path,
                disp_nums=disp_nums,
            )
        )
    return written


def _infer_disp_from_tables(rep_psdrf: Path) -> list[int]:
    nums: set[int] = set()
    for loader in (load_psdrf_tables_elab, load_psdrf_tables_elab_plac):
        for df in loader(rep_psdrf).values():
            if isinstance(df, pd.DataFrame) and "NumDisp" in df.columns:
                nums.update(
                    int(x)
                    for x in pd.to_numeric(df["NumDisp"], errors="coerce").dropna()
                )
    if not nums:
        raise ValueError(
            f"Impossible d'inférer NumDisp depuis {rep_psdrf / 'tables'}"
        )
    return sorted(nums)
