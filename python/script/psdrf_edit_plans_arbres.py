"""Plans d'arbres pour la remesure — miroir de psdrf_EditPlansArbres.R."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable, Union

from python.script.psdrf_dispositif import parse_disp_nums
from python.template.plans_arbres.build_pdf import build_plans_arbres_pdf
from python.template.plans_arbres.context import (
    load_plans_arbres_context,
    list_dispositifs_from_donnees,
    resolve_project_and_disp,
)

PathLike = Union[Path, str]
logger = logging.getLogger(__name__)


def psdrf_edit_plans_arbres(
    rep_psdrf: PathLike,
    *,
    disp_list: Iterable[int | str] | None = None,
    num_disp: int | None = None,
    rep_data: PathLike | None = None,
) -> list[Path]:
    """
    Édite les plans d'arbres par placettes (PDF) pour chaque dispositif retenu.

    Parameters
    ----------
    rep_psdrf
        Racine du dépôt ou dossier ``out/{num}-{nom}/``.
    disp_list
        Numéros ou slugs de dispositifs. Si omis, ``num_disp`` est requis.
    num_disp
        Raccourci pour un seul dispositif.
    rep_data
        Dossier campagne ou ``out/…/`` contenant ``tables/*.pkl``.

    Returns
    -------
    list[Path]
        Chemins des PDF produits.
    """
    project, default_disp = resolve_project_and_disp(Path(rep_psdrf), num_disp)

    if disp_list is None:
        nums = [default_disp] if default_disp is not None else []
    else:
        nums = parse_disp_nums(disp_list)
    if not nums:
        raise ValueError("Aucun dispositif à traiter (fournir disp_list ou num_disp).")

    outputs: list[Path] = []
    for n in nums:
        ctx = load_plans_arbres_context(
            project,
            n,
            rep_data=rep_data or Path(rep_psdrf),
        )
        pdf = build_plans_arbres_pdf(ctx)
        outputs.append(pdf)
        logger.info("Plan arbres écrit : %s", pdf)
    return outputs


def available_dispositifs(rep_data: PathLike) -> list[str]:
    """Liste des slugs dispositifs détectés dans les données (équivalent choose_disp)."""
    from python.template.carnet.context import _resolve_campagne_path
    from python.script.io_storage import load_pickle

    rep = Path(rep_data).resolve()
    project = rep.parents[2] if (rep.parents[2] / "out").is_dir() else rep.parent
    if rep.name.startswith("Campagne"):
        num = int(rep.parent.name.split("-", 1)[0])
        campagne = rep
    elif "-" in rep.name and rep.name.split("-", 1)[0].isdigit():
        num = int(rep.name.split("-", 1)[0])
        campagne = _resolve_campagne_path(project, num, rep)
    else:
        raise ValueError("rep_data invalide pour lister les dispositifs")
    codes = load_pickle(campagne / "tables" / "psdrfCodes.pkl")
    donnees = load_pickle(campagne / "tables" / "psdrfDonneesBrutes.pkl")
    return list_dispositifs_from_donnees(donnees, codes)
