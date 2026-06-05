"""
Chemins de sortie : out/{disp}/Campagne{annee}/tables|carnet|remesure.

Année (règle C) : max(Annee) sur la feuille Cycles pour NumDisp + cycle.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional

import pandas as pd

from .annexes import clean_names
from .io_paths import OUT_DIR, PROJECT_ROOT

PSDRF_VERSION = 4


def campagne_year_rule_c(
    donnees: Mapping[str, Any],
    num_disp: int,
    cycle: int,
) -> int:
    """max(Annee) sur Cycles pour le dispositif et le cycle donnés."""
    cycles = donnees.get("Cycles")
    if not isinstance(cycles, pd.DataFrame) or cycles.empty:
        raise ValueError(
            f"Cycles introuvable pour déduire l'année campagne (disp {num_disp}, cycle {cycle})"
        )
    if "Annee" not in cycles.columns:
        raise ValueError("Colonne Annee absente de Cycles")
    sub = cycles[
        (cycles["NumDisp"].astype(int) == int(num_disp))
        & (pd.to_numeric(cycles["Cycle"], errors="coerce") == int(cycle))
    ]
    years = pd.to_numeric(sub["Annee"], errors="coerce").dropna()
    if years.empty:
        raise ValueError(
            f"Aucune Annee pour NumDisp={num_disp}, Cycle={cycle} dans Cycles"
        )
    return int(years.max())


def campagne_dir_name(year: int) -> str:
    return f"Campagne{int(year)}"


def disp_dir_slug(num_disp: int, codes: Mapping[str, Any]) -> str:
    """Même logique que out/{NumDisp}-{nom} (noms PDF)."""
    nom = str(num_disp)
    dispositifs = codes.get("Dispositifs")
    if isinstance(dispositifs, pd.DataFrame) and not dispositifs.empty:
        sub = dispositifs[dispositifs["NumDisp"].astype(int) == int(num_disp)]
        if not sub.empty and "Nom" in sub.columns:
            nom = f"{num_disp}-{clean_names(str(sub['Nom'].iloc[0]))}"
            return nom.replace(" ", "_")
    return f"{num_disp}"


def find_disp_output_root(
    project_root: Path | None = None,
    num_disp: int | None = None,
) -> Path:
    root = Path(project_root or PROJECT_ROOT)
    out_root = root / "out"
    if num_disp is None:
        return out_root
    matches = sorted(out_root.glob(f"{int(num_disp)}-*"))
    if not matches:
        raise FileNotFoundError(f"Aucun dossier out/{num_disp}-* sous {out_root}")
    if len(matches) > 1:
        names = ", ".join(p.name for p in matches)
        raise ValueError(f"Plusieurs dossiers pour le dispositif {num_disp} : {names}")
    return matches[0]


def campagne_dir(
    project_root: Path,
    num_disp: int,
    cycle: int,
    donnees: Mapping[str, Any],
    codes: Mapping[str, Any],
    *,
    create: bool = True,
) -> Path:
    """out/{slug}/Campagne{annee}/ pour le cycle (un dossier par cycle via l'année max)."""
    disp_root = find_disp_output_root(project_root, num_disp)
    if not disp_root.is_dir():
        disp_root = project_root / "out" / disp_dir_slug(num_disp, codes)
    year = campagne_year_rule_c(donnees, num_disp, cycle)
    path = disp_root / campagne_dir_name(year)
    if create:
        ensure_campagne_layout(
            path,
            num_disp=num_disp,
            cycle=cycle,
            year=year,
            disp_slug=disp_root.name,
        )
    return path


def ensure_campagne_layout(
    campagne: Path,
    *,
    num_disp: int,
    cycle: int,
    year: int,
    disp_slug: str,
) -> None:
    campagne = Path(campagne).resolve()
    for name in ("tables", "carnet", "remesure"):
        (campagne / name).mkdir(parents=True, exist_ok=True)
    remesure_marker = campagne / "remesure" / ".gitkeep"
    if not remesure_marker.is_file():
        remesure_marker.write_text("", encoding="utf-8")
    meta_path = campagne / ".campagne_meta.json"
    if not meta_path.is_file():
        meta = {
            "num_disp": int(num_disp),
            "disp_slug": disp_slug,
            "cycle": int(cycle),
            "annee": int(year),
            "annee_source": "max(Annee) feuille Cycles (règle C)",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "psdrf_version": PSDRF_VERSION,
        }
        meta_path.write_text(
            json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


def resolve_campagne_rep(
    rep: Path | str,
    *,
    project_root: Path | None = None,
    num_disp: int | None = None,
    cycle: int | None = None,
    donnees: Mapping[str, Any] | None = None,
    codes: Mapping[str, Any] | None = None,
    create: bool = True,
) -> Path:
    """
    Normalise --rep vers le dossier campagne.

    Si rep pointe déjà sur .../Campagne{annee}/, le retourne tel quel.
  Si rep est out/{disp}/ ou racine projet, résout via donnees/codes.
    """
    rep = Path(rep).resolve()
    if rep.name.startswith("Campagne") and rep.parent.name.count("-") >= 1:
        if create:
            ensure_campagne_layout(
                rep,
                num_disp=int(num_disp or 0),
                cycle=int(cycle or 1),
                year=int(rep.name.replace("Campagne", "") or 0),
                disp_slug=rep.parent.name,
            )
        return rep
    proj = Path(project_root or PROJECT_ROOT).resolve()
    if num_disp is None or cycle is None or donnees is None or codes is None:
        if (rep / "tables" / "psdrfDonneesBrutes.pkl").is_file():
            return rep
        raise ValueError(
            "resolve_campagne_rep : fournir num_disp, cycle, donnees et codes, "
            "ou un chemin .../Campagne{annee}/"
        )
    if rep == proj or rep == proj / "out" or rep.name == "out":
        return campagne_dir(proj, num_disp, cycle, donnees, codes, create=create)
    if rep.parent.name == "out" or (proj / "out" / rep.name).is_dir():
        disp_root = rep if rep.parent.name != "out" else proj / "out" / rep.name
        year = campagne_year_rule_c(donnees, num_disp, cycle)
        path = disp_root / campagne_dir_name(year)
        if create:
            ensure_campagne_layout(
                path,
                num_disp=num_disp,
                cycle=cycle,
                year=year,
                disp_slug=disp_root.name,
            )
        return path
    return rep
