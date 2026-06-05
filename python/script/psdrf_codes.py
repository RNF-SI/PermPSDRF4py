"""
Import des données administrateur — miroir de psdrf_Codes.R
"""

from __future__ import annotations

from pathlib import Path
from typing import Union

import pandas as pd

from .io_excel import parse_dispositif_dates, read_sheet
from .io_paths import OBJECTS_CODES
from .io_storage import save_psdrf_codes

PathLike = Union[Path, str]


def psdrf_codes(rep_psdrf: PathLike, file: PathLike) -> dict[str, pd.DataFrame]:
    """
    Import du classeur PsdrfListes.xlsx → dict des tables (équivalent psdrfCodes.Rdata).
    """
    file = Path(file)
    if not file.is_file():
        raise FileNotFoundError(file)

    dispositifs = read_sheet(
        file,
        "Dispositifs",
        [
            "NumDisp", "Nom",
            "Nom1", "Statut1", "Code1", "DateCreation1", "Surface1",
            "Nom2", "Statut2", "Code2", "DateCreation2", "Surface2",
        ],
    )
    dispositifs = parse_dispositif_dates(dispositifs)

    communes = read_sheet(
        file, "Communes", ["NumDisp", "Nom", "CPT", "Ville", "Dep"]
    )
    cycles_codes = read_sheet(
        file, "Cycles", ["NumDisp", "Nom", "Cycle", "Monitor", "DateIni", "DateFin"]
    )
    referents = read_sheet(
        file,
        "Referents",
        [
            "NumDisp", "Nom", "Cycle",
            "NumRef1", "NomRef1", "NumRef2", "NomRef2",
            "NumRef3", "NomRef3", "NumRef4", "NomRef4",
            "NumRef5", "NomRef5",
        ],
    )
    tarifs = read_sheet(
        file,
        "Tarifs",
        ["NumDisp", "Essence", "TypeTarif", "NumTarif", "TypeTarifIFN", "NumTarifIFN"],
    )

    tiers = read_sheet(file, "Tiers")
    tiers_cols = [
        "Id", "Nom", "CPT", "Ville", "Adresse1", "Adresse2", "Pays",
        "E-Mail", "Tel", "Port", "Organisme", "Role", "Commentaire",
    ]
    tiers = tiers[[c for c in tiers_cols if c in tiers.columns]]

    code_essence = read_sheet(
        file, "CodeEssence", ["Id", "Nom", "Essence", "Latin", "EssReg", "Couleur"]
    )
    ess_reg = read_sheet(
        file, "EssReg", ["NumDisp", "Essence", "EssRegPar", "Couleur"]
    )
    code_durete = read_sheet(
        file, "CodeDurete", ["Id", "Code", "Descriptif", "Observation"]
    )
    code_ecologie = read_sheet(
        file, "CodeEcologie", ["Codification", "Code", "Descriptif", "Couleur"]
    )
    code_ecorce = read_sheet(
        file, "CodeEcorce", ["Id", "Code", "Descriptif", "Observation"]
    )
    code_typo_arbres = read_sheet(
        file, "CodeTypoArbres", ["Id", "Code", "Descriptif", "Observation"]
    )
    cat = read_sheet(file, "Cat", ["NumDisp", "PB", "BM", "GB", "TGB"])

    suivi_cols = [
        "Nom", "NumDisp", "Cycle", "Strate", "PoidsPlacette",
        "Annee", "Coeff", "DiamLim",
        "CorrectionPente", "Gestion", "NbPlac", "NbPlacTot", "Ref_CodeEcolo", "Surface1", "SIG",
        "Id_Formation", "Hôte_Formation", "Année_Formation", "Formation_Dendro",
        "Data_State", "Commentaires",
    ]
    suivi_raw = read_sheet(file, "Suivi")
    keep = [c for c in suivi_cols if c in suivi_raw.columns]
    for col in suivi_raw.columns:
        if "Formation" in str(col) and col not in keep:
            keep.append(col)
    suivi = suivi_raw[keep]

    data = {
        "Tiers": tiers,
        "CodeEcorce": code_ecorce,
        "CodeEcologie": code_ecologie,
        "CodeEssence": code_essence,
        "CodeDurete": code_durete,
        "Dispositifs": dispositifs,
        "Tarifs": tarifs,
        "CodeTypoArbres": code_typo_arbres,
        "Communes": communes,
        "CyclesCodes": cycles_codes,
        "Referents": referents,
        "EssReg": ess_reg,
        "Cat": cat,
        "Suivi": suivi,
    }

    path = save_psdrf_codes(rep_psdrf, data)
    print(f"Import PsdrfListes termine -> {path}")
    return data
