"""Assemblage PDF multi-placettes."""

from __future__ import annotations

import logging
from pathlib import Path

from python.template.plans_arbres.context import PlansArbresContext, plans_arbres_pdf_path
from python.template.plans_arbres.plot_placette import draw_placette_plan
from python.template.plans_arbres.prepare_data import (
    build_arbres_table,
    build_pdf_essence_palette,
    skip_placette_plot,
    warn_empty_diam_placette,
)

logger = logging.getLogger(__name__)


def build_plans_arbres_pdf(ctx: PlansArbresContext) -> Path:
    """Produit le PDF {num}_plans_arbres_{annee}.pdf."""
    try:
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_pdf import PdfPages
    except ModuleNotFoundError as exc:
        raise ImportError(
            "matplotlib est requis pour les plans d'arbres. "
            "pip install matplotlib"
        ) from exc

    t1 = build_arbres_table(ctx)
    palette = build_pdf_essence_palette(t1, ctx.output_dir)
    list_plac = sorted(t1["NumPlac"].dropna().unique().tolist())
    warn_plac: list = []

    out_path = plans_arbres_pdf_path(ctx)
    (ctx.output_dir / "figures").mkdir(parents=True, exist_ok=True)

    with PdfPages(out_path) as pdf:
        for plac in list_plac:
            p = t1[t1["NumPlac"] == plac].copy()
            if skip_placette_plot(p):
                if warn_empty_diam_placette(p):
                    warn_plac.append(plac)
                continue
            fig, ax = plt.subplots(
                figsize=(8.5, 9.0),
                subplot_kw={"projection": "polar"},
            )
            fig.subplots_adjust(bottom=0.22, top=0.92)
            ok = draw_placette_plan(fig, ax, p, ctx, plac, palette)
            if not ok:
                plt.close(fig)
                continue
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)

    if warn_plac:
        plac_ids = sorted(set(warn_plac))
        if len(plac_ids) > 1:
            logger.warning(
                "Les placettes N° %s n'ont aucun Diam1 non vide. "
                "Pas de plans créés pour ces placettes.",
                ",".join(str(x) for x in plac_ids),
            )
        else:
            logger.warning(
                "La placette N° %s n'a aucun Diam1 non vide. "
                "Pas de plan créé pour cette placette.",
                plac_ids[0],
            )

    return out_path
