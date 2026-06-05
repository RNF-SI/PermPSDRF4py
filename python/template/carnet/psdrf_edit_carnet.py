"""Carnet d'analyse — génération Python (étape 0 : coquille LaTeX)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Union

from python.template.carnet.build_shell import build_carnet_shell_tex, compile_carnet_pdf
from python.template.carnet.context import load_carnet_context

PathLike = Union[Path, str]


def psdrf_edit_carnet(
    rep_psdrf: PathLike,
    num_disp: int,
    *,
    rep_sav: Optional[PathLike] = None,
    compile_pdf: bool = False,
    groups: Optional[list[str]] = None,
    include_conservation: bool = True,
    include_ign: bool = False,
    ign_data_dir: Optional[PathLike] = None,
    template: str = "psdrf_Carnet_V3.Rnw",
) -> Path:
    """
    Génère la coquille du carnet PSDRF pour un dispositif.

    Parameters
    ----------
    rep_psdrf
        Racine du projet (contient ``out/``, ``template/``, ``data/``).
    num_disp
        Numéro de dispositif (ex. 239).
    rep_sav
        Dossier campagne ``out/{num}-{nom}/Campagne{annee}/`` ; détecté si omis.
    compile_pdf
        Si True, lance ``pdflatex`` lorsque l'exécutable est disponible.
    groups
        Colonnes de regroupement (ex. ``["Strate"]``). Si omis, aucune section
        « Analyse par regroupement » n'est générée.
    include_conservation
        Inclure le chapitre État de conservation (radar RNF).
    include_ign
        Inclure le chapitre comparaison IFN (nécessite les CSV dans ``tables/IGN/``).
    ign_data_dir
        Répertoire des tables IGN (défaut : ``tables/IGN`` sous la racine projet).
    template
        Conservé pour compatibilité avec l'API R ; non utilisé à l'étape 0.

    Returns
    -------
    Path
        Chemin du fichier ``.tex`` produit.
    """
    del template
    ctx = load_carnet_context(
        rep_psdrf,
        num_disp,
        rep_sav=rep_sav,
        group_columns=groups,
        include_conservation=include_conservation,
        include_ign=include_ign,
        ign_data_dir=ign_data_dir,
    )
    tex_path = build_carnet_shell_tex(ctx)
    if compile_pdf:
        compile_carnet_pdf(tex_path)
    return tex_path
