"""
Chemins du projet — équivalent implicite de setwd(repPSDRF) en R.

En R, tout est relatif au répertoire administrateur choisi (contient tables/).
Ici, on distingue :
  - la racine du dépôt (code + data/ de test)
  - rep_psdrf : répertoire de travail d’une analyse (comme en production)
  - reference_tables_dir(disp) : jeux R de référence dans data/tables/{disp}-tables/
"""

from __future__ import annotations

from pathlib import Path

# Racine du dépôt PermPSDRF4py/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
OUT_DIR = PROJECT_ROOT / "out"
LISTES_DIR = DATA_DIR / "listes"
INVENTAIRES_DIR = DATA_DIR / "inventaires"
REFERENCE_R_DIR = DATA_DIR / "reference_r"

# Archives produites par le pipeline (emplacement « production »)
RDATA_CODES = "psdrfCodes.Rdata"
RDATA_DONNEES_BRUTES = "psdrfDonneesBrutes.Rdata"
RDATA_TABLES_BRUTES = "psdrfTablesBrutes.Rdata"
RDATA_TABLES_ELAB_PLAC = "psdrfTablesElaboreesPlac.Rdata"
RDATA_TABLES_ELAB = "psdrfTablesElaborees.Rdata"
RDATA_LIVRET = "psdrf_tables_livret.Rdata"

# Objets attendus dans chaque archive (noms R)
OBJECTS_CODES = (
    "Tiers", "CodeEcorce", "CodeEcologie", "CodeEssence", "CodeDurete",
    "Dispositifs", "Tarifs", "CodeTypoArbres", "Communes", "CyclesCodes",
    "Referents", "EssReg", "Cat", "Suivi",
)
OBJECTS_DONNEES_BRUTES = (
    "Placettes", "IdArbres", "ValArbres", "PCQM", "Reges",
    "Transect", "BMSsup30", "Reperes", "Cycles",
)
OBJECTS_TABLES_BRUTES = (
    "Arbres", "Perches", "Taillis", "BMP", "BMSLineaires", "BMSsup30",
    "Reges", "Codes", "acct_bv", "acct_bmp", "acct_bms",
)
OBJECTS_TABLES_ELAB_PLAC = ("TabPla",)
OBJECTS_TABLES_ELAB = ("Tableaux",)


def default_data_dir() -> Path:
    return DATA_DIR


def tables_dir(rep_psdrf: Path | str) -> Path:
    """Sous-dossier tables/ du répertoire administrateur (comme en R)."""
    return Path(rep_psdrf) / "tables"


def reference_tables_dir(num_disp: int | str) -> Path:
    """Références R : data/reference_r/205-tables/, etc."""
    legacy = DATA_DIR / "tables" / f"{num_disp}-tables"
    if legacy.is_dir():
        return legacy
    return REFERENCE_R_DIR / f"{num_disp}-tables"


def psdrf_listes_path(data_dir: Path | None = None) -> Path:
    if data_dir is not None:
        for candidate in (
            Path(data_dir) / "PsdrfListes.xlsx",
            Path(data_dir) / "listes" / "PsdrfListes.xlsx",
        ):
            if candidate.is_file():
                return candidate
    for candidate in (
        LISTES_DIR / "PsdrfListes.xlsx",
        DATA_DIR / "PsdrfListes.xlsx",
        PROJECT_ROOT / "PsdrfListes.xlsx",
    ):
        if candidate.is_file():
            return candidate
    return LISTES_DIR / "PsdrfListes.xlsx"


def inventory_workbook_path(num_disp: int | str, data_dir: Path | None = None) -> Path:
    """Retrouve le classeur d’inventaire à partir du numéro de dispositif."""
    roots = []
    if data_dir is not None:
        roots.append(Path(data_dir))
    roots.extend([INVENTAIRES_DIR, DATA_DIR, PROJECT_ROOT])
    patterns = (f"{num_disp}-*.xlsx", f"{num_disp} -*.xlsx")
    for root in roots:
        if not root.is_dir():
            continue
        for pattern in patterns:
            matches = sorted(root.glob(pattern))
            if matches:
                return matches[0]
    raise FileNotFoundError(
        f"Aucun classeur d'inventaire pour le dispositif {num_disp} "
        f"dans {INVENTAIRES_DIR} ou {DATA_DIR}"
    )
