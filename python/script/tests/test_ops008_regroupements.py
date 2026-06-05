"""OPS-008 : regroupements multiples réduits (warning explicite)."""

from __future__ import annotations

import pandas as pd
import pytest

from python.script.psdrf_agreg_placettes import _normalize_results_by_group


def test_normalize_multiple_group_columns_warns_and_keeps_first():
    plac = pd.DataFrame(
        {
            "NumDisp": [1],
            "NumPlac": [1],
            "Cycle": [1],
            "Strate": ["A"],
            "Habitat": ["H"],
        }
    )
    req = pd.DataFrame({"V1": ["Disp"], "V2": ["Strate"], "V3": ["Habitat"]})
    with pytest.warns(UserWarning, match="Regroupement multiple"):
        out = _normalize_results_by_group(req, plac)
    # Toujours Disp + première variable demandée (sans croisement)
    assert out.iloc[0]["V1"] == "Disp"
    assert out.iloc[1]["V1"] == "Disp"
    assert out.iloc[1]["V2"] == "Strate"


def test_normalize_multiple_group_columns_honors_keep_group():
    plac = pd.DataFrame(
        {
            "NumDisp": [1],
            "NumPlac": [1],
            "Cycle": [1],
            "Strate": ["A"],
            "Habitat": ["H"],
        }
    )
    req = pd.DataFrame({"V1": ["Disp"], "V2": ["Strate"], "V3": ["Habitat"]})
    with pytest.warns(UserWarning, match="Regroupement multiple"):
        out = _normalize_results_by_group(
            req, plac, preferred_group_to_keep="Habitat"
        )
    assert out.iloc[1]["V2"] == "Habitat"

