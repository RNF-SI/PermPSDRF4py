"""
Import des classeurs d'inventaire — miroir de psdrf_Xls2Rdata.R
(anciennement psdrf_xls2rdata ; sortie .pkl + compatibilité noms R)
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any, Optional, Union

import numpy as np
import pandas as pd

from .io_excel import (
    ensure_columns,
    file_disp_token,
    parse_cycles_annee,
    read_sheet,
    sheet_names,
)
from .io_storage import save_psdrf_donnees_brutes

PathLike = Union[Path, str]

# --- colonnes attendues (comme select(one_of(...)) en R) ---

ARBRES_COLS = [
    "NumDisp", "NumPlac", "NumArbre", "Cycle",
    "Essence", "Azimut", "Dist",
    "Diam1", "Diam2", "Type", "Haut", "HautV",
    "StadeD", "StadeE", "Taillis",
    "Coupe", "Limite", "CodeEcolo", "Ref_CodeEcolo", "CodeSanit", "Observation",
]

BMS_COLS = [
    "NumDisp", "NumPlac", "Id", "NumArbre", "Cycle",
    "Essence", "Azimut", "Dist",
    "Orientation", "AzimutS", "DistS",
    "DiamIni", "DiamMed", "DiamFin", "Diam130",
    "Longueur", "Contact", "Chablis", "StadeD", "StadeE", "Observation",
]

PLACETTES_COLS = [
    "NumDisp", "NumPlac", "Cycle", "Strate", "PoidsPlacette",
    "Pente", "CorrectionPente", "Exposition", "PrecisionGPS",
    "Habitat", "Station", "Typologie", "Groupe", "Groupe1", "Groupe2",
    "Ref_Habitat", "Precision_Habitat", "Ref_Station", "Ref_Typologie",
    "Descriptif_Groupe", "Descriptif_Groupe1", "Descriptif_Groupe2",
    "Date_Intervention", "Nature_Intervention", "Gestion", "Cheminement",
]

REGE_COLS = [
    "NumDisp", "NumPlac", "Cycle", "SsPlac", "Essence",
    "Recouv", "Class1", "Class2", "Class3", "Taillis", "Abroutis", "Observation",
]

TRANSECT_COLS = [
    "NumDisp", "NumPlac", "Id", "Cycle",
    "Essence", "Transect", "Dist", "Diam", "Contact", "Angle", "Chablis",
    "StadeD", "StadeE", "Observation",
]

REPERES_COLS = [
    "NumDisp", "NumPlac", "Azimut", "Dist", "Diam", "Repere", "Observation",
]

ID_ARBRE_COLS = ["NumDisp", "NumPlac", "NumArbre", "Essence", "Azimut", "Dist"]


def _empty_pcqm() -> pd.DataFrame:
    return pd.DataFrame(
        columns=["NumDisp", "NumPlac", "Cycle", "Quart"]
    )


def _empty_arbres_med() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "NumDisp", "NumPlac", "Cycle", "Azimut", "Dist", "Diam1", "Diam2"
        ]
    )


def _empty_bms() -> pd.DataFrame:
    return pd.DataFrame(columns=BMS_COLS)


def _empty_reperes() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "NumDisp": pd.Series(dtype=float),
            "NumPlac": pd.Series(dtype=str),
            "Azimut": pd.Series(dtype=float),
            "Dist": pd.Series(dtype=float),
            "Diam": pd.Series(dtype=float),
            "Repere": pd.Series(dtype=str),
            "Observation": pd.Series(dtype=str),
        }
    )


def _check_numdisp_na(
    df: pd.DataFrame,
    sheet_label: str,
    file_path: Path,
    errors: dict[str, list[str]],
    err_key: str,
) -> None:
    if df.empty:
        return
    if "NumDisp" not in df.columns:
        return
    if df["NumDisp"].isna().any():
        token = file_disp_token(file_path)
        errors.setdefault(err_key, []).append(token)


def _read_arbres_standard(path: Path) -> pd.DataFrame:
    df = read_sheet(path, "Arbres")
    if df.empty:
        return pd.DataFrame(columns=ARBRES_COLS)
    df = ensure_columns(df, {"HautV": np.nan, "CodeSanit": np.nan})
    cols = [c for c in ARBRES_COLS if c in df.columns]
    return df[cols]


def _read_bms(path: Path, sheet: str) -> pd.DataFrame:
    try:
        df = read_sheet(path, sheet)
    except ValueError:
        return _empty_bms()
    if df.empty:
        return _empty_bms()
    df = ensure_columns(
        df,
        {
            "Orientation": np.nan,
            "AzimutS": np.nan,
            "DistS": np.nan,
            "Diam130": np.nan,
            "RatioHaut": np.nan,
        },
    )
    return read_sheet(path, sheet, BMS_COLS)


def build_id_arbres(arbres: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Séparation IdArbres / ValArbres (identité permanente inter-cycles).

    - IdArbre : identifiant global unique (ordre = 1er passage dans les classeurs,
      comme ``IdArbres$IdArbre <- 1:n`` en R sur l'ensemble importé).
    - IdArbreLocal : numérotation 1..n à l'intérieur de chaque NumDisp ; c'est
      cette valeur qui coincide avec les exports R calculés dispositif par dispositif.
    """
    id_cols = ID_ARBRE_COLS + ["IdArbre", "IdArbreLocal"]
    if arbres.empty:
        return (
            pd.DataFrame(columns=id_cols),
            pd.DataFrame(),
        )

    work = arbres.copy()
    work["Taillis"] = work["Taillis"].where(work["Taillis"].notna(), "f")
    if "NumPlac" in work.columns:
        work["NumPlac"] = work["NumPlac"].astype(str)

    # Ordre = 1er passage dans les classeurs (comme distinct() en R, sans tri prealable)
    id_arbres = work[ID_ARBRE_COLS].drop_duplicates(keep="first").reset_index(drop=True)
    id_arbres["IdArbre"] = np.arange(1, len(id_arbres) + 1, dtype=np.int64)
    id_arbres["IdArbreLocal"] = (
        id_arbres.groupby("NumDisp", sort=False).cumcount() + 1
    ).astype(np.int64)

    merged = work.merge(id_arbres, on=ID_ARBRE_COLS, how="left")
    val_cols = ["IdArbre", "IdArbreLocal"] + [
        c
        for c in merged.columns
        if c not in ID_ARBRE_COLS and c not in ("IdArbre", "IdArbreLocal")
    ]
    val_arbres = merged[val_cols].copy()
    return id_arbres, val_arbres


def _import_one_workbook(path: Path) -> dict[str, pd.DataFrame]:
    sheets = sheet_names(path)
    mediterranean = "BMSsup20" in sheets

    if mediterranean:
        arbres_tmp = _empty_arbres_med()
        pcqm_tmp = read_sheet(path, "Arbres")
        bms_tmp = _read_bms(path, "BMSsup20")
    else:
        pcqm_tmp = _empty_pcqm()
        arbres_tmp = _read_arbres_standard(path)
        bms_tmp = _read_bms(path, "BMSsup30")
        if bms_tmp.empty and "BMSsup30" in sheets:
            print(
                f"Attention colonne NumDisp vide dans la feuille BMSsup30 "
                f"pour le dispositif {path}"
            )

    placettes_tmp = read_sheet(path, "Placettes", PLACETTES_COLS)
    rege_tmp = read_sheet(path, "Rege", REGE_COLS)
    if rege_tmp.empty and "Rege" in sheets:
        print(
            f"Attention colonne NumDisp vide dans la feuille Rege pour le dispositif {path}"
        )

    transect_tmp = read_sheet(path, "Transect", TRANSECT_COLS)
    reperes_tmp = read_sheet(path, "Reperes", REPERES_COLS)

    cycles_tmp = read_sheet(path, "Cycles")
    cycles_tmp = parse_cycles_annee(cycles_tmp)

    return {
        "Placettes": placettes_tmp,
        "Arbres": arbres_tmp,
        "PCQM": pcqm_tmp,
        "Reges": rege_tmp,
        "Transect": transect_tmp,
        "BMSsup30": bms_tmp,
        "Reperes": reperes_tmp,
        "Cycles": cycles_tmp,
    }


def _coerce_stacked(frames: dict[str, list[pd.DataFrame]]) -> dict[str, pd.DataFrame]:
    """Empile les feuilles de plusieurs classeurs et applique les types R."""
    out: dict[str, pd.DataFrame] = {}

    if frames["Placettes"]:
        p = pd.concat(frames["Placettes"], ignore_index=True)
        p["NumPlac"] = p["NumPlac"].astype(str)
        p["PoidsPlacette"] = pd.to_numeric(p["PoidsPlacette"], errors="coerce")
        out["Placettes"] = p
    else:
        out["Placettes"] = pd.DataFrame(columns=PLACETTES_COLS)

    if frames["Arbres"]:
        a = pd.concat(frames["Arbres"], ignore_index=True)
        for col in ("NumDisp", "Cycle", "Azimut", "Dist", "Diam1", "Diam2"):
            if col in a.columns:
                a[col] = pd.to_numeric(a[col], errors="coerce")
        a["NumPlac"] = a["NumPlac"].astype(str)
        out["Arbres"] = a
    else:
        out["Arbres"] = pd.DataFrame(columns=ARBRES_COLS)

    if frames["PCQM"]:
        q = pd.concat(frames["PCQM"], ignore_index=True)
        for col in ("NumDisp", "Cycle"):
            if col in q.columns:
                q[col] = pd.to_numeric(q[col], errors="coerce")
        if "NumPlac" in q.columns:
            q["NumPlac"] = q["NumPlac"].astype(str)
        if "Haut" in q.columns:
            q["Haut"] = pd.to_numeric(q["Haut"], errors="coerce")
        out["PCQM"] = q
    else:
        out["PCQM"] = _empty_pcqm()

    if frames["Reges"]:
        r = pd.concat(frames["Reges"], ignore_index=True)
        for col in ("NumDisp", "Cycle"):
            if col in r.columns:
                r[col] = pd.to_numeric(r[col], errors="coerce")
        r["NumPlac"] = r["NumPlac"].astype(str)
        out["Reges"] = r
    else:
        out["Reges"] = pd.DataFrame(columns=REGE_COLS)

    if frames["Transect"]:
        t = pd.concat(frames["Transect"], ignore_index=True)
        for col in ("NumDisp", "Cycle", "Diam", "Angle"):
            if col in t.columns:
                t[col] = pd.to_numeric(t[col], errors="coerce")
        t["NumPlac"] = t["NumPlac"].astype(str)
        out["Transect"] = t
    else:
        out["Transect"] = pd.DataFrame(columns=TRANSECT_COLS)

    if frames["BMSsup30"]:
        b = pd.concat(frames["BMSsup30"], ignore_index=True)
        for col in (
            "NumDisp", "Cycle", "DiamIni", "DiamMed", "DiamFin", "Longueur", "Dist"
        ):
            if col in b.columns:
                b[col] = pd.to_numeric(b[col], errors="coerce")
        b["NumPlac"] = b["NumPlac"].astype(str)
        if "Essence" in b.columns:
            b["Essence"] = b["Essence"].astype(str)
        out["BMSsup30"] = b
    else:
        out["BMSsup30"] = _empty_bms()

    if frames["Reperes"]:
        rep = pd.concat(frames["Reperes"], ignore_index=True)
        rep["NumPlac"] = rep["NumPlac"].astype(str)
        out["Reperes"] = rep
    else:
        out["Reperes"] = _empty_reperes()

    if frames["Cycles"]:
        c = pd.concat(frames["Cycles"], ignore_index=True)
        for col in ("NumDisp", "Coeff"):
            if col in c.columns:
                c[col] = pd.to_numeric(c[col], errors="coerce")
        c["NumPlac"] = c["NumPlac"].astype(str)
        out["Cycles"] = c
    else:
        out["Cycles"] = pd.DataFrame()

    return out


def psdrf_xls2data(
    rep_psdrf: PathLike,
    files: list[PathLike],
) -> dict[str, Any]:
    """
    Import des classeurs Excel → équivalent psdrfDonneesBrutes.Rdata (.pkl).
    """
    paths = [Path(f) for f in files if not Path(f).name.startswith("~$")]
    if not paths:
        raise ValueError("Aucun classeur d'inventaire fourni.")

    stacked: dict[str, list[pd.DataFrame]] = {
        k: [] for k in (
            "Placettes", "Arbres", "PCQM", "Reges", "Transect", "BMSsup30",
            "Reperes", "Cycles",
        )
    }
    errors: dict[str, list[str]] = {}

    for i, path in enumerate(paths, start=1):
        print(path)
        chunk = _import_one_workbook(path)

        _check_numdisp_na(chunk["Placettes"], "Placettes", path, errors, "ErrPlacettes")
        _check_numdisp_na(chunk["Arbres"], "Arbres", path, errors, "ErrArbres")
        _check_numdisp_na(chunk["Reges"], "Rege", path, errors, "ErrRege")
        _check_numdisp_na(chunk["Transect"], "Transect", path, errors, "ErrTransect")
        _check_numdisp_na(chunk["BMSsup30"], "BMSsup30", path, errors, "ErrBMSsup30")
        _check_numdisp_na(chunk["Reperes"], "Reperes", path, errors, "ErrReperes")
        _check_numdisp_na(chunk["Cycles"], "Cycles", path, errors, "ErrCycles")

        for key in stacked:
            stacked[key].append(chunk[key])

        pct = round(i / len(paths) * 100)
        print(f"Importation des classeurs d'inventaire : {pct} %")

    data = _coerce_stacked(stacked)

    warn_msgs = []
    for err_key, tokens in errors.items():
        sheet = err_key.replace("Err", "")
        msg = (
            f"Numéro de dispositif vide détecté dans la feuille {sheet} "
            f"du dispositif {', '.join(tokens)}. A compléter"
        )
        warn_msgs.append(msg)
    if warn_msgs:
        warnings.warn("\n".join(warn_msgs))

    if not data["Arbres"].empty:
        id_arbres, val_arbres = build_id_arbres(data["Arbres"])
        data["IdArbres"] = id_arbres
        data["ValArbres"] = val_arbres
    else:
        data["IdArbres"] = pd.DataFrame(
            columns=ID_ARBRE_COLS + ["IdArbre", "IdArbreLocal"]
        )
        data["ValArbres"] = pd.DataFrame()

    if not data["Transect"].empty and "Angle" in data["Transect"].columns:
        data["Transect"]["Angle"] = data["Transect"]["Angle"].fillna(0)

    if not data["Placettes"].empty and "Pente" in data["Placettes"].columns:
        data["Placettes"]["Pente"] = data["Placettes"]["Pente"].fillna(0)

    if not data["Reges"].empty:
        data["Reges"] = data["Reges"].copy()
        for col in ("Recouv", "Class1", "Class2", "Class3", "Taillis", "Abroutis"):
            if col in data["Reges"].columns:
                data["Reges"][col] = data["Reges"][col].fillna(0)

    out_path = save_psdrf_donnees_brutes(rep_psdrf, data)
    print(f"Import inventaires termine -> {out_path}")
    return data
