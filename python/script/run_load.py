#!/usr/bin/env python
"""
Charge les données administrateur + inventaires (étapes 1 et 2 du pipeline).

Usage :
  py -3 python/script/run_load.py --project . --disp 35 --cycle 2
  py -3 python/script/run_load.py --rep out/35-Ballons_Comtois/Campagne2026/
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from python.script.campagne_paths import campagne_dir, disp_dir_slug  # noqa: E402
from python.script.io_paths import INVENTAIRES_DIR, PROJECT_ROOT, inventory_workbook_path, psdrf_listes_path  # noqa: E402
from python.script.io_storage import (  # noqa: E402
    codes_pickle_path,
    donnees_brutes_pickle_path,
    load_psdrf_codes,
    load_psdrf_donnees_brutes,
)
from python.script.psdrf_codes import psdrf_codes  # noqa: E402
from python.script.psdrf_xls2data import psdrf_xls2data  # noqa: E402


def _resolve_campagne(
    project: Path,
    rep: Path | None,
    num_disp: int,
    cycle: int | None,
) -> Path:
    if rep is not None:
        campagne = rep.resolve()
        (campagne / "tables").mkdir(parents=True, exist_ok=True)
        return campagne
    if cycle is None:
        raise SystemExit(
            "Sans --rep, indiquer --cycle pour créer out/{disp}/Campagne{annee}/"
        )
    staging = project / "out" / "_staging_load"
    staging.mkdir(parents=True, exist_ok=True)
    listes = psdrf_listes_path()
    psdrf_codes(staging, listes)
    files = [inventory_workbook_path(num_disp, INVENTAIRES_DIR)]
    psdrf_xls2data(staging, files)
    codes = load_psdrf_codes(staging)
    donnees = load_psdrf_donnees_brutes(staging)
    campagne = campagne_dir(project, num_disp, cycle, donnees, codes)
    (campagne / "tables").mkdir(parents=True, exist_ok=True)
    for src_name in ("psdrfCodes.pkl", "psdrfDonneesBrutes.pkl"):
        src = staging / "tables" / src_name
        dst = campagne / "tables" / src_name
        if src.is_file():
            shutil.copy2(src, dst)
    return campagne


def main() -> None:
    parser = argparse.ArgumentParser(description="PSDRF — import codes + inventaires")
    parser.add_argument("--project", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--rep", type=Path, default=None, help="Dossier campagne")
    parser.add_argument("--cycle", type=int, default=None)
    parser.add_argument("--listes", type=Path, default=None)
    parser.add_argument("--disp", nargs="*", type=int, default=[205, 23])
    parser.add_argument("--inventaires", nargs="*", type=Path, default=None)
    args = parser.parse_args()

    project = args.project.resolve()
    listes = args.listes or psdrf_listes_path()

    if args.inventaires:
        files = [Path(f) for f in args.inventaires]
        disp_for_campagne = None
    else:
        files = [inventory_workbook_path(d, INVENTAIRES_DIR) for d in args.disp]
        disp_for_campagne = int(args.disp[0]) if len(args.disp) == 1 else None

    if args.rep is not None:
        campagne = args.rep.resolve()
        (campagne / "tables").mkdir(parents=True, exist_ok=True)
    elif disp_for_campagne is not None:
        campagne = _resolve_campagne(project, None, disp_for_campagne, args.cycle)
    else:
        raise SystemExit(
            "Plusieurs dispositifs : fournir --rep (campagne) ou lancer un dispositif à la fois avec --cycle"
        )

    print(f"Campagne : {campagne}")
    print(f"1/ psdrf_codes <- {listes}")
    psdrf_codes(campagne, listes)

    print("2/ psdrf_xls2data <-")
    for f in files:
        print(f"   {f}")
    psdrf_xls2data(campagne, files)

    print("\nArchives :")
    print(f"  {codes_pickle_path(campagne)}")
    print(f"  {donnees_brutes_pickle_path(campagne)}")


if __name__ == "__main__":
    main()
