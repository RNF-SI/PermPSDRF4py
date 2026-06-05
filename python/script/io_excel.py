"""Lecture Excel alignée sur openxlsx / dplyr (feuilles PSDRF)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd

EXCEL_ORIGIN = "1899-12-30"


def read_sheet(
    path: Path | str,
    sheet: str,
    columns: Optional[Iterable[str]] = None,
) -> pd.DataFrame:
    """Lit une feuille et ne garde que les colonnes existantes (équivalent one_of)."""
    df = pd.read_excel(path, sheet_name=sheet, engine="openpyxl")
    if columns is not None:
        cols = [c for c in columns if c in df.columns]
        df = df[cols]
    return df


def sheet_names(path: Path | str) -> list[str]:
    return pd.ExcelFile(path, engine="openpyxl").sheet_names


def ensure_columns(df: pd.DataFrame, columns: dict[str, object]) -> pd.DataFrame:
    """Ajoute les colonnes manquantes avec une valeur par défaut."""
    out = df.copy()
    for col, default in columns.items():
        if col not in out.columns:
            out[col] = default
    return out


def find_annee_column(df: pd.DataFrame) -> Optional[str]:
    for col in df.columns:
        if re.match(r"^Ann[eéèë]", str(col), re.IGNORECASE):
            return col
    return None


def parse_dispositif_dates(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in ("DateCreation1", "DateCreation2"):
        if col in out.columns:
            out[col] = pd.to_datetime(out[col], errors="coerce", dayfirst=True)
    return out


def parse_cycles_annee(cycles: pd.DataFrame) -> pd.DataFrame:
    """
    Reproduit la logique R (feuille Cycles des classeurs d'inventaire).
    """
    out = cycles.copy()
    year_col = find_annee_column(out)
    if year_col is None:
        out["Annee"] = pd.NA
        return out

    annee = pd.to_numeric(out[year_col], errors="coerce")
    out = out.drop(columns=[year_col])

    excel_dates = annee > 3000
    if excel_dates.any():
        converted = pd.to_datetime(
            annee[excel_dates], unit="D", origin=EXCEL_ORIGIN, errors="coerce"
        )
        annee = annee.copy()
        annee.loc[excel_dates] = converted.dt.year

    if "Date" in out.columns:
        date_years = pd.to_datetime(out["Date"], errors="coerce").dt.year
        low = annee < 2000
        if low.any():
            annee = annee.copy()
            annee.loc[low] = date_years.loc[low]

    out["Annee"] = pd.to_numeric(annee, errors="coerce")
    return out


def file_disp_token(path: Path | str) -> str:
    """Extrait un identifiant dispositif depuis le nom de fichier (messages d'erreur R)."""
    stem = Path(path).stem
    if " " in stem:
        return stem.split(" ", 1)[0]
    return stem.split("-", 1)[0]
