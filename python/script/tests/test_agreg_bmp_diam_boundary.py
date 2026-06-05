"""OPS-001 : frontière BMPinf / BMPsup au diamètre 30 cm."""

from __future__ import annotations

import pandas as pd
import pytest

from python.script.agreg_core import prepare_population_tables


def _minimal_bmp_table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "NumDisp": [1, 1, 1],
            "NumPlac": [1, 1, 1],
            "Cycle": [1, 1, 1],
            "Type": ["FUT", "FUT", "FUT"],
            "Essence": ["BE", "BE", "BE"],
            "EssReg": ["BE", "BE", "BE"],
            "EssRegPar": ["BE", "BE", "BE"],
            "StadeD": [pd.NA, pd.NA, pd.NA],
            "StadeE": [pd.NA, pd.NA, pd.NA],
            "Classe": [pd.NA, pd.NA, pd.NA],
            "Cat": [pd.NA, pd.NA, pd.NA],
            "Vha": [1.0, 2.0, 3.0],
            "Gha": [pd.NA, pd.NA, pd.NA],
            "AcctVper": [pd.NA, pd.NA, pd.NA],
            "AcctGper": [pd.NA, pd.NA, pd.NA],
            "Coupe": [pd.NA, pd.NA, pd.NA],
            "Diam": [29.9, 30.0, 30.1],
        }
    )


def test_bmp_diam_boundary_partition():
    """Chaque ligne BMP est affectée à BMPinf ou BMPsup, sans perte à Diam==30."""
    tables = {
        "BMP": _minimal_bmp_table(),
        "Arbres": pd.DataFrame(),
        "Perches": pd.DataFrame(),
        "Taillis": pd.DataFrame(),
        "Codes": pd.DataFrame(),
        "BMSsup30": pd.DataFrame(),
        "BMSLineaires": pd.DataFrame(),
        "Reges": pd.DataFrame(),
    }
    out = prepare_population_tables(tables, last_cycle=1)
    t_bm = out["tBM"]
    assert not t_bm.empty

    bmp_inf = float(t_bm["BMPinf"].sum())
    bmp_sup = float(t_bm["BMPsup"].sum())
    assert bmp_inf == pytest.approx(1.0)
    assert bmp_sup == pytest.approx(5.0)
    assert bmp_inf + bmp_sup == pytest.approx(6.0)
