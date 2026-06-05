"""Tests libellés export Excel (miroir R)."""

from python.script.tables2xls_labels import (
    build_result_label,
    group_tables_for_summary,
    split_table_name,
)


def test_split_table_name_disp_tot():
    pop, grp, car = split_table_name("psdrfDispTot_Essence")
    assert pop == ["Tot"]
    assert grp == ["Disp"]
    assert car == ["Essence"]


def test_build_result_label_pla_tot():
    lbl = build_result_label("psdrfPlaTot_")
    assert "par placettes" in lbl
    assert "toutes tiges confondues" in lbl


def test_group_tables_plot_section():
    tables = ["psdrfPlaTot_", "psdrfDispTot_Essence"]
    labels = [build_result_label(t) for t in tables]
    grouped = group_tables_for_summary(tables, labels)
    assert "Résultats par placettes" in grouped
    assert "psdrfPlaTot_" in grouped["Résultats par placettes"]
