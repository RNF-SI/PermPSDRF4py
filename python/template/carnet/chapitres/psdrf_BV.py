"""Chapitre Bois vivant (BV) pour le carnet PSDRF."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from python.template.carnet.context import CarnetContext
from python.template.carnet.latex_util import includegraphics_if_exists
from python.template.carnet.carnet_group_utils import (
    latex_group_data_insufficient_notice,
    subset_group_tables as _subset_group_tables_impl,
)
from python.template.carnet.carnet_utils import pick_cycle as _pick_cycle, safe_slug as _safe_slug
from python.template.carnet.carnet_texts import (
    BV_GROUP_QUOTE,
    CAPTION_BV_CLASSE,
    CAPTION_BV_COMPO,
    CAPTION_BV_COMPO_GLOBAL,
    CAPTION_BV_COMPO_NG,
    CAPTION_BV_DENDRO,
    CAPTION_BV_GRAPH_DENDRO,
    caption_bv_structure,
    CAPTION_BV_TAB_COMPO,
    FOOTNOTE_BV_BOX,
    FOOTNOTE_BV_CV,
    FOOTNOTE_BV_ER,
    IC_CAPTION_OK,
)
from python.template.carnet.colors import build_essreg_palette
from python.template.carnet.ic_errorbars import plot_ic95_errorbars_aligned as _plot_ic95_errorbars_aligned


CAT_ORDER = ["PER", "PB", "BM", "GB", "TGB"]
GROUP_COLUMNS = ["Strate", "Habitat", "Groupe", "Groupe1", "Groupe2", "Gestion"]
MIN_GROUP_PLOTS = 2

# Alias locaux (historique) — textes dans carnet_texts.py
_CAPTION_DENDRO = CAPTION_BV_DENDRO
_CAPTION_GRAPH_DENDRO = CAPTION_BV_GRAPH_DENDRO
_CAPTION_CLASSE = CAPTION_BV_CLASSE
_CAPTION_COMPO_GLOBAL = CAPTION_BV_COMPO_GLOBAL
_CAPTION_COMPO = CAPTION_BV_COMPO
_CAPTION_TAB_COMPO = CAPTION_BV_TAB_COMPO
_CAPTION_COMPO_NG = CAPTION_BV_COMPO_NG
_FOOTNOTE_CV = FOOTNOTE_BV_CV
_FOOTNOTE_ER = FOOTNOTE_BV_ER
_FOOTNOTE_BOX = FOOTNOTE_BV_BOX
_IC_LEGEND_FIG = IC_CAPTION_OK
_GROUP_QUOTE = BV_GROUP_QUOTE


def _bv_figure_suffix(ctx: CarnetContext, suffix: str | None = None) -> str:
    """Nom de fichier figure unique par dispositif et cycle de bilan."""
    return suffix or f"disp{ctx.num_disp}_c{ctx.bilan_cycle}"


def _bv_quote_group(group_col: str | None = None) -> str:
    if not group_col:
        return "le dispositif"
    return _GROUP_QUOTE.get(group_col, "ce regroupement")


def _count_sampled_species(tableaux: dict, ctx: CarnetContext) -> int | None:
    """Nombre d'espèces (noms) échantillonnées — logique proche du chunk Listes R."""
    ess: set[str] = set()
    t_tot = _pick_cycle(
        tableaux.get("psdrfDispTot_Essence", pd.DataFrame()), ctx.bilan_cycle
    )
    t_rege = _pick_cycle(
        tableaux.get("psdrfDispRege_Essence", pd.DataFrame()), ctx.bilan_cycle
    )
    for t in (t_tot, t_rege):
        if isinstance(t, pd.DataFrame) and not t.empty and "Essence" in t.columns:
            ess.update(t["Essence"].dropna().astype(str).unique().tolist())
    if not ess:
        return None
    code_ess = ctx.codes.get("CodeEssence")
    if isinstance(code_ess, pd.DataFrame) and {"Essence", "Nom"}.issubset(code_ess.columns):
        sub = code_ess[code_ess["Essence"].astype(str).isin(ess)]
        if not sub.empty:
            return int(sub["Nom"].dropna().nunique())
    return len(ess)


def _load_bv_tables(ctx: CarnetContext) -> tuple[dict, dict]:
    te = ctx.tables_elab
    tep = ctx.tables_elab_plac
    tableaux = te.get("Tableaux", {}) if isinstance(te, dict) else {}
    tab_pla = tep.get("TabPla", {}) if isinstance(tep, dict) else {}
    return tableaux, tab_pla


def _is_psdrfma_monitor(ctx: CarnetContext) -> bool:
    """
    Parité R (psdrf_Carnet_V3.Rnw):
    Eval_PSDRFMA = TRUE si Monitor in c("PSDRF Alluvial", "PFA").
    """
    cyc = ctx.codes.get("CyclesCodes")
    if not isinstance(cyc, pd.DataFrame) or cyc.empty:
        return False
    need = {"NumDisp", "Monitor"}
    if not need.issubset(cyc.columns):
        return False
    sub = cyc[cyc["NumDisp"] == ctx.num_disp].copy()
    if "Cycle" in sub.columns:
        sub = sub[sub["Cycle"] == ctx.bilan_cycle]
    mons = (
        sub["Monitor"].dropna().astype(str).str.strip().unique().tolist()
        if "Monitor" in sub.columns
        else []
    )
    return any(m in ("PSDRF Alluvial", "PFA") for m in mons)


def _bv_psdrfma_hauteurs_ready(ctx: CarnetContext) -> bool:
    """
    True si la sous-section Hauteurs peut être rendue (OPS-011).

    Option A : masquage tant que le portage du chunk R ``Hauteurs`` n'est pas fait.
    """
    return False


def _bv_psdrfma_etat_sanitaire_ready(ctx: CarnetContext) -> bool:
    """
    True si la sous-section État sanitaire peut être rendue (OPS-011).

    Option A : masquage tant que le portage du chunk R ``Etat_Sanitaire`` n'est pas fait.
    """
    return False


def _build_bv_hauteurs_section_tex(ctx: CarnetContext, lid: str) -> str:
    """Sous-section Hauteurs (PSDRFMA uniquement) ; chaîne vide si non disponible."""
    if not _is_psdrfma_monitor(ctx) or not _bv_psdrfma_hauteurs_ready(ctx):
        return ""
    return ""  # futur : figure diamètre × hauteur (cf. template/psdrf_BV.Rnw)


def _build_bv_etat_sanitaire_section_tex(ctx: CarnetContext, lid: str) -> str:
    """Sous-section État sanitaire (PSDRFMA uniquement) ; chaîne vide si non disponible."""
    if not _is_psdrfma_monitor(ctx) or not _bv_psdrfma_etat_sanitaire_ready(ctx):
        return ""
    return ""  # futur : diagrammes CodeSanit (cf. template/psdrf_BV.Rnw)


def _latex_escape_min(text: object) -> str:
    s = str(text)
    return (
        s.replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("_", r"\_")
        .replace("#", r"\#")
        .replace("{", r"\{")
        .replace("}", r"\}")
    )


def _build_group_blocks(ctx: CarnetContext) -> str:
    """
    Reproduit la logique R "global puis groupes", sans croisements.
    Pour ce lot, on ajoute les sections de regroupement et le contrôle d'effectif.
    """
    plac = ctx.donnees.get("Placettes")
    if not isinstance(plac, pd.DataFrame) or plac.empty:
        return ""
    need = {"NumDisp", "NumPlac", "Cycle"}
    if not need.issubset(plac.columns):
        return ""
    sub = plac[plac["NumDisp"] == ctx.num_disp].copy()
    if "Cycle" in sub.columns:
        sub = sub[sub["Cycle"] == ctx.bilan_cycle]
    if sub.empty:
        return ""

    return _build_group_analyses(ctx)


_BV_GROUP_TABLE_BASES = [
    "psdrfDispTot_",
    "psdrfDispTot_Cat",
    "psdrfDispFpied_Cat",
    "psdrfDispDen_",
    "psdrfDispTaillis_",
    "psdrfDispTot_Classe",
    "psdrfDispFpied_Classe",
    "psdrfDispTaillis_Classe",
    "psdrfDispFpied_EssenceCat",
    "psdrfDispDen_Essence",
    "psdrfDispTaillis_Essence",
    "psdrfDispRege_Essence",
    "psdrfDispTot_EssReg",
    "psdrfDispTot_EssRegCat",
]


def _group_plot_ids(ctx: CarnetContext, group_col: str, group_val: str) -> list[str]:
    plac = ctx.donnees.get("Placettes")
    if not isinstance(plac, pd.DataFrame) or plac.empty:
        return []
    if group_col not in plac.columns:
        return []
    d = plac[plac["NumDisp"] == ctx.num_disp].copy()
    if "Cycle" in d.columns:
        d = d[d["Cycle"] == ctx.bilan_cycle]
    d = d[d[group_col].astype(str) == str(group_val)]
    if "NumPlac" not in d.columns:
        return []
    return d["NumPlac"].astype(str).dropna().unique().tolist()


def _render_bv_group_section(
    ctx: CarnetContext,
    grouped_tables: dict,
    plot_ids: list[str],
    *,
    group_col: str,
    group_val: str,
) -> str:
    suffix = f"{group_col}_{_safe_slug(group_val)}_c{ctx.bilan_cycle}"
    label_suffix = _safe_slug(suffix)

    tot = _pick_cycle(grouped_tables.get("psdrfDispTot_", pd.DataFrame()), ctx.bilan_cycle)
    tot_cat = _pick_cycle(grouped_tables.get("psdrfDispTot_Cat", pd.DataFrame()), ctx.bilan_cycle)
    fpied_cat = _pick_cycle(grouped_tables.get("psdrfDispFpied_Cat", pd.DataFrame()), ctx.bilan_cycle)
    den = _pick_cycle(grouped_tables.get("psdrfDispDen_", pd.DataFrame()), ctx.bilan_cycle)
    taillis = _pick_cycle(grouped_tables.get("psdrfDispTaillis_", pd.DataFrame()), ctx.bilan_cycle)
    dendro, _ = _dendro_population_table(tot, tot_cat, fpied_cat, den, taillis)
    structure, _ = _structure_table(tot_cat)

    fig_d = _build_variability_figure_for_subset(
        ctx.tables_elab_plac.get("TabPla", {}), ctx, plot_ids=plot_ids, suffix=suffix
    )
    fig_d_ltx = includegraphics_if_exists(fig_d, width="0.75\\linewidth")
    fig_c = _build_classe_figure_for_subset(grouped_tables, ctx, suffix=suffix)
    fig_c_ltx = includegraphics_if_exists(fig_c, width="0.95\\linewidth")
    fig_cg = _build_compo_global_figure_for_subset(grouped_tables, ctx, suffix=suffix)
    fig_cg_ltx = includegraphics_if_exists(fig_cg, width="0.95\\linewidth")
    fig_cp = _build_compo_figure_for_subset(grouped_tables, ctx, suffix=suffix)
    fig_cp_ltx = includegraphics_if_exists(fig_cp, width="0.9\\linewidth")
    tab_cp = _build_compo_summary_table(grouped_tables, ctx)
    fig_ng = _build_compo_ng_figure_for_subset(grouped_tables, ctx, suffix=suffix)
    fig_ng_ltx = includegraphics_if_exists(fig_ng, width="0.98\\linewidth")

    return (
        _table_to_latex(
            dendro,
            _CAPTION_DENDRO,
            f"DendroBisDisp_{label_suffix}",
        )
        + "\n\\begin{figure}[H]\n\\centering\n"
        + f"{fig_d_ltx}\n"
        + f"\\caption{{{_CAPTION_GRAPH_DENDRO}}}\n"
        + f"\\label{{fig:GraphDendro_{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
        + _table_to_latex(
            structure,
            caption_bv_structure(ctx.codes, ctx.num_disp),
            f"StructureBisDisp_{label_suffix}",
        )
        + "\n\\begin{figure}[H]\n\\centering\n"
        + f"{fig_c_ltx}\n"
        + f"\\caption{{{_CAPTION_CLASSE}}}\n"
        + f"\\label{{fig:Classe_{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
        + "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_cg_ltx}\n"
        + f"\\caption{{{_CAPTION_COMPO_GLOBAL}}}\n"
        + f"\\label{{fig:CompoGlobal_{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
        + "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_cp_ltx}\n"
        + f"\\caption{{{_CAPTION_COMPO}}}\n"
        + f"\\label{{fig:Compo_{label_suffix}}}\n"
        + "\\end{figure}\n"
        + _table_to_latex(
            tab_cp,
            _CAPTION_TAB_COMPO,
            f"TabCompoBis_{label_suffix}",
        )
        + "\n\\FloatBarrier\n\n"
        + "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_ng_ltx}\n"
        + f"\\caption{{{_CAPTION_COMPO_NG}}}\n"
        + f"\\label{{fig:CompoNG_{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
    )


def _build_group_analyses(ctx: CarnetContext) -> str:
    groups = tuple(getattr(ctx, "group_columns", None) or ())
    if not groups:
        return ""

    plac = ctx.donnees.get("Placettes")
    tableaux = ctx.tables_elab.get("Tableaux", {})
    if not isinstance(plac, pd.DataFrame) or plac.empty or not isinstance(tableaux, dict):
        return ""
    need = {"NumDisp", "NumPlac", "Cycle"}
    if not need.issubset(plac.columns):
        return ""
    sub = plac[plac["NumDisp"] == ctx.num_disp].copy()
    if "Cycle" in sub.columns:
        sub = sub[sub["Cycle"] == ctx.bilan_cycle]
    if sub.empty:
        return ""

    parts: list[str] = []

    for col in groups:
        if col not in sub.columns:
            continue
        vals = sub[[col, "NumPlac"]].dropna(subset=[col]).drop_duplicates()
        if vals.empty:
            continue
        vals["_val_txt"] = vals[col].astype(str)
        for val_txt in sorted(vals["_val_txt"].unique().tolist()):
            plot_count = vals[vals["_val_txt"] == val_txt]["NumPlac"].nunique()
            title = f"{col} : {_latex_escape_min(val_txt)}"
            parts.append(f"\\subsection{{{title}}}\n")
            if plot_count < MIN_GROUP_PLOTS:
                parts.append("Nombre insuffisant de placettes dans ce regroupement.\n\n")
            else:
                gt, insufficient = _subset_group_tables_impl(
                    tableaux, col, val_txt, _BV_GROUP_TABLE_BASES
                )
                if insufficient:
                    parts.append(latex_group_data_insufficient_notice())
                    continue
                gp = _group_plot_ids(ctx, col, val_txt)
                parts.append(
                    _render_bv_group_section(
                        ctx, gt, gp, group_col=col, group_val=val_txt
                    )
                )
    if not parts:
        return ""

    return (
        "\\section{Analyse par regroupement de placettes}\n"
        "Les analyses ci-dessous sont présentées sans croisement de facteurs "
        "(même logique que le script R), après l'analyse globale du dispositif.\n\n"
        + "".join(parts)
    )


def _safe_sum(df: pd.DataFrame, col: str) -> float:
    if col not in df.columns or df.empty:
        return 0.0
    return float(pd.to_numeric(df[col], errors="coerce").fillna(0).sum())


def _error_from_ic95_or_er(
    df: pd.DataFrame,
    value_col: str,
    *,
    er_col: str | None = None,
    anchor: pd.Series | None = None,
) -> pd.Series:
    """
    Renvoie une erreur absolue (demi-largeur) pour barres d'erreur :
    - priorité aux bornes IC95 (IC95_inf_* / IC95_sup_*)
    - fallback sur Er_* (%).
    """
    if df.empty or value_col not in df.columns:
        return pd.Series(dtype=float)

    values = pd.to_numeric(df[value_col], errors="coerce")
    ic_inf_col = f"IC95_inf_{value_col}"
    ic_sup_col = f"IC95_sup_{value_col}"
    if ic_inf_col in df.columns and ic_sup_col in df.columns:
        low = pd.to_numeric(df[ic_inf_col], errors="coerce")
        high = pd.to_numeric(df[ic_sup_col], errors="coerce")
        if anchor is not None:
            offset = pd.to_numeric(anchor, errors="coerce") - values
            offset = offset.where(values.notna(), 0.0).fillna(0.0)
            low = low + offset
            high = high + offset
            values = pd.to_numeric(anchor, errors="coerce")
        err_low = (values - low).clip(lower=0)
        err_high = (high - values).clip(lower=0)
        return pd.concat([err_low, err_high], axis=1).max(axis=1).fillna(0.0)

    if er_col and er_col in df.columns:
        ref = (
            pd.to_numeric(anchor, errors="coerce")
            if anchor is not None
            else values
        )
        er = pd.to_numeric(df[er_col], errors="coerce").fillna(0.0)
        return ((er / 100.0) * ref).abs().fillna(0.0)

    return pd.Series([0.0] * len(df), index=df.index, dtype=float)


def _plot_ic95_errorbars_aligned(
    ax,
    x,
    stack_y,
    meta: pd.DataFrame,
    value_col: str,
    *,
    er_col: str | None = None,
) -> float:
    """
    Trace les barres d'erreur (IC95 prioritaire) en les alignant sur le sommet
    de la barre empilée et retourne le ymax dessiné.
    """
    try:
        import numpy as np
    except ModuleNotFoundError:
        return float("nan")

    stack = np.asarray(stack_y, dtype=float)
    if meta.empty or len(stack) != len(meta):
        return float(np.nanmax(stack)) if stack.size else float("nan")

    tot_v = pd.to_numeric(meta.get(value_col), errors="coerce").to_numpy(dtype=float)
    ic_inf_col = f"IC95_inf_{value_col}"
    ic_sup_col = f"IC95_sup_{value_col}"

    if ic_inf_col in meta.columns and ic_sup_col in meta.columns:
        ymin = pd.to_numeric(meta[ic_inf_col], errors="coerce").to_numpy(dtype=float)
        ymax = pd.to_numeric(meta[ic_sup_col], errors="coerce").to_numpy(dtype=float)
        offset = np.where(np.isfinite(tot_v), stack - tot_v, 0.0)
        ymin = ymin + offset
        ymax = ymax + offset
    elif er_col and er_col in meta.columns:
        ref = np.where(np.isfinite(tot_v), tot_v, stack)
        half = (
            pd.to_numeric(meta[er_col], errors="coerce")
            .fillna(0.0)
            .to_numpy(dtype=float)
            / 100.0
        ) * ref
        ymin = stack - half
        ymax = stack + half
    else:
        return float(np.nanmax(stack)) if stack.size else float("nan")

    valid = np.isfinite(ymin) & np.isfinite(ymax) & (ymax >= ymin)
    if np.any(valid):
        mid = (ymin[valid] + ymax[valid]) / 2.0
        half = (ymax[valid] - ymin[valid]) / 2.0
        ax.errorbar(
            np.asarray(x)[valid],
            mid,
            yerr=half,
            fmt="none",
            ecolor="black",
            elinewidth=0.8,
            capsize=2,
            zorder=5,
        )
        return float(np.nanmax(ymax[valid]))
    return float(np.nanmax(stack)) if stack.size else float("nan")


def _dendro_population_table(
    tot: pd.DataFrame,
    tot_cat: pd.DataFrame,
    fpied_cat: pd.DataFrame,
    den: pd.DataFrame,
    taillis: pd.DataFrame,
) -> tuple[pd.DataFrame, list[str]]:
    notes: list[str] = []
    rows: list[dict[str, float | str | int]] = []

    if "Cat" in fpied_cat.columns:
        per = fpied_cat[fpied_cat["Cat"] == "PER"].copy()
    else:
        per = pd.DataFrame()
    if not per.empty:
        s = per.iloc[0]
        rows.append(
            {
                "Population": "Perches de franc-pied",
                "N": s.get("Nha", 0),
                "G": s.get("Gha", 0),
                "V": s.get("Vha", 0),
                "Nombre de placettes": s.get("NbrePlacettes", 0),
            }
        )
    else:
        notes.append(
            "Perches de franc-pied indisponibles "
            "(table \\texttt{psdrfDispFpied\\_Cat} absente)."
        )

    if not den.empty:
        s = den.iloc[0]
        rows.append(
            {
                "Population": "Précomptables de franc-pied",
                "N": s.get("Nha", 0),
                "G": s.get("Gha", 0),
                "V": s.get("Vha", 0),
                "Nombre de placettes": s.get("NbrePlacettes", 0),
            }
        )
    else:
        if "Cat" in tot_cat.columns:
            den_src = tot_cat[
                tot_cat["Cat"].isin(["PB", "BM", "GB", "TGB"])
            ].copy()
        else:
            den_src = pd.DataFrame()
        if not den_src.empty:
            rows.append(
                {
                    "Population": "Précomptables (fallback depuis classes PB->TGB)",
                    "N": _safe_sum(den_src, "Nha"),
                    "G": _safe_sum(den_src, "Gha"),
                    "V": _safe_sum(den_src, "Vha"),
                    "Nombre de placettes": int(
                        pd.to_numeric(
                            den_src.get("NbrePlacettes", pd.Series([0])),
                            errors="coerce",
                        )
                        .dropna()
                        .max()
                        if "NbrePlacettes" in den_src.columns
                        else 0
                    ),
                }
            )
            notes.append(
                "Précomptables reconstruits à partir de "
                "\\texttt{psdrfDispTot\\_Cat} "
                "(absence de \\texttt{psdrfDispDen\\_})."
            )
        else:
            notes.append(
                "Précomptables indisponibles "
                "(\\texttt{psdrfDispDen\\_} et classes PB/BM/GB/TGB manquantes)."
            )

    if not taillis.empty:
        s = taillis.iloc[0]
        rows.append(
            {
                "Population": "Taillis",
                "N": s.get("Nha", 0),
                "G": s.get("Gha", 0),
                "V": s.get("Vha", 0),
                "Nombre de placettes": s.get("NbrePlacettes", 0),
            }
        )
    else:
        notes.append(
            "Taillis non produit: table \\texttt{psdrfDispTaillis\\_} absente côté Python."
        )

    if not tot.empty:
        s = tot.iloc[0]
        rows.append(
            {
                "Population": "Total",
                "N": s.get("Nha", 0),
                "G": s.get("Gha", 0),
                "V": s.get("Vha", 0),
                "Nombre de placettes": s.get("NbrePlacettes", 0),
            }
        )
    else:
        notes.append("Total indisponible (\\texttt{psdrfDispTot\\_} absent).")

    base = pd.DataFrame(rows)
    if base.empty:
        return base, notes
    for col in ["N", "G", "V"]:
        base[col] = pd.to_numeric(base[col], errors="coerce")

    # Erreurs relatives disponibles quand on part d'une ligne source unique.
    # Pour les précomptables reconstruits (somme PB->TGB), on laisse NA.
    er_lookup: dict[str, dict[str, float | None]] = {}
    if not per.empty:
        s = per.iloc[0]
        er_lookup["Perches de franc-pied"] = {
            "N": pd.to_numeric(s.get("Er_Nha"), errors="coerce"),
            "G": pd.to_numeric(s.get("Er_Gha"), errors="coerce"),
            "V": pd.to_numeric(s.get("Er_Vha"), errors="coerce"),
        }
    if not tot.empty:
        s = tot.iloc[0]
        er_lookup["Total"] = {
            "N": pd.to_numeric(s.get("Er_Nha"), errors="coerce"),
            "G": pd.to_numeric(s.get("Er_Gha"), errors="coerce"),
            "V": pd.to_numeric(s.get("Er_Vha"), errors="coerce"),
        }
    if not den.empty:
        s = den.iloc[0]
        er_lookup["Précomptables de franc-pied"] = {
            "N": pd.to_numeric(s.get("Er_Nha"), errors="coerce"),
            "G": pd.to_numeric(s.get("Er_Gha"), errors="coerce"),
            "V": pd.to_numeric(s.get("Er_Vha"), errors="coerce"),
        }
    else:
        er_lookup.setdefault(
            "Précomptables (fallback depuis classes PB->TGB)",
            {"N": pd.NA, "G": pd.NA, "V": pd.NA},
        )
    if not taillis.empty:
        s = taillis.iloc[0]
        er_lookup["Taillis"] = {
            "N": pd.to_numeric(s.get("Er_Nha"), errors="coerce"),
            "G": pd.to_numeric(s.get("Er_Gha"), errors="coerce"),
            "V": pd.to_numeric(s.get("Er_Vha"), errors="coerce"),
        }

    out_rows: list[dict[str, object]] = []
    for _, r in base.iterrows():
        pop = str(r["Population"])
        er = er_lookup.get(pop, {"N": pd.NA, "G": pd.NA, "V": pd.NA})
        # Ligne moyenne
        out_rows.append(
            {
                "Population": "",
                "Stat": "Moyenne",
                "N": r["N"],
                "G": r["G"],
                "V": r["V"],
                "Nombre de placettes": r["Nombre de placettes"],
            }
        )
        # Ligne erreur relative
        out_rows.append(
            {
                "Population": pop,
                "Stat": "Erreur relative (%)",
                "N": er["N"],
                "G": er["G"],
                "V": er["V"],
                "Nombre de placettes": "",
            }
        )
        # Ligne intervalle de confiance
        ic_row: dict[str, object] = {
            "Population": "",
            "Stat": "Intervalle de confiance",
            "Nombre de placettes": "",
        }
        for m in ("N", "G", "V"):
            val = pd.to_numeric(r[m], errors="coerce")
            er_val = pd.to_numeric(er[m], errors="coerce")
            if pd.isna(val) or pd.isna(er_val):
                ic_row[m] = ""
            else:
                d = float(val) * float(er_val) / 100.0
                ic_row[m] = f"[{val - d:.1f} - {val + d:.1f}]"
        out_rows.append(ic_row)

    return pd.DataFrame(out_rows), notes


def _structure_table(tot_cat: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    notes: list[str] = []
    if tot_cat.empty:
        return pd.DataFrame(), [
            "Structure indisponible (\\texttt{psdrfDispTot\\_Cat} absent)."
        ]
    t = tot_cat.copy()
    if "Cat" in t.columns:
        t["Cat"] = pd.Categorical(t["Cat"], categories=CAT_ORDER, ordered=True)
        t = t.sort_values("Cat")
    out = t.rename(columns={"Cat": "Catégorie", "Nha": "N", "Gha": "G", "Vha": "V"})
    keep = [
        c
        for c in ["Catégorie", "N", "G", "V", "Er_Nha", "Er_Gha", "Er_Vha", "NbrePlacettes"]
        if c in out.columns
    ]
    out = out[keep].copy().rename(columns={"NbrePlacettes": "Nombre de placettes"})
    for col in ("N", "G", "V", "Er_Nha", "Er_Gha", "Er_Vha"):
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")

    rows: list[dict[str, object]] = []
    for _, r in out.iterrows():
        rows.append(
            {
                "Catégorie": "",
                "Stat": "Moyenne",
                "N": r.get("N"),
                "G": r.get("G"),
                "V": r.get("V"),
                "Nombre de placettes": r.get("Nombre de placettes"),
            }
        )
        rows.append(
            {
                "Catégorie": r["Catégorie"],
                "Stat": "Erreur relative (%)",
                "N": r.get("Er_Nha"),
                "G": r.get("Er_Gha"),
                "V": r.get("Er_Vha"),
                "Nombre de placettes": "",
            }
        )
        ic_row: dict[str, object] = {"Catégorie": "", "Stat": "Intervalle de confiance", "Nombre de placettes": ""}
        for m, e in (("N", "Er_Nha"), ("G", "Er_Gha"), ("V", "Er_Vha")):
            val = pd.to_numeric(r.get(m), errors="coerce")
            er_val = pd.to_numeric(r.get(e), errors="coerce")
            if pd.isna(val) or pd.isna(er_val):
                ic_row[m] = ""
            else:
                d = float(val) * float(er_val) / 100.0
                ic_row[m] = f"[{val - d:.1f} - {val + d:.1f}]"
        rows.append(ic_row)
    return pd.DataFrame(rows), notes


def _format_numeric_one_decimal(df: pd.DataFrame) -> pd.DataFrame:
    """Affiche N/G/V avec exactement une décimale dans le LaTeX."""
    out = df.copy()
    int_cols = {"Nombre de placettes", "NbrePlacettes"}
    for col in out.columns:
        if col in int_cols:
            s = pd.to_numeric(out[col], errors="coerce").round(0)
            out[col] = s.map(lambda v: "" if pd.isna(v) else f"{int(v)}")
            continue
        out[col] = out[col].map(
            lambda v: (
                ""
                if pd.isna(v)
                else v
                if isinstance(v, str) and v.strip().startswith("[")
                else f"{float(v):.1f}"
                if pd.notna(pd.to_numeric(v, errors="coerce"))
                else str(v)
            )
        )

    # Nombre de placettes affiche une seule fois, positionnee au milieu visuel.
    for col in ("Nombre de placettes", "NbrePlacettes"):
        if col in out.columns:
            first_idx = None
            for i, v in out[col].items():
                if str(v).strip() != "":
                    first_idx = i
                    break
            if first_idx is not None:
                val = out.at[first_idx, col]
                for i in out.index:
                    out.at[i, col] = ""
                if "Stat" in out.columns:
                    cand = [
                        i
                        for i in out.index
                        if str(out.at[i, "Stat"]).strip() == "Erreur relative (%)"
                    ]
                    if cand:
                        mid = len(out.index) / 2.0
                        target = min(cand, key=lambda i: abs(list(out.index).index(i) - mid))
                    else:
                        target = out.index[len(out.index) // 2]
                else:
                    target = out.index[len(out.index) // 2]
                out.at[target, col] = val
    return out


def _table_to_latex(df: pd.DataFrame, caption: str, label: str) -> str:
    if df.empty:
        return r"\begin{center}\textit{Pas de données inventoriées.}\end{center}" + "\n"
    render = _format_numeric_one_decimal(df)
    ncols = render.shape[1]
    column_format = _centered_m_column_format(ncols)
    tex = (
        render.fillna("")
        .to_latex(
            index=False,
            escape=True,
            caption=caption,
            label=label,
            column_format=column_format,
        )
        .replace(r"\toprule", r"\hline")
        .replace(r"\midrule", r"\hline")
        .replace(r"\bottomrule", r"\hline")
    )
    tex = tex.replace(r"\begin{table}", r"\begin{table}[H]")
    tex = tex.replace(r"\begin{table}[H]", "\\begin{table}[H]\n\\centering\n\\footnotesize")

    # Regles de lignes selon le type de tableau.
    lines = tex.splitlines()
    out_lines: list[str] = []
    in_tabular = False
    for line in lines:
        out_lines.append(line)
        if line.startswith(r"\begin{tabular}"):
            in_tabular = True
            continue
        if line.startswith(r"\end{tabular}"):
            in_tabular = False
            continue
        if not in_tabular:
            continue
        if "&" not in line or not line.rstrip().endswith(r"\\"):
            continue
        if label.startswith("DendroBis") or label.startswith("StructureBis"):
            # Ignore l'entete de colonnes (ligne contenant Stat/N/G/V)
            if "Stat" in line and "N" in line and "G" in line and "V" in line:
                continue
            out_lines.append(r"\cline{2-5}")
            if "Intervalle de confiance" in line:
                out_lines.append(r"\cline{1-5}")
        elif label.startswith("TabCompoBis"):
            # Une ligne separatrice entre chaque groupe d'essence.
            if "Groupes d'essence" in line and "N relatif" in line and "V relatif" in line:
                continue
            out_lines.append(r"\hline")
    tex = "\n".join(out_lines) + "\n"
    return tex


def _centered_m_column_format(ncols: int) -> str:
    """
    Format LaTeX avec centrage horizontal + vertical dans chaque cellule.
    Repose sur les colonnes `M{}` définies dans le préambule PSDRF.
    """
    if ncols <= 0:
        return "|c|"
    # Tables BV courantes: Population/Categorie, Stat, N, G, V, Nb placettes.
    # Largeurs compactes pour eviter le depassement horizontal.
    base_widths = [3.0, 2.6, 2.0, 2.0, 2.0, 1.6]
    widths = (base_widths + [2.0] * ncols)[:ncols]
    specs = [f"M{{{w:.1f}cm}}" for w in widths]
    return "|" + "|".join(specs) + "|"


def _build_variability_figure(tab_pla: dict, ctx: CarnetContext) -> Path | None:
    return _build_variability_figure_for_subset(tab_pla, ctx)


def _build_variability_figure_for_subset(
    tab_pla: dict,
    ctx: CarnetContext,
    *,
    plot_ids: list[str] | None = None,
    suffix: str | None = None,
) -> Path | None:
    pla_tot = tab_pla.get("psdrfPlaTot_")
    if not isinstance(pla_tot, pd.DataFrame) or pla_tot.empty:
        return None
    t = _pick_cycle(pla_tot, ctx.bilan_cycle)
    if plot_ids and "NumPlac" in t.columns:
        t = t[t["NumPlac"].astype(str).isin([str(x) for x in plot_ids])]
    if t.empty:
        return None
    cols = [c for c in ["Nha", "Gha", "Vha"] if c in t.columns]
    if not cols:
        return None
    try:
        import matplotlib.pyplot as plt
    except ModuleNotFoundError:
        return None

    fig, axes = plt.subplots(1, len(cols), figsize=(7.0, 2.4))
    if len(cols) == 1:
        axes = [axes]
    ylabels = {"Nha": "(tiges/ha)", "Gha": "(m2/ha)", "Vha": "(m3/ha)"}
    titles = {"Nha": "N", "Gha": "G", "Vha": "V"}
    for ax, col in zip(axes, cols):
        vals = pd.to_numeric(t[col], errors="coerce").dropna()
        if vals.empty:
            ax.text(0.5, 0.5, "NA", ha="center", va="center")
            ax.set_axis_off()
            continue
        ax.boxplot(vals.values, vert=True)
        ax.set_title(titles[col], fontsize=10)
        ax.set_ylabel(ylabels[col], fontsize=8)
        ax.set_xticks([])
    fig.tight_layout()
    sfx = _bv_figure_suffix(ctx, suffix)
    out = ctx.figures_dir / f"GraphDendro_{sfx}.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def _build_classe_figure(tableaux: dict, ctx: CarnetContext) -> Path | None:
    return _build_classe_figure_for_subset(tableaux, ctx)


def _build_classe_figure_for_subset(
    tableaux: dict,
    ctx: CarnetContext,
    *,
    suffix: str | None = None,
) -> Path | None:
    fp = _pick_cycle(tableaux.get("psdrfDispFpied_Classe", pd.DataFrame()), ctx.bilan_cycle)
    ta = _pick_cycle(tableaux.get("psdrfDispTaillis_Classe", pd.DataFrame()), ctx.bilan_cycle)
    tot = _pick_cycle(tableaux.get("psdrfDispTot_Classe", pd.DataFrame()), ctx.bilan_cycle)
    if fp.empty and ta.empty:
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None

    def _prep(df: pd.DataFrame, pop_label: str) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=["Classe", "Nha", "Vha", "Population"])
        out = df.copy()
        if "Classe" not in out.columns:
            return pd.DataFrame(columns=["Classe", "Nha", "Vha", "Population"])
        out["Classe"] = pd.to_numeric(out["Classe"], errors="coerce")
        out["Nha"] = pd.to_numeric(out.get("Nha", 0), errors="coerce").fillna(0.0)
        out["Vha"] = pd.to_numeric(out.get("Vha", 0), errors="coerce").fillna(0.0)
        out = out[["Classe", "Nha", "Vha"]].dropna(subset=["Classe"])
        out["Population"] = pop_label
        return out

    fp_p = _prep(fp, "Tiges de franc-pied")
    ta_p = _prep(ta, "Tiges de taillis")
    data = pd.concat([fp_p, ta_p], ignore_index=True)
    if data.empty:
        return None
    classes = sorted(data["Classe"].dropna().unique().tolist())
    if not classes:
        return None

    vol_fp = (
        fp_p.groupby("Classe", as_index=True)["Vha"].sum().reindex(classes, fill_value=0.0)
    )
    vol_ta = (
        ta_p.groupby("Classe", as_index=True)["Vha"].sum().reindex(classes, fill_value=0.0)
    )
    nha_fp = (
        fp_p.groupby("Classe", as_index=True)["Nha"].sum().reindex(classes, fill_value=0.0)
    )
    nha_ta = (
        ta_p.groupby("Classe", as_index=True)["Nha"].sum().reindex(classes, fill_value=0.0)
    )

    tot_plot = pd.DataFrame()
    if not tot.empty and "Classe" in tot.columns:
        tot_plot = tot.copy()
        tot_plot["Classe"] = pd.to_numeric(tot_plot["Classe"], errors="coerce")
        tot_plot["Vha"] = pd.to_numeric(tot_plot.get("Vha", 0), errors="coerce")
        tot_plot["Nha"] = pd.to_numeric(tot_plot.get("Nha", 0), errors="coerce")
        tot_plot["Er_Vha"] = pd.to_numeric(tot_plot.get("Er_Vha", 0), errors="coerce")
        tot_plot["Er_Nha"] = pd.to_numeric(tot_plot.get("Er_Nha", 0), errors="coerce")
        tot_plot = tot_plot.dropna(subset=["Classe"])

    x = np.arange(len(classes))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 3.4))
    w = 0.8
    ax1.bar(x, vol_fp.values, w, color="#cccccc", label="Tiges de\nfranc-pied")
    ax1.bar(x, vol_ta.values, w, bottom=vol_fp.values, color="#666666", label="Tiges de\ntaillis")
    ax1.set_ylabel("Volume à l'hectare (m3/ha)")
    ax1.set_xlabel("Classes de diamètre")
    tick_pos = [i for i, c in enumerate(classes) if int(round(float(c))) % 20 == 0]
    if not tick_pos:
        tick_pos = list(range(0, len(classes), 2))
        if (len(classes) - 1) not in tick_pos:
            tick_pos.append(len(classes) - 1)
    ax1.set_xticks(tick_pos)
    ax1.set_xticklabels([str(int(classes[i])) for i in tick_pos], rotation=0, fontsize=8)
    ax1.set_ylim(bottom=0)

    ax2.bar(x, nha_fp.values, w, color="#cccccc")
    ax2.bar(x, nha_ta.values, w, bottom=nha_fp.values, color="#666666")
    ax2.set_ylabel("Densité de tiges à l'hectare (tiges/ha)")
    ax2.set_xlabel("Classes de diamètre")
    ax2.set_xticks(tick_pos)
    ax2.set_xticklabels([str(int(classes[i])) for i in tick_pos], rotation=0, fontsize=8)
    ax2.set_ylim(bottom=0)

    max_v = float(np.nanmax((vol_fp + vol_ta).to_numpy(dtype=float)))
    max_n = float(np.nanmax((nha_fp + nha_ta).to_numpy(dtype=float)))
    if not tot_plot.empty:
        tot_plot = tot_plot.set_index("Classe").reindex(classes).reset_index()
        stack_v = (vol_fp + vol_ta).to_numpy(dtype=float)
        stack_n = (nha_fp + nha_ta).to_numpy(dtype=float)
        max_v = max(
            max_v,
            _plot_ic95_errorbars_aligned(
            ax1, x, stack_v, tot_plot, "Vha", er_col="Er_Vha"
            ),
        )
        max_n = max(
            max_n,
            _plot_ic95_errorbars_aligned(
            ax2, x, stack_n, tot_plot, "Nha", er_col="Er_Nha"
            ),
        )

    ax1.set_ylim(0, max_v if max_v > 0 else 1.0)
    ax2.set_ylim(0, max_n if max_n > 0 else 1.0)

    ax1.legend(
        loc="upper right",
        fontsize=7,
        title="Origine\nvégétative",
    )
    fig.text(0.5, 0.01, _IC_LEGEND_FIG, ha="center", fontsize=7)
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    sfx = _bv_figure_suffix(ctx, suffix)
    out = ctx.figures_dir / f"Classe_{sfx}.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def _build_compo_figure(tableaux: dict, ctx: CarnetContext) -> Path | None:
    return _build_compo_figure_for_subset(tableaux, ctx)


def _build_compo_figure_for_subset(
    tableaux: dict,
    ctx: CarnetContext,
    *,
    suffix: str | None = None,
) -> Path | None:
    t = _pick_cycle(tableaux.get("psdrfDispTot_EssReg", pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or "EssReg" not in t.columns:
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None

    d = t.copy()
    d["Nha"] = pd.to_numeric(d.get("Nha", 0), errors="coerce").fillna(0.0)
    d["Vha"] = pd.to_numeric(d.get("Vha", 0), errors="coerce").fillna(0.0)
    d = d.groupby("EssReg", as_index=False)[["Nha", "Vha"]].sum()
    d = d[(d["Nha"] > 0) | (d["Vha"] > 0)]
    if d.empty:
        return None

    d = d.sort_values("Vha", ascending=False).reset_index(drop=True)
    labels = d["EssReg"].astype(str).tolist()
    nvals = d["Nha"].to_numpy(dtype=float)
    vvals = d["Vha"].to_numpy(dtype=float)
    n_total = float(np.sum(nvals))
    v_total = float(np.sum(vvals))
    if n_total <= 0 or v_total <= 0:
        return None

    # Palette EssReg issue des codes du dispositif (fallback tab20).
    colors_map = build_essreg_palette(ctx.codes, ctx.num_disp)

    cmap = plt.get_cmap("tab20")
    colors = [
        colors_map.get(lbl, cmap(i % 20))
        for i, lbl in enumerate(labels)
    ]

    fig, ax = plt.subplots(figsize=(11.8, 6.2))
    ax.set_aspect("equal")

    # Anneau externe = Volume
    wedges_v, _ = ax.pie(
        vvals,
        radius=1.0,
        startangle=90,
        counterclock=False,
        colors=colors,
        wedgeprops={"width": 0.40, "edgecolor": "#f2f2f2", "linewidth": 1.2},
    )
    # Anneau interne = Nombre de tiges
    wedges_n, _ = ax.pie(
        nvals,
        radius=0.58,
        startangle=90,
        counterclock=False,
        colors=colors,
        wedgeprops={"width": 0.28, "edgecolor": "#f2f2f2", "linewidth": 1.0},
    )

    # Libellés centrés (proches du style R historique)
    main_idx = int(np.argmax(nvals))
    ax.text(
        0.0,
        0.07,
        f"{labels[main_idx]} : {nvals[main_idx] / n_total * 100:.1f} %",
        ha="center",
        va="bottom",
        fontsize=12,
    )
    ax.text(0.0, -0.03, "Nombre\nde tiges", ha="center", va="center", fontsize=17)
    ax.text(
        0.0,
        -0.46,
        f"Volume (m3/ha) {v_total:.0f} m3/ha",
        ha="center",
        va="center",
        fontsize=15,
    )

    # Labels sur l'anneau volume pour les classes principales (>= 12 %)
    for w, v in zip(wedges_v, vvals):
        ratio = float(v) / v_total
        if ratio < 0.12:
            continue
        ang = np.deg2rad((w.theta1 + w.theta2) / 2.0)
        r = 0.80
        x = r * np.cos(ang)
        y = r * np.sin(ang)
        ax.text(x, y, f"{v:.0f} m3/ha", ha="center", va="center", fontsize=12)

    # Graduations de pourcentage autour du disque externe
    for pct in (0, 25, 50, 75, 100):
        theta = np.deg2rad(90 - 3.6 * pct)
        x0, y0 = 1.03 * np.cos(theta), 1.03 * np.sin(theta)
        x1, y1 = 1.08 * np.cos(theta), 1.08 * np.sin(theta)
        ax.plot([x0, x1], [y0, y1], color="#d9d9d9", linewidth=0.8, zorder=0)
        xt, yt = 1.14 * np.cos(theta), 1.14 * np.sin(theta)
        if pct in (0, 100):
            label = "0%/100%"
        else:
            label = f"{pct}%"
        ax.text(xt, yt, label, ha="center", va="center", fontsize=10, color="#666666")

    # Légende unique à droite pour les deux anneaux.
    ax.legend(
        wedges_v,
        labels,
        title="Essences Regroupées :",
        loc="center left",
        bbox_to_anchor=(1.11, 0.5),
        fontsize=13,
        title_fontsize=15,
        frameon=False,
        ncol=2,
    )
    ax.set_xlim(-1.22, 2.00)
    ax.set_ylim(-1.20, 1.20)
    fig.tight_layout()
    sfx = _bv_figure_suffix(ctx, suffix)
    out = ctx.figures_dir / f"Compo_{sfx}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_compo_global_figure(tableaux: dict, ctx: CarnetContext) -> Path | None:
    return _build_compo_global_figure_for_subset(tableaux, ctx)


def _build_compo_global_figure_for_subset(
    tableaux: dict,
    ctx: CarnetContext,
    *,
    suffix: str | None = None,
) -> Path | None:
    """
    Répartition de la densité de tiges entre essences selon stades de vie.
    (Recouvrement, Classes 1-3, Taillis, Perches, Précomptables)
    """
    rege = _pick_cycle(tableaux.get("psdrfDispRege_Essence", pd.DataFrame()), ctx.bilan_cycle)
    per = _pick_cycle(tableaux.get("psdrfDispFpied_EssenceCat", pd.DataFrame()), ctx.bilan_cycle)
    den = _pick_cycle(tableaux.get("psdrfDispDen_Essence", pd.DataFrame()), ctx.bilan_cycle)
    tai = _pick_cycle(tableaux.get("psdrfDispTaillis_Essence", pd.DataFrame()), ctx.bilan_cycle)
    if rege.empty and per.empty and den.empty and tai.empty:
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None

    rows: list[dict[str, object]] = []
    # Régénération
    if not rege.empty and "Essence" in rege.columns:
        for src, lbl in [
            ("Recouv", "Recouvrement"),
            ("Classe1Ha", "Classe 1"),
            ("Classe2Ha", "Classe 2"),
            ("Classe3Ha", "Classe 3"),
        ]:
            if src in rege.columns:
                tmp = rege[["Essence", src]].copy()
                tmp["value"] = pd.to_numeric(tmp[src], errors="coerce").fillna(0.0)
                tmp = tmp[tmp["value"] > 0]
                for _, r in tmp.iterrows():
                    rows.append({"Essence": str(r["Essence"]), "Stade": lbl, "value": float(r["value"])})

    # Taillis
    if not tai.empty and {"Essence", "Nha"}.issubset(tai.columns):
        tmp = tai[["Essence", "Nha"]].copy()
        tmp["value"] = pd.to_numeric(tmp["Nha"], errors="coerce").fillna(0.0)
        tmp = tmp[tmp["value"] > 0]
        for _, r in tmp.iterrows():
            rows.append({"Essence": str(r["Essence"]), "Stade": "Taillis", "value": float(r["value"])})

    # Perches (Cat = PER)
    if not per.empty and {"Essence", "Nha"}.issubset(per.columns):
        tmp = per.copy()
        if "Cat" in tmp.columns:
            tmp = tmp[tmp["Cat"] == "PER"]
        tmp = tmp[["Essence", "Nha"]]
        tmp["value"] = pd.to_numeric(tmp["Nha"], errors="coerce").fillna(0.0)
        tmp = tmp[tmp["value"] > 0]
        for _, r in tmp.iterrows():
            rows.append({"Essence": str(r["Essence"]), "Stade": "Perches", "value": float(r["value"])})

    # Précomptables
    if not den.empty and {"Essence", "Nha"}.issubset(den.columns):
        tmp = den[["Essence", "Nha"]].copy()
        tmp["value"] = pd.to_numeric(tmp["Nha"], errors="coerce").fillna(0.0)
        tmp = tmp[tmp["value"] > 0]
        for _, r in tmp.iterrows():
            rows.append({"Essence": str(r["Essence"]), "Stade": "Précomptables", "value": float(r["value"])})

    if not rows:
        return None
    df = pd.DataFrame(rows)
    if df.empty:
        return None

    # Noms essence
    code_ess = ctx.codes.get("CodeEssence")
    if isinstance(code_ess, pd.DataFrame) and {"Essence", "Nom"}.issubset(code_ess.columns):
        map_nom = (
            code_ess[["Essence", "Nom"]]
            .dropna()
            .drop_duplicates(subset=["Essence"])
            .set_index("Essence")["Nom"]
            .to_dict()
        )
        df["EssenceNom"] = df["Essence"].map(lambda x: str(map_nom.get(x, x)))
    else:
        df["EssenceNom"] = df["Essence"]

    stades = ["Recouvrement", "Classe 1", "Classe 2", "Classe 3", "Taillis", "Perches", "Précomptables"]
    df = df[df["Stade"].isin(stades)].copy()
    if df.empty:
        return None

    # Taux (%) par stade (colonne)
    df["sum_stade"] = df.groupby("Stade")["value"].transform("sum")
    df["taux"] = np.where(df["sum_stade"] > 0, df["value"] / df["sum_stade"] * 100.0, 0.0)

    essences = sorted(df["EssenceNom"].dropna().unique().tolist())
    if not essences:
        return None
    x_map = {s: i for i, s in enumerate(stades)}
    y_map = {e: i for i, e in enumerate(essences)}

    mat = np.full((len(essences), len(stades)), np.nan)
    lab = [["" for _ in stades] for _ in essences]
    for _, r in df.iterrows():
        y = y_map[str(r["EssenceNom"])]
        x = x_map[str(r["Stade"])]
        mat[y, x] = float(r["taux"])
        v = float(r["value"])
        lab[y][x] = f"{v:.1f}" if v >= 0.1 else f"{v:.3f}"

    fig_h = max(4.6, min(11.0, 2.2 + 0.33 * len(essences)))
    fig, ax = plt.subplots(figsize=(10.6, fig_h))
    im = ax.imshow(mat, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(stades)))
    ax.set_xticklabels(stades, rotation=40, ha="right")
    ax.set_yticks(range(len(essences)))
    ax.set_yticklabels(essences)
    for y in range(len(essences)):
        for x in range(len(stades)):
            if lab[y][x]:
                ax.text(x, y, lab[y][x], ha="center", va="center", fontsize=7)
    cbar = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label("Part de la densité (%)")
    fig.tight_layout()
    sfx = _bv_figure_suffix(ctx, suffix)
    out = ctx.figures_dir / f"CompoGlobal_{sfx}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_compo_summary_table(tableaux: dict, ctx: CarnetContext) -> pd.DataFrame:
    """
    Tableau "Répartition absolue et relative ... en N et V".
    Colonnes: groupe, N absolu, N relatif, V absolu, V relatif.
    """
    t = _pick_cycle(tableaux.get("psdrfDispTot_EssReg", pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or "EssReg" not in t.columns:
        return pd.DataFrame()
    d = t.copy()
    d["Nha"] = pd.to_numeric(d.get("Nha", 0), errors="coerce").fillna(0.0)
    d["Vha"] = pd.to_numeric(d.get("Vha", 0), errors="coerce").fillna(0.0)
    d = d.groupby("EssReg", as_index=False)[["Nha", "Vha"]].sum()
    d = d[(d["Nha"] > 0) | (d["Vha"] > 0)]
    if d.empty:
        return pd.DataFrame()
    n_tot = float(d["Nha"].sum())
    v_tot = float(d["Vha"].sum())
    d["N_rel"] = (d["Nha"] / n_tot * 100.0) if n_tot > 0 else 0.0
    d["V_rel"] = (d["Vha"] / v_tot * 100.0) if v_tot > 0 else 0.0
    d = d.sort_values("EssReg").reset_index(drop=True)
    out = d.rename(
        columns={
            "EssReg": "Groupes d'essence",
            "Nha": "N",
            "N_rel": "N relatif (%)",
            "Vha": "V",
            "V_rel": "V relatif (%)",
        }
    )
    return out[["Groupes d'essence", "N", "N relatif (%)", "V", "V relatif (%)"]]


def _build_compo_ng_figure(tableaux: dict, ctx: CarnetContext) -> Path | None:
    return _build_compo_ng_figure_for_subset(tableaux, ctx)


def _build_compo_ng_figure_for_subset(
    tableaux: dict,
    ctx: CarnetContext,
    *,
    suffix: str | None = None,
) -> Path | None:
    """
    Composition absolue/relative en N et V, par categories de bois.
    """
    t = _pick_cycle(
        tableaux.get("psdrfDispTot_EssRegCat", pd.DataFrame()), ctx.bilan_cycle
    )
    tot_cat = _pick_cycle(
        tableaux.get("psdrfDispTot_Cat", pd.DataFrame()), ctx.bilan_cycle
    )
    if t.empty or not {"Cat", "EssReg"}.issubset(t.columns):
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None

    cats = ["PER", "PB", "BM", "GB", "TGB"]
    d = t.copy()
    d["Cat"] = d["Cat"].astype(str)
    d = d[d["Cat"].isin(cats)]
    if d.empty:
        return None

    d["Nha"] = pd.to_numeric(d.get("Nha", 0), errors="coerce").fillna(0.0)
    d["Vha"] = pd.to_numeric(d.get("Vha", 0), errors="coerce").fillna(0.0)
    d = d.groupby(["Cat", "EssReg"], as_index=False)[["Nha", "Vha"]].sum()
    d = d[(d["Nha"] > 0) | (d["Vha"] > 0)]
    if d.empty:
        return None

    ess = sorted(d["EssReg"].astype(str).unique().tolist())
    colors_map = build_essreg_palette(ctx.codes, ctx.num_disp)
    cmap = plt.get_cmap("tab20")
    color_list = [colors_map.get(e, cmap(i % 20)) for i, e in enumerate(ess)]
    color_map = dict(zip(ess, color_list))

    # matrices Cat x EssReg
    n_mat = (
        d.pivot_table(index="Cat", columns="EssReg", values="Nha", aggfunc="sum")
        .reindex(index=cats, columns=ess)
        .fillna(0.0)
    )
    v_mat = (
        d.pivot_table(index="Cat", columns="EssReg", values="Vha", aggfunc="sum")
        .reindex(index=cats, columns=ess)
        .fillna(0.0)
    )
    if n_mat.values.sum() <= 0 and v_mat.values.sum() <= 0:
        return None

    tc_plot = pd.DataFrame()
    if not tot_cat.empty and {"Cat", "Nha", "Vha"}.issubset(tot_cat.columns):
        tc = tot_cat.copy()
        tc = tc[tc["Cat"].astype(str).isin(cats)]
        tc["Cat"] = tc["Cat"].astype(str)
        tc["Nha"] = pd.to_numeric(tc.get("Nha", 0), errors="coerce").fillna(0.0)
        tc["Vha"] = pd.to_numeric(tc.get("Vha", 0), errors="coerce").fillna(0.0)
        if "Er_Nha" in tc.columns:
            tc["Er_Nha"] = pd.to_numeric(tc["Er_Nha"], errors="coerce").fillna(0.0)
        if "Er_Vha" in tc.columns:
            tc["Er_Vha"] = pd.to_numeric(tc["Er_Vha"], errors="coerce").fillna(0.0)
        agg_cols = ["Nha", "Vha"]
        for c in (
            "Er_Nha",
            "Er_Vha",
            "IC95_inf_Nha",
            "IC95_sup_Nha",
            "IC95_inf_Vha",
            "IC95_sup_Vha",
        ):
            if c in tc.columns:
                tc[c] = pd.to_numeric(tc[c], errors="coerce")
                agg_cols.append(c)
        tc = tc.groupby("Cat", as_index=False)[agg_cols].mean()
        tc_plot = tc.set_index("Cat").reindex(cats).reset_index()

    x = np.arange(len(cats))
    fig, axs = plt.subplots(2, 2, figsize=(11.0, 7.2), sharex=True)
    ax_n_abs, ax_n_rel = axs[0, 0], axs[0, 1]
    ax_v_abs, ax_v_rel = axs[1, 0], axs[1, 1]

    def _stacked(ax, mat: pd.DataFrame, relative: bool, ylabel: str) -> None:
        base = np.zeros(len(cats))
        data = mat.copy()
        if relative:
            s = data.sum(axis=1).replace(0, np.nan)
            data = data.div(s, axis=0).fillna(0.0) * 100.0
        for e in ess:
            vals = data[e].to_numpy(dtype=float)
            ax.bar(
                x,
                vals,
                bottom=base,
                width=0.8,
                color=color_map[e],
                edgecolor="white",
                linewidth=0.3,
                label=e,
            )
            base += vals
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", linestyle=":", alpha=0.25)
        if relative:
            ax.set_ylim(0, 100)

    n_tot = n_mat.sum(axis=1).to_numpy(dtype=float)
    v_tot = v_mat.sum(axis=1).to_numpy(dtype=float)
    _stacked(ax_n_abs, n_mat, relative=False, ylabel="Densité de tiges\n(tiges/ha)")
    _stacked(ax_n_rel, n_mat, relative=True, ylabel="Part de la densité\nde tiges (%)")
    _stacked(ax_v_abs, v_mat, relative=False, ylabel="Volume à l'hectare (m3/ha)")
    _stacked(ax_v_rel, v_mat, relative=True, ylabel="Part du volume (%)")
    max_n_abs = float(np.nanmax(n_tot)) if len(n_tot) else 0.0
    max_v_abs = float(np.nanmax(v_tot)) if len(v_tot) else 0.0

    # Barres d'erreur IC95 sur le total empilé (alignées sur le sommet des barres).
    if not tc_plot.empty:
        max_n_abs = max(
            max_n_abs,
            _plot_ic95_errorbars_aligned(
                ax_n_abs, x, n_tot, tc_plot, "Nha", er_col="Er_Nha"
            ),
        )
        max_v_abs = max(
            max_v_abs,
            _plot_ic95_errorbars_aligned(
                ax_v_abs, x, v_tot, tc_plot, "Vha", er_col="Er_Vha"
            ),
        )
    ax_n_abs.set_ylim(0, max_n_abs if max_n_abs > 0 else 1.0)
    ax_v_abs.set_ylim(0, max_v_abs if max_v_abs > 0 else 1.0)

    for ax in (ax_n_abs, ax_n_rel, ax_v_abs, ax_v_rel):
        ax.set_xticks(x)
        ax.set_xticklabels(cats)
        ax.set_xlabel("Catégories de diamètre")

    handles = [
        plt.Rectangle((0, 0), 1, 1, facecolor=color_map[e], edgecolor="none")
        for e in ess
    ]
    fig.legend(
        handles,
        ess,
        title="Essences Regroupées",
        loc="lower center",
        ncol=6 if len(ess) > 6 else max(1, len(ess)),
        frameon=False,
        bbox_to_anchor=(0.5, -0.01),
        fontsize=9,
        title_fontsize=10,
    )
    fig.tight_layout(rect=[0, 0.06, 1, 1])
    sfx = _bv_figure_suffix(ctx, suffix)
    out = ctx.figures_dir / f"CompoNG_{sfx}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def build_bv_chapter_tex(ctx: CarnetContext) -> str:
    lid = f"c{ctx.bilan_cycle}"
    tableaux, tab_pla = _load_bv_tables(ctx)
    tot = _pick_cycle(tableaux.get("psdrfDispTot_", pd.DataFrame()), ctx.bilan_cycle)
    tot_cat = _pick_cycle(
        tableaux.get("psdrfDispTot_Cat", pd.DataFrame()), ctx.bilan_cycle
    )
    fpied_cat = _pick_cycle(
        tableaux.get("psdrfDispFpied_Cat", pd.DataFrame()), ctx.bilan_cycle
    )
    den = _pick_cycle(tableaux.get("psdrfDispDen_", pd.DataFrame()), ctx.bilan_cycle)
    taillis = _pick_cycle(
        tableaux.get("psdrfDispTaillis_", pd.DataFrame()), ctx.bilan_cycle
    )

    dendro, notes_dendro = _dendro_population_table(
        tot, tot_cat, fpied_cat, den, taillis
    )
    structure, notes_structure = _structure_table(tot_cat)
    fig_path = _build_variability_figure(tab_pla, ctx)
    fig_latex = includegraphics_if_exists(fig_path, width="0.75\\linewidth")
    fig_classe_path = _build_classe_figure(tableaux, ctx)
    fig_classe_latex = includegraphics_if_exists(fig_classe_path, width="0.95\\linewidth")
    fig_compo_global_path = _build_compo_global_figure(tableaux, ctx)
    fig_compo_global_latex = includegraphics_if_exists(
        fig_compo_global_path, width="0.95\\linewidth"
    )
    fig_compo_path = _build_compo_figure(tableaux, ctx)
    fig_compo_latex = includegraphics_if_exists(fig_compo_path, width="0.9\\linewidth")
    compo_table = _build_compo_summary_table(tableaux, ctx)
    fig_compong_path = _build_compo_ng_figure(tableaux, ctx)
    fig_compong_latex = includegraphics_if_exists(fig_compong_path, width="0.98\\linewidth")
    group_blocks = _build_group_blocks(ctx)

    notes = notes_dendro + notes_structure
    notes_block = ""
    if notes:
        items = "\n".join(f"\\item {n}" for n in notes)
        notes_block = (
            "\\paragraph{Fallbacks/écarts actuels côté Python}\n"
            "\\begin{itemize}\n"
            f"{items}\n"
            "\\end{itemize}\n"
        )

    n_species = _count_sampled_species(tableaux, ctx)
    species_txt = str(n_species) if n_species is not None else "..."
    quote = _bv_quote_group()

    hauteurs_block = _build_bv_hauteurs_section_tex(ctx, lid)
    etat_block = _build_bv_etat_sanitaire_section_tex(ctx, lid)

    return (
        "\\chapter{Bois Vivant}\n"
        f"\\label{{chap:BV-{lid}}}\n\n"
        "\\section{Analyse du dispositif entier}\n"
        "\\subsection{Moyennes et variations}\n"
        f"Le tableau~\\ref{{DendroBisDisp-{lid}}} présente la moyenne des principales "
        "caractéristiques dendrométriques (volume, surface terrière et nombre de tiges "
        "à l'hectare) pour les arbres vivants, accompagnées du coefficient de variation"
        f"\\footnote{{{_FOOTNOTE_CV}}} et de la précision"
        f"\\footnote{{{_FOOTNOTE_ER}}} associée.\\\\\n"
        "On distingue ici, selon leur origine végétative, les arbres de franc-pied du taillis. Ainsi :\n"
        "\\begin{itemize}\n"
        "\\item les perches de franc-pied désignent les arbres de franc-pied de diamètre "
        "inférieur à 17, 5 cm\n"
        "\\item les précomptables de franc-pied désignent les arbres de franc-pied de diamètre "
        "supérieur à 17, 5 cm\n"
        "\\item le taillis désigne les arbres de toutes dimensions appartenant à une cépée "
        "de plusieurs tiges.\n"
        "\\end{itemize}\n"
        'La ligne « total » inclut à la fois les arbres de franc-pied et le taillis.\n\n'
        + _table_to_latex(dendro, _CAPTION_DENDRO, f"DendroBisDisp-{lid}")
        + "\n"
        f"La figure~\\ref{{fig:GraphDendroDisp-{lid}}}\\footnote{{{_FOOTNOTE_BOX}}} "
        f"complète le tableau~\\ref{{DendroBisDisp-{lid}}} en illustrant la variabilité "
        "des données entre les placettes.\\\\\n\n"
        "\\begin{figure}[H]\n"
        "\\centering\n"
        f"{fig_latex}\n"
        f"\\caption{{{_CAPTION_GRAPH_DENDRO}}}\n"
        f"\\label{{fig:GraphDendroDisp-{lid}}}\n"
        "\\end{figure}\n"
        "\\FloatBarrier\n"
        "A la différence du tableau précédent, le tableau~"
        f"\\ref{{StructureBisDisp-{lid}}} présente les principales caractéristiques "
        "dendrométriques (volume, surface terrière et nombre de tiges à l'hectare) des "
        "arbres vivants par catégories de diamètre, accompagnée de leur coefficient de "
        "variation et précision.\\\\\n"
        "Dans ce tableau, les arbres de franc-pied et les tiges de taillis ne sont pas "
        "différenciées.\n\n"
        + _table_to_latex(
            structure, caption_bv_structure(ctx.codes, ctx.num_disp), f"StructureBisDisp-{lid}"
        )
        + "\n\\FloatBarrier\n\\newpage\n\n"
        "\\subsection{Structure}\n"
        f"La figure~\\ref{{fig:ClasseDisp-{lid}}} permet de visualiser la répartition du "
        "volume et du nombre de tiges par classe de diamètre (espacées chacune de 5 cm). "
        "On distingue ici, selon leur origine végétative, les arbres de franc-pied des "
        "tiges de taillis.\n\n"
        "\\begin{figure}[H]\n"
        "\\centering\n"
        f"{fig_classe_latex}\n"
        f"\\caption{{{_CAPTION_CLASSE}}}\n"
        f"\\label{{fig:ClasseDisp-{lid}}}\n"
        "\\end{figure}\n"
        "\\FloatBarrier\n\\newpage\n\n"
        + hauteurs_block
        + "\\subsection{Composition}\n"
        f"Sur {quote}, {species_txt} espèces sous forme de semis, de brins de taillis ou "
        f"d'arbres de franc-pied ont été échantillonnées. La figure~\\ref{{fig:CompoGlobalDisp-{lid}}} "
        "donne une image de la répartition de la densité des différentes essences dans "
        "chacun des stades de vie de l'arbre :\n"
        "\\begin{itemize}\n"
        "\\item semis (inférieurs à 50 cm de hauteur ; exprimé en pourcentage de recouvrement),\n"
        "\\item classes de régénération (tiges de hauteur supérieure à 50 cm et de diamètre "
        "inférieur à 7, 5 cm ; classes 1, 2 et 3).\n"
        "\\item brins de taillis (tiges de diamètre supérieur à 7, 5 cm)\n"
        "\\item perches de franc-pied (tiges dont le diamètre est compris entre 7, 5 et 17, 5 cm)\n"
        "\\item arbres précomptables (tiges de diamètre supérieur à 17, 5 cm)\n"
        "\\end{itemize}\n\n"
        "\\begin{figure}[H]\n"
        "\\centering\n"
        f"{fig_compo_global_latex}\n"
        f"\\caption{{{_CAPTION_COMPO_GLOBAL}}}\n"
        f"\\label{{fig:CompoGlobalDisp-{lid}}}\n"
        "\\end{figure}\n"
        "\\FloatBarrier\n\n"
        f"La figure~\\ref{{fig:CompoDisp-{lid}}} illustre la part relative des différentes "
        "essences relevées, selon un regroupement opéré et précisé dans le tableau~\\ref{EssReg} "
        "en annexe~\\ref{Regroupement}. Elle est constituée de deux cercles concentriques :\n"
        "\\begin{itemize}\n"
        '\\item Le cercle « intérieur » présente la part des différentes essences en nombre '
        "de tiges (Nha)\n"
        '\\item Le cercle « extérieur » présente la part des différentes essences en volume '
        "(m\\up{3}/ha).\n"
        "\\end{itemize}\n\n"
        "\\begin{figure}[H]\n"
        "\\centering\n"
        f"{fig_compo_latex}\n"
        f"\\caption{{{_CAPTION_COMPO}}}\n"
        f"\\label{{fig:CompoDisp-{lid}}}\n"
        "\\end{figure}\n"
        f"Le tableau~\\ref{{TabCompoBisDisp-{lid}}} précise les valeurs absolues et relatives "
        "pour chaque groupe d'essence, en nombre de tiges et en volume.\n"
        + _table_to_latex(compo_table, _CAPTION_TAB_COMPO, f"TabCompoBisDisp-{lid}")
        + "\n"
        "\\FloatBarrier\n\\clearpage\n\n"
        "\\subsection{Composition et structure}\n"
        f"La figure~\\ref{{fig:CompoNGDisp-{lid}}} précise la figure précédente en introduisant "
        "la notion de structure du peuplement. Ainsi, on visualise la distribution des essences "
        "relevées (regroupement précisé dans le tableau~\\ref{EssReg} en annexe~\\ref{Regroupement}) "
        "dans les différentes catégories de diamètre, à la fois en densité et en volume, pour "
        "toutes tiges confondues (taillis et franc-pied).\n\n"
        "\\begin{figure}[H]\n"
        "\\centering\n"
        f"{fig_compong_latex}\n"
        f"\\caption{{{_CAPTION_COMPO_NG}}}\n"
        f"\\label{{fig:CompoNGDisp-{lid}}}\n"
        "\\end{figure}\n"
        "\\FloatBarrier\n\n"
        + etat_block
        + group_blocks
        + notes_block
    )
