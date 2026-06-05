"""Tests utilitaires regroupement carnet (OPS-006)."""

from __future__ import annotations

import pandas as pd

from python.template.carnet.carnet_group_utils import (
    latex_group_data_insufficient_notice,
    subset_group_tables,
)


def test_subset_detects_missing_group_column():
    tableaux = {
        "psdrfDispStrateTot_": pd.DataFrame(
            {"Cycle": [1, 1], "Nha": [10.0, 20.0]}
        ),
    }
    out, insufficient = subset_group_tables(
        tableaux, "Strate", "A", ["psdrfDispTot_"]
    )
    assert insufficient is True
    assert len(out["psdrfDispTot_"]) == 2


def test_subset_ok_when_group_column_present():
    tableaux = {
        "psdrfDispStrateTot_": pd.DataFrame(
            {
                "Strate": ["A", "B", "A"],
                "Cycle": [1, 1, 1],
                "Nha": [10.0, 20.0, 30.0],
            }
        ),
    }
    out, insufficient = subset_group_tables(
        tableaux, "Strate", "A", ["psdrfDispTot_"]
    )
    assert insufficient is False
    assert len(out["psdrfDispTot_"]) == 2


def test_latex_notice_contains_message():
    tex = latex_group_data_insufficient_notice()
    assert "Jeux de données insuffisants" in tex
