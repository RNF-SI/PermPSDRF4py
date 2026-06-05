"""Tests garde-fou EssReg bois mort (OPS-013)."""

from __future__ import annotations

import warnings

import pandas as pd

from python.template.carnet.bm_essreg_guard import (
    aggregate_essreg_classe_by_classe,
    aggregate_essreg_classe_by_essreg,
    bm_naive_sum_all_rows,
    device_vhabmt_from_table,
    essreg_export_notice,
    is_bm_essreg_export_table,
    prepend_export_notice,
    warn_if_naive_essreg_classe_inflated,
)


def _sample_essreg_classe() -> pd.DataFrame:
    """Deux EssReg × deux classes — somme naïve = 20, total dispositif de référence = 10."""
    return pd.DataFrame(
      {
          "EssReg": ["FEU", "FEU", "RES", "RES"],
          "Classe": [10.0, 20.0, 10.0, 20.0],
          "BMSinf": [2, 3, 2, 3],
          "BMSsup": [0, 0, 0, 0],
          "BMPinf": [0, 0, 0, 0],
          "BMPsup": [5, 0, 5, 0],
      }
  )


def test_naive_sum_inflates_vs_device_total():
    df = _sample_essreg_classe()
    assert bm_naive_sum_all_rows(df) == 20.0
    ref = device_vhabmt_from_table(pd.DataFrame({"VhaBMT": [10.0]}))
    assert ref == 10.0


def test_aggregate_by_essreg_for_compo():
    df = _sample_essreg_classe()
    out = aggregate_essreg_classe_by_essreg(df)
    assert set(out["EssReg"]) == {"FEU", "RES"}
    assert float(out.loc[out["EssReg"] == "FEU", "Vha"].iloc[0]) == 10.0


def test_aggregate_by_classe_for_structure():
    df = _sample_essreg_classe()
    out = aggregate_essreg_classe_by_classe(df)
    assert len(out) == 2
    row10 = out[out["Classe"] == 10.0].iloc[0]
    assert float(row10["VhaBMT"]) == 14.0


def test_warn_on_inflated_naive_sum():
    df = _sample_essreg_classe()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        warn_if_naive_essreg_classe_inflated(df, 10.0, context="test")
    assert any("somme brute" in str(w.message).lower() for w in caught)


def test_export_table_detection_and_notice():
    assert is_bm_essreg_export_table("psdrfDispBM_EssRegClasse")
    assert not is_bm_essreg_export_table("psdrfDispBM_Classe")
    df = prepend_export_notice(pd.DataFrame({"A": [1], "B": [2]}))
    assert essreg_export_notice() in str(df.iloc[0, 0])
