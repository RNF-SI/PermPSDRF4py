"""Tests extension sélection par groupe (--include-groups)."""

from python.script.psdrf_tables2xls import (
    expand_selection_with_groups,
    _discover_regroups_in_tables,
)


def test_expand_strate_from_pla():
    avail = {
        "psdrfPlaTot_Essence",
        "psdrfDispTot_Essence",
        "psdrfDispStrateTot_Essence",
        "psdrfDispHabitatTot_Essence",
    }
    out = expand_selection_with_groups(
        ["psdrfPlaTot_Essence"], ["Strate"], avail
    )
    assert out == [
        "psdrfPlaTot_Essence",
        "psdrfDispTot_Essence",
        "psdrfDispStrateTot_Essence",
    ]


def test_discover_regroups():
    avail = [
        "psdrfDispTot_",
        "psdrfDispStrateTot_",
        "psdrfDispHabitatFpied_Cat",
    ]
    reg = _discover_regroups_in_tables(avail)
    assert ["Disp", "Strate"] in reg
    assert ["Disp", "Habitat"] in reg
