"""Paramètres métier : sources listes / dispositif / protocole."""

import pandas as pd

from python.script.metier_params import (
    DEFAULT_CAT_BREAKS,
    DIAM_BM_SPLIT,
    assign_cat_column,
    get_cat_breaks,
    living_wood_precomptable_threshold_series,
    mask_perches,
    mask_precomptables,
)


def _codes_cat(pb=18.0, bm=28.0, gb=48.0, tgb=68.0):
    return {
        "Cat": pd.DataFrame(
            [{"NumDisp": 1, "PB": pb, "BM": bm, "GB": gb, "TGB": tgb}]
        )
    }


def test_cat_breaks_from_listes():
    codes = _codes_cat()
    assert get_cat_breaks(codes, 1) == [0.0, 18.0, 28.0, 48.0, 68.0, 200.0]
    assert get_cat_breaks(None, None) == DEFAULT_CAT_BREAKS


def test_assign_cat_respects_num_disp():
    codes = {
        "Cat": pd.DataFrame(
            [
                {"NumDisp": 1, "PB": 17.5, "BM": 27.5, "GB": 47.5, "TGB": 67.5},
                {"NumDisp": 2, "PB": 20.0, "BM": 30.0, "GB": 50.0, "TGB": 70.0},
            ]
        )
    }
    df = pd.DataFrame(
        {
            "NumDisp": [1, 1, 2, 2],
            "Diam1": [10.0, 20.0, 10.0, 25.0],
        }
    )
    cat = assign_cat_column(df, codes=codes)
    assert cat.iloc[0] == "PER"
    assert cat.iloc[1] == "PB"
    assert cat.iloc[2] == "PER"
    assert cat.iloc[3] == "PB"


def test_living_threshold_diam_lim():
    df = pd.DataFrame({"DiamLim": [15.0], "Coeff": [1.8]})
    assert living_wood_precomptable_threshold_series(df).iloc[0] == 15.0


def test_living_threshold_coeff_fallback():
    df = pd.DataFrame({"DiamLim": [pd.NA], "Coeff": [1.75]})
    assert living_wood_precomptable_threshold_series(df).iloc[0] == 17.5


def test_living_threshold_default_30():
    df = pd.DataFrame({"DiamLim": [pd.NA], "Coeff": [pd.NA]})
    assert living_wood_precomptable_threshold_series(df).iloc[0] == 30.0


def test_perche_split_uses_living_rule():
    df = pd.DataFrame(
        {
            "Diam1": [14.0, 16.0, 25.0, 28.0],
            "DiamLim": [15.0, pd.NA, pd.NA, pd.NA],
            "Coeff": [1.8, 1.6, 1.6, pd.NA],
            "Type": [None, None, None, None],
        }
    )
    assert mask_perches(df).tolist() == [True, False, False, True]
    assert mask_precomptables(df).tolist() == [False, True, True, False]


def test_dead_wood_split_stays_at_30():
    assert DIAM_BM_SPLIT == 30.0
