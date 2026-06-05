"""Chapitre Bois mort (BM) pour le carnet PSDRF."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from python.template.carnet.context import CarnetContext
from python.template.carnet.latex_util import includegraphics_if_exists
from python.template.carnet.carnet_group_utils import (
    latex_group_data_insufficient_notice,
    subset_group_tables as _subset_group_tables_impl,
)
from python.template.carnet.carnet_texts import (
    BM_FOOTNOTE_BOX,
    BM_FOOTNOTE_CV,
    BM_FOOTNOTE_ER,
    BM_INTRO,
    CAPTION_BM_BMP_TYPE,
    CAPTION_BM_CLASSE,
    CAPTION_BM_COMPO,
    CAPTION_BM_DIV,
    CAPTION_BM_RATIO,
    CAPTION_BM_STADES3,
    CAPTION_BM_TABLE,
    CAPTION_BM_VAR,
)
from python.template.carnet.bm_essreg_guard import (
    BM_CLASSE_TABLE,
    BM_DEVICE_TABLE,
    BM_ESSREG_CLASSE_TABLE,
    aggregate_essreg_classe_by_essreg,
    device_vhabmt_from_table,
    warn_if_naive_essreg_classe_inflated,
)
from python.template.carnet.carnet_utils import pick_cycle as _pick_cycle, safe_slug as _safe_slug
from python.template.carnet.colors import build_essreg_palette

MIN_GROUP_PLOTS = 2
BM_TYPES = ["BMSinf", "BMSsup", "BMPinf", "BMPsup", "VhaBMT"]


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


def _load_bm_tables(ctx: CarnetContext) -> tuple[dict, dict]:
    te = ctx.tables_elab
    tep = ctx.tables_elab_plac
    tableaux = te.get("Tableaux", {}) if isinstance(te, dict) else {}
    tab_pla = tep.get("TabPla", {}) if isinstance(tep, dict) else {}
    return tableaux, tab_pla


def _plot_ic95_errorbars_aligned(
    ax,
    x,
    stack_y,
    meta: pd.DataFrame,
    value_col: str,
    *,
    er_col: str | None = None,
) -> None:
    """
    Trace des barres d'erreur IC95 comme en R (ymin/ymax), alignées sur le
    sommet des barres empilées lorsque la somme empilée diffère du total IC.
    """
    try:
        import numpy as np
    except ModuleNotFoundError:
        return

    stack = np.asarray(stack_y, dtype=float)
    if meta.empty or len(stack) != len(meta):
        return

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
            pd.to_numeric(meta[er_col], errors="coerce").fillna(0.0).to_numpy(dtype=float)
            / 100.0
        ) * ref
        ymin = stack - half
        ymax = stack + half
    else:
        return

    valid = np.isfinite(ymin) & np.isfinite(ymax) & (ymax >= ymin)
    if not np.any(valid):
        return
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


def _format_numeric(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if col in ("Stat", " "):
            continue
        if col == "Nombre de placettes":
            s = pd.to_numeric(out[col], errors="coerce").round(0)
            out[col] = s.map(lambda v: "" if pd.isna(v) else f"{int(v)}")
        else:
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
    return out


def _centered_m_column_format(ncols: int) -> str:
    if ncols <= 0:
        return "|c|"
    base_widths = [2.1, 2.4, 1.7, 1.7, 1.7, 1.7, 1.7, 1.2]
    widths = (base_widths + [2.0] * ncols)[:ncols]
    specs = [f"M{{{w:.1f}cm}}" for w in widths]
    return "|" + "|".join(specs) + "|"


def _table_to_latex(df: pd.DataFrame, caption: str, label: str) -> str:
    if df.empty:
        return r"\begin{center}\textit{Pas de données inventoriées.}\end{center}" + "\n"
    render = _format_numeric(df)
    tex = (
        render.fillna("")
        .to_latex(
            index=False,
            escape=True,
            caption=caption,
            label=label,
            column_format=_centered_m_column_format(render.shape[1]),
        )
        .replace(r"\toprule", r"\hline")
        .replace(r"\midrule", r"\hline")
        .replace(r"\bottomrule", r"\hline")
    )
    tex = tex.replace(r"\begin{table}", r"\begin{table}[H]")
    tex = tex.replace(r"\begin{table}[H]", "\\begin{table}[H]\n\\centering\n\\footnotesize")
    if "BoisMortBis" in label:
        tex = tex.replace(
            r"\begin{tabular}{",
            "\\setlength{\\tabcolsep}{3pt}\n\\renewcommand{\\arraystretch}{1.08}\n\\begin{tabular}{",
            1,
        )
        lines = tex.splitlines()
        out_lines: list[str] = []
        in_tab = False
        for line in lines:
            out_lines.append(line)
            if line.startswith(r"\begin{tabular}"):
                in_tab = True
                continue
            if line.startswith(r"\end{tabular}"):
                in_tab = False
                continue
            if not in_tab:
                continue
            if "&" not in line or not line.rstrip().endswith(r"\\"):
                continue
            if "Stat" in line and "Volume total" in line:
                continue
            # Ne pas tracer de ligne interne sur la dernière colonne
            # ("Nombre de placettes"), identique pour tout le tableau.
            last_col_without_count = max(2, render.shape[1] - 1)
            out_lines.append(rf"\cline{{2-{last_col_without_count}}}")
        tex = "\n".join(out_lines) + "\n"
    return tex


def _build_bm_summary_table(bm: pd.DataFrame) -> pd.DataFrame:
    if bm.empty:
        return pd.DataFrame()
    src = bm.iloc[0]
    rows: list[dict[str, object]] = []
    vars_map = ["BMPinf", "BMPsup", "BMSinf", "BMSsup", "VhaBMT"]
    labels = {
        "BMPinf": "Volume sur pied < 30 cm de diam",
        "BMPsup": "Volume sur pied > 30 cm de diam",
        "BMSinf": "Volume au sol < 30 cm de diam",
        "BMSsup": "Volume au sol > 30 cm de diam",
        "VhaBMT": "Volume total",
    }
    stats = [("Moyenne", ""), ("Erreur relative (%)", "Er_")]
    for stat, pref in stats:
        row: dict[str, object] = {"Stat": stat}
        for v in vars_map:
            row[labels[v]] = src.get(f"{pref}{v}" if pref else v, "")
        row["Nombre de placettes"] = src.get("NbrePlacettes", "") if stat == "Moyenne" else ""
        rows.append(row)

    ic_row: dict[str, object] = {"Stat": "Intervalle de confiance", "Nombre de placettes": ""}
    for v in vars_map:
        val = pd.to_numeric(src.get(v), errors="coerce")
        er = pd.to_numeric(src.get(f"Er_{v}"), errors="coerce")
        if pd.isna(val) or pd.isna(er):
            ic_row[labels[v]] = ""
        else:
            d = float(val) * float(er) / 100.0
            ic_row[labels[v]] = f"[{val - d:.1f}-{val + d:.1f}]"
    rows.append(ic_row)
    return pd.DataFrame(rows)


def _build_variability_figure(tab_pla: dict, ctx: CarnetContext, *, suffix: str, plot_ids: list[str] | None = None) -> Path | None:
    t = _pick_cycle(tab_pla.get("psdrfPlaBM_", pd.DataFrame()), ctx.bilan_cycle)
    if t.empty:
        return None
    if plot_ids and "NumPlac" in t.columns:
        t = t[t["NumPlac"].astype(str).isin([str(x) for x in plot_ids])]
    if t.empty:
        return None
    try:
        import matplotlib.pyplot as plt
    except ModuleNotFoundError:
        return None
    vars_ok = [v for v in BM_TYPES if v in t.columns]
    if not vars_ok:
        return None
    labels = {
        "BMSinf": "Volume\nau sol\ninférieur\nà 30 cm",
        "BMSsup": "Volume\nau sol\nsupérieur\nà 30 cm",
        "BMPinf": "Volume\nsur pied\ninférieur\nà 30 cm",
        "BMPsup": "Volume\nsur pied\nsupérieur\nà 30 cm",
        "VhaBMT": "Volume\nde bois\nmort total",
    }
    fig, axes = plt.subplots(1, len(vars_ok), figsize=(2.1 * len(vars_ok), 2.8))
    if len(vars_ok) == 1:
        axes = [axes]
    for ax, col in zip(axes, vars_ok):
        vals = pd.to_numeric(t[col], errors="coerce").dropna()
        if vals.empty:
            ax.text(0.5, 0.5, "NA", ha="center", va="center")
            ax.set_axis_off()
            continue
        ax.boxplot(vals.values)
        ax.set_title(labels.get(col, col), fontsize=8)
        ax.set_ylabel("(m3/ha)", fontsize=7)
        ax.set_xticks([])
    fig.tight_layout()
    out = ctx.figures_dir / f"GraphBMT2_{suffix}.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def _breaks_from_classes(classes: list[float]) -> list[float]:
    if not classes:
        return [10, 20, 30, 40, 50]
    xmax = max(classes)
    if xmax <= 50:
        return [10, 20, 30, 40, 50]
    vals = [10, 30]
    cur = 50
    while cur <= xmax:
        vals.append(cur)
        cur += 20
    return vals


def _disp_device_volumes(tableaux: dict, ctx: CarnetContext) -> tuple[float, float]:
    """Volumes moyens au dispositif (m³/ha) — alignés sur le tableau BoisMortBis."""
    bm_vol = float("nan")
    viv_vol = float("nan")
    bm = _pick_cycle(tableaux.get(BM_DEVICE_TABLE, pd.DataFrame()), ctx.bilan_cycle)
    tot = _pick_cycle(tableaux.get("psdrfDispTot_", pd.DataFrame()), ctx.bilan_cycle)
    if not bm.empty:
        bm_vol = device_vhabmt_from_table(bm)
    if not tot.empty and "Vha" in tot.columns:
        viv_vol = float(pd.to_numeric(tot["Vha"], errors="coerce").iloc[0])
    return bm_vol, viv_vol


def _bm_classe_df(tableaux: dict, ctx: CarnetContext) -> pd.DataFrame:
    """
    Volumes de bois mort par classe de diamètre (m³/ha).

    Utilise psdrfDispBM_Classe (voir ``bm_essreg_guard`` : pas de somme brute sur
    ``psdrfDispBM_EssRegClasse``).
    """
    t = _pick_cycle(tableaux.get(BM_CLASSE_TABLE, pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or "Classe" not in t.columns:
        return pd.DataFrame()
    d = t.copy()
    d["Classe"] = pd.to_numeric(d["Classe"], errors="coerce")
    for c in ("BMSinf", "BMSsup", "BMPinf", "BMPsup", "VhaBMT"):
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0.0)
    d["VS"] = d.get("BMSinf", 0.0) + d.get("BMSsup", 0.0)
    d["VP"] = d.get("BMPinf", 0.0) + d.get("BMPsup", 0.0)
    if "VhaBMT" not in d.columns:
        d["VhaBMT"] = d["VS"] + d["VP"]
    return d.dropna(subset=["Classe"]).sort_values("Classe")


def _tot_classe_df(tableaux: dict, ctx: CarnetContext) -> pd.DataFrame:
    """Volume de bois vivant par classe (m³/ha) — psdrfDispTot_Classe."""
    t = _pick_cycle(tableaux.get("psdrfDispTot_Classe", pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or not {"Classe", "Vha"}.issubset(t.columns):
        return pd.DataFrame()
    d = t.copy()
    d["Classe"] = pd.to_numeric(d["Classe"], errors="coerce")
    d["Vha"] = pd.to_numeric(d["Vha"], errors="coerce").fillna(0.0)
    return d.dropna(subset=["Classe"]).sort_values("Classe")


def _build_hist_classe_figure(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> Path | None:
    d = _bm_classe_df(tableaux, ctx)
    if d.empty:
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None
    d = d.sort_values("Classe")
    classes = d["Classe"].tolist()
    x = np.array(classes, dtype=float)
    w = 3.5

    p = d["VS"] + d["VP"]
    stack_v = p.to_numpy(dtype=float)
    p_rel_vs = (d["VS"] / p.replace(0, pd.NA) * 100).fillna(0)
    p_rel_vp = (d["VP"] / p.replace(0, pd.NA) * 100).fillna(0)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.6, 5.6), sharex=True)
    ax1.bar(x, d["VS"], width=w, color="#00B2EE", label="Bois mort au sol")
    ax1.bar(x, d["VP"], width=w, bottom=d["VS"], color="#00CD00", label="Bois mort sur pied")
    ic_cols = ["Classe", "VhaBMT"]
    for c in ("Er_VhaBMT", "IC95_inf_VhaBMT", "IC95_sup_VhaBMT"):
        if c in d.columns:
            ic_cols.append(c)
    ic = d[ic_cols].copy()
    if not ic.empty:
        _plot_ic95_errorbars_aligned(ax1, x, stack_v, ic, "VhaBMT", er_col="Er_VhaBMT")
    ax1.set_ylabel("Volume à l'hectare (m3/ha)")
    leg = ax1.legend(loc="upper right", fontsize=8, title="Type de\nbois mort")
    if leg:
        leg.get_title().set_fontsize(8)
    ax1.grid(axis="y", linestyle=":", alpha=0.3)
    ax1.set_ylim(bottom=0)

    ax2.bar(x, p_rel_vs, width=w, color="#00B2EE")
    ax2.bar(x, p_rel_vp, width=w, bottom=p_rel_vs, color="#00CD00")
    ax2.set_ylabel("Part du volume de bois")
    ax2.set_ylim(0, 100)
    ax2.grid(axis="y", linestyle=":", alpha=0.3)
    ax2.set_xlabel("Classes de diamètre")
    ax2.set_xticks(_breaks_from_classes(classes))
    fig.tight_layout()
    out = ctx.figures_dir / f"HistBMClasse2_{suffix}.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def _build_bmp_type_figure(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> Path | None:
    t = _pick_cycle(tableaux.get("psdrfDispBMP_ClasseType", pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or not {"Classe", "Type", "Vha"}.issubset(t.columns):
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None
    d = t.copy()
    d["Classe"] = pd.to_numeric(d["Classe"], errors="coerce")
    d["Type"] = pd.to_numeric(d["Type"], errors="coerce")
    d["Vha"] = pd.to_numeric(d["Vha"], errors="coerce").fillna(0)
    d = d.dropna(subset=["Classe", "Type"])
    if d.empty:
        return None
    type_code = ctx.codes.get("CodeTypoArbres")
    type_labels: dict[float, str] = {}
    if isinstance(type_code, pd.DataFrame) and {"Id", "Descriptif"}.issubset(type_code.columns):
        for _, r in type_code[["Id", "Descriptif"]].dropna().iterrows():
            type_labels[float(r["Id"])] = str(r["Descriptif"])
    piv = d.pivot_table(index="Classe", columns="Type", values="Vha", aggfunc="first").fillna(0.0)
    if piv.empty:
        return None
    bmp_by_cl = _pick_cycle(tableaux.get("psdrfDispBMP_Classe", pd.DataFrame()), ctx.bilan_cycle)
    if not bmp_by_cl.empty and {"Classe", "Vha"}.issubset(bmp_by_cl.columns):
        ref = bmp_by_cl.copy()
        ref["Classe"] = pd.to_numeric(ref["Classe"], errors="coerce")
        ref["Vha"] = pd.to_numeric(ref["Vha"], errors="coerce").fillna(0.0)
        ref = ref.set_index("Classe")["Vha"]
        row_sum = piv.sum(axis=1).replace(0, np.nan)
        scale = ref.reindex(piv.index) / row_sum
        piv = piv.mul(scale, axis=0).fillna(0.0)
    classes = piv.index.to_numpy(dtype=float)
    x = np.array(classes, dtype=float)
    w = 3.5
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 3.6), sharex=True)
    bottom = np.zeros(len(classes), dtype=float)
    for i, typ in enumerate(piv.columns.tolist()):
        vals = piv[typ].to_numpy(dtype=float)
        lbl = type_labels.get(float(typ), f"Type {int(typ)}")
        col = str(0.2 + 0.6 * (i / max(1, len(piv.columns) - 1)))
        ax1.bar(x, vals, width=w, bottom=bottom, color=col, label=lbl)
        bottom += vals
    stack_v = bottom.copy()
    bmp_cl = bmp_by_cl
    if not bmp_cl.empty and {"Classe", "Vha"}.issubset(bmp_cl.columns):
        ic = bmp_cl.copy()
        ic["Classe"] = pd.to_numeric(ic["Classe"], errors="coerce")
        ic["Vha"] = pd.to_numeric(ic["Vha"], errors="coerce")
        if "Er_Vha" in ic.columns:
            ic["Er_Vha"] = pd.to_numeric(ic["Er_Vha"], errors="coerce")
        ic = ic.dropna(subset=["Classe"])
        if not ic.empty:
            agg_cols = ["Vha"]
            if "Er_Vha" in ic.columns:
                agg_cols.append("Er_Vha")
            for c in ("IC95_inf_Vha", "IC95_sup_Vha"):
                if c in ic.columns:
                    agg_cols.append(c)
            ic = ic.groupby("Classe", as_index=False)[agg_cols].mean()
            ic = ic.set_index("Classe").reindex(classes).reset_index()
            _plot_ic95_errorbars_aligned(ax1, x, stack_v, ic, "Vha", er_col="Er_Vha")
    ax1.set_ylabel("Volume à l'hectare (m3/ha)")
    ax1.set_xlabel("Classes de diamètre")
    ax1.grid(axis="y", linestyle=":", alpha=0.3)
    ax1.set_ylim(bottom=0)
    sum_a = sum_c = sum_s = float("nan")
    if isinstance(type_code, pd.DataFrame) and {"Id", "Descriptif"}.issubset(type_code.columns):
        rev = {float(r["Id"]): str(r["Descriptif"]) for _, r in type_code[["Id", "Descriptif"]].dropna().iterrows()}
        souche_labels = {
            "Souches",
            "Souches d'origine anthropique",
            "Souches d'origine naturelle",
        }
        sums_by_desc: dict[str, float] = {}
        for typ in piv.columns.tolist():
            desc = rev.get(float(typ), "")
            sums_by_desc[desc] = sums_by_desc.get(desc, 0.0) + float(piv[typ].sum())
        sum_s = round(sum(sums_by_desc.get(lbl, 0.0) for lbl in souche_labels), 1)
        sum_a = round(sums_by_desc.get("Arbres", 0.0), 1)
        sum_c = round(sums_by_desc.get("Chandelles", 0.0), 1)
    txt_lines = []
    if np.isfinite(sum_a):
        txt_lines.append(f"Volume 'Arbres' total  = {sum_a}m3/ha")
    if np.isfinite(sum_c):
        txt_lines.append(f"Volume 'Chandelles' total  = {sum_c}m3/ha")
    if np.isfinite(sum_s):
        txt_lines.append(f"Volume 'Souches' total  = {sum_s}m3/ha")
    if txt_lines:
        ax1.text(
            0.98,
            0.98,
            "\n".join(txt_lines),
            transform=ax1.transAxes,
            ha="right",
            va="top",
            fontsize=6.5,
            color="darkred",
        )
    totals = piv.sum(axis=1).replace(0, pd.NA)
    rel = piv.div(totals, axis=0).fillna(0.0) * 100.0
    bottom = np.zeros(len(classes), dtype=float)
    for i, typ in enumerate(rel.columns.tolist()):
        vals = rel[typ].to_numpy(dtype=float)
        col = str(0.2 + 0.6 * (i / max(1, len(rel.columns) - 1)))
        ax2.bar(x, vals, width=w, bottom=bottom, color=col)
        bottom += vals
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("Part du volume (%)")
    ax2.set_xlabel("Classes de diamètre")
    ax2.grid(axis="y", linestyle=":", alpha=0.3)
    handles, labels = ax1.get_legend_handles_labels()
    if handles:
        fig.legend(
            handles,
            labels,
            loc="lower center",
            ncol=max(1, min(4, len(labels))),
            frameon=False,
            fontsize=7,
            bbox_to_anchor=(0.5, -0.02),
        )
    fig.tight_layout(rect=[0, 0.06, 1, 1])
    out = ctx.figures_dir / f"BMPtypo_{suffix}.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def _build_ratio_figure(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> Path | None:
    tbm = _bm_classe_df(tableaux, ctx)
    ttot = _tot_classe_df(tableaux, ctx)
    if tbm.empty or ttot.empty:
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None
    d = tbm[["Classe", "VhaBMT"]].merge(ttot[["Classe", "Vha"]], on="Classe", how="outer").fillna(0)
    d = d.sort_values("Classe")
    if d.empty:
        return None
    x = d["Classe"].to_numpy(dtype=float)
    w = 3.5
    total = d["VhaBMT"] + d["Vha"]
    bm_dev, viv_dev = _disp_device_volumes(tableaux, ctx)
    if np.isfinite(bm_dev) and np.isfinite(viv_dev) and (bm_dev + viv_dev) > 0:
        ratio = float(bm_dev / (bm_dev + viv_dev))
        bm_tot_txt = bm_dev
        all_tot_txt = bm_dev + viv_dev
    else:
        ratio = float(d["VhaBMT"].sum() / total.sum()) if float(total.sum()) > 0 else 0.0
        bm_tot_txt = float(d["VhaBMT"].sum())
        all_tot_txt = float(total.sum())

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 3.8), sharex=True)
    stack_v = total.to_numpy(dtype=float)
    ax1.bar(x, d["VhaBMT"], width=w, color="limegreen", label="Bois mort")
    ax1.bar(x, d["Vha"], width=w, bottom=d["VhaBMT"], color="palegoldenrod", label="Bois vivant")
    bm_cl = _pick_cycle(tableaux.get(BM_CLASSE_TABLE, pd.DataFrame()), ctx.bilan_cycle)
    tot_cl = _pick_cycle(tableaux.get("psdrfDispTot_Classe", pd.DataFrame()), ctx.bilan_cycle)
    if not bm_cl.empty and not tot_cl.empty and {"Classe", "VhaBMT"}.issubset(bm_cl.columns) and {"Classe", "Vha"}.issubset(tot_cl.columns):
        cols1 = ["Classe", "VhaBMT"] + [c for c in ("Er_VhaBMT", "IC95_inf_VhaBMT", "IC95_sup_VhaBMT") if c in bm_cl.columns]
        cols2 = ["Classe", "Vha"] + [c for c in ("Er_Vha", "IC95_inf_Vha", "IC95_sup_Vha") if c in tot_cl.columns]
        ic1 = bm_cl[cols1].copy()
        ic2 = tot_cl[cols2].copy()
        for col in ic1.columns:
            if col != "Classe":
                ic1[col] = pd.to_numeric(ic1[col], errors="coerce")
        for col in ic2.columns:
            if col != "Classe":
                ic2[col] = pd.to_numeric(ic2[col], errors="coerce")
        ic = ic1.dropna(subset=["Classe"]).merge(ic2.dropna(subset=["Classe"]), on="Classe", how="inner")
        if not ic.empty:
            agg_cols = ["VhaBMT", "Vha"]
            for c in ("Er_VhaBMT", "Er_Vha", "IC95_inf_VhaBMT", "IC95_sup_VhaBMT", "IC95_inf_Vha", "IC95_sup_Vha"):
                if c in ic.columns:
                    agg_cols.append(c)
            ic = ic.groupby("Classe", as_index=False)[agg_cols].mean()
            ic["VhaTot"] = ic["VhaBMT"] + ic["Vha"]
            if "IC95_inf_VhaBMT" in ic.columns and "IC95_inf_Vha" in ic.columns:
                ic["IC95_inf_VhaTot"] = ic["IC95_inf_VhaBMT"] + ic["IC95_inf_Vha"]
            if "IC95_sup_VhaBMT" in ic.columns and "IC95_sup_Vha" in ic.columns:
                ic["IC95_sup_VhaTot"] = ic["IC95_sup_VhaBMT"] + ic["IC95_sup_Vha"]
            er_tot = None
            if "Er_VhaBMT" in ic.columns and "Er_Vha" in ic.columns:
                er_tot = "Er_VhaTot"
                ic["Er_VhaTot"] = (ic["Er_VhaBMT"].fillna(0.0) ** 2 + ic["Er_Vha"].fillna(0.0) ** 2) ** 0.5
            ic = ic.set_index("Classe").reindex(d["Classe"]).reset_index()
            _plot_ic95_errorbars_aligned(
                ax1, x, stack_v, ic, "VhaTot", er_col=er_tot
            )
    ax1.set_ylabel("Volume de bois (m3/ha)")
    ax1.set_xlabel("Classes de diamètre")
    leg = ax1.legend(loc="upper right", fontsize=8, title="Population")
    if leg:
        leg.get_title().set_fontsize(8)
    ax1.grid(axis="y", linestyle=":", alpha=0.3)
    ax1.set_ylim(bottom=0)
    ax1.text(
        x.mean() if len(x) else 0,
        float(total.max()) * 0.96 if len(total) else 0,
        f"Volume bois mort total = {bm_tot_txt:.1f} m3/ha\n"
        f"Volume bois total = {all_tot_txt:.1f} m3/ha",
        ha="center",
        va="top",
        fontsize=7,
        color="navy",
    )

    rel_viv = d["Vha"] / total.replace(0, pd.NA) * 100
    rel_bm = d["VhaBMT"] / total.replace(0, pd.NA) * 100
    rel_viv = rel_viv.fillna(0)
    rel_bm = rel_bm.fillna(0)
    ax2.bar(x, rel_bm, width=w, color="limegreen", label="Bois mort")
    ax2.bar(x, rel_viv, width=w, bottom=rel_bm, color="palegoldenrod", label="Bois vivant")
    ax2.axhline(ratio * 100.0, linestyle="--", color="blue", linewidth=0.9)
    ax2.set_ylabel("Part du volume total")
    ax2.set_ylim(0, 100)
    ax2.set_xlabel("Classes de diamètre")
    ax2.grid(axis="y", linestyle=":", alpha=0.3)
    ax2.text(x.mean() if len(x) else 0, min(98, ratio * 100 + 4), f"ratio bois mort / bois total = {ratio * 100:.1f} %", ha="center", fontsize=7, color="navy")
    fig.tight_layout()
    out = ctx.figures_dir / f"RatioBis_{suffix}.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def _build_stades_figure(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> Path | None:
    t = _pick_cycle(tableaux.get("psdrfDispBM_StadeDStadeE", pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or not {"StadeD", "StadeE"}.issubset(t.columns):
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None
    d = t.copy()
    d["StadeD"] = pd.to_numeric(d["StadeD"], errors="coerce")
    d["StadeE"] = pd.to_numeric(d["StadeE"], errors="coerce")
    d["Vha"] = (
        pd.to_numeric(d.get("BMSinf", 0), errors="coerce").fillna(0)
        + pd.to_numeric(d.get("BMSsup", 0), errors="coerce").fillna(0)
        + pd.to_numeric(d.get("BMPinf", 0), errors="coerce").fillna(0)
        + pd.to_numeric(d.get("BMPsup", 0), errors="coerce").fillna(0)
    )
    d = d.dropna(subset=["StadeD", "StadeE"])
    if d.empty:
        return None
    d = d.groupby(["StadeD", "StadeE"], as_index=False)["Vha"].sum()
    tot = float(d["Vha"].sum())
    if tot <= 0:
        return None
    d["taux"] = d["Vha"] / tot * 100.0
    xs = sorted(d["StadeD"].unique().tolist())
    ys = sorted(d["StadeE"].unique().tolist())
    mat = np.zeros((len(ys), len(xs)), dtype=float)
    for _, r in d.iterrows():
        xi = xs.index(r["StadeD"])
        yi = ys.index(r["StadeE"])
        mat[yi, xi] = float(r["taux"])
    fig, ax = plt.subplots(figsize=(6.2, 2.8))
    im = ax.imshow(mat, cmap="Greys", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(xs)))
    ax.set_xticklabels([str(int(v)) for v in xs])
    ax.set_yticks(range(len(ys)))
    ax.set_yticklabels([str(int(v)) for v in ys])
    ax.set_xlabel("Stade de pourriture")
    ax.set_ylabel("Stade écorce")
    for y in range(len(ys)):
        for x in range(len(xs)):
            if mat[y, x] > 0:
                ax.text(x, y, f"{mat[y, x]:.1f}", ha="center", va="center", fontsize=7)
    cbar = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cbar.set_label("Part du volume\nde bois mort total (%)")
    fig.tight_layout()
    out = ctx.figures_dir / f"BMStades3_{suffix}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_stades_panels_figure(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> Path | None:
    t = _pick_cycle(tableaux.get("psdrfDispBM_StadeDStadeE", pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or not {"StadeD", "StadeE"}.issubset(t.columns):
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None
    d = t.copy()
    d["StadeD"] = pd.to_numeric(d["StadeD"], errors="coerce")
    d["StadeE"] = pd.to_numeric(d["StadeE"], errors="coerce")
    d = d.dropna(subset=["StadeD", "StadeE"])
    if d.empty:
        return None
    types = [
        ("BMSinf", "Bois mort au sol < 30 cm"),
        ("BMSsup", "Bois mort au sol > 30 cm"),
        ("BMPinf", "Bois mort sur pied < 30 cm"),
        ("BMPsup", "Bois mort sur pied > 30 cm"),
    ]
    xs = sorted(d["StadeD"].unique().tolist())
    ys = sorted(d["StadeE"].unique().tolist())
    fig, axes = plt.subplots(2, 2, figsize=(8.8, 6.0), sharex=True, sharey=True)
    for ax, (typ, title) in zip(axes.ravel(), types):
        vals = pd.to_numeric(d.get(typ, 0), errors="coerce").fillna(0.0)
        tmp = d[["StadeD", "StadeE"]].copy()
        tmp["Vha"] = vals
        tmp = tmp.groupby(["StadeD", "StadeE"], as_index=False)["Vha"].sum()
        tot = float(tmp["Vha"].sum())
        if tot <= 0:
            ax.text(0.5, 0.5, "NA", ha="center", va="center")
            ax.set_title(title, fontsize=8)
            ax.set_axis_off()
            continue
        tmp["taux"] = tmp["Vha"] / tot * 100.0
        mat = np.zeros((len(ys), len(xs)), dtype=float)
        for _, r in tmp.iterrows():
            xi = xs.index(r["StadeD"])
            yi = ys.index(r["StadeE"])
            mat[yi, xi] = float(r["taux"])
        im = ax.imshow(mat, cmap="Greens", vmin=0, vmax=100, aspect="auto")
        for y in range(len(ys)):
            for x in range(len(xs)):
                if mat[y, x] > 0:
                    ax.text(x, y, f"{mat[y, x]:.0f}", ha="center", va="center", fontsize=6)
        ax.set_title(title, fontsize=8)
        ax.set_xticks(range(len(xs)))
        ax.set_xticklabels([str(int(v)) for v in xs], fontsize=7)
        ax.set_yticks(range(len(ys)))
        ax.set_yticklabels([str(int(v)) for v in ys], fontsize=7)
    cbar = fig.colorbar(
        im,
        ax=axes.ravel().tolist(),
        orientation="horizontal",
        fraction=0.04,
        pad=0.10,
    )
    cbar.set_label("Part du volume (%)")
    fig.text(0.5, 0.03, "Stade de pourriture", ha="center", fontsize=9)
    fig.text(0.02, 0.5, "Stade écorce", va="center", rotation=90, fontsize=9)
    fig.subplots_adjust(left=0.08, right=0.96, bottom=0.16, top=0.95, wspace=0.18, hspace=0.24)
    out = ctx.figures_dir / f"BMStades2_{suffix}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_diversite_bm_figure(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> Path | None:
    t = _pick_cycle(tableaux.get("psdrfDispBM_Essence", pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or "Essence" not in t.columns:
        return None
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ModuleNotFoundError:
        return None
    d = t.copy()
    code_ess = ctx.codes.get("CodeEssence")
    names = {}
    if isinstance(code_ess, pd.DataFrame) and {"Essence", "Nom"}.issubset(code_ess.columns):
        names = code_ess[["Essence", "Nom"]].dropna().drop_duplicates("Essence").set_index("Essence")["Nom"].to_dict()
    d["Nom"] = d["Essence"].map(lambda x: str(names.get(x, x)))
    for c in ("BMSinf", "BMSsup", "BMPinf", "BMPsup"):
        d[c] = pd.to_numeric(d.get(c, 0), errors="coerce").fillna(0.0)
    d = d[["Nom", "BMSinf", "BMSsup", "BMPinf", "BMPsup"]]
    d["tot"] = d[["BMSinf", "BMSsup", "BMPinf", "BMPsup"]].sum(axis=1)
    d = d[d["tot"] > 0].sort_values("Nom")
    if d.empty:
        return None
    mat = d[["BMSinf", "BMSsup", "BMPinf", "BMPsup"]].to_numpy(dtype=float)
    row_sum = mat.sum(axis=1, keepdims=True)
    taux = (mat / row_sum) * 100.0
    fig_h = max(3.0, min(10.0, 1.8 + 0.28 * len(d)))
    fig, ax = plt.subplots(figsize=(7.2, fig_h))
    im = ax.imshow(taux, cmap="Greens", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(4))
    ax.set_xticklabels(
        [
            "Bois Mort au sol \n< 30 cm de Diam",
            "Bois Mort au sol \n> 30 cm de Diam",
            "Bois Mort sur pied \n< 30 cm de Diam",
            "Bois Mort sur pied \n> 30 cm de Diam",
        ],
        rotation=45,
        ha="right",
    )
    ax.set_yticks(range(len(d)))
    ax.set_yticklabels(d["Nom"].tolist())
    for y in range(len(d)):
        for x in range(4):
            val = mat[y, x]
            if val > 0:
                ax.text(x, y, f"{val:.1f}", ha="center", va="center", fontsize=7)
    cbar = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label("Part du \nvolume (%)")
    fig.tight_layout()
    out = ctx.figures_dir / f"DiversiteBoisMort_{suffix}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_compo_bm_figure(tableaux: dict, ctx: CarnetContext, *, suffix: str) -> Path | None:
    t = _pick_cycle(tableaux.get(BM_ESSREG_CLASSE_TABLE, pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or "EssReg" not in t.columns:
        return None
    bm_ref = _pick_cycle(tableaux.get(BM_DEVICE_TABLE, pd.DataFrame()), ctx.bilan_cycle)
    warn_if_naive_essreg_classe_inflated(
        t,
        device_vhabmt_from_table(bm_ref),
        context="composition BM",
    )
    d = aggregate_essreg_classe_by_essreg(t)
    if d.empty:
        return None
    try:
        import matplotlib.pyplot as plt
    except ModuleNotFoundError:
        return None
    labels = d["EssReg"].astype(str).tolist()
    colors_map = build_essreg_palette(ctx.codes, ctx.num_disp)
    cmap = plt.get_cmap("tab20")
    colors = [colors_map.get(lbl, cmap(i % 20)) for i, lbl in enumerate(labels)]
    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    wedges, _, _ = ax.pie(
        d["Vha"].to_numpy(dtype=float),
        labels=None,
        autopct=lambda p: f"{p:.1f}%" if p >= 10 else "",
        startangle=90,
        counterclock=False,
        colors=colors,
    )
    ax.legend(wedges, labels, title="Essences regroupées", loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8)
    ax.set_aspect("equal")
    fig.tight_layout()
    out = ctx.figures_dir / f"CompoBoisMort_{suffix}.png"
    fig.savefig(out, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return out


_BM_GROUP_TABLE_BASES = [
    "psdrfDispBM_",
    "psdrfDispBM_Classe",
    "psdrfDispBM_EssRegClasse",
    "psdrfDispBMP_Classe",
    "psdrfDispBMP_ClasseType",
    "psdrfDispTot_Classe",
    "psdrfDispTot_EssenceClasse",
    "psdrfDispBM_StadeDStadeE",
    "psdrfDispBM_Essence",
]


_BM_STADES_CODIFICATION_TABLE = r"""
\begin{{table}}[ht]
\centering
{{\footnotesize
\begin{{tabular}}{{cc}}
\hline
Pourriture & Ecorce\\
\hline
1. Dur ou non altéré & 1. Présente sur tout le billon\\
2. Pourriture <1/4 du diamètre & 2. Présente sur plus de 50\% de la surface\\
3. Pourriture entre 1/4 et 1/2 du diamètre & 3. Présente sur moins de 50\% de la surface\\
4. Pourriture entre 1/2 et 3/4 du diamètre & 4. Absente du billon\\
5. Pourriture supérieure à 3/4. & \\
\hline
\end{{tabular}}
\caption{{Codification des stades de décomposition (pourriture et écorce)}}
\label{{TabCodeStade{label}}}
}}
\end{{table}}
\FloatBarrier
"""


def _has_stades_data(tableaux: dict, ctx: CarnetContext) -> bool:
    t = _pick_cycle(tableaux.get("psdrfDispBM_StadeDStadeE", pd.DataFrame()), ctx.bilan_cycle)
    if t.empty or "StadeD" not in t.columns:
        return False
    return bool(pd.to_numeric(t["StadeD"], errors="coerce").notna().any())


def _composition_intro_text(
    ctx: CarnetContext,
    tableaux: dict,
    *,
    label_suffix: str,
    quote_group: str,
) -> str:
    """Paragraphe d'intro de la sous-section Composition (miroir psdrf_BM.Rnw)."""
    tot_ess = _pick_cycle(tableaux.get("psdrfDispTot_Essence", pd.DataFrame()), ctx.bilan_cycle)
    bm_ess = _pick_cycle(tableaux.get("psdrfDispBM_Essence", pd.DataFrame()), ctx.bilan_cycle)
    code_ess = ctx.codes.get("CodeEssence")
    n_tot = 0
    n_bm = 0
    if isinstance(code_ess, pd.DataFrame) and "Essence" in code_ess.columns:
        names = code_ess[["Essence", "Nom"]].dropna().drop_duplicates("Essence")
        if not tot_ess.empty and "Essence" in tot_ess.columns:
            t1 = tot_ess.merge(names, on="Essence", how="left")
            n_tot = int(t1["Nom"].dropna().nunique())
        if not bm_ess.empty and "Essence" in bm_ess.columns:
            vol_cols = [c for c in ("BMSinf", "BMSsup", "BMPinf", "BMPsup") if c in bm_ess.columns]
            if vol_cols:
                v = bm_ess[vol_cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
                t2 = bm_ess.loc[v > 0].merge(names, on="Essence", how="left")
                n_bm = int(t2["Nom"].dropna().nunique())
    if n_tot <= 0 and not tot_ess.empty and "Essence" in tot_ess.columns:
        n_tot = int(tot_ess["Essence"].nunique())
    if n_bm <= 0 and not bm_ess.empty and "Essence" in bm_ess.columns:
        n_bm = int(bm_ess["Essence"].nunique())
    return (
        f"Sur les {n_tot} espèces échantillonnées au total sur {quote_group}, "
        f"{n_bm} présentent des signes de mortalité. "
        "La figure~\\ref{fig:DiversiteBoisMort%s} donne une image de la répartition du volume "
        "de bois mort représenté par les différentes essences selon la taille et la position.\n\n"
        % label_suffix
    )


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


def _render_bm_core(ctx: CarnetContext, tableaux: dict, tab_pla: dict, *, suffix: str, label_suffix: str, plot_ids: list[str] | None = None, is_group: bool = False) -> str:
    bm = _pick_cycle(tableaux.get(BM_DEVICE_TABLE, pd.DataFrame()), ctx.bilan_cycle)
    tab = _build_bm_summary_table(bm)
    fig_var = includegraphics_if_exists(_build_variability_figure(tab_pla, ctx, suffix=suffix, plot_ids=plot_ids), width="0.98\\linewidth")
    fig_cls = includegraphics_if_exists(_build_hist_classe_figure(tableaux, ctx, suffix=suffix), width="0.95\\linewidth")
    fig_typ = includegraphics_if_exists(_build_bmp_type_figure(tableaux, ctx, suffix=suffix), width="0.95\\linewidth")
    fig_ratio = includegraphics_if_exists(_build_ratio_figure(tableaux, ctx, suffix=suffix), width="0.95\\linewidth")
    fig_stades2 = includegraphics_if_exists(_build_stades_panels_figure(tableaux, ctx, suffix=suffix), width="0.95\\linewidth")
    fig_stade = includegraphics_if_exists(_build_stades_figure(tableaux, ctx, suffix=suffix), width="0.78\\linewidth")
    fig_div = includegraphics_if_exists(_build_diversite_bm_figure(tableaux, ctx, suffix=suffix), width="0.96\\linewidth")
    fig_compo = includegraphics_if_exists(_build_compo_bm_figure(tableaux, ctx, suffix=suffix), width="0.78\\linewidth")
    no_data_text = "Pas de données inventoriées."
    has_bm = not bm.empty
    has_stades = _has_stades_data(tableaux, ctx)
    quote_group = "ce regroupement" if is_group else "le dispositif"
    table_caption = CAPTION_BM_TABLE
    bmp_caption = CAPTION_BM_BMP_TYPE
    stades_label = label_suffix.lstrip("_")
    parts: list[str] = []
    if not is_group:
        parts.append(BM_INTRO)
    parts.append("\\subsection{Moyennes et variations}\n" if not is_group else "")
    if has_bm:
        parts.append(
            f"Le tableau~\\ref{{BoisMortBis{label_suffix}}} présente la moyenne obtenue pour le volume "
            "de bois mort ainsi que sa répartition selon la taille et la position. Les moyennes sont "
            f"accompagnées du coefficient de variation\\footnote{{{BM_FOOTNOTE_CV}}} "
            f"et de la précision\\footnote{{{BM_FOOTNOTE_ER}}} associée.\\\\\n\n"
            + _table_to_latex(tab, table_caption, f"BoisMortBis{label_suffix}")
            + f"La figure~\\ref{{fig:GraphBMT2{label_suffix}}}\\footnote{{{BM_FOOTNOTE_BOX}}} "
            f"complète le tableau~\\ref{{BoisMortBis{label_suffix}}} en illustrant la variabilité des données.\n\n"
            + "\\begin{figure}[H]\n\\centering\n"
            + f"{fig_var}\n"
            + f"\\caption{{{CAPTION_BM_VAR}}}\n"
            + f"\\label{{fig:GraphBMT2{label_suffix}}}\n"
            + "\\end{figure}\n\\FloatBarrier\n\n"
        )
    else:
        parts.append(f"\\begin{{center}}\\textit{{{no_data_text}}}\\end{{center}}\n\n")
    parts.append("\\subsection{Structure}\n")
    parts.append("\\subsubsection{Répartition du bois mort par classe de diamètre}\n\n")
    parts.append(
        f"La figure~\\ref{{fig:HistBMClasse2{label_suffix}}} permet de visualiser la répartition — en absolu "
        "et en relatif — du volume de bois mort par classe de diamètre (espacées chacune de 5 cm). "
        "On distingue ici les arbres morts au sol et morts sur pied.\\\\\n\n"
        + "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_cls}\n"
        + f"\\caption{{{CAPTION_BM_CLASSE}}}\n"
        + f"\\label{{fig:HistBMClasse2{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
    )
    parts.append(
        f"La figure~\\ref{{fig:BMPtypo{label_suffix}}} s'intéresse uniquement au bois mort sur pied et permet "
        "de visualiser la répartition — en absolu et en relatif — du volume, selon les 3 types de bois morts "
        "sur pied relevés par le PSDRF (types arbres\\footnote{\\underline{Type arbre :} c'est le cas des arbres "
        "qui viennent de dépérir, ou bien des arbres qui ont perdu une partie de leurs rameaux fins, mais pas de "
        "parties importantes de leur squelette.}, chandelles\\footnote{\\underline{Type chandelle :} il comprend "
        "les volis de hauteur supérieure à 1, 30 m, ainsi que les arbres ayant perdu une partie importante de "
        "leur squelette.} et souches\\footnote{\\underline{Type souche :} il comprend les volis de hauteur "
        "inférieure à 1,30 m, ainsi que les souches non déracinées. Les souches sont échantillonnées quelle que "
        "soit leur hauteur.}).\n\n"
        + "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_typ}\n"
        + f"\\caption{{{bmp_caption}}}\n"
        + f"\\label{{fig:BMPtypo{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
    )
    parts.append("\\subsubsection{Ratio volume de bois mort / volume total}\n\n")
    parts.append(
        "Cet indicateur exprime une potentialité en fonction de la productivité du peuplement. On considère "
        "qu'au-delà de 15\\% en moyenne sur toutes les phases du cycle, on est dans des proportions proches des "
        "conditions naturelles.\\\\\n"
        f"La figure~\\ref{{fig:RatioBis{label_suffix}}} est une représentation graphique du ratio. Elle permet "
        "de visualiser la répartition — en absolu et en relatif — du volume de bois mort et de bois vivant par "
        "classe de diamètre (espacées chacune de 5 cm).\\\\\n\n"
        + "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_ratio}\n"
        + f"\\caption{{{CAPTION_BM_RATIO}}}\n"
        + f"\\label{{fig:RatioBis{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
    )
    if has_stades:
        parts.append(
            "\\subsubsection{Diversité des stades de décomposition (pourriture et écorce) par types de bois mort}\n\n"
            "En plus de l'essence et du diamètre du bois mort, de nombreuses espèces saproxyliques sont "
            "particulièrement sensibles au stade de décomposition. On rencontre en effet des cortèges très "
            "différents selon les cas de figure (notamment chez les champignons lignicoles). L'application du "
            "PSDRF prévoit de relever cette information selon les classes suivantes\n\n"
            + _BM_STADES_CODIFICATION_TABLE.format(label=stades_label)
            + f"La figure~\\ref{{BMStades2{label_suffix}}} permet de visualiser la distribution du volume de "
            "bois mort selon la taille et la position par paires de stades de décomposition (pourriture et écorce)\n\n"
            + "\\begin{figure}[H]\n\\centering\n"
            + f"{fig_stades2}\n"
            + "\\caption[Distribution des volumes de bois mort par stades de pourriture et par stades "
            "écorce]{Distribution des volumes de bois mort par stades de pourriture et par stades écorce}\n"
            + f"\\label{{BMStades2{label_suffix}}}\n"
            + "\\end{figure}\n\\FloatBarrier\n\n"
            + f"La figure~\\ref{{fig:BMStades3{label_suffix}}} permet de visualiser la distribution du volume "
            "de bois mort par paires de stades de décomposition (pourriture et écorce), sans distinction de "
            "taille ou de position.\n\n"
            + "\\begin{figure}[H]\n\\centering\n"
            + f"{fig_stade}\n"
            + f"\\caption{{{CAPTION_BM_STADES3}}}\n"
            + f"\\label{{fig:BMStades3{label_suffix}}}\n"
            + "\\end{figure}\n\\FloatBarrier\n\n"
        )
    parts.append("\\subsection{Composition}\n")
    parts.append(
        _composition_intro_text(
            ctx, tableaux, label_suffix=label_suffix, quote_group=quote_group
        )
    )
    parts.append(
        "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_div}\n"
        + f"\\caption{{{CAPTION_BM_DIV}}}\n"
        + f"\\label{{fig:DiversiteBoisMort{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
        + "La figure~\\ref{fig:CompoBoisMort"
        + label_suffix
        + "} illustre la part relative des différentes essences relevées en volume et selon un regroupement "
        "opéré et précisé dans le tableau~\\ref{EssReg} en annexe~\\ref{Regroupement}.\n\n"
        + "\\begin{figure}[H]\n\\centering\n"
        + f"{fig_compo}\n"
        + f"\\caption{{{CAPTION_BM_COMPO}}}\n"
        + f"\\label{{fig:CompoBoisMort{label_suffix}}}\n"
        + "\\end{figure}\n\\FloatBarrier\n\n"
    )
    return "".join(parts)


def _build_group_blocks(ctx: CarnetContext, tableaux: dict, tab_pla: dict) -> str:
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
                tableaux, col, val_txt, _BM_GROUP_TABLE_BASES
            )
            if insufficient:
                parts.append(latex_group_data_insufficient_notice())
                continue
            gp = _group_plot_ids(ctx, col, val_txt)
            suffix = f"{col}_{_safe_slug(val_txt)}_c{ctx.bilan_cycle}"
            label_suffix = _safe_slug(suffix)
            g_tab_pla = {"psdrfPlaBM_": _pick_cycle(tab_pla.get(f"psdrfPla{col}BM_", pd.DataFrame()), ctx.bilan_cycle)}
            if g_tab_pla["psdrfPlaBM_"].empty:
                g_tab_pla = tab_pla
            parts.append(
                _render_bm_core(
                    ctx,
                    gt,
                    g_tab_pla,
                    suffix=suffix,
                    label_suffix=f"_{label_suffix}",
                    plot_ids=gp,
                    is_group=True,
                )
            )
    if not parts:
        return ""
    return "\\section{Analyse par regroupement de placettes}\n" + "".join(parts)


def build_bm_chapter_tex(ctx: CarnetContext) -> str:
    lid = f"c{ctx.bilan_cycle}"
    tableaux, tab_pla = _load_bm_tables(ctx)
    suffix = f"disp{ctx.num_disp}_c{ctx.bilan_cycle}"
    body = _render_bm_core(
        ctx,
        tableaux,
        tab_pla,
        suffix=suffix,
        label_suffix=f"Disp_{lid}",
        plot_ids=None,
        is_group=False,
    )
    groups = _build_group_blocks(ctx, tableaux, tab_pla)
    return (
        "\\chapter{Bois Mort}\n"
        f"\\label{{chap:BM-{lid}}}\n\n"
        + "\\section{Analyse du dispositif entier}\n"
        + body
        + groups
    )
