"""Tests ordre des colonnes à l'export Excel."""

import pandas as pd

from python.script.psdrf_tables2xls import reorder_columns_for_export


def test_reorder_den_with_acct_before_cv():
    """Cas dispositif 40 : Acct* mélangés aux volumes, puis CV/Er."""
    df = pd.DataFrame(
        columns=[
            "NumDisp",
            "Cycle",
            "Disp",
            "AcctG",
            "AcctGper",
            "AcctV",
            "AcctVper",
            "Gha",
            "Nha",
            "Vha",
            "VhaIFN",
            "CV_Gha",
            "Er_Nha",
            "PoidsPlacettes",
        ]
    )
    out = reorder_columns_for_export(df)
    assert out.columns.tolist() == [
        "NumDisp",
        "Cycle",
        "Disp",
        "Nha",
        "Gha",
        "Vha",
        "VhaIFN",
        "AcctG",
        "AcctGper",
        "AcctV",
        "AcctVper",
        "CV_Gha",
        "Er_Nha",
        "PoidsPlacettes",
    ]


def test_reorder_tot_essence_categories_then_metrics():
    df = pd.DataFrame(
        columns=[
            "NumDisp",
            "Cycle",
            "Essence",
            "Disp",
            "Gha",
            "Nha",
            "Vha",
            "VhaIFN",
            "CV_Gha",
            "Er_Nha",
            "NbrePlacettes",
        ]
    )
    out = reorder_columns_for_export(df)
    assert out.columns.tolist() == [
        "NumDisp",
        "Cycle",
        "Essence",
        "Disp",
        "Nha",
        "Gha",
        "Vha",
        "VhaIFN",
        "CV_Gha",
        "Er_Nha",
        "NbrePlacettes",
    ]


def test_reorder_bm_other_volumes_before_cv():
    df = pd.DataFrame(
        columns=[
            "NumDisp",
            "Cycle",
            "EssReg",
            "Classe",
            "Disp",
            "BMPinf",
            "VhaBMT",
            "CV_BMPinf",
            "Er_VhaBMT",
        ]
    )
    out = reorder_columns_for_export(df)
    assert out.columns.tolist() == [
        "NumDisp",
        "Cycle",
        "EssReg",
        "Classe",
        "Disp",
        "BMPinf",
        "VhaBMT",
        "CV_BMPinf",
        "Er_VhaBMT",
    ]
