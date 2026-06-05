"""Chapitre État de conservation (radar RNF) pour le carnet PSDRF."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from python.template.carnet.context import CarnetContext
from python.script.metier_params import get_cat_breaks
from python.template.carnet.carnet_utils import pick_cycle as _pick_cycle, safe_slug as _safe_slug
from python.template.carnet.carnet_texts import (
    CONSERV_CAPTION_DISP,
    CONSERV_INTRO_DISP,
    format_label,
)
from python.template.carnet.latex_util import latex_path

MIN_GROUP_PLOTS = 2

_CONSERVATION_TABLES = (
    "psdrfDispFpied_",
    "psdrfDispFpied_Classe",
    "psdrfDispTaillis_",
    "psdrfDispTaillis_Classe",
    "psdrfDispBMP_",
    "psdrfDispBMS_",
    "psdrfDispBM_",
    "psdrfDispBM_StadeD",
)

_RADAR_AXES = ("BMort", "BMort30", "StadeD", "DivClasses", "PartTGB")
_RADAR_LABELS = (
    "Rapport :\nBMort/BTotal",
    "Rapport :\nBMort>30/BMort total",
    "Stades de \npourriture présents",
    "Diversité des \nclasses de diamètre ",
    "Part de TGB",
)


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


def _load_tableaux(ctx: CarnetContext) -> dict:
    te = ctx.tables_elab
    return te.get("Tableaux", {}) if isinstance(te, dict) else {}


def _filter_disp_cycle(
    df: pd.DataFrame, ctx: CarnetContext
) -> pd.DataFrame:
    if df.empty:
        return df
    d = df[df["NumDisp"] == ctx.num_disp].copy()
    return _pick_cycle(d, ctx.bilan_cycle)


def _format_group_val(value: object) -> str:
    num = pd.to_numeric(value, errors="coerce")
    if pd.notna(num) and float(num) == int(float(num)):
        return str(int(float(num)))
    return str(value).strip()


def _effective_group_columns(
    ctx: CarnetContext, plac: pd.DataFrame
) -> tuple[str, ...]:
    """Colonnes de regroupement demandées via --groups (aucun repli par défaut)."""
    requested = tuple(ctx.group_columns) if ctx.group_columns else ()
    if not requested:
        return ()
    usable = tuple(c for c in requested if c in plac.columns)
    if usable:
        return usable
    for fallback in ("Strate", "Habitat", "Groupe", "Groupe1", "Groupe2"):
        if fallback in plac.columns:
            return (fallback,)
    return requested


def _match_group_mask(series: pd.Series, group_val: str) -> pd.Series:
    """Aligne placettes (Strate 1) et tables (Strate 1.0)."""
    target_num = pd.to_numeric(group_val, errors="coerce")
    col_num = pd.to_numeric(series, errors="coerce")
    if pd.notna(target_num) and col_num.notna().any():
        return col_num == float(target_num)
    return series.astype(str).str.strip() == str(group_val).strip()


def _subset_conservation_tables(
    tableaux: dict,
    ctx: CarnetContext,
    *,
    group_col: str | None = None,
    group_val: str | None = None,
) -> dict[str, pd.DataFrame]:
    out: dict[str, pd.DataFrame] = {}
    for base in _CONSERVATION_TABLES:
        if group_col:
            name = base.replace("psdrfDisp", f"psdrfDisp{group_col}")
        else:
            name = base
        df = tableaux.get(name, pd.DataFrame())
        if not isinstance(df, pd.DataFrame):
            df = pd.DataFrame()
        df = _filter_disp_cycle(df, ctx)
        if group_col and group_val and group_col in df.columns:
            df = df[_match_group_mask(df[group_col], str(group_val))].copy()
        out[base] = df
    return out


def _includegraphics_carnet(
    ctx: CarnetContext, path: Path, *, width: str
) -> str:
    """Chemin relatif au .tex (carnet/) pour une compilation fiable."""
    if not path.is_file():
        return "% image absente"
    try:
        rel = path.resolve().relative_to(ctx.carnet_dir.resolve()).as_posix()
    except ValueError:
        rel = latex_path(path)
    return rf"\includegraphics[width={width}]{{{rel}}}"


def _numeric_series(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series(dtype=float)
    return pd.to_numeric(df[col], errors="coerce")


def _cut_score(
    values: pd.Series,
    breaks: list[float],
    labels: list[int],
    *,
    right: bool = True,
) -> pd.Series:
    cats = pd.cut(values, bins=breaks, labels=labels, right=right)
    return pd.to_numeric(cats, errors="coerce")


def _get_radar_coords(
    tables: dict[str, pd.DataFrame],
    *,
    codes=None,
    num_disp: int | None = None,
) -> dict[str, float] | None:
    """Portage de get_radar_coords() (psdrf_Carnet_V3.Rnw)."""
    fpied = tables.get("psdrfDispFpied_", pd.DataFrame())
    taillis = tables.get("psdrfDispTaillis_", pd.DataFrame())
    bmp = tables.get("psdrfDispBMP_", pd.DataFrame())
    bms = tables.get("psdrfDispBMS_", pd.DataFrame())
    bm = tables.get("psdrfDispBM_", pd.DataFrame())
    fpied_cl = tables.get("psdrfDispFpied_Classe", pd.DataFrame())
    taillis_cl = tables.get("psdrfDispTaillis_Classe", pd.DataFrame())
    bm_stade = tables.get("psdrfDispBM_StadeD", pd.DataFrame())

    def _vol_part(src: pd.DataFrame, col: str) -> float:
        if src.empty or col not in src.columns:
            return 0.0
        v = _numeric_series(src, col)
        v = v[(v.notna()) & (v != 0)]
        return float(v.sum()) if len(v) else 0.0

    v_arb = _vol_part(fpied, "Vha")
    v_tai = _vol_part(taillis, "Vha")
    v_bmp = _vol_part(bmp, "Vha")
    v_bms = _vol_part(bms, "Vha")
    b_viv = v_arb + v_tai
    b_mort = v_bmp + v_bms
    b_tot = b_viv + b_mort
    if b_tot <= 0:
        return None

    ratio_bmt = b_mort / b_tot * 100.0
    note_bmt = float(
        _cut_score(
            pd.Series([ratio_bmt]),
            [-np.inf, 3, 5, 10, 15, 100],
            [1, 2, 3, 4, 5],
        ).iloc[0]
    )

    note_bm30 = 1.0
    if not bm.empty:
        bmp_sup = float(_numeric_series(bm, "BMPsup").sum())
        bms_sup = float(_numeric_series(bm, "BMSsup").sum())
        vha_bmt = float(_numeric_series(bm, "VhaBMT").sum())
        if vha_bmt > 0:
            ratio_bm30 = (bmp_sup + bms_sup) / vha_bmt * 100.0
            note_bm30 = float(
                _cut_score(
                    pd.Series([ratio_bm30]),
                    [-np.inf, 5, 25, 50, 75, 100],
                    [1, 2, 3, 4, 5],
                ).iloc[0]
            )

    note_bmd = 1.0
    if not bm_stade.empty and {"StadeD", "VhaBMT"}.issubset(bm_stade.columns):
        sd = bm_stade.copy()
        sd["VhaBMT"] = _numeric_series(sd, "VhaBMT")
        sd = sd[sd["VhaBMT"].notna() & (sd["VhaBMT"] > 0)]
        sd = sd[sd["StadeD"].notna()]
        if not sd.empty:
            vha_tot = float(sd["VhaBMT"].sum())
            if vha_tot > 0:
                sd["RatioBMD"] = sd["VhaBMT"] / vha_tot * 100.0
                sd["NoteRatioBMD"] = (sd["RatioBMD"] > 5).astype(int)
                note_bmd = float(sd["NoteRatioBMD"].cumsum().max())

    note_div = 1.0
    ba_parts: list[pd.DataFrame] = []
    if not fpied_cl.empty and "Gha" in fpied_cl.columns:
        f = fpied_cl.copy()
        f["Gha"] = _numeric_series(f, "Gha")
        f = f[f["Gha"].notna() & (f["Gha"] != 0)]
        if not f.empty:
            ba_parts.append(f[["Classe", "Gha"]].rename(columns={"Gha": "GhaArbres"}))
    if not taillis_cl.empty and "Gha" in taillis_cl.columns:
        t = taillis_cl.copy()
        t["Gha"] = _numeric_series(t, "Gha")
        t = t[t["Gha"].notna() & (t["Gha"] != 0)]
        if not t.empty:
            ba_parts.append(t[["Classe", "Gha"]].rename(columns={"Gha": "GhaTaillis"}))
    if ba_parts:
        basal = ba_parts[0]
        for extra in ba_parts[1:]:
            basal = basal.merge(extra, on="Classe", how="outer")
        for col in ("GhaArbres", "GhaTaillis"):
            if col not in basal.columns:
                basal[col] = 0.0
            basal[col] = basal[col].fillna(0.0)
        basal["Gha"] = basal["GhaArbres"] + basal["GhaTaillis"]
        gha_tot = float(basal["Gha"].sum())
        if gha_tot > 0:
            basal["RatioGha"] = basal["Gha"] / gha_tot * 100.0
            basal["NoteRatioGha"] = (basal["RatioGha"] > 5).astype(int)
            cum_gha = float(basal["NoteRatioGha"].cumsum().max())
            note_div = float(
                _cut_score(
                    pd.Series([cum_gha]),
                    [-np.inf, 3, 4, 5, 6, np.inf],
                    [1, 2, 3, 4, 5],
                    right=False,
                ).iloc[0]
            )

    note_tgb = 1.0
    if ba_parts:
        basal = ba_parts[0]
        for extra in ba_parts[1:]:
            basal = basal.merge(extra, on="Classe", how="outer")
        for col in ("GhaArbres", "GhaTaillis"):
            if col not in basal.columns:
                basal[col] = 0.0
            basal[col] = basal[col].fillna(0.0)
        basal["Gha"] = basal["GhaArbres"] + basal["GhaTaillis"]
        gha_tot = float(basal["Gha"].sum())
        if gha_tot > 0:
            brk = get_cat_breaks(codes, num_disp, upper=np.inf)
            basal["Cat"] = pd.cut(
                pd.to_numeric(basal["Classe"], errors="coerce"),
                bins=[-np.inf, *brk[1:]],
                labels=["PER", "PB", "BM", "GB", "TGB"],
            )
            tgb = basal[basal["Cat"].astype(str) == "TGB"]
            if not tgb.empty:
                ratio_tgb = float(tgb["Gha"].sum()) / gha_tot * 100.0
                note_tgb = float(
                    _cut_score(
                        pd.Series([ratio_tgb]),
                        [-np.inf, 0, 5, 10, 15, np.inf],
                        [1, 2, 3, 4, 5],
                        right=False,
                    ).iloc[0]
                )

    return {
        "BMort": note_bmt,
        "BMort30": note_bm30,
        "StadeD": note_bmd,
        "DivClasses": note_div,
        "PartTGB": note_tgb,
    }


def _plot_count(
    ctx: CarnetContext,
    *,
    group_col: str | None = None,
    group_val: str | None = None,
) -> int:
    plac = ctx.donnees.get("Placettes")
    if not isinstance(plac, pd.DataFrame) or plac.empty:
        return 0
    d = plac[plac["NumDisp"] == ctx.num_disp].copy()
    if "Cycle" in d.columns:
        d = d[d["Cycle"] == ctx.bilan_cycle]
    if group_col and group_val and group_col in d.columns:
        d = d[_match_group_mask(d[group_col], str(group_val))]
    if "NumPlac" not in d.columns:
        return len(d)
    return int(d["NumPlac"].nunique())


def _radar_angles(n: int) -> np.ndarray:
    """Angles cartésiens, sens horaire depuis le sommet (comme radarchart R / fmsb)."""
    return np.array([np.pi / 2 - i * (2 * np.pi / n) for i in range(n)])


def _radar_xy(theta: float, radius: float) -> tuple[float, float]:
    return float(radius * np.cos(theta)), float(radius * np.sin(theta))


def _draw_radar_figure(
    out_path: Path,
    coords: dict[str, float],
    plot_nb: int,
) -> None:
    values = np.array([coords[a] for a in _RADAR_AXES], dtype=float)
    n = len(_RADAR_AXES)
    angles = _radar_angles(n)
    max_score = 5.0
    grid_r = max_score
    label_r = 7.35
    label_r_outer = 8.05

    fig, ax = plt.subplots(figsize=(9.0, 9.5))
    ax.set_aspect("equal")
    ax.axis("off")

    # Grille pentagonale (notes 0 à 5).
    for level in range(1, int(grid_r) + 1):
        ring_x, ring_y = [], []
        for th in angles:
            x, y = _radar_xy(th, level)
            ring_x.append(x)
            ring_y.append(y)
        ring_x.append(ring_x[0])
        ring_y.append(ring_y[0])
        ax.plot(ring_x, ring_y, color="0.55", linewidth=0.55, zorder=1)

    for th in angles:
        x, y = _radar_xy(th, grid_r)
        ax.plot([0, x], [0, y], color="0.55", linewidth=0.55, zorder=1)

    for level in range(int(grid_r) + 1):
        ax.text(
            0.14,
            level,
            str(level),
            fontsize=10,
            ha="left",
            va="center",
            color="0.35",
        )

    data_x, data_y = [], []
    for th, val in zip(angles, values):
        x, y = _radar_xy(th, val)
        data_x.append(x)
        data_y.append(y)
    data_x.append(data_x[0])
    data_y.append(data_y[0])
    ax.fill(data_x, data_y, color="salmon", alpha=0.5, zorder=2)
    ax.plot(data_x, data_y, color="black", linewidth=1.0, zorder=3)

    # Libellés à l'extérieur du réseau (coordonnées cartésiennes, lisibles).
    for th, label in zip(angles, _RADAR_LABELS):
        lx, ly = _radar_xy(th, label_r)
        ox, oy = _radar_xy(th, label_r_outer)
        dx, dy = ox - lx, oy - ly
        dist = float(np.hypot(dx, dy)) or 1.0
        ox += 0.22 * dx / dist
        oy += 0.22 * dy / dist
        ax.text(
            ox,
            oy,
            label,
            ha="center",
            va="center",
            fontsize=11.5,
            linespacing=1.15,
            zorder=4,
        )

    ax.text(
        0.0,
        -label_r_outer - 0.85,
        f"Nombre de \n placettes : {plot_nb}",
        ha="center",
        va="top",
        fontsize=11,
        color="firebrick",
        zorder=4,
    )

    margin = label_r_outer + 1.35
    ax.set_xlim(-margin, margin)
    ax.set_ylim(-margin, margin)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)


def _render_conservation_section(
    ctx: CarnetContext,
    tables: dict[str, pd.DataFrame],
    *,
    suffix: str,
    label_suffix: str,
    group_col: str | None = None,
    group_val: str | None = None,
) -> str:
    coords = _get_radar_coords(tables, codes=ctx.codes, num_disp=ctx.num_disp)
    if coords is None:
        return (
            "\\begin{center}\\textit{Données insuffisantes pour le radar de conservation.}"
            "\\end{center}\n\n"
        )
    plot_nb = _plot_count(ctx, group_col=group_col, group_val=group_val)
    fig_path = ctx.figures_dir / f"ConservHabitats1_{suffix}.png"
    _draw_radar_figure(fig_path, coords, plot_nb)
    fig_ltx = _includegraphics_carnet(ctx, fig_path, width="0.75\\linewidth")
    caption = CONSERV_CAPTION_DISP
    return (
        "Les bras du radar représentent les indicateurs issus de la méthodologie RNF "
        'et permettent d\'évaluer la "qualité" de la structure forestière au regard '
        "de l'état de conservation optimal.\\\\\n"
        "Lors de l'interprétation, il sera tenu compte, à la fois :\n"
        "\\begin{itemize}\n"
        "\\item Du nombre de placettes concernées par l'ensemble présenté ici.\n"
        "\\item De la variabilité du volume entre les placettes\n"
        "\\end{itemize}\n\n"
        "\\begin{figure}[H]\n\\centering\n"
        f"{fig_ltx}\n"
        f"\\caption{{{caption}}}\n"
        f"\\label{{fig:ConservHabitats1{label_suffix}}}\n"
        "\\end{figure}\n\\FloatBarrier\n\n"
    )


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
    group_cols = _effective_group_columns(ctx, sub)
    for col in group_cols:
        vals = sub[[col, "NumPlac"]].dropna(subset=[col]).drop_duplicates()
        if vals.empty:
            continue
        unique_vals: list[str] = []
        for raw in vals[col].tolist():
            txt = _format_group_val(raw)
            if txt and txt not in unique_vals:
                unique_vals.append(txt)

        def _sort_key(v: str) -> tuple[int, str]:
            num = pd.to_numeric(v, errors="coerce")
            if pd.notna(num):
                return (0, f"{float(num):08.3f}")
            return (1, v)

        for val_txt in sorted(unique_vals, key=_sort_key):
            mask = _match_group_mask(vals[col], val_txt)
            n_plac = vals.loc[mask, "NumPlac"].nunique()
            title = f"{col} : {_latex_escape_min(val_txt)}"
            parts.append(f"\\subsection{{{title}}}\n")
            if n_plac < MIN_GROUP_PLOTS:
                parts.append(
                    "Nombre insuffisant de placettes dans ce regroupement.\n\n"
                )
                continue
            gt = _subset_conservation_tables(
                tableaux, ctx, group_col=col, group_val=val_txt
            )
            suffix = f"{col}_{_safe_slug(val_txt)}_c{ctx.bilan_cycle}"
            label_suffix = f"_{_safe_slug(suffix)}"
            parts.append(
                _render_conservation_section(
                    ctx,
                    gt,
                    suffix=suffix,
                    label_suffix=label_suffix,
                    group_col=col,
                    group_val=val_txt,
                )
            )

    if not parts:
        return ""

    return (
        "\\FloatBarrier\n"
        "\\section{Analyse par regroupement de placettes}\n"
        + "".join(parts)
        + "\\FloatBarrier\n"
    )


def build_conservation_chapter_tex(ctx: CarnetContext) -> str:
    lid = f"c{ctx.bilan_cycle}"
    tableaux = _load_tableaux(ctx)
    disp_tables = _subset_conservation_tables(tableaux, ctx)
    suffix = f"disp{ctx.num_disp}_c{ctx.bilan_cycle}"
    body = _render_conservation_section(
        ctx,
        disp_tables,
        suffix=suffix,
        label_suffix=f"Disp_{lid}",
    )
    groups = _build_group_blocks(ctx, tableaux)
    intro = format_label(CONSERV_INTRO_DISP, f"Disp_{lid}")
    return (
        "\\chapter[Evaluation de l'état de conservation]"
        "{Evaluation de l'état de conservation des habitats forestiers : "
        "analyse des données de structure"
        "\\protect\\footnote{Commission scientifique  et groupe forêts de Réserves "
        "naturelles de France. Evaluation de l'état de conservation (habitats "
        "forestiers et éco-complexes alluviaux). Cahier  RNF n°02. 2013, 72 p. "
        "La méthode est disponible en téléchargement sur le site internet de RNF "
        "(www.reserves-naturelles.org/publications/numero-2-des-cahiers-rnf-"
        "evaluation-de-l-etat-de-conservation-habitats-forestiers-et) ou sur "
        "demande (rnf@espaces-naturels.fr)}}\n"
        f"\\label{{chap:Conservation-{lid}}}\n\n"
        + intro
        + "\\section{A l'échelle du dispositif}\n"
        + body
        + groups
    )
