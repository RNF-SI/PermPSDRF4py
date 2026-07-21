"""Régression : un intervalle inter-cycles nul ne doit pas produire d'accroissement infini.

Quand deux relevés d'une même placette portent la même année, ``Inter`` vaut 0.
La division par cet intervalle donnait ±Inf, qui se propageait dans
AcctD/AcctV/AcctG et faisait échouer le tracé du carnet
(« Axis limits cannot be NaN or Inf »).
"""

import numpy as np
import pandas as pd

from python.script.calculs_core import calculs_acct_bv


def _arbres_deux_cycles():
    """Un arbre mesuré sur deux cycles, diamètre passant de 30 à 34 cm."""
    lignes = []
    for cycle, diam, gha, vha in ((1, 30.0, 0.7, 5.0), (2, 34.0, 0.9, 7.0)):
        lignes.append({
            "NumDisp": 1,
            "NumPlac": "1",
            "NumArbre": 1,
            "IdArbre": "1-1-1",
            "Cycle": cycle,
            "Essence": "HET",
            "EssReg": "HET",
            "Azimut": 45.0,
            "Dist": 7.0,
            "Diam": diam,
            "Classe": 30.0,
            "Nha": 14.0,
            "Gha": gha,
            "Vha": vha,
            "Type": np.nan,
            "Coupe": np.nan,
            "Limite": np.nan,
            "Taillis": False,
        })
    return pd.DataFrame(lignes)


def _cycles_inv(annee_cycle1, annee_cycle2):
    return pd.DataFrame([
        {"NumDisp": 1, "NumPlac": "1", "Cycle": 1, "Annee": annee_cycle1},
        {"NumDisp": 1, "NumPlac": "1", "Cycle": 2, "Annee": annee_cycle2},
    ])


def test_intervalle_normal_donne_l_accroissement_attendu():
    out, _ = calculs_acct_bv(
        _arbres_deux_cycles(), 2, _cycles_inv(2010, 2020)
    )
    acct_d = out.loc[out["Cycle"] == 2, "AcctD"]
    # (34 - 30) / 10 ans
    assert acct_d.iloc[0] == 0.4


def test_intervalle_nul_ne_produit_pas_d_infini():
    out, acct = calculs_acct_bv(
        _arbres_deux_cycles(), 2, _cycles_inv(2010, 2010)
    )
    for col in ("AcctD", "AcctGper", "AcctVper"):
        valeurs = pd.to_numeric(out[col], errors="coerce").dropna()
        assert np.isfinite(valeurs).all(), f"{col} contient une valeur infinie"
    # L'intervalle nul est traité comme inconnu, pas comme un accroissement réel.
    assert not np.isinf(pd.to_numeric(acct["Acct_Diam"], errors="coerce").dropna()).any()
