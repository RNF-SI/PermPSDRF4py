"""Chapitre comparaison PSDRF / IFN (IGN) pour le carnet PSDRF."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from python.template.carnet.context import (
    CarnetContext,
    ign_data_files_present,
    resolve_ign_data_dir,
)
from python.template.carnet.latex_util import includegraphics_if_exists
from python.template.carnet.carnet_utils import pick_cycle as _pick_cycle, safe_slug as _safe_slug
from python.template.carnet.carnet_texts import (
    CAPTION_IGN_GHA,
    CAPTION_IGN_VHA,
    IGN_GHA_TEXT,
    IGN_INTRO,
    IGN_VHA_TEXT,
    format_label,
)

MIN_GROUP_PLOTS = 2
_COLORS = {"PSDRF": "#F4F1E4", "IFN": "#8AAC3E"}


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


def _filter_disp_cycle(df: pd.DataFrame, ctx: CarnetContext) -> pd.DataFrame:
    if df.empty:
        return df
    return _pick_cycle(df[df["NumDisp"] == ctx.num_disp].copy(), ctx.bilan_cycle)


def _subset_ign_tables(
    tableaux: dict,
    ctx: CarnetContext,
    *,
    group_col: str | None = None,
    group_val: str | None = None,
) -> dict[str, pd.DataFrame]:
    bases = (
        "psdrfDispTot_",
        "psdrfDispTot_Essence",
        "psdrfDispTot_Cat",
        "psdrfDispBMS_",
    )
    out: dict[str, pd.DataFrame] = {}
    for base in bases:
        name = (
            base.replace("psdrfDisp", f"psdrfDisp{group_col}")
            if group_col
            else base
        )
        df = tableaux.get(name, pd.DataFrame())
        if not isinstance(df, pd.DataFrame):
            df = pd.DataFrame()
        df = _filter_disp_cycle(df, ctx)
        if group_col and group_val and group_col in df.columns:
            df = df[df[group_col].astype(str) == str(group_val)].copy()
        out[base] = df
    return out


def _read_ign_csv(path: Path) -> pd.DataFrame:
    sep = ";" if path.suffix.lower() == ".csv" else ","
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return pd.read_csv(path, sep=sep, encoding=enc, low_memory=False)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(path, sep=sep, encoding="latin-1", low_memory=False)


def _load_ign_reference(ctx: CarnetContext) -> dict[str, pd.DataFrame]:
    ign_dir = resolve_ign_data_dir(ctx.rep_psdrf, ctx.ign_data_dir)
    return {
        "indices": _read_ign_csv(ign_dir / "Indice_GRECO_IFN.csv"),
        "biais": _read_ign_csv(ign_dir / "Biais_BMS.csv"),
        "essence": _read_ign_csv(ign_dir / "Essence.csv"),
        "greco": _read_ign_csv(ign_dir / "table_GRECO.csv"),
    }


def _prepare_ifn_corrected(ref: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Correction log+1 des indices IFN (psdrf_IGN.Rnw)."""
    indices = ref["indices"].copy()
    biais = ref["biais"].copy()
    for col in ("Gha", "Gha_ic", "Gha_GB", "Gha_GB_ic", "Vha_BMS", "Vha_BMS_ic"):
        if col in indices.columns:
            indices[col] = pd.to_numeric(indices[col], errors="coerce")
    if "biais_Vha" in biais.columns:
        biais["biais_Vha"] = pd.to_numeric(biais["biais_Vha"], errors="coerce")
    biais["N.ha"] = pd.to_numeric(biais.get("N.ha"), errors="coerce")
    biais["N.ha_class"] = pd.cut(
        biais["N.ha"],
        bins=[-np.inf, 350, 750, np.inf],
        labels=["faible", "moyen", "fort"],
    ).astype(str)

    ut = indices[
        ["periode", "GRECO", "Gha", "Gha_ic", "Gha_GB", "Gha_GB_ic", "Vha_BMS", "Vha_BMS_ic"]
    ].copy()
    dens = pd.DataFrame({"N.ha": ["faible", "moyen", "fort"]})
    comp = pd.DataFrame({"Composition": ["Feuillus", "Conifère"]})
    ut = ut.merge(dens, how="cross").merge(comp, how="cross")
    ut["type_peuplement"] = "mélangé"

    pieces: list[pd.DataFrame] = []
    for nom, transformation in (
        ("Gha", "none"),
        ("Gha_GB", "none"),
        ("Vha_BMS", "log+1"),
    ):
        col_biais = "biais_Vha" if nom == "Vha_BMS" else None
        ic_col = f"{nom}_ic"
        work = ut.copy()
        if col_biais and col_biais in biais.columns:
            merged = work.merge(
                biais[
                    ["GRECO", "Composition", "type_peuplement", "N.ha_class", col_biais]
                ].rename(columns={"N.ha_class": "N.ha"}),
                on=["GRECO", "Composition", "type_peuplement", "N.ha"],
                how="left",
            )

            def _correct(row: pd.Series) -> float:
                raw = row[nom]
                if pd.isna(raw):
                    return np.nan
                b = pd.to_numeric(row.get(col_biais), errors="coerce")
                if pd.isna(b):
                    return float(raw)
                x = float(raw)
                if transformation == "log+1":
                    adj = np.log(x + 1) + (abs(b) if b > 0 else -abs(b))
                    return float(np.exp(adj) - 1)
                return x

            merged["valeur_corrigee"] = merged.apply(_correct, axis=1)
        else:
            merged = work.assign(valeur_corrigee=work[nom])
        merged["ic"] = merged[ic_col] if ic_col in merged.columns else np.nan
        merged["indice"] = nom
        pieces.append(
            merged[
                ["GRECO", "indice", "valeur_corrigee", "ic", "N.ha", "Composition", "periode"]
            ]
        )

    long = pd.concat(pieces, ignore_index=True)
    wide_parts = []
    for nom, out_cols in (
        ("Gha", ("Gha_ifn", "ic_Gha_ifn")),
        ("Gha_GB", ("Gha_GB_ifn", "ic_Gha_GB_ifn")),
        ("Vha_BMS", ("Vha_BMS_ifn", "ic_Vha_BMS_ifn")),
    ):
        sub = long[long["indice"] == nom][
            ["GRECO", "N.ha", "Composition", "periode", "valeur_corrigee", "ic"]
        ].rename(columns={"valeur_corrigee": out_cols[0], "ic": out_cols[1]})
        wide_parts.append(sub)
    wide = wide_parts[0]
    for part in wide_parts[1:]:
        wide = wide.merge(part, on=["GRECO", "N.ha", "Composition", "periode"], how="outer")
    wide["type_peuplement"] = "mélangé"
    pp = wide["periode"].astype(str).str.split("-", expand=True)
    wide["annee_debut"] = pd.to_numeric(pp[0], errors="coerce")
    wide["annee_fin"] = pd.to_numeric(pp[1], errors="coerce")
    return wide


def _site_variables(
    ctx: CarnetContext,
    tables: dict[str, pd.DataFrame],
    ref: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    psdrf_tot = tables.get("psdrfDispTot_", pd.DataFrame())
    ess = tables.get("psdrfDispTot_Essence", pd.DataFrame())
    cat = tables.get("psdrfDispTot_Cat", pd.DataFrame())
    bms = tables.get("psdrfDispBMS_", pd.DataFrame())
    if psdrf_tot.empty:
        return pd.DataFrame()

    essence_map = ref["essence"]
    if essence_map.shape[1] >= 7:
        essence_map = essence_map.iloc[:, [2, 6]].copy()
    essence_map.columns = ["Essence", "Groupe"]
    ess = ess.merge(essence_map, on="Essence", how="left")
    groupe_col = next(
        (c for c in ("Groupe", "Groupe.y", "Groupe.x") if c in ess.columns),
        None,
    )
    if groupe_col is None:
        return pd.DataFrame()
    ess["composition"] = ess[groupe_col].astype(str).replace("Resineux", "Conifère")

    compo = (
        ess.groupby(["NumDisp", "Cycle", "composition"], as_index=False)["Nha"]
        .sum()
        .sort_values("Nha", ascending=False)
    )
    dom = (
        compo.groupby(["NumDisp", "Cycle"], as_index=False)
        .first()
        .rename(columns={"composition": "composition_dominante"})
    )

    nha = psdrf_tot.copy()
    nha["N.ha"] = pd.cut(
        pd.to_numeric(nha.get("Nha"), errors="coerce"),
        bins=[-np.inf, 350, 750, np.inf],
        labels=["faible", "moyen", "fort"],
    ).astype(str)

    gha_gb = pd.DataFrame(columns=["NumDisp", "Cycle", "Gha_GB", "ic_Gha_GB"])
    if not cat.empty and {"Gha", "Er_Gha", "Cat"}.issubset(cat.columns):
        sub = cat[cat["Cat"].isin(["GB", "TGB"])].copy()
        sub["Gha"] = pd.to_numeric(sub["Gha"], errors="coerce")
        sub["Er_Gha"] = pd.to_numeric(sub["Er_Gha"], errors="coerce")
        if not sub.empty:
            gha_gb = sub.groupby(["NumDisp", "Cycle"], as_index=False).agg(
                Gha_GB=("Gha", "sum")
            )
            ic_vals = sub.groupby(["NumDisp", "Cycle"]).apply(
                lambda g: np.sqrt(
                    np.nansum((g["Gha"] * (g["Er_Gha"] / 100)) ** 2)
                ),
                include_groups=False,
            )
            gha_gb["ic_Gha_GB"] = ic_vals.values

    vha_bms = bms[["NumDisp", "Cycle", "Vha", "Er_Vha"]].rename(
        columns={"Vha": "Vha_BMS", "Er_Vha": "Er_Vha"}
    )
    out = psdrf_tot[["NumDisp", "Cycle", "Disp", "Gha", "Er_Gha", "Nha"]].copy()
    out = out.merge(dom, on=["NumDisp", "Cycle"], how="left")
    out = out.merge(nha[["NumDisp", "Cycle", "N.ha"]], on=["NumDisp", "Cycle"], how="left")
    out = out.merge(
        ref["greco"][["NumDisp", "GRECO"]],
        on="NumDisp",
        how="left",
    )
    out["type_peuplement"] = "mélangé"
    out = out.merge(gha_gb, on=["NumDisp", "Cycle"], how="left")
    out = out.merge(vha_bms, on=["NumDisp", "Cycle"], how="left")
    out["ic_Gha"] = pd.to_numeric(out["Gha"], errors="coerce") * (
        pd.to_numeric(out["Er_Gha"], errors="coerce") / 100
    )
    out["ic_Vha_BMS"] = pd.to_numeric(out["Vha_BMS"], errors="coerce") * (
        pd.to_numeric(out["Er_Vha"], errors="coerce") / 100
    )

    cycles_codes = ctx.codes.get("CyclesCodes")
    if isinstance(cycles_codes, pd.DataFrame) and "DateIni" in cycles_codes.columns:
        cc = cycles_codes[
            (cycles_codes["NumDisp"] == ctx.num_disp)
            & (cycles_codes["Cycle"] == ctx.bilan_cycle)
        ]
        if not cc.empty:
            out["Annee"] = pd.to_numeric(cc["DateIni"].iloc[0], errors="coerce")
    if "Annee" not in out.columns or out["Annee"].isna().all():
        out["Annee"] = float(ctx.bilan_cycle)

    out = out.rename(
        columns={
            "composition_dominante": "Composition",
            "Gha": "Gha_psdrf",
            "Gha_GB": "Gha_GB_psdrf",
            "Vha_BMS": "Vha_BMS_psdrf",
            "ic_Gha": "ic_Gha_psdrf",
            "ic_Gha_GB": "ic_Gha_GB_psdrf",
            "ic_Vha_BMS": "ic_Vha_BMS_psdrf",
        }
    )
    return out


def _choix_periode_ifn(
    site: pd.DataFrame,
    ifn_wide: pd.DataFrame,
    indice: str,
) -> pd.DataFrame:
    psdrf_col = f"{indice}_psdrf"
    ifn_col = f"{indice}_ifn"
    ic_psdrf_col = f"ic_{indice}_psdrf"
    ic_ifn_col = f"ic_{indice}_ifn"
    rows: list[pd.DataFrame] = []
    for _, site_row in site.iterrows():
        cand = ifn_wide[
            (ifn_wide["GRECO"].astype(str) == str(site_row["GRECO"]))
            & (ifn_wide["Composition"].astype(str) == str(site_row["Composition"]))
            & (
                ifn_wide["type_peuplement"].astype(str)
                == str(site_row["type_peuplement"])
            )
            & (ifn_wide["N.ha"].astype(str) == str(site_row["N.ha"]))
        ].copy()
        if cand.empty:
            continue
        annee = float(site_row["Annee"])
        cand["inside"] = (cand["annee_debut"] <= annee) & (annee <= cand["annee_fin"])
        cand["previous"] = cand["annee_fin"] < annee
        cand["next_"] = cand["annee_debut"] > annee
        cand["case_rank"] = np.select(
            [cand["inside"], cand["previous"], cand["next_"]],
            [1, 2, 3],
            default=99,
        )
        cand["dist_years"] = np.where(
            cand["inside"],
            0,
            np.where(
                cand["previous"],
                annee - cand["annee_fin"],
                np.where(cand["next_"], cand["annee_debut"] - annee, np.inf),
            ),
        )
        cand["has_value"] = cand[ifn_col].notna()
        cand = cand.sort_values(
            ["case_rank", "dist_years", "annee_debut", "annee_fin"]
        )
        cand = cand.drop_duplicates(
            subset=["GRECO", "Composition", "type_peuplement", "N.ha"], keep="first"
        )
        best = cand.iloc[0]
        rows.append(
            pd.DataFrame(
                [
                    {
                        "indice": indice,
                        "GRECO": site_row["GRECO"],
                        "Composition": site_row["Composition"],
                        "type_peuplement": site_row["type_peuplement"],
                        "N.ha": site_row["N.ha"],
                        "Annee": annee,
                        "valeur_psdrf": site_row[psdrf_col],
                        "valeur_ifn": best[ifn_col],
                        "ic_psdrf": site_row[ic_psdrf_col],
                        "ic_ifn": best[ic_ifn_col],
                        "NumDisp": site_row["NumDisp"],
                        "Cycle": site_row["Cycle"],
                        "Cycle_psdrf": site_row["Cycle"],
                    }
                ]
            )
        )
    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)


def _compare_gha(site: pd.DataFrame, ifn_wide: pd.DataFrame) -> pd.DataFrame:
    res_gha = _choix_periode_ifn(site, ifn_wide, "Gha")
    res_ggb = _choix_periode_ifn(site, ifn_wide, "Gha_GB")
    if res_gha.empty and res_ggb.empty:
        return pd.DataFrame()
    base = pd.concat([res_gha, res_ggb], ignore_index=True)
    base = (
        base.groupby(["GRECO", "Cycle_psdrf", "indice"], as_index=False)[
            ["valeur_psdrf", "ic_psdrf", "valeur_ifn", "ic_ifn"]
        ]
        .mean()
    )
    psdrf = base.assign(protocole="PSDRF").rename(
        columns={"valeur_psdrf": "valeur", "ic_psdrf": "ic"}
    )
    ifn = base.assign(protocole="IFN").rename(
        columns={"valeur_ifn": "valeur", "ic_ifn": "ic"}
    )
    return pd.concat(
        [
            psdrf[["GRECO", "indice", "Cycle_psdrf", "protocole", "valeur", "ic"]],
            ifn[["GRECO", "indice", "Cycle_psdrf", "protocole", "valeur", "ic"]],
        ],
        ignore_index=True,
    )


def _compare_vha_bms(site: pd.DataFrame, ifn_wide: pd.DataFrame) -> pd.DataFrame:
    res = _choix_periode_ifn(site, ifn_wide, "Vha_BMS")
    if res.empty:
        return pd.DataFrame()
    base = (
        res.groupby(["GRECO", "Cycle_psdrf", "indice"], as_index=False)[
            ["valeur_psdrf", "ic_psdrf", "valeur_ifn", "ic_ifn"]
        ]
        .mean()
    )
    psdrf = base.assign(protocole="PSDRF").rename(
        columns={"valeur_psdrf": "valeur", "ic_psdrf": "ic"}
    )
    ifn = base.assign(protocole="IFN").rename(
        columns={"valeur_ifn": "valeur", "ic_ifn": "ic"}
    )
    return pd.concat(
        [
            psdrf[["GRECO", "indice", "Cycle_psdrf", "protocole", "valeur", "ic"]],
            ifn[["GRECO", "indice", "Cycle_psdrf", "protocole", "valeur", "ic"]],
        ],
        ignore_index=True,
    )


def _save_stacked_bars(out_path: Path, data: pd.DataFrame, *, kind: str) -> bool:
    """Figure combinée GRECO (une rangée par GRECO)."""
    if data.empty:
        return False
    grecos = sorted(data["GRECO"].dropna().astype(str).unique().tolist())
    cycles = sorted(data["Cycle_psdrf"].dropna().unique().tolist())
    if not grecos or not cycles:
        return False
    cycle = cycles[0]
    n = len(grecos)
    fig, axes = plt.subplots(n, 1, figsize=(7, 3.8 * n))
    if n == 1:
        axes = [axes]
    for ax, greco in zip(axes, grecos):
        sub = data[(data["GRECO"] == greco) & (data["Cycle_psdrf"] == cycle)]
        if kind == "gha":
            indices = ["Gha", "Gha_GB"]
            x = np.arange(len(indices))
            width = 0.35
            labels = {"Gha": "Total", "Gha_GB": "Gros bois +\nTGB"}
            for i, prot in enumerate(("PSDRF", "IFN")):
                vals, errs = [], []
                for ind in indices:
                    row = sub[(sub["indice"] == ind) & (sub["protocole"] == prot)]
                    vals.append(float(row["valeur"].iloc[0]) if len(row) else 0.0)
                    errs.append(float(row["ic"].iloc[0]) if len(row) else 0.0)
                pos = x + (i - 0.5) * width
                ax.bar(
                    pos,
                    vals,
                    width=width,
                    label=prot,
                    color=_COLORS[prot],
                    yerr=errs,
                    capsize=3,
                    edgecolor="black",
                    linewidth=0.5,
                )
                for xp, v in zip(pos, vals):
                    ax.text(xp, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
            ax.set_xticks(x)
            ax.set_xticklabels([labels[i] for i in indices], rotation=20, ha="right")
            ax.set_ylabel("m²/ha")
        else:
            # Une seule modalité en abscisse : barres étroites et espacées (proche du R).
            bar_width = 0.16
            bar_gap = 0.1
            centers = (-bar_gap, bar_gap)
            for center, prot in zip(centers, ("PSDRF", "IFN")):
                row = sub[sub["protocole"] == prot]
                val = float(row["valeur"].iloc[0]) if len(row) else 0.0
                err = float(row["ic"].iloc[0]) if len(row) else 0.0
                ax.bar(
                    center,
                    val,
                    width=bar_width,
                    label=prot,
                    color=_COLORS[prot],
                    yerr=err,
                    capsize=3,
                    edgecolor="black",
                    linewidth=0.5,
                )
                ax.text(
                    center, val, f"{val:.2f}", ha="center", va="bottom", fontsize=8
                )
            ax.set_xlim(-0.42, 0.42)
            ax.set_xticks([0])
            ax.set_xticklabels(["Volume de bois mort au sol"])
            ax.set_ylabel("m³/ha")
        ax.set_title(f"GRECO = {greco} — Cycle {int(cycle)}")
        ax.legend(loc="upper center", fontsize=8)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return True


def _render_ign_section(
    ctx: CarnetContext,
    tables: dict[str, pd.DataFrame],
    ref: dict[str, pd.DataFrame],
    ifn_wide: pd.DataFrame,
    *,
    suffix: str,
    label_suffix: str,
) -> str:
    site = _site_variables(ctx, tables, ref)
    if site.empty:
        return (
            "\\begin{center}\\textit{Données PSDRF insuffisantes pour la comparaison IGN.}"
            "\\end{center}\n\n"
        )
    compare_gha = _compare_gha(site, ifn_wide)
    compare_vha = _compare_vha_bms(site, ifn_wide)
    if compare_gha.empty and compare_vha.empty:
        return (
            "\\begin{center}\\textit{Aucune correspondance IFN pour ce regroupement.}"
            "\\end{center}\n\n"
        )

    gha_path = ctx.figures_dir / f"Gha_IGN_PSDRF_{suffix}.png"
    vha_path = ctx.figures_dir / f"VhaBMS_IGN_PSDRF_{suffix}.png"
    _save_stacked_bars(gha_path, compare_gha, kind="gha")
    _save_stacked_bars(vha_path, compare_vha, kind="vha")

    out = IGN_INTRO
    if not compare_gha.empty:
        out += (
            "\\subsection{Comparaison de Surfaces terrières}\n"
            + format_label(IGN_GHA_TEXT, label_suffix)
            + "\\begin{figure}[H]\n\\centering\n"
            + includegraphics_if_exists(gha_path, width="0.85\\linewidth")
            + f"\n\\caption{{{CAPTION_IGN_GHA}}}\n"
            + f"\\label{{fig:Gha_IGN_PSDRF{label_suffix}}}\n"
            + "\\end{figure}\n\\FloatBarrier\n\n"
        )
    if not compare_vha.empty:
        out += (
            "\\subsection{Comparaison du volume de bois mort au sol}\n"
            + format_label(IGN_VHA_TEXT, label_suffix)
            + "\\begin{figure}[H]\n\\centering\n"
            + includegraphics_if_exists(vha_path, width="0.85\\linewidth")
            + f"\n\\caption{{{CAPTION_IGN_VHA}}}\n"
            + f"\\label{{fig:VhaBMS_IGN_PSDRF{label_suffix}}}\n"
            + "\\end{figure}\n\\FloatBarrier\n\n"
        )
    return out


def _build_group_blocks(
    ctx: CarnetContext,
    tableaux: dict,
    ref: dict[str, pd.DataFrame],
    ifn_wide: pd.DataFrame,
) -> str:
    if not tuple(getattr(ctx, "group_columns", None) or ()):
        return ""

    plac = ctx.donnees.get("Placettes")
    if not isinstance(plac, pd.DataFrame) or plac.empty:
        return ""
    sub = plac[plac["NumDisp"] == ctx.num_disp].copy()
    if "Cycle" in sub.columns:
        sub = sub[sub["Cycle"] == ctx.bilan_cycle]
    parts: list[str] = []
    for col in list(ctx.group_columns):
        if col not in sub.columns:
            continue
        vals = sub[[col, "NumPlac"]].dropna(subset=[col]).drop_duplicates()
        vals["_val_txt"] = vals[col].astype(str)
        for val_txt in sorted(vals["_val_txt"].unique().tolist()):
            n_plac = vals[vals["_val_txt"] == val_txt]["NumPlac"].nunique()
            parts.append(
                f"\\subsection{{{col} : {_latex_escape_min(val_txt)}}}\n"
            )
            if n_plac < MIN_GROUP_PLOTS:
                parts.append(
                    "Nombre insuffisant de placettes dans ce regroupement.\n\n"
                )
                continue
            gt = _subset_ign_tables(tableaux, ctx, group_col=col, group_val=val_txt)
            suffix = f"{col}_{_safe_slug(val_txt)}_c{ctx.bilan_cycle}"
            label_suffix = f"_{_safe_slug(suffix)}"
            parts.append(
                _render_ign_section(
                    ctx,
                    gt,
                    ref,
                    ifn_wide,
                    suffix=suffix,
                    label_suffix=label_suffix,
                )
            )
    if not parts:
        return ""
    return "\\section{Analyse par regroupement de placettes}\n" + "".join(parts)


def build_ign_chapter_tex(ctx: CarnetContext) -> str:
    if not ctx.include_ign:
        return ""
    if not ign_data_files_present(ctx.rep_psdrf, ctx.ign_data_dir):
        return ""

    lid = f"c{ctx.bilan_cycle}"
    ref = _load_ign_reference(ctx)
    ifn_wide = _prepare_ifn_corrected(ref)
    tableaux = _load_tableaux(ctx)
    disp_tables = _subset_ign_tables(tableaux, ctx)
    suffix = f"disp{ctx.num_disp}_c{ctx.bilan_cycle}"
    body = _render_ign_section(
        ctx,
        disp_tables,
        ref,
        ifn_wide,
        suffix=suffix,
        label_suffix=f"Disp_{lid}",
    )
    groups = _build_group_blocks(ctx, tableaux, ref, ifn_wide)
    return (
        "\\chapter{Comparaison avec les forêts exploitées}\n"
        f"\\label{{chap:IGN-{lid}}}\n\n"
        "\\section{A l'échelle du dispositif}\n"
        + body
        + groups
    )
