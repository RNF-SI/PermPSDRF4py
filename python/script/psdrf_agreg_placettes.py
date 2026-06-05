"""Agrégation par ensemble / groupe — miroir de psdrf_AgregPlacettes.R (Tableaux)."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Union

import pandas as pd
import warnings

from .agreg_plac_core import agreg_moy_sd_er, build_tableaux
from .io_paths import RDATA_TABLES_ELAB, tables_dir
from .io_storage import load_psdrf_codes, load_psdrf_donnees_brutes, load_pickle, save_pickle
from .psdrf_agreg_arbres import load_psdrf_tables_elab_plac
from .psdrf_dispositif import filter_tables_by_disp, get_last_cycle, parse_disp_nums

PathLike = Union[Path, str]


DEFAULT_GROUP_COLUMNS = ["Strate", "Habitat", "Groupe", "Groupe1", "Groupe2", "Gestion"]


def _non_empty_values(row: pd.Series) -> list[str]:
    vals: list[str] = []
    for v in row.tolist():
        if pd.isna(v):
            continue
        s = str(v).strip()
        if s:
            vals.append(s)
    return vals


def _normalize_results_by_group(
    results_by_group_to_get: Optional[pd.DataFrame],
    placettes: pd.DataFrame,
    preferred_group_to_keep: Optional[str] = None,
) -> pd.DataFrame:
    """
    Construit une liste de regroupements simple (sans croisement) :
    - toujours ['Disp'] (global)
    - puis ['Disp', <variable>] pour chaque variable demandée/disponible.
    """
    available = set(placettes.columns.tolist())
    rows: list[list[str]] = [["Disp"]]
    missing: set[str] = set()

    if results_by_group_to_get is None:
        requested = DEFAULT_GROUP_COLUMNS
    else:
        requested = []
        for _, row in results_by_group_to_get.iterrows():
            vals = _non_empty_values(row)
            if not vals:
                continue
            without_disp = [v for v in vals if v != "Disp"]
            if len(without_disp) > 1:
                preferred = (preferred_group_to_keep or "").strip()
                kept = preferred if preferred and preferred in without_disp else without_disp[0]
                if preferred and preferred not in without_disp:
                    warnings.warn(
                        f"--keep-group={preferred!r} ignoré pour cette ligne (absent de {without_disp}). "
                        f"Conservé={kept!r}.",
                        stacklevel=2,
                    )
                warnings.warn(
                    "Regroupement multiple détecté (croisement non supporté, parité carnet R). "
                    f"Demandé={without_disp} -> conservé={kept}.",
                    stacklevel=2,
                )
            if without_disp:
                requested.append(kept if len(without_disp) > 1 else without_disp[0])
            elif "Disp" in vals:
                requested.append("Disp")

    seen_requested: set[str] = set()
    for col in requested:
        if col in seen_requested:
            continue
        seen_requested.add(col)
        if col == "Disp":
            continue
        if col not in available:
            missing.add(col)
            continue
        rows.append(["Disp", col])

    if missing:
        warnings.warn(
            "Colonnes de regroupement absentes de Placettes, ignorées : "
            + ", ".join(sorted(missing)),
            stacklevel=2,
        )

    max_len = max(len(r) for r in rows)
    cols = [f"V{i}" for i in range(1, max_len + 1)]
    out = pd.DataFrame([{cols[i]: r[i] if i < len(r) else "" for i in range(max_len)} for r in rows])
    return out


def tables_elab_pickle_path(rep_psdrf: PathLike) -> Path:
    return tables_dir(rep_psdrf) / RDATA_TABLES_ELAB.replace(".Rdata", ".pkl")


def save_psdrf_tables_elab(
    rep_psdrf: PathLike,
    tableaux: dict[str, pd.DataFrame],
    rep_sav: Optional[PathLike] = None,
) -> Path:
    out_dir = tables_dir(rep_sav or rep_psdrf)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / RDATA_TABLES_ELAB.replace(".Rdata", ".pkl")
    save_pickle(path, {"Tableaux": tableaux})
    return path


def load_psdrf_tables_elab(rep_psdrf: PathLike) -> dict[str, pd.DataFrame]:
    data = load_pickle(tables_elab_pickle_path(rep_psdrf))
    tab = data.get("Tableaux", {})
    return tab if isinstance(tab, dict) else {}


def psdrf_agreg_moy_sd_er(
    data_table: pd.DataFrame,
    regroup: str | list[str],
    donnees: str = "Dendro",
    table_ponderation: pd.DataFrame | None = None,
    plot_table: pd.DataFrame | None = None,
) -> pd.DataFrame:
    if plot_table is None or table_ponderation is None:
        raise ValueError("plot_table et table_ponderation requis")
    return agreg_moy_sd_er(
        data_table, regroup, donnees, table_ponderation, plot_table
    )


def psdrf_agreg_placettes(
    rep_psdrf: PathLike,
    results_by_group_to_get: Optional[pd.DataFrame] = None,
    rep_sav: Optional[PathLike] = None,
    disp_list: Optional[Iterable[PathLike]] = None,
    last_cycle: Optional[int] = None,
    keep_group: Optional[str] = None,
) -> dict[str, pd.DataFrame]:
    rep_psdrf = Path(rep_psdrf)
    rep_sav = Path(rep_sav or rep_psdrf)

    brutes = load_psdrf_donnees_brutes(rep_psdrf)
    codes = load_psdrf_codes(rep_psdrf)
    placettes = brutes.get("Placettes", pd.DataFrame())
    dispositifs = codes.get("Dispositifs", pd.DataFrame())

    tab_pla = load_psdrf_tables_elab_plac(rep_sav)
    if not tab_pla:
        raise FileNotFoundError(
            f"TabPla absent : lancer psdrf_agreg_arbres sur {rep_sav}"
        )

    if disp_list is None:
        disp_list = sorted(
            placettes["NumDisp"].dropna().unique().astype(int).tolist()
        )
    disp_list = parse_disp_nums(disp_list)
    if last_cycle is None:
        last_cycle = get_last_cycle({"TabPla": tab_pla, "Placettes": placettes}, disp_list)

    work_pla = {"TabPla": tab_pla}
    filter_tables_by_disp(work_pla, ["TabPla"], disp_list, last_cycle)
    tab_pla = work_pla["TabPla"]

    work_plac = {"Placettes": placettes}
    filter_tables_by_disp(work_plac, ["Placettes"], disp_list, last_cycle)
    placettes = work_plac["Placettes"]

    results_by_group_to_get = _normalize_results_by_group(
        results_by_group_to_get, placettes, preferred_group_to_keep=keep_group
    )

    tableaux = build_tableaux(
        tab_pla,
        placettes,
        results_by_group_to_get,
        last_cycle,
        dispositifs=dispositifs,
    )

    out_path = save_psdrf_tables_elab(rep_sav, tableaux)
    print(f"Agrégation ensembles terminee -> {out_path} ({len(tableaux)} tables)")
    return tableaux
