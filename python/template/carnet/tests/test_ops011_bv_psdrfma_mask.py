"""Tests masquage sections BV PSDRFMA (OPS-011 option A)."""

from __future__ import annotations

from types import SimpleNamespace

import pandas as pd

from python.template.carnet.chapitres.psdrf_BV import (
    _build_bv_etat_sanitaire_section_tex,
    _build_bv_hauteurs_section_tex,
    _bv_psdrfma_etat_sanitaire_ready,
    _bv_psdrfma_hauteurs_ready,
    _is_psdrfma_monitor,
)


def _psdrfma_ctx() -> SimpleNamespace:
    return SimpleNamespace(
        num_disp=1,
        bilan_cycle=2,
        codes={
            "CyclesCodes": pd.DataFrame(
                {
                    "NumDisp": [1],
                    "Cycle": [2],
                    "Monitor": ["PSDRF Alluvial"],
                }
            )
        },
    )


def test_psdrfma_monitor_detected():
    assert _is_psdrfma_monitor(_psdrfma_ctx()) is True


def test_hauteurs_and_etat_not_ready_option_a():
    ctx = _psdrfma_ctx()
    assert _bv_psdrfma_hauteurs_ready(ctx) is False
    assert _bv_psdrfma_etat_sanitaire_ready(ctx) is False


def test_psdrfma_sections_omitted_not_placeholder():
    ctx = _psdrfma_ctx()
    lid = "1"
    assert _build_bv_hauteurs_section_tex(ctx, lid) == ""
    assert _build_bv_etat_sanitaire_section_tex(ctx, lid) == ""
    tex = _build_bv_hauteurs_section_tex(ctx, lid) + _build_bv_etat_sanitaire_section_tex(
        ctx, lid
    )
    assert "branchées" not in tex
    assert "\\subsection{Hauteurs}" not in tex
    assert "\\subsection{Etat sanitaire}" not in tex
