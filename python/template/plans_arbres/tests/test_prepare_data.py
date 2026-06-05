"""Tests unitaires — préparation plans d'arbres."""

import numpy as np

from python.template.plans_arbres.essence_palette import (
    build_distinct_essence_palette,
    is_valid_essence,
)
from python.template.plans_arbres.prepare_data import (
    DIAM_SIZE_VISUAL_FACTOR,
    RATIO_TTGB_PER,
    SIZE_PER_POINTS2,
    TTGB_DIAM_CM,
    _type_to_shape,
    diam_class_legend_entries,
    diam_cm_to_point_size,
    per_diam_ref_cm,
    resolve_plot_color,
    skip_placette_plot,
)


def test_type_to_shape():
    assert _type_to_shape(None) == 21
    assert _type_to_shape(1) == 22
    assert _type_to_shape(2) == 24
    assert _type_to_shape(4) == 25
    assert _type_to_shape("vivant") == 21
    assert _type_to_shape("A") == 22


def test_resolve_plot_color_r_names():
    assert resolve_plot_color("cyan4").startswith("#")
    assert resolve_plot_color("gray80").startswith("#")


def test_skip_placette_single_diam():
    import pandas as pd

    p = pd.DataFrame({"Diam1": [30.0, 30.0]})
    assert skip_placette_plot(p) is True
    p2 = pd.DataFrame({"Diam1": [30.0, 40.0]})
    assert skip_placette_plot(p2) is False


def test_ttgb_ratio_per_surface():
    s_per = diam_cm_to_point_size(np.array([per_diam_ref_cm()]))[0]
    s_ttgb = diam_cm_to_point_size(np.array([TTGB_DIAM_CM]))[0]
    assert s_per == SIZE_PER_POINTS2 * DIAM_SIZE_VISUAL_FACTOR
    assert abs(s_ttgb / s_per - RATIO_TTGB_PER) < 1e-6


def test_diam_scale_spreads_large_trees():
    diam = np.array([15.0, 82.0, 95.0, 110.0])
    sizes = diam_cm_to_point_size(diam)
    assert sizes[3] > sizes[2] > sizes[1] > sizes[0]
    assert sizes[3] / sizes[0] >= 12.0


def test_power_curve_beats_linear_midspan():
    """À diamètre intermédiaire, la loi puissance reste plus petite qu'une linéaire."""
    d_mid = per_diam_ref_cm() + (TTGB_DIAM_CM - per_diam_ref_cm()) / 2
    s_pow = float(diam_cm_to_point_size(np.array([d_mid]))[0])
    s_per = SIZE_PER_POINTS2
    s_ttgb = SIZE_PER_POINTS2 * RATIO_TTGB_PER
    s_lin = s_per + 0.5 * (s_ttgb - s_per)
    assert s_pow < s_lin


def test_diam_class_legend_has_ttgb():
    entries = diam_class_legend_entries({}, 40)
    labels = [e[0] for e in entries]
    assert labels == ["PER", "PB", "BM", "GB", "TGB", "TTGB"]
    assert entries[-1][1] == int(TTGB_DIAM_CM)


def test_distinct_essence_palette():
    pal = build_distinct_essence_palette(["CH", "FP", "CH"])
    assert pal["CH"] == pal["CH"]
    assert pal["CH"] != pal["FP"]
    assert len(pal) == 2


def test_epi_sp_hints_are_far_apart():
    from python.template.plans_arbres.essence_palette import (
        _hue_distance,
        load_essence_hints,
    )

    hints = load_essence_hints()
    if "EPI" in hints and "S.P" in hints:
        assert _hue_distance(hints["EPI"], hints["S.P"]) > 0.25
    pal = build_distinct_essence_palette(["EPI", "S.P", "FP", "CH", "HE"])
    hues = {_hue_distance(pal[a], pal[b]) for a in pal for b in pal if a < b}
    assert max(hues) > 0.15


def test_swatch_spans_hue_wheel():
    from python.template.plans_arbres.essence_palette import (
        _hue_distance,
        load_essence_swatch,
    )

    sw = load_essence_swatch()
    assert len(sw) >= 20
    assert _hue_distance(sw[0], sw[len(sw) // 2]) > 0.2


def test_is_valid_essence_rejects_nan_string():
    assert is_valid_essence("CH") is True
    assert is_valid_essence("nan") is False
