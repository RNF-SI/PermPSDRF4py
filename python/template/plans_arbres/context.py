"""Contexte d'édition des plans d'arbres."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from python.script.annexes import clean_names
from python.script.campagne_paths import campagne_year_rule_c, find_disp_output_root
from python.script.io_paths import PROJECT_ROOT
from python.script.io_storage import load_pickle
from python.script.psdrf_dispositif import get_last_cycle
from python.template.carnet.context import _resolve_campagne_path


@dataclass(frozen=True)
class PlansArbresContext:
    rep_psdrf: Path
    disp_root: Path
    tables_dir: Path
    num_disp: int
    disp_slug: str
    disp_nom: str
    last_cycle: int
    ending_year: int
    output_dir: Path
    codes: dict[str, Any]
    donnees: dict[str, Any]


def _disp_nom(codes: dict[str, Any], num_disp: int, disp_slug: str) -> str:
    dispositifs = codes.get("Dispositifs")
    if isinstance(dispositifs, pd.DataFrame) and "Nom" in dispositifs.columns:
        sub = dispositifs[dispositifs["NumDisp"].astype(int) == int(num_disp)]
        if not sub.empty:
            return str(sub["Nom"].iloc[0])
    if "-" in disp_slug:
        return disp_slug.split("-", 1)[-1].replace("_", " ")
    return disp_slug


def ending_year_from_cycles_codes(
    codes: dict[str, Any],
    donnees: dict[str, Any],
    num_disp: int,
    last_cycle: int,
) -> int:
    """Miroir R : CyclesCodes$DateFin pour le dernier cycle."""
    cc = codes.get("CyclesCodes")
    if isinstance(cc, pd.DataFrame) and not cc.empty:
        sub = cc[
            (cc["NumDisp"].astype(int) == int(num_disp))
            & (pd.to_numeric(cc["Cycle"], errors="coerce") == int(last_cycle))
        ]
        if "DateFin" in sub.columns:
            vals = pd.to_numeric(sub["DateFin"], errors="coerce").dropna().unique()
            if len(vals) > 1:
                raise ValueError(
                    "Correction du classeur administrateur nécessaire : "
                    "plusieurs DateFin distinctes pour le même cycle."
                )
            if len(vals) == 1:
                return int(vals[0])
    return int(campagne_year_rule_c(donnees, num_disp, last_cycle))


def load_plans_arbres_context(
    rep_psdrf: Path | str,
    num_disp: int,
    *,
    rep_data: Path | str | None = None,
) -> PlansArbresContext:
    project_root = Path(rep_psdrf).resolve()
    campagne = _resolve_campagne_path(project_root, num_disp, rep_data)

    if campagne.name.startswith("Campagne"):
        disp_slug = campagne.parent.name
        disp_root = campagne.parent
    else:
        disp_slug = campagne.name
        disp_root = campagne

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
    ending_year = ending_year_from_cycles_codes(
        codes, donnees, num_disp, last_cycle
    )
    disp_nom = _disp_nom(codes, num_disp, disp_slug)

    output_dir = disp_root / "remesures" / "plans_arbres"
    output_dir.mkdir(parents=True, exist_ok=True)

    return PlansArbresContext(
        rep_psdrf=project_root,
        disp_root=disp_root,
        tables_dir=tables_dir,
        num_disp=int(num_disp),
        disp_slug=disp_slug,
        disp_nom=disp_nom,
        last_cycle=last_cycle,
        ending_year=ending_year,
        output_dir=output_dir,
        codes=codes,
        donnees=donnees,
    )


def plans_arbres_pdf_path(ctx: PlansArbresContext) -> Path:
    return ctx.output_dir / f"{ctx.num_disp}_plans_arbres_{ctx.ending_year}.pdf"


def resolve_project_and_disp(
    rep: Path | str,
    num_disp: int | None,
) -> tuple[Path, int | None]:
    """Déduit la racine projet et le numéro de dispositif depuis --rep."""
    rep = Path(rep).resolve()
    if (rep / "tables" / "psdrfDonneesBrutes.pkl").is_file():
        root = PROJECT_ROOT if (PROJECT_ROOT / "out").is_dir() else rep.parent.parent
        if num_disp is not None:
            return root, int(num_disp)
        if "-" in rep.name and rep.name.split("-", 1)[0].isdigit():
            return root, int(rep.name.split("-", 1)[0])
    if num_disp is not None:
        return rep, int(num_disp)
    name = rep.name
    if name.startswith("Campagne"):
        parent = rep.parent.name
        if "-" in parent:
            root = PROJECT_ROOT if (PROJECT_ROOT / "out").is_dir() else rep.parents[1]
            return root, int(parent.split("-", 1)[0])
    if "-" in name and name.split("-", 1)[0].isdigit():
        root = PROJECT_ROOT if rep.parent.name == "out" else rep
        return root, int(name.split("-", 1)[0])
    raise ValueError(
        "Indiquer --disp ou un chemin out/{num}-{nom}/ (ou Campagne{annee}/)."
    )


def list_dispositifs_from_donnees(
    donnees: dict[str, Any],
    codes: dict[str, Any],
) -> list[str]:
    """Équivalent choose_disp : slugs NumDisp-Nom triés."""
    nums: set[int] = set()
    for obj in donnees.values():
        if isinstance(obj, pd.DataFrame) and "NumDisp" in obj.columns:
            for v in pd.to_numeric(obj["NumDisp"], errors="coerce").dropna():
                nums.add(int(v))
    dispositifs = codes.get("Dispositifs")
    names: dict[int, str] = {}
    if isinstance(dispositifs, pd.DataFrame):
        for _, row in dispositifs.iterrows():
            names[int(row["NumDisp"])] = str(row.get("Nom", row["NumDisp"]))
    out = []
    for n in sorted(nums):
        nom = clean_names(names.get(n, str(n)))
        out.append(f"{n}-{nom}")
    return out
