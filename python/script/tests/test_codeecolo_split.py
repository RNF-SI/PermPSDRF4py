"""OPS-004 : éclatement idempotent des CodeEcolo composites."""

from __future__ import annotations

import pandas as pd
import pytest

from python.script.codeecolo_split import (
    explode_codeecolo_dataframe,
    is_composite_codeecolo,
    split_codeecolo_units,
)


def test_split_composite_with_ref():
    assert split_codeecolo_units("efi EP11-EP21") == ["efi EP11", "efi EP21"]


def test_split_composite_without_ref():
    assert split_codeecolo_units("EP11-EP21") == ["EP11", "EP21"]


def test_split_unitary_unchanged():
    assert split_codeecolo_units("efi EP11") == ["efi EP11"]
    assert not is_composite_codeecolo("efi EP11")


def test_explode_composite_row_count():
    df = pd.DataFrame(
        {
            "NumArbre": [1],
            "CodeEcolo": ["efi EP11-EP21"],
            "Nha": [10.0],
        }
    )
    out = explode_codeecolo_dataframe(df, warn_if_expanded=False)
    assert len(out) == 2
    assert set(out["CodeEcolo"]) == {"efi EP11", "efi EP21"}
    assert out["Nha"].tolist() == [10.0, 10.0]


def test_explode_idempotent():
    df = pd.DataFrame(
        {
            "CodeEcolo": ["efi EP11", "efi EP21"],
            "Nha": [5.0, 6.0],
        }
    )
    once = explode_codeecolo_dataframe(df, warn_if_expanded=False)
    twice = explode_codeecolo_dataframe(once, warn_if_expanded=False)
    pd.testing.assert_frame_equal(once.reset_index(drop=True), twice.reset_index(drop=True))


def test_explode_twice_on_composite_stable_units():
    """Deux passes sur un composite : même découpe, pas de multiplication exponentielle."""
    df = pd.DataFrame({"CodeEcolo": ["efi EP11-EP21"], "Nha": [1.0]})
    once = explode_codeecolo_dataframe(df, warn_if_expanded=False)
    twice = explode_codeecolo_dataframe(once, warn_if_expanded=False)
    assert len(once) == 2
    assert len(twice) == 2


def test_agreg_guard_matches_calculs_split():
    """prepare_population_tables n'augmente pas les lignes si Codes déjà unitaires."""
    from python.script.agreg_core import prepare_population_tables

    codes = pd.DataFrame(
        {
            "NumDisp": [1, 1],
            "NumPlac": [1, 1],
            "NumArbre": [10, 10],
            "Cycle": [1, 1],
            "Essence": ["BE", "BE"],
            "EssReg": ["BE", "BE"],
            "EssRegPar": ["BE", "BE"],
            "Classe": ["PB", "PB"],
            "Cat": ["PB", "PB"],
            "CodeEcolo": ["efi EP11", "efi EP21"],
            "Nha": [3.0, 3.0],
            "Gha": [1.0, 1.0],
            "Vha": [2.0, 2.0],
            "VhaIFN": [0.0, 0.0],
        }
    )
    tables = {
        "Arbres": pd.DataFrame(),
        "Perches": pd.DataFrame(),
        "Taillis": pd.DataFrame(),
        "Codes": codes,
        "BMSsup30": pd.DataFrame(),
        "BMSLineaires": pd.DataFrame(),
        "BMP": pd.DataFrame(),
        "Reges": pd.DataFrame(),
    }
    out = prepare_population_tables(tables, last_cycle=1)
    t_codes = out["tCodes"]
    assert len(t_codes) == 2
