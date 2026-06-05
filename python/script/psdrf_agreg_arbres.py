"""Agrégation par placette — miroir de psdrf_AgregArbres.R (TabPla)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Optional, Union

import pandas as pd

from .agreg_core import build_tab_pla, prepare_population_tables
from .annexes import default_results_by_plot
from .io_paths import OBJECTS_TABLES_BRUTES, RDATA_TABLES_ELAB_PLAC, tables_dir
from .io_storage import load_pickle, load_psdrf_tables_brutes, save_pickle
from .psdrf_dispositif import filter_tables_by_disp, get_last_cycle, parse_disp_nums

PathLike = Union[Path, str]

FILTER_BRUTES = list(OBJECTS_TABLES_BRUTES)


def tables_elab_plac_pickle_path(rep_psdrf: PathLike) -> Path:
    return tables_dir(rep_psdrf) / RDATA_TABLES_ELAB_PLAC.replace(".Rdata", ".pkl")


def save_psdrf_tables_elab_plac(
    rep_psdrf: PathLike,
    tab_pla: dict[str, pd.DataFrame],
    rep_sav: Optional[PathLike] = None,
) -> Path:
    out_dir = tables_dir(rep_sav or rep_psdrf)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / RDATA_TABLES_ELAB_PLAC.replace(".Rdata", ".pkl")
    payload = {"TabPla": tab_pla}
    save_pickle(path, payload)
    return path


def load_psdrf_tables_elab_plac(rep_psdrf: PathLike) -> dict[str, pd.DataFrame]:
    data = load_pickle(tables_elab_plac_pickle_path(rep_psdrf))
    tab = data.get("TabPla", {})
    return tab if isinstance(tab, dict) else {}


def psdrf_agreg_arbres(
    rep_psdrf: PathLike,
    results_by_plot_to_get: Optional[pd.DataFrame] = None,
    rep_sav: Optional[PathLike] = None,
    disp_list: Optional[Iterable[PathLike]] = None,
    last_cycle: Optional[int] = None,
) -> dict[str, pd.DataFrame]:
    """
    Agrège les résultats arboricoles à l'échelle placette (TabPla).
    """
    rep_psdrf = Path(rep_psdrf)
    rep_sav = Path(rep_sav or rep_psdrf)

    brutes = load_psdrf_tables_brutes(rep_psdrf)
    if disp_list is None:
        disp_list = sorted(brutes["Arbres"]["NumDisp"].dropna().unique().astype(int).tolist())
    disp_list = parse_disp_nums(disp_list)
    if last_cycle is None:
        last_cycle = get_last_cycle(brutes, disp_list)

    work = dict(brutes)
    filter_tables_by_disp(work, FILTER_BRUTES, disp_list, last_cycle)

    if results_by_plot_to_get is None:
        results_by_plot_to_get = default_results_by_plot()

    populations = prepare_population_tables(work, last_cycle)
    tab_pla = build_tab_pla(populations, results_by_plot_to_get)

    out_path = save_psdrf_tables_elab_plac(rep_sav, tab_pla)
    print(f"Agrégation placettes terminee -> {out_path} ({len(tab_pla)} tables)")
    return tab_pla
