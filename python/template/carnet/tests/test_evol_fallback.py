"""Tests politique fallback évolution (OPS-010)."""

from __future__ import annotations

import warnings
from types import SimpleNamespace

import pandas as pd

from python.template.carnet.chapitres.psdrf_Evol_common import (
    _pick_tableau_or_rebuild,
    resolve_evol_flux_inventory,
)
from python.template.carnet.chapitres.psdrf_Evol_Flux import _calcul_plac_remesure


def _flux_ctx(
    *,
    placettes: pd.DataFrame,
    arbres: pd.DataFrame,
    bmp: pd.DataFrame | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        num_disp=1,
        donnees={"Placettes": placettes},
        tables_brutes={
            "Arbres": arbres,
            "BMP": bmp if bmp is not None else pd.DataFrame(),
            "Perches": pd.DataFrame(),
            "Taillis": pd.DataFrame(),
            "BMSsup30": pd.DataFrame(),
        },
    )


def test_pick_tableau_or_rebuild_warns_and_uses_rebuild():
    ctx = SimpleNamespace()
    tableaux = {"psdrfDispBM_": pd.DataFrame()}
    rebuilt = pd.DataFrame({"Cycle": [1, 2], "VhaBMT": [1.0, 2.0]})

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = _pick_tableau_or_rebuild(
            ctx,
            tableaux,
            "psdrfDispBM_",
            lambda _c: rebuilt,
            [1, 2],
            section="BM",
        )
    assert len(out) == 2
    assert any("psdrfDispBM_" in str(w.message) for w in caught)


def test_resolve_evol_flux_inventory_partial_optional():
    cols = ["NumDisp", "NumPlac", "Cycle", "Nha", "Vha", "Cat", "EssReg", "EssRegPar", "Type", "Coupe", "IdArbre"]
    plac = pd.DataFrame(
        {
            "NumDisp": [1, 1],
            "NumPlac": ["A", "A"],
            "Cycle": [1, 2],
            "Gestion": ["Géré", "Géré"],
            "PoidsPlacette": [1.0, 1.0],
        }
    )
    arbres = pd.DataFrame(
        {
            "NumDisp": [1, 1],
            "NumPlac": ["A", "A"],
            "Cycle": [1, 2],
            "Nha": [1.0, 1.0],
            "Vha": [2.0, 2.0],
            "Cat": ["PB", "PB"],
            "EssReg": ["FEU", "FEU"],
            "EssRegPar": ["FEU", "FEU"],
            "Type": [pd.NA, pd.NA],
            "Coupe": [pd.NA, pd.NA],
            "IdArbre": ["1_1", "1_2"],
        }
    )
    ctx = _flux_ctx(placettes=plac, arbres=arbres, bmp=pd.DataFrame())

    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        tables, report = resolve_evol_flux_inventory(ctx, 1, 2)

    assert tables
    assert "BMP" in report["missing_optional"]
    assert tables["BMP"].empty
    assert list(tables["BMP"].columns) == cols


def test_resolve_evol_flux_inventory_missing_arbres():
    plac = pd.DataFrame(
        {
            "NumDisp": [1],
            "NumPlac": ["A"],
            "Cycle": [1],
            "Gestion": ["Géré"],
            "PoidsPlacette": [1.0],
        }
    )
    ctx = _flux_ctx(placettes=plac, arbres=pd.DataFrame())
    tables, report = resolve_evol_flux_inventory(ctx, 1, 2)
    assert not tables
    assert "Arbres" in report["missing_required"]


def test_calcul_plac_remesure_empty_bmp_uses_arbres_columns():
    cols = ["NumDisp", "NumPlac", "Cycle", "Nha", "Vha", "Cat", "EssReg", "EssRegPar", "Type", "Coupe"]
    arbres = pd.DataFrame({c: [1, 1] for c in cols})
    arbres["NumPlac"] = ["A", "A"]
    arbres["Cycle"] = [1, 2]
    plac = pd.DataFrame(
        {
            "NumDisp": [1],
            "NumPlac": ["A"],
            "Cycle": [2],
            "Gestion": ["Géré"],
        }
    )
    tab_ini, plac_cn = _calcul_plac_remesure(
        arbres,
        pd.DataFrame(),
        pd.DataFrame(),
        pd.DataFrame(),
        plac,
        2,
    )
    for c in cols:
        assert c in tab_ini.columns
    assert not tab_ini.empty


def test_calcul_plac_remesure_no_inventory_returns_empty():
    tab_ini, plac_cn = _calcul_plac_remesure(
        pd.DataFrame(),
        pd.DataFrame(),
        pd.DataFrame(),
        pd.DataFrame(),
        pd.DataFrame(),
        2,
    )
    assert tab_ini.empty and plac_cn.empty
