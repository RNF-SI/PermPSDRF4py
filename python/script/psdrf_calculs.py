"""
Calculs dendrométriques — miroir de psdrf_Calculs.R
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Optional, Union

import numpy as np
import pandas as pd

from .metier_params import (
    RAYON_BMP_LARGE,
    RAYON_PFA_BMS,
    mask_perches,
    mask_precomptables,
)
from .calculs_core import (
    build_acct_export_tables,
    calculs_acct_bms,
    calculs_acct_bmp,
    calculs_acct_bv,
    calculs_arbres,
    calculs_bms_lineaire,
    calculs_bms_sup30,
    calculs_dmh,
    calculs_pcqm,
    calculs_reges,
    check_protocol,
    set_up_calcul_tables,
)
from .io_storage import (
    load_psdrf_codes,
    load_psdrf_donnees_brutes,
    save_pickle,
    tables_brutes_pickle_path,
)
from .psdrf_dispositif import filter_tables_by_disp, get_last_cycle, parse_disp_nums

PathLike = Union[Path, str]


def _merge_arbres(id_arbres: pd.DataFrame, val_arbres: pd.DataFrame) -> pd.DataFrame:
    val = val_arbres.drop(columns=["IdArbreLocal"], errors="ignore")
    return id_arbres.merge(val, on="IdArbre", how="inner")


def psdrf_calculs(
    rep_psdrf: PathLike,
    rep_sav: Optional[PathLike] = None,
    disp_list: Optional[Iterable[PathLike]] = None,
    last_cycle: Optional[int] = None,
) -> dict[str, Any]:
    rep_psdrf = Path(rep_psdrf)
    rep_sav = Path(rep_sav or rep_psdrf)

    codes = load_psdrf_codes(rep_psdrf)
    brutes = load_psdrf_donnees_brutes(rep_psdrf)

    if disp_list is None:
        disp_list = sorted(brutes["IdArbres"]["NumDisp"].dropna().unique().astype(int).tolist())

    if last_cycle is None:
        last_cycle = get_last_cycle(brutes, disp_list)

    work = {**brutes, **codes}
    filter_tables_by_disp(
        work,
        ["IdArbres", "BMSsup30", "Transect", "Cycles", "Reges", "Reperes", "CyclesCodes", "PCQM"],
        disp_list,
        last_cycle,
    )
    # Recharger les refs locales
    code_essence = work["CodeEssence"]
    ess_reg = work["EssReg"]
    tarifs = work["Tarifs"]
    cycles = work["Cycles"]
    cycles_codes = work["CyclesCodes"]
    placettes = work["Placettes"]
    id_arbres = work["IdArbres"]
    val_arbres = work["ValArbres"]

    arbres_all = _merge_arbres(id_arbres, val_arbres)
    arbres_all = set_up_calcul_tables(
        arbres_all, code_essence, ess_reg, cycles, cycles_codes, tarifs
    )
    arbres_all = calculs_arbres(arbres_all, codes=codes)

    bmp_pop = arbres_all[arbres_all["Type"].notna()].copy()
    arbres_all, _acct_bv_work = calculs_acct_bv(
        arbres_all, last_cycle, cycles, echant_change=False, rep_psdrf=rep_psdrf
    )
    acct_bv_source = arbres_all.copy()
    arbres_all["AcctV"] = arbres_all["TauxV"] * arbres_all["Vha"] * arbres_all["AcctD"]
    arbres_all["AcctG"] = np.pi / 20000 * arbres_all["AcctD"] * arbres_all["Diam"] * arbres_all["Nha"]
    arbres_all["AcctG"] = arbres_all["AcctG"].fillna(0)

    perches = arbres_all[mask_perches(arbres_all, codes)].copy()
    arbres = arbres_all[mask_precomptables(arbres_all, codes)].copy()

    pcqm = calculs_pcqm(work.get("PCQM", pd.DataFrame()), placettes, codes=codes)

    bmp, _acct_bmp_work = calculs_acct_bmp(bmp_pop, last_cycle, cycles)
    acct_bmp_source = bmp.copy()

    transect = work.get("Transect", pd.DataFrame())
    if not transect.empty:
        bms_lineaires = calculs_bms_lineaire(
            set_up_calcul_tables(transect, code_essence, ess_reg),
            codes=codes,
        )
    else:
        bms_lineaires = pd.DataFrame()

    bms_sup30 = work.get("BMSsup30", pd.DataFrame())
    if not bms_sup30.empty:
        bms_sup30 = bms_sup30.merge(
            cycles_codes[["NumDisp", "Cycle", "Monitor"]],
            on=["NumDisp", "Cycle"],
            how="left",
        )
        bms_sup30["Rayon"] = np.where(
            bms_sup30["Monitor"] == "PFA", RAYON_PFA_BMS, RAYON_BMP_LARGE
        )
        bms_sup30 = set_up_calcul_tables(bms_sup30, code_essence, ess_reg)
        bms_sup30 = calculs_bms_sup30(bms_sup30, codes=codes)
        bms_sup30, _acct_bms_work = calculs_acct_bms(
            bms_sup30, last_cycle, cycles, rep_psdrf=rep_psdrf
        )
        acct_bms_source = bms_sup30.copy()
    else:
        acct_bms_source = pd.DataFrame()

    reges = work.get("Reges", pd.DataFrame())
    if not reges.empty:
        reges = set_up_calcul_tables(reges, code_essence, ess_reg)
        reges = reges.merge(cycles_codes, on=["NumDisp", "Cycle"], how="left")
        reges = calculs_reges(reges)
    else:
        reges = pd.DataFrame()

    # Codes écologiques (DMH)
    dmh_src = pd.concat([arbres, perches], ignore_index=True)
    dmh_src = dmh_src[
        dmh_src["CodeEcolo"].notna()
        & (dmh_src["CodeEcolo"].astype(str) != "")
        & dmh_src["NumDisp"].notna()
        & dmh_src["NumPlac"].notna()
        & dmh_src["NumArbre"].notna()
    ].copy()
    if not dmh_src.empty:
        dmh_src["Ref_CodeEcolo"] = dmh_src["Ref_CodeEcolo"].astype(str).str.lower()
        codes_eco = calculs_dmh(dmh_src, work["CodeEcologie"])
        if not codes_eco.empty and "IdArbreLocal" in codes_eco.columns:
            codes_eco = codes_eco.copy()
            codes_eco["IdArbre"] = codes_eco["IdArbreLocal"]
    else:
        codes_eco = pd.DataFrame()

    taillis = pd.concat([perches, arbres], ignore_index=True)
    taillis = taillis[taillis["Taillis"] == "t"]
    arbres = arbres[arbres["Taillis"] != "t"]
    perches = perches[perches["Taillis"] != "t"]

    acct_bv, acct_bmp, acct_bms = build_acct_export_tables(
        acct_bv_source, acct_bmp_source, acct_bms_source, last_cycle
    )

    result = {
        "Arbres": arbres,
        "Perches": perches,
        "Taillis": taillis,
        "BMP": bmp,
        "BMSLineaires": bms_lineaires,
        "BMSsup30": bms_sup30,
        "Reges": reges,
        "Codes": codes_eco,
        "acct_bv": acct_bv,
        "acct_bmp": acct_bmp,
        "acct_bms": acct_bms,
    }

    out_path = tables_brutes_pickle_path(rep_sav)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_pickle(out_path, result)
    print(f"Calculs termines -> {out_path}")
    return result
