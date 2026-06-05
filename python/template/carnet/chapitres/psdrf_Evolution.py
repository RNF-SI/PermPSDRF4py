"""Partie Evolution du carnet PSDRF (≥ 2 cycles d'inventaire)."""

from __future__ import annotations

from python.template.carnet.context import CarnetContext
from python.script.psdrf_dispositif import get_disp_cycles
from python.template.carnet.chapitres.psdrf_Evol_BM import build_evol_bm_section_tex
from python.template.carnet.chapitres.psdrf_Evol_BV import build_evol_bv_section_tex
from python.template.carnet.chapitres.psdrf_Evol_DMH import build_evol_dmh_section_tex
from python.template.carnet.chapitres.psdrf_Evol_Flux import build_evol_flux_section_tex


def build_evolution_part_tex(ctx: CarnetContext) -> str:
    """
    Assemble \\part{Evolution} et les chapitres Bois vivant / Bois mort / DMH / Flux.
    Parité psdrf_Carnet_V3.Rnw (chunk Evol).
    """
    cycles = get_disp_cycles(ctx.donnees, [ctx.num_disp])
    if len(cycles) < 2:
        return ""

    bv = build_evol_bv_section_tex(ctx)
    bm = build_evol_bm_section_tex(ctx)
    flux = build_evol_flux_section_tex(ctx)
    dmh = build_evol_dmh_section_tex(ctx)
    if not bv and not bm and not dmh and not flux:
        return ""

    parts = ["\\part{Evolution}\n\n"]
    if bv:
        parts.append("\\chapter{Bois vivant}\n\n")
        parts.append(bv)
    if bm:
        parts.append("\\chapter{Bois Mort}\n\n")
        parts.append(bm)
    if dmh:
        parts.append("\\chapter{Dendromicrohabitats}\n\n")
        parts.append(dmh)
    if flux:
        parts.append("\\chapter{Flux}\n\n")
        parts.append(flux)
    return "".join(parts)
