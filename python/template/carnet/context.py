"""Contexte d'édition d'un carnet (dispositif, chemins, métadonnées)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from python.script.annexes import clean_names
from python.script.campagne_paths import (
    campagne_year_rule_c,
    ensure_campagne_layout,
    find_disp_output_root,
)
from python.script.io_paths import PROJECT_ROOT
from python.script.io_storage import load_pickle
from python.script.psdrf_dispositif import get_last_cycle


@dataclass(frozen=True)
class CarnetContext:
    """rep_psdrf = racine dépôt ; rep_sav = dossier campagne (out/…/Campagne{annee}/)."""

    rep_psdrf: Path
    rep_sav: Path
    num_disp: int
    disp_slug: str
    disp_nom: str
    last_cycle: int
    bilan_cycle: int
    ending_year_label: str
    carnet_dir: Path
    figures_dir: Path
    tables_dir: Path
    images_dir: Path
    codes: dict[str, Any]
    donnees: dict[str, Any]
    tables_brutes: dict[str, Any]
    tables_elab: dict[str, Any]
    tables_elab_plac: dict[str, Any]
    group_columns: tuple[str, ...]
    include_conservation: bool = True
    include_ign: bool = False
    ign_data_dir: Path | None = None


IGN_REQUIRED_FILES = (
    "Indice_GRECO_IFN.csv",
    "Biais_BMS.csv",
    "Essence.csv",
    "table_GRECO.csv",
)


def resolve_ign_data_dir(campagne: Path, ign_data_dir: Path | None) -> Path:
    if ign_data_dir is not None:
        return Path(ign_data_dir).resolve()
    for candidate in (
        campagne / "tables" / "IGN",
        campagne.parent / "tables" / "IGN",
    ):
        if candidate.is_dir():
            return candidate
    return (campagne / "tables" / "IGN").resolve()


def ign_data_files_present(campagne: Path, ign_data_dir: Path | None = None) -> bool:
    ign_dir = resolve_ign_data_dir(campagne, ign_data_dir)
    return all((ign_dir / name).is_file() for name in IGN_REQUIRED_FILES)


def _resolve_campagne_path(
    project_root: Path,
    num_disp: int,
    rep_hint: Path | None,
) -> Path:
    """Trouve out/{disp}/Campagne{annee}/ ou l'ancien out/{disp}/tables/."""
    if rep_hint is not None:
        rep = rep_hint.resolve()
        if (rep / "tables" / "psdrfCodes.pkl").is_file():
            return rep
        if rep.name.startswith("Campagne"):
            return rep
        disp_root = rep
    else:
        disp_root = find_disp_output_root(project_root, num_disp)

    legacy_tables = disp_root / "tables" / "psdrfCodes.pkl"
    if legacy_tables.is_file():
        return disp_root

    candidates = sorted(disp_root.glob("Campagne*/tables/psdrfCodes.pkl"))
    if not candidates:
        raise FileNotFoundError(
            f"Aucune campagne (Campagne*/tables/) sous {disp_root}"
        )
    return candidates[-1].parent


def _ending_year_label(
    donnees: dict[str, Any], num_disp: int, last_cycle: int
) -> str:
    try:
        return str(campagne_year_rule_c(donnees, num_disp, last_cycle))
    except ValueError:
        return "NA"


def _disp_nom(codes: dict[str, Any], num_disp: int, disp_slug: str) -> str:
    dispositifs = codes.get("Dispositifs")
    if isinstance(dispositifs, pd.DataFrame) and "Nom" in dispositifs.columns:
        sub = dispositifs[dispositifs["NumDisp"] == num_disp]
        if not sub.empty:
            return str(sub["Nom"].iloc[0])
    if "-" in disp_slug:
        return disp_slug.split("-", 1)[-1].replace("_", " ")
    return disp_slug


def load_carnet_context(
    rep_psdrf: Path | str,
    num_disp: int,
    *,
    rep_sav: Path | str | None = None,
    group_columns: list[str] | tuple[str, ...] | None = None,
    include_conservation: bool = True,
    include_ign: bool = False,
    ign_data_dir: Path | str | None = None,
) -> CarnetContext:
    project_root = Path(rep_psdrf).resolve()
    rep_hint = Path(rep_sav).resolve() if rep_sav else None
    campagne = _resolve_campagne_path(project_root, num_disp, rep_hint)

    if campagne.name.startswith("Campagne"):
        disp_slug = campagne.parent.name
    else:
        disp_slug = campagne.name

    tables_dir = campagne / "tables"
    codes_path = tables_dir / "psdrfCodes.pkl"
    donnees_path = tables_dir / "psdrfDonneesBrutes.pkl"
    if not codes_path.is_file():
        raise FileNotFoundError(f"Codes introuvables : {codes_path}")
    if not donnees_path.is_file():
        raise FileNotFoundError(f"Données introuvables : {donnees_path}")

    codes = load_pickle(codes_path)
    donnees = load_pickle(donnees_path)
    last_cycle = get_last_cycle(donnees, [num_disp])
    year = campagne_year_rule_c(donnees, num_disp, last_cycle)
    ensure_campagne_layout(
        campagne,
        num_disp=num_disp,
        cycle=last_cycle,
        year=year,
        disp_slug=disp_slug,
    )

    tables_brutes_path = tables_dir / "psdrfTablesBrutes.pkl"
    tables_brutes = (
        load_pickle(tables_brutes_path) if tables_brutes_path.is_file() else {}
    )
    tables_elab_path = tables_dir / "psdrfTablesElaborees.pkl"
    tables_elab = (
        load_pickle(tables_elab_path) if tables_elab_path.is_file() else {}
    )
    tables_elab_plac_path = tables_dir / "psdrfTablesElaboreesPlac.pkl"
    tables_elab_plac = (
        load_pickle(tables_elab_plac_path)
        if tables_elab_plac_path.is_file()
        else {}
    )

    ending_year_label = _ending_year_label(donnees, num_disp, last_cycle)
    disp_nom = _disp_nom(codes, num_disp, disp_slug)

    carnet_dir = campagne / "carnet"
    carnet_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = carnet_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    images_dir = PROJECT_ROOT / "data" / "images"
    if not images_dir.is_dir():
        images_dir = project_root / "data" / "images"

    if group_columns is None:
        groups: tuple[str, ...] = ()
    else:
        seen: set[str] = set()
        ordered: list[str] = []
        for g in group_columns:
            gs = str(g).strip()
            if not gs or gs in seen:
                continue
            seen.add(gs)
            ordered.append(gs)
        groups = tuple(ordered)

    return CarnetContext(
        rep_psdrf=project_root,
        rep_sav=campagne,
        num_disp=num_disp,
        disp_slug=disp_slug,
        disp_nom=disp_nom,
        last_cycle=last_cycle,
        bilan_cycle=last_cycle,
        ending_year_label=ending_year_label,
        carnet_dir=carnet_dir,
        figures_dir=figures_dir,
        tables_dir=tables_dir,
        images_dir=images_dir,
        codes=codes,
        donnees=donnees,
        tables_brutes=tables_brutes,
        tables_elab=tables_elab,
        tables_elab_plac=tables_elab_plac,
        group_columns=groups,
        include_conservation=include_conservation,
        include_ign=include_ign,
        ign_data_dir=Path(ign_data_dir).resolve() if ign_data_dir else None,
    )


def carnet_output_basename(ctx: CarnetContext) -> str:
    nom = clean_names(ctx.disp_nom)
    year = clean_names(ctx.ending_year_label)
    return f"carnet_{nom}_{year}"


def carnet_title_line(ctx: CarnetContext) -> str:
    return (
        f"Dispositif n°{ctx.num_disp} : {ctx.disp_nom} - Cycle {ctx.last_cycle}"
    )
