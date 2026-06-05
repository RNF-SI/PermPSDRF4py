"""Export des archives pickle PSDRF vers .Rdata (lecture R)."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Union

from .io_paths import (
    RDATA_DONNEES_BRUTES,
    RDATA_TABLES_BRUTES,
    RDATA_TABLES_ELAB,
    RDATA_TABLES_ELAB_PLAC,
    tables_dir,
)
from .io_rdata import save_rdata
from .io_storage import load_pickle

PathLike = Union[Path, str]

ARCHIVE_SPECS: dict[str, tuple[str, str]] = {
    "donnees_brutes": (
        "psdrfDonneesBrutes.pkl",
        RDATA_DONNEES_BRUTES,
    ),
    "tables_brutes": (
        "psdrfTablesBrutes.pkl",
        RDATA_TABLES_BRUTES,
    ),
    "elab_plac": (
        "psdrfTablesElaboreesPlac.pkl",
        RDATA_TABLES_ELAB_PLAC,
    ),
    "elab": (
        "psdrfTablesElaborees.pkl",
        RDATA_TABLES_ELAB,
    ),
}

ALL_ARCHIVE_KEYS = tuple(ARCHIVE_SPECS.keys())


def export_pickle_to_rdata(
    pkl_path: Path,
    rdata_path: Path,
) -> Path:
    """Charge un .pkl et écrit l’archive .Rdata équivalente."""
    if not pkl_path.is_file():
        raise FileNotFoundError(pkl_path)
    data = load_pickle(pkl_path)
    if not isinstance(data, dict):
        raise TypeError(f"{pkl_path} : contenu attendu dict, reçu {type(data)}")
    save_rdata(rdata_path, data)
    return rdata_path


def psdrf_pkl2rdata(
    rep_psdrf: PathLike,
    *,
    which: Iterable[str] = ALL_ARCHIVE_KEYS,
    out_dir: Optional[PathLike] = None,
) -> list[Path]:
    """
    Exporte les pickles de rep/tables/ vers .Rdata.

    which : donnees_brutes | tables_brutes | elab_plac | elab (ou plusieurs).
    out_dir : défaut rep/tables_R/ (miroir des exports R historiques).
    """
    rep = Path(rep_psdrf)
    src_dir = tables_dir(rep)
    dest_dir = Path(out_dir or (rep / "tables_R"))
    dest_dir.mkdir(parents=True, exist_ok=True)

    keys = list(which)
    unknown = set(keys) - set(ARCHIVE_SPECS)
    if unknown:
        raise ValueError(
            f"which invalide : {sorted(unknown)}. "
            f"Valeurs : {', '.join(ALL_ARCHIVE_KEYS)}"
        )

    written: list[Path] = []
    for key in keys:
        pkl_name, rdata_name = ARCHIVE_SPECS[key]
        pkl_path = src_dir / pkl_name
        rdata_path = dest_dir / rdata_name
        data = load_pickle(pkl_path)
        save_rdata(rdata_path, data)
        written.append(rdata_path)
        print(f"  {key}: {pkl_name} -> {rdata_name} ({len(data)} objet(s) racine)")

    print(f"Export Rdata termine -> {dest_dir} ({len(written)} fichier(s))")
    return written
