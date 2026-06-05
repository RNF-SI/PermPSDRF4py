"""
Lecture / écriture des archives .Rdata / .RData (références R, export pickle → R).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

try:
    import pyreadr
except ImportError as exc:  # pragma: no cover
    pyreadr = None  # type: ignore
    _PYREADR_IMPORT_ERROR = exc
else:
    _PYREADR_IMPORT_ERROR = None

try:
    import rdata as _rdata
except ImportError as exc:  # pragma: no cover
    _rdata = None  # type: ignore
    _RDATA_IMPORT_ERROR = exc
else:
    _RDATA_IMPORT_ERROR = None


def _require_pyreadr() -> None:
    if pyreadr is None:
        raise ImportError(
            "pyreadr est requis pour lire les .Rdata. "
            "Installez les dépendances : pip install -r requirements.txt"
        ) from _PYREADR_IMPORT_ERROR


def load_rdata(path: Path | str) -> dict[str, pd.DataFrame | Any]:
    """
    Charge tous les objets d’une archive R dans un dict {nom: objet}.

    Les data.frames R deviennent des pandas.DataFrame.
    Les listes nommées (ex. TabPla) restent des dict de DataFrames si pyreadr
    les expose ainsi ; sinon voir load_reference_tables().
    """
    _require_pyreadr()
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    result = pyreadr.read_r(str(path))
    return dict(result)


def load_reference_tables(
    num_disp: int | str,
    which: str = "brutes",
    base_dir: Path | None = None,
) -> dict[str, pd.DataFrame | Any]:
    """
    Charge une archive de référence depuis data/tables/{disp}-tables/.

    which : 'brutes' | 'elab_plac' | 'elab'
    """
    from .io_paths import (
        RDATA_TABLES_BRUTES,
        RDATA_TABLES_ELAB,
        RDATA_TABLES_ELAB_PLAC,
        reference_tables_dir,
    )

    folder = base_dir or reference_tables_dir(num_disp)
    files = {
        "brutes": RDATA_TABLES_BRUTES,
        "elab_plac": RDATA_TABLES_ELAB_PLAC,
        "elab": RDATA_TABLES_ELAB,
    }
    if which not in files:
        raise ValueError(f"which doit être parmi {list(files)}")
    return load_rdata(folder / files[which])


def _require_rdata_writer() -> Any:
    if _rdata is None:
        raise ImportError(
            "rdata est requis pour écrire des .Rdata. "
            "Installez : pip install -r python/requirements.txt"
        ) from _RDATA_IMPORT_ERROR
    return _rdata


def _series_for_r_export(series: pd.Series) -> pd.Series:
    """Séries compatibles rdata (pas de colonnes object hétérogènes int/str)."""
    s = series
    if isinstance(s.dtype, pd.CategoricalDtype):
        return s.astype(str).replace("nan", pd.NA)
    if pd.api.types.is_datetime64_any_dtype(s.dtype):
        out = pd.to_datetime(s, errors="coerce")
        return out.dt.strftime("%Y-%m-%d %H:%M:%S").where(out.notna(), other=pd.NA)
    if pd.api.types.is_integer_dtype(s.dtype) and s.isna().any():
        return s.astype("float64")
    if s.dtype == object or str(s.dtype) == "string":
        def _cell_to_str(value: object) -> object:
            if value is None or (isinstance(value, float) and pd.isna(value)):
                return pd.NA
            if pd.isna(value):
                return pd.NA
            return str(value)

        return s.map(_cell_to_str)
    return s


def _df_for_r_export(df: pd.DataFrame) -> pd.DataFrame:
    """Ajustements pour compatibilité R / rdata."""
    out = df.copy()
    out.columns = [str(c) for c in out.columns]
    for col in out.columns:
        out[col] = _series_for_r_export(out[col])
    return out


def _object_for_r_export(obj: Any) -> Any:
    if isinstance(obj, pd.DataFrame):
        return _df_for_r_export(obj)
    if isinstance(obj, dict):
        return {str(k): _object_for_r_export(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_object_for_r_export(v) for v in obj]
    return obj


def save_rdata(path: Path | str, data: dict[str, Any]) -> Path:
    """
    Écrit une archive .Rdata / .RData (plusieurs objets nommés, listes de tables possibles).
    """
    rdata = _require_rdata_writer()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {str(k): _object_for_r_export(v) for k, v in data.items()}
    rdata.write_rda(str(path), payload)
    return path
