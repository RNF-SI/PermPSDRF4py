"""Chapitre Dendromicrohabitats (CodeEco) pour le carnet PSDRF."""

from __future__ import annotations

from pathlib import Path
import math
import textwrap

import pandas as pd

from python.template.carnet.context import CarnetContext
from python.template.carnet.latex_util import includegraphics_if_exists
from python.template.carnet.carnet_texts import (
    CAPTION_CODEECO_BY_CAT,
    CAPTION_CODEECO_MAIN,
    CAPTION_CODEECO_RARE,
    CODEECO_BY_CAT_FIG_REF,
    CODEECO_INTRO,
    CODEECO_MAIN_FIG_REF,
    CODEECO_RARE_FIG_REF,
    CODEECO_YLABEL_CAT_BOTTOM,
    CODEECO_YLABEL_CAT_TOP,
    codeeco_ylabel_main,
    codeeco_ylabel_rare,
    format_label,
)
from python.template.carnet.codeeco_palette import (
    colors_for_notes,
    get_codeeco_palette,
    note_to_code_map,
    resolve_codeeco_color,
)
from python.script.codeecolo_split import explode_codeecolo_dataframe
from python.template.carnet.carnet_group_utils import (
    latex_group_data_insufficient_notice,
    subset_group_tables as _subset_group_tables_impl,
)
from python.template.carnet.carnet_utils import pick_cycle as _pick_cycle, safe_slug as _safe_slug
from python.template.carnet.ic_errorbars import (
    ic95_ratio_from_numerator_bounds,
    plot_ic95_errorbars_aligned,
    plot_ic95_interval,
    psdrf_ic_95_limits,
)

MIN_GROUP_PLOTS = 2
SEUIL = 0.01
CAT_ORDER = ["PER", "PB", "BM", "GB", "TGB"]
_KNOWN_CODIFS = {"2018", "efi", "prosilva", "engref", "irstea"}


def _normalize_codeeco_token(v: object) -> str:
    """Normalise un code DMH (ex: 500.0 -> 500, cv11 -> CV11)."""
    s = str(v).strip()
    if not s:
        return ""
    # Cas fréquent après lecture tabulaire: 500.0 au lieu de 500
    try:
        f = float(s.replace(",", "."))
        if math.isfinite(f) and f.is_integer():
            return str(int(f))
    except (TypeError, ValueError):
        pass
    # Cas "EFI CV11" / "PROSILVA 500" : on garde le token code.
    parts = s.split()
    if len(parts) >= 2 and parts[0].strip().lower() in _KNOWN_CODIFS:
        s = parts[-1]
    return s.upper()


def _extract_codif_hint(v: object) -> str:
    s = str(v).strip()
    if not s:
        return ""
    parts = s.split()
    if not parts:
        return ""
    p0 = parts[0].strip().lower()
    return p0 if p0 in _KNOWN_CODIFS else ""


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


def _wrap_label(s: str, width: int = 50) -> str:
    txt = " ".join(str(s).split())
    if not txt:
        return ""
    return "\n".join(textwrap.wrap(txt, width=width, break_long_words=False, break_on_hyphens=False))


def _load_tables(ctx: CarnetContext) -> dict:
    te = ctx.tables_elab
    return te.get("Tableaux", {}) if isinstance(te, dict) else {}


def _codeeco_label_map(ctx: CarnetContext) -> dict[str, str]:
    ce = ctx.codes.get("CodeEcologie")
    if not isinstance(ce, pd.DataFrame) or ce.empty:
        return {}
    if not {"Codification", "Code", "Descriptif"}.issubset(ce.columns):
        return {}
    ref = ce.copy()
    ref["Code"] = ref["Code"].map(_normalize_codeeco_token)
    ref["Codification"] = ref["Codification"].astype(str).str.strip().str.lower()
    ref["Descriptif"] = ref["Descriptif"].astype(str).str.strip()
    # Priorité aux libellés 2018 (les plus explicites dans les jeux récents),
    # puis EFI, puis le reste.
    prio = {"2018": 0, "efi": 1}
    ref["_prio"] = ref["Codification"].map(lambda v: prio.get(v, 9))
    ref = ref.sort_values(["Code", "_prio", "Descriptif"])
    return (
        ref[["Code", "Descriptif"]]
        .dropna()
        .drop_duplicates("Code", keep="first")
        .set_index("Code")["Descriptif"]
        .to_dict()
    )


def _label_for_code(raw_code: object, map_desc: dict[str, str]) -> str:
    code = _normalize_codeeco_token(raw_code)
    direct = map_desc.get(code)
    if direct:
        return direct
    # Codes agrégés possibles (ex: CV21-DE11)
    parts = [p for p in code.split("-") if p]
    if not parts:
        return code
    labels = [map_desc.get(p, p) for p in parts]
    return " + ".join(labels)


def _is_valid_codeeco(v: object) -> bool:
    if pd.isna(v):
        return False
    s = str(v).strip()
    if not s:
        return False
    return s.lower() not in ("nan", "na", "none")


def _explode_codeeco_units(df: pd.DataFrame, code_col: str = "CodeEcolo") -> pd.DataFrame:
    if not isinstance(df, pd.DataFrame) or df.empty or code_col not in df.columns:
        return pd.DataFrame()
    d = df.copy()
    d = d[d[code_col].map(_is_valid_codeeco)].copy()
    if d.empty:
        return pd.DataFrame()
    d["_raw_codeeco"] = d[code_col].astype(str)
    if "Codification" not in d.columns:
        d["Codification"] = d["_raw_codeeco"].map(_extract_codif_hint)
    else:
        d["Codification"] = d["Codification"].fillna("").astype(str).str.strip().str.lower()
        missing = d["Codification"].eq("")
        if missing.any():
            d.loc[missing, "Codification"] = d.loc[missing, "_raw_codeeco"].map(_extract_codif_hint)
    # Éclatement idempotent (même logique que calculs / agrégation).
    d = explode_codeecolo_dataframe(d, code_col, warn_if_expanded=False)
    if d.empty:
        return d
    d[code_col] = d[code_col].map(_normalize_codeeco_token)
    d = d[d[code_col].map(_is_valid_codeeco)].copy()
    d = d.drop(columns=["_raw_codeeco"], errors="ignore")
    return d


def _ic_bounds(mean_val: float, er_percent: float) -> tuple[float, float] | None:
    if not math.isfinite(mean_val) or not math.isfinite(er_percent):
        return None
    d = abs(float(mean_val) * float(er_percent) / 100.0)
    return max(0.0, float(mean_val) - d), float(mean_val) + d


def _codeeco_by_code_table(tableaux: dict, ctx: CarnetContext) -> pd.DataFrame:
    t = _pick_cycle(tableaux.get("psdrfDispCodes_CodeEcolo", pd.DataFrame()), ctx.bilan_cycle)
    if isinstance(t, pd.DataFrame) and not t.empty:
        d = t.copy()
    else:
        # Fallback robuste fréquent: tables Codes vides, Tot_CatCodeEcolo disponible.
        base = _pick_cycle(tableaux.get("psdrfDispTot_CatCodeEcolo", pd.DataFrame()), ctx.bilan_cycle)
        if base.empty or "CodeEcolo" not in base.columns:
            return pd.DataFrame()
        d = base.copy()
        d["Nha"] = pd.to_numeric(d.get("Nha", 0), errors="coerce").fillna(0.0)
        d["Er_Nha"] = pd.to_numeric(d.get("Er_Nha", 0), errors="coerce").fillna(0.0)
        d["NbrePlacettes"] = pd.to_numeric(d.get("NbrePlacettes", 0), errors="coerce").fillna(0.0)
        d = (
            d.groupby("CodeEcolo", as_index=False)
            .agg(
                Nha=("Nha", "sum"),
                Er_Nha=("Er_Nha", lambda x: float((x**2).sum()) ** 0.5),
                NbrePlacettes=("NbrePlacettes", "max"),
            )
        )
    if d.empty or "CodeEcolo" not in d.columns:
        return pd.DataFrame()
    d = _explode_codeeco_units(d, "CodeEcolo")
    if d.empty:
        return pd.DataFrame()
    d["Nha"] = pd.to_numeric(d.get("Nha", 0), errors="coerce").fillna(0.0)
    d["Er_Nha"] = pd.to_numeric(d.get("Er_Nha", 0), errors="coerce")
    d["NbrePlacettes"] = pd.to_numeric(d.get("NbrePlacettes", 0), errors="coerce")
    desc_map = _codeeco_label_map(ctx)
    d["Note"] = d["CodeEcolo"].map(lambda x: _label_for_code(x, desc_map))
    agg_map: dict[str, tuple[str, str | callable]] = {
        "CodeEcolo": ("CodeEcolo", "first"),
        "Nha": ("Nha", "sum"),
        "Er_Nha": (
            "Er_Nha",
            lambda x: float((pd.to_numeric(x, errors="coerce").fillna(0.0) ** 2).sum())
            ** 0.5,
        ),
        "NbrePlacettes": ("NbrePlacettes", "max"),
    }
    if "Codification" in d.columns:
        agg_map["Codification"] = ("Codification", "first")
    if {"IC95_inf_Nha", "IC95_sup_Nha"}.issubset(d.columns):
        agg_map["IC95_inf_Nha"] = ("IC95_inf_Nha", "sum")
        agg_map["IC95_sup_Nha"] = ("IC95_sup_Nha", "sum")
    d = d.groupby("Note", as_index=False).agg(**agg_map)
    d = d[d["Nha"] > 0].copy()
    return d


def _codeeco_by_cat_table(tableaux: dict, ctx: CarnetContext) -> pd.DataFrame:
    t = _pick_cycle(tableaux.get("psdrfDispCodes_CatCodeEcolo", pd.DataFrame()), ctx.bilan_cycle)
    if isinstance(t, pd.DataFrame) and not t.empty:
        d = t.copy()
    else:
        d = _pick_cycle(tableaux.get("psdrfDispTot_CatCodeEcolo", pd.DataFrame()), ctx.bilan_cycle)
    if d.empty or not {"Cat", "CodeEcolo"}.issubset(d.columns):
        return pd.DataFrame()
    d = _explode_codeeco_units(d, "CodeEcolo")
    if d.empty:
        return pd.DataFrame()
    d["Nha"] = pd.to_numeric(d.get("Nha", 0), errors="coerce").fillna(0.0)
    d["Er_Nha"] = pd.to_numeric(d.get("Er_Nha", 0), errors="coerce").fillna(0.0)
    d["NbrePlacettes"] = pd.to_numeric(d.get("NbrePlacettes", 0), errors="coerce").fillna(0.0)
    desc_map = _codeeco_label_map(ctx)
    d["Note"] = d["CodeEcolo"].map(lambda x: _label_for_code(x, desc_map))
    agg_map: dict[str, tuple[str, str | callable]] = {
        "CodeEcolo": ("CodeEcolo", "first"),
        "Nha": ("Nha", "sum"),
        "Er_Nha": ("Er_Nha", lambda x: float((x**2).sum()) ** 0.5),
        "NbrePlacettes": ("NbrePlacettes", "max"),
    }
    if "Codification" in d.columns:
        agg_map["Codification"] = ("Codification", "first")
    if {"IC95_inf_Nha", "IC95_sup_Nha"}.issubset(d.columns):
        agg_map["IC95_inf_Nha"] = ("IC95_inf_Nha", "sum")
        agg_map["IC95_sup_Nha"] = ("IC95_sup_Nha", "sum")
    d = d.groupby(["Cat", "Note"], as_index=False).agg(**agg_map)
    d = d[d["Nha"] > 0].copy()
    d["Cat"] = pd.Categorical(d["Cat"], categories=CAT_ORDER, ordered=True)
    d = d.sort_values(["Cat", "Nha"])
    return d


def _build_main_and_rare_figures(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> tuple[Path | None, Path | None, bool]:
    d = _codeeco_by_code_table(tableaux, ctx)
    if d.empty:
        return None, None, False
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None, None, False

    total = float(d["Nha"].sum())
    if total <= 0:
        return None, None, False
    main = d[d["Nha"] > total * SEUIL].copy().sort_values("Nha")
    rare = d[d["Nha"] <= total * SEUIL].copy().sort_values("Nha")
    if main.empty:
        return None, None, bool(not rare.empty)
    for df in (main, rare):
        if not df.empty:
            df["NoteW"] = df["Note"].astype(str).map(lambda s: _wrap_label(s, 50))

    # Palette stable (codification + code), pour toutes les codifications.
    palette = get_codeeco_palette(ctx.codes)
    note_color: dict[str, str] = {}
    for _, r in d.iterrows():
        note = str(r.get("Note", "")).strip()
        if not note or note in note_color:
            continue
        code = _normalize_codeeco_token(r.get("CodeEcolo", ""))
        codif = str(r.get("Codification", "")).strip().lower() if "Codification" in d.columns else ""
        note_color[note] = resolve_codeeco_color(palette, code, codification=codif or None)

    def _plot(df: pd.DataFrame, *, title_y: str, fname: str) -> Path | None:
        if df.empty:
            return None
        y = np.arange(len(df))
        vals = df["Nha"].to_numpy(dtype=float)
        bar_colors = [note_color.get(str(n), "#9e9e9e") for n in df["Note"].tolist()]
        # Plus de hauteur + marge gauche pour éviter la superposition des labels.
        fig_h = max(4.2, min(14.0, 2.4 + 0.48 * len(df)))
        fig, ax = plt.subplots(figsize=(11.8, fig_h))
        ax.barh(y, vals, color=bar_colors, edgecolor="white")
        for i, (_, r) in enumerate(df.iterrows()):
            v = float(vals[i])
            plot_ic95_errorbars_aligned(
                ax,
                [i],
                [v],
                r,
                "Nha",
                er_col="Er_Nha",
                horizontal=True,
            )
        for i, v in enumerate(vals):
            ax.text(v * 1.01, i, f"{v:.2f}" if v < 10 else f"{v:.0f}", va="center", fontsize=7, color="#555555")
        ax.set_yticks(y)
        ax.set_yticklabels(df["NoteW"].tolist(), fontsize=8.2)
        ax.set_xlabel(title_y)
        ax.set_ylabel("Microhabitats", fontsize=8.2)
        ax.grid(axis="x", linestyle=":", alpha=0.3)
        ax.set_xlim(0, float(max(vals) * 1.18))
        fig.subplots_adjust(left=0.43, right=0.98, top=0.98, bottom=0.08)
        out = ctx.figures_dir / fname
        fig.savefig(out, dpi=220, bbox_inches="tight")
        plt.close(fig)
        return out

    seuil_pct = int(SEUIL * 100)
    main_fig = _plot(
        main,
        title_y=codeeco_ylabel_main(seuil_pct),
        fname=f"CodesEco_{suffix}.png",
    )
    rare_fig = _plot(
        rare,
        title_y=codeeco_ylabel_rare(seuil_pct),
        fname=f"CodesEcoRare_{suffix}.png",
    )
    return main_fig, rare_fig, bool(not rare.empty)


def _build_by_cat_figure(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> Path | None:
    d = _codeeco_by_cat_table(tableaux, ctx)
    if d.empty:
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None
    # Filtre seuil par catégorie comme en R.
    d["TotCat"] = d.groupby("Cat")["Nha"].transform("sum")
    d = d[d["Nha"] > d["TotCat"] * SEUIL].copy()
    if d.empty:
        return None

    notes = sorted(d["Note"].astype(str).unique().tolist())
    cats = [c for c in CAT_ORDER if c in d["Cat"].astype(str).unique().tolist()]
    if not cats:
        return None
    mat = (
        d.pivot_table(index="Cat", columns="Note", values="Nha", aggfunc="sum")
        .reindex(index=cats, columns=notes)
        .fillna(0.0)
    )
    # Dénominateur du panneau bas comme dans le R:
    # nombre d'arbres porteurs de DMH par catégorie (table Tot_CatCodeEcolo, sans filtre seuil).
    tot_src = _pick_cycle(tableaux.get("psdrfDispTot_CatCodeEcolo", pd.DataFrame()), ctx.bilan_cycle)
    if isinstance(tot_src, pd.DataFrame) and not tot_src.empty and {"Cat", "Nha"}.issubset(tot_src.columns):
        den = tot_src.copy()
        if "CodeEcolo" in den.columns:
            den = den[den["CodeEcolo"].notna()]
        den["Cat"] = den["Cat"].astype(str)
        den["Nha"] = pd.to_numeric(den["Nha"], errors="coerce").fillna(0.0)
        den = den.groupby("Cat", as_index=True)["Nha"].sum().reindex(cats).fillna(0.0)
    else:
        den = mat.sum(axis=1)
    rel = mat.div(den.replace(0, pd.NA), axis=0).fillna(0.0)
    x = np.arange(len(cats))
    palette = get_codeeco_palette(ctx.codes)
    n2c = note_to_code_map(d)
    if not n2c:
        desc_map = _codeeco_label_map(ctx)
        n2c = {str(desc): str(code) for code, desc in desc_map.items()}
    # Couleurs stables par note, en tenant compte de la codification si disponible.
    note_colors = colors_for_notes(notes, palette, n2c)
    if "Codification" in d.columns and "CodeEcolo" in d.columns:
        d_note = d.sort_values("Nha", ascending=False).drop_duplicates(subset=["Note"])
        for _, r in d_note.iterrows():
            note = str(r.get("Note", ""))
            if not note:
                continue
            code = _normalize_codeeco_token(r.get("CodeEcolo", ""))
            codif = str(r.get("Codification", "")).strip().lower()
            note_colors[note] = resolve_codeeco_color(palette, code, codification=codif or None)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.2, 6.9), sharex=True)
    b1 = np.zeros(len(cats))
    b2 = np.zeros(len(cats))
    for i, note in enumerate(notes):
        v1 = mat[note].to_numpy(dtype=float)
        v2 = rel[note].to_numpy(dtype=float)
        col = note_colors.get(str(note), "#9e9e9e")
        ax1.bar(x, v1, bottom=b1, color=col, edgecolor="white", linewidth=0.3, label=_wrap_label(note, 35))
        ax2.bar(x, v2, bottom=b2, color=col, edgecolor="white", linewidth=0.3)
        b1 += v1
        b2 += v2
    # IC95 panneau haut : comme psdrf_CodeEco.Rnw (ic_cat + psdrf_ic_95_limits sur le cumul par Cat).
    ic_cat = (
        d.groupby("Cat", as_index=False)
        .agg(
            Nha=("Nha", "sum"),
            Er_Nha=(
                "Er_Nha",
                lambda s: float((pd.to_numeric(s, errors="coerce").fillna(0.0) ** 2).sum()) ** 0.5,
            ),
            NbrePlacettes=("NbrePlacettes", "max"),
        )
        .set_index("Cat")
        .reindex(cats)
    )
    stacked_max = float(mat.sum(axis=1).max()) if not mat.empty else 0.0
    ycap_abs = stacked_max * 1.35 if stacked_max > 0 else 1.0
    ymin_ic, ymax_ic = psdrf_ic_95_limits(
        ic_cat["Nha"].to_numpy(dtype=float),
        ic_cat["Er_Nha"].to_numpy(dtype=float),
        ic_cat["NbrePlacettes"].to_numpy(dtype=float),
    )
    if ymin_ic is not None:
        plot_ic95_interval(ax1, x, ymin_ic, ymax_ic, cap=ycap_abs)
    ax1.set_ylabel(CODEECO_YLABEL_CAT_TOP, fontsize=10)
    ax1.grid(axis="y", linestyle=":", alpha=0.3)
    if math.isfinite(ycap_abs) and ycap_abs > 0:
        ax1.set_ylim(0, ycap_abs)
    ax2.set_ylabel(CODEECO_YLABEL_CAT_BOTTOM, fontsize=10)
    ax2.grid(axis="y", linestyle=":", alpha=0.3)
    ratio_tot = rel.sum(axis=1) if not rel.empty else pd.Series(dtype=float)
    ymax2 = float(ratio_tot.max()) if not ratio_tot.empty else 0.0
    ycap_rel = ymax2 * 1.18 if math.isfinite(ymax2) and ymax2 > 0 else 1.0
    if math.isfinite(ycap_rel) and ycap_rel > 0:
        ax2.set_ylim(0, ycap_rel)
    # IC sur le ratio : IC(Nha) / arbres porteurs (NhaTot), aligné sur le cumul empilé.
    if ymin_ic is not None:
        den_arr = den.reindex(cats).fillna(0.0).to_numpy(dtype=float)
        stack_ratio = rel.sum(axis=1).reindex(cats).fillna(0.0).to_numpy(dtype=float)
        n_arr = ic_cat["Nha"].to_numpy(dtype=float)
        ymin_r, ymax_r = ic95_ratio_from_numerator_bounds(
            ymin_ic,
            ymax_ic,
            n_arr,
            den_arr,
            stack_ratio,
        )
        if ymin_r is not None:
            plot_ic95_interval(ax2, x, ymin_r, ymax_r, cap=ycap_rel)
    ax2.set_xticks(x)
    ax2.set_xticklabels(cats, fontsize=10)
    ax1.tick_params(axis="y", labelsize=9)
    ax1.tick_params(axis="x", labelsize=9)
    ax2.tick_params(axis="y", labelsize=9)
    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="center left",
        frameon=False,
        fontsize=7.0,
        title="Microhabitats",
        title_fontsize=9,
        ncol=1,
        bbox_to_anchor=(0.995, 0.5),
    )
    fig.subplots_adjust(left=0.10, right=0.74, top=0.98, bottom=0.08, hspace=0.14)
    out = ctx.figures_dir / f"CodesEco3_{suffix}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


_CODEECO_GROUP_TABLE_BASES = [
    "psdrfDispCodes_",
    "psdrfDispCodes_CodeEcolo",
    "psdrfDispCodes_CatCodeEcolo",
    "psdrfDispTot_CatCodeEcolo",
]


def _group_plot_ids(ctx: CarnetContext, group_col: str, group_val: str) -> list[str]:
    plac = ctx.donnees.get("Placettes")
    if not isinstance(plac, pd.DataFrame) or plac.empty or group_col not in plac.columns:
        return []
    d = plac[plac["NumDisp"] == ctx.num_disp].copy()
    if "Cycle" in d.columns:
        d = d[d["Cycle"] == ctx.bilan_cycle]
    d = d[d[group_col].astype(str) == str(group_val)]
    if "NumPlac" not in d.columns:
        return []
    return d["NumPlac"].astype(str).dropna().unique().tolist()


def _render_codeeco_core(
    ctx: CarnetContext,
    tableaux: dict,
    *,
    suffix: str,
    label_suffix: str,
) -> str:
    main_fig, rare_fig, has_rare = _build_main_and_rare_figures(tableaux, ctx, suffix=suffix)
    by_cat_fig = _build_by_cat_figure(tableaux, ctx, suffix=suffix)

    if main_fig is None and by_cat_fig is None:
        return "\\begin{center}\\textit{Pas de données renseignées.}\\end{center}\n\n"

    out = [CODEECO_INTRO]
    if main_fig is not None:
        out.append(
            format_label(CODEECO_MAIN_FIG_REF, label_suffix)
            + "\\begin{figure}[H]\n\\centering\n"
            + includegraphics_if_exists(main_fig, width="0.96\\linewidth")
            + f"\n\\caption{{{CAPTION_CODEECO_MAIN}}}\n"
            + f"\\label{{fig:CodesEco{label_suffix}}}\n"
            + "\\end{figure}\n\\FloatBarrier\n\n"
        )
    if has_rare:
        out.append(
            format_label(CODEECO_RARE_FIG_REF, label_suffix)
            + "\\begin{figure}[H]\n\\centering\n"
            + includegraphics_if_exists(rare_fig, width="0.96\\linewidth")
            + f"\n\\caption{{{CAPTION_CODEECO_RARE}}}\n"
            + f"\\label{{fig:CodesEcoRare{label_suffix}}}\n"
            + "\\end{figure}\n\\FloatBarrier\n\n"
        )
    if by_cat_fig is not None:
        out.append(
            format_label(CODEECO_BY_CAT_FIG_REF, label_suffix)
            + "\\begin{figure}[H]\n\\centering\n"
            + includegraphics_if_exists(by_cat_fig, width="0.96\\linewidth")
            + f"\n\\caption{{{CAPTION_CODEECO_BY_CAT}}}\n"
            + f"\\label{{fig:CodesEco3{label_suffix}}}\n"
            + "\\end{figure}\n\\FloatBarrier\n\n"
        )
    return "".join(out)


def _build_group_blocks(ctx: CarnetContext, tableaux: dict) -> str:
    if not tuple(getattr(ctx, "group_columns", None) or ()):
        return ""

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

    parts: list[str] = []
    for col in list(ctx.group_columns):
        if col not in sub.columns:
            continue
        vals = sub[[col, "NumPlac"]].dropna(subset=[col]).drop_duplicates()
        if vals.empty:
            continue
        vals["_val_txt"] = vals[col].astype(str)
        for val_txt in sorted(vals["_val_txt"].unique().tolist()):
            n_plac = vals[vals["_val_txt"] == val_txt]["NumPlac"].nunique()
            title = f"{col} : {_latex_escape_min(val_txt)}"
            parts.append(f"\\subsection{{{title}}}\n")
            if n_plac < MIN_GROUP_PLOTS:
                parts.append("Nombre insuffisant de placettes dans ce regroupement.\n\n")
                continue
            gt, insufficient = _subset_group_tables_impl(
                tableaux, col, val_txt, _CODEECO_GROUP_TABLE_BASES
            )
            if insufficient:
                parts.append(latex_group_data_insufficient_notice())
                continue
            _ = _group_plot_ids(ctx, col, val_txt)
            suffix = f"{col}_{_safe_slug(val_txt)}_c{ctx.bilan_cycle}"
            label_suffix = _safe_slug(suffix)
            parts.append(
                _render_codeeco_core(
                    ctx,
                    gt,
                    suffix=suffix,
                    label_suffix=f"_{label_suffix}",
                )
            )
    if not parts:
        return ""
    return "\\section{Analyse par regroupement de placettes}\n" + "".join(parts)


def build_codeeco_chapter_tex(ctx: CarnetContext) -> str:
    lid = f"c{ctx.bilan_cycle}"
    tableaux = _load_tables(ctx)
    suffix = f"disp{ctx.num_disp}_c{ctx.bilan_cycle}"
    body = _render_codeeco_core(
        ctx,
        tableaux,
        suffix=suffix,
        label_suffix=f"Disp_{lid}",
    )
    groups = _build_group_blocks(ctx, tableaux)
    return (
        "\\chapter{Dendromicrohabitats}\n"
        f"\\label{{chap:CodeEco-{lid}}}\n\n"
        + "\\section{Analyse du dispositif entier}\n"
        + body
        + groups
    )

