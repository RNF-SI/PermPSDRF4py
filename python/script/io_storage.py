"""Sauvegarde / chargement des archives (équivalent .Rdata)."""

from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any

import pandas as pd

from .io_paths import (
    OBJECTS_CODES,
    OBJECTS_DONNEES_BRUTES,
    RDATA_CODES,
    RDATA_DONNEES_BRUTES,
    RDATA_TABLES_BRUTES,
)


def save_pickle(path: Path | str, data: dict[str, Any]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fh:
        pickle.dump(data, fh, protocol=pickle.HIGHEST_PROTOCOL)
    return path


def load_pickle(path: Path | str) -> dict[str, Any]:
    with Path(path).open("rb") as fh:
        return pickle.load(fh)


def codes_pickle_path(rep_psdrf: Path | str) -> Path:
    return Path(rep_psdrf) / "tables" / RDATA_CODES.replace(".Rdata", ".pkl")


def donnees_brutes_pickle_path(rep_psdrf: Path | str) -> Path:
    return (
        Path(rep_psdrf)
        / "tables"
        / RDATA_DONNEES_BRUTES.replace(".Rdata", ".pkl")
    )


def save_psdrf_codes(rep_psdrf: Path | str, data: dict[str, pd.DataFrame]) -> Path:
    missing = set(OBJECTS_CODES) - set(data)
    if missing:
        raise ValueError(f"Tables administrateur manquantes : {sorted(missing)}")
    return save_pickle(codes_pickle_path(rep_psdrf), data)


def save_psdrf_donnees_brutes(
    rep_psdrf: Path | str, data: dict[str, Any]
) -> Path:
    missing = set(OBJECTS_DONNEES_BRUTES) - set(data)
    if missing:
        raise ValueError(f"Tables inventaire manquantes : {sorted(missing)}")
    return save_pickle(donnees_brutes_pickle_path(rep_psdrf), data)


def load_psdrf_codes(rep_psdrf: Path | str) -> dict[str, pd.DataFrame]:
    return load_pickle(codes_pickle_path(rep_psdrf))


def load_psdrf_donnees_brutes(rep_psdrf: Path | str) -> dict[str, Any]:
    return load_pickle(donnees_brutes_pickle_path(rep_psdrf))


def tables_brutes_pickle_path(rep_psdrf: Path | str) -> Path:
    return Path(rep_psdrf) / "tables" / RDATA_TABLES_BRUTES.replace(".Rdata", ".pkl")


def load_psdrf_tables_brutes(rep_psdrf: Path | str) -> dict[str, Any]:
    return load_pickle(tables_brutes_pickle_path(rep_psdrf))
