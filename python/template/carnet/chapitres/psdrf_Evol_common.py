"""Utilitaires communs pour la partie Evolution du carnet PSDRF."""

from __future__ import annotations

import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Iterable

import pandas as pd

from python.template.carnet.context import CarnetContext
from python.script.psdrf_dispositif import get_disp_cycles
from python.template.carnet.colors import normalize_r_color

CAT_ORDER = ["PER", "PB", "BM", "GB", "TGB"]
PALETTE_CAT = {
    cat: normalize_r_color(col)
    for cat, col in zip(
        CAT_ORDER,
        ("gold", "green3", "dodgerblue", "orangered3", "purple"),
    )
}
PALETTE_CYCLES = {
    "prev": "#228B22",  # forestgreen
    "last": "#1E90FF",  # dodgerblue3
}

METRIC_COLS = ("Nha", "Gha", "Vha", "AcctGper", "AcctVper")
STAT_ORDER = (
    "Moyenne",
    "Coefficient de variation",
    "Erreur relative (%)",
    "Intervalle de confiance",
)
EVOL_STAT_ORDER = (
    "Moyenne",
    "Erreur relative (%)",
    "Intervalle de confiance",
)

_POP_LATEX = {
    "Perches de franc-pied": "Perches de franc-pied",
    "Précomptables de franc-pied": "Précomptables de franc-pied",
    "Taillis": "Taillis",
    "Total": "Total",
    "PER": "PER",
    "PB": "PB",
    "BM": "BM",
    "GB": "GB",
    "TGB": "TGB",
}


def evol_cycles(ctx: CarnetContext) -> tuple[int, int] | None:
    """Paire (cycle précédent, dernier cycle) si évolution possible."""
    cycles = get_disp_cycles(ctx.donnees, [ctx.num_disp])
    if len(cycles) < 2:
        return None
    c_last = int(ctx.last_cycle)
    c_prev = c_last - 1
    if c_prev not in cycles:
        c_prev = int(cycles[-2])
        c_last = int(cycles[-1])
    return c_prev, c_last


def evol_all_cycles(ctx: CarnetContext) -> list[int]:
    """Tous les cycles disponibles du dispositif, triés."""
    return [int(c) for c in get_disp_cycles(ctx.donnees, [ctx.num_disp])]


def evol_cycle_pairs(ctx: CarnetContext) -> list[tuple[int, int]]:
    """Toutes les paires de cycles consécutifs disponibles pour le dispositif."""
    cycles = [int(c) for c in get_disp_cycles(ctx.donnees, [ctx.num_disp])]
    if len(cycles) < 2:
        return []
    return [(cycles[i - 1], cycles[i]) for i in range(1, len(cycles))]


def evol_label_suffix(ctx: CarnetContext) -> str:
    """Suffixe des labels LaTeX (parité R : Disp_-N)."""
    return f"Disp_-{ctx.last_cycle}"


def evol_figures_dir(ctx: CarnetContext) -> Path:
    d = ctx.figures_dir / "Evol"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load_tableaux(ctx: CarnetContext) -> dict:
    te = ctx.tables_elab
    if isinstance(te, dict):
        tab = te.get("Tableaux", {})
        if isinstance(tab, dict):
            return tab
    return {}


def _filter_cycles(df: pd.DataFrame, cycles: Iterable[int]) -> pd.DataFrame:
    if not isinstance(df, pd.DataFrame) or df.empty or "Cycle" not in df.columns:
        return pd.DataFrame()
    cyc = {int(c) for c in cycles}
    out = df[df["Cycle"].astype(int).isin(cyc)].copy()
    return out


def _has_taillis(ctx: CarnetContext, cycles: Iterable[int]) -> bool:
    tai = ctx.donnees.get("Taillis")
    if not isinstance(tai, pd.DataFrame) or tai.empty:
        return False
    sub = tai[tai["NumDisp"] == ctx.num_disp] if "NumDisp" in tai.columns else tai
    if "Cycle" not in sub.columns:
        return False
    cyc = {int(c) for c in cycles}
    return bool(sub[sub["Cycle"].astype(int).isin(cyc)].shape[0])


def _ic_interval(val: float, er_pct: float) -> str:
    if pd.isna(val) or pd.isna(er_pct):
        return ""
    d = float(val) * float(er_pct) / 100.0
    return f"[{val - d:.1f}-{val + d:.1f}]"


def _round_metric(name: str, val: object) -> object:
    v = pd.to_numeric(val, errors="coerce")
    if pd.isna(v):
        return ""
    if name in ("AcctGper", "AcctVper"):
        return round(float(v), 2)
    return round(float(v), 1)


_METRIC_OUT = {
    "Nha": "N",
    "Gha": "G",
    "Vha": "V",
    "AcctGper": "Acct G",
    "AcctVper": "Acct V",
}


def build_evol_metrics_table(
    sources: list[tuple[str, pd.DataFrame]],
    *,
    population_col: str = "Population",
    include_cv: bool = False,
) -> pd.DataFrame:
    """
    Tableau multi-cycles par population et cycle (Moyenne, Er%, IC ; CV optionnel).
    Chaque source est un DataFrame filtré sur les cycles d'évolution.
    """
    stat_order = STAT_ORDER if include_cv else EVOL_STAT_ORDER
    rows: list[dict[str, object]] = []
    cycles_all: set[int] = set()
    for _, src in sources:
        if not src.empty and "Cycle" in src.columns:
            cycles_all.update(src["Cycle"].astype(int).unique().tolist())
    for cycle in sorted(cycles_all):
        first_placette_written = False
        for pop_label, src in sources:
            if src.empty:
                continue
            s = src[src["Cycle"].astype(int) == int(cycle)]
            if s.empty:
                continue
            row0 = s.iloc[0]
            n_plac = row0.get("NbrePlacettes", "")
            for stat in stat_order:
                out: dict[str, object] = {
                    "Cycle": int(cycle),
                    population_col: pop_label if stat == "Moyenne" else "",
                    " ": stat,
                }
                for m, col_out in _METRIC_OUT.items():
                    val = row0.get(m)
                    er = row0.get(f"Er_{m}")
                    cv = row0.get(f"CV_{m}")
                    if stat == "Moyenne":
                        out[col_out] = _round_metric(m, val)
                    elif stat == "Coefficient de variation":
                        out[col_out] = _round_metric(m, cv)
                    elif stat == "Erreur relative (%)":
                        if m in ("AcctGper", "AcctVper") and pd.isna(er):
                            out[col_out] = ""
                        else:
                            out[col_out] = _round_metric(m, er)
                    else:
                        if m in ("AcctGper", "AcctVper") and pd.isna(er):
                            out[col_out] = ""
                        else:
                            vnum = pd.to_numeric(val, errors="coerce")
                            ernum = pd.to_numeric(er, errors="coerce")
                            out[col_out] = (
                                _ic_interval(float(vnum), float(ernum))
                                if pd.notna(vnum) and pd.notna(ernum)
                                else ""
                            )
                out["Nombre de placettes"] = (
                    n_plac if (stat == "Moyenne" and not first_placette_written) else ""
                )
                rows.append(out)
                if stat == "Moyenne":
                    first_placette_written = True

    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    col_order = [
        "Cycle",
        population_col,
        " ",
        "N",
        "G",
        "V",
        "Acct G",
        "Acct V",
        "Nombre de placettes",
    ]
    return df[[c for c in col_order if c in df.columns]]


def build_evol_bm_metrics_table(
    bm: pd.DataFrame,
    *,
    var_cols: list[str],
    var_labels: dict[str, str],
) -> pd.DataFrame:
    """Tableau évolution bois mort (cycles en lignes, variables en colonnes)."""
    if bm.empty:
        return pd.DataFrame()
    src = _filter_cycles(bm, bm["Cycle"].astype(int).unique())
    rows: list[dict[str, object]] = []
    for cycle in sorted(src["Cycle"].astype(int).unique()):
        s = src[src["Cycle"].astype(int) == int(cycle)]
        if s.empty:
            continue
        row0 = s.iloc[0]
        n_plac = row0.get("NbrePlacettes", "")
        for stat in EVOL_STAT_ORDER:
            out: dict[str, object] = {"Cycle": int(cycle), " ": stat}
            for v in var_cols:
                lbl = var_labels[v]
                val = row0.get(v)
                er = row0.get(f"Er_{v}")
                if stat == "Moyenne":
                    out[lbl] = _round_metric(v, val)
                elif stat == "Erreur relative (%)":
                    out[lbl] = _round_metric(v, er)
                else:
                    vnum = pd.to_numeric(val, errors="coerce")
                    ernum = pd.to_numeric(er, errors="coerce")
                    out[lbl] = _ic_interval(float(vnum), float(ernum)) if pd.notna(vnum) and pd.notna(ernum) else ""
            out["Nombre de placettes"] = n_plac if stat == "Moyenne" else ""
            rows.append(out)
    return pd.DataFrame(rows)


def _multirow_cell(text: object, n_rows: int, width_cm: float) -> str:
    s = str(text).strip()
    if n_rows <= 1:
        return s
    return rf"\multirow{{{n_rows}}}{{*}}{{\parbox{{{width_cm:.1f}cm}}{{\centering {s}}}}}"


def _apply_evol_multirow(
    df: pd.DataFrame,
    *,
    population_col: str = "Population",
) -> pd.DataFrame:
    """Cycle et population en \\multirow (parité carnet R)."""
    if df.empty:
        return df
    out = df.copy()
    out["_cyc_key"] = pd.to_numeric(out["Cycle"], errors="coerce").ffill().bfill()

    if population_col in out.columns:
        out["_pop_key"] = out[population_col].replace("", pd.NA).ffill()
        for (_cyc, pop), grp in out.groupby(["_cyc_key", "_pop_key"], sort=False):
            if pd.isna(pop) or pop == "":
                continue
            idx = grp.index.tolist()
            label = _POP_LATEX.get(str(pop), str(pop))
            out.loc[idx[0], population_col] = _multirow_cell(label, len(idx), 1.6)
            for i in idx[1:]:
                out.loc[i, population_col] = ""

    for cyc, grp in out.groupby("_cyc_key", sort=False):
        idx = grp.index.tolist()
        if not idx:
            continue
        out.loc[idx[0], "Cycle"] = _multirow_cell(int(cyc), len(idx), 0.55)
        for i in idx[1:]:
            out.loc[i, "Cycle"] = ""
        # Ne pas fusionner « Nombre de placettes » : \multirow en dernière colonne
        # casse l'alignement (& en trop) sur les lignes suivantes.

    return out.drop(columns=["_cyc_key", "_pop_key"], errors="ignore")


def _latex_escape_cell(value: object) -> object:
    """Échappement minimal pour to_latex(escape=False)."""
    if not isinstance(value, str) or not value:
        return value
    if value.startswith(r"\multirow") or value.startswith(r"\parbox"):
        return value
    return (
        value.replace("\\", r"\textbackslash{}")
        .replace("%", r"\%")
        .replace("&", r"\&")
        .replace("#", r"\#")
        .replace("_", r"\_")
    )


def _stat_label(stat: object) -> str:
    return str(stat).replace(r"\%", "%").strip()


def _evol_table_row_rules(
    df: pd.DataFrame,
    *,
    population_col: str = "Population",
    stat_cline_from_col: int = 3,
) -> list[str]:
    """
    Règles de séparation LaTeX après chaque ligne du tableau évolution :
    - \\cline{stat_cline_from_col..} entre Moyenne / Erreur relative / IC ;
    - \\cline{2..} entre populations ;
    - \\hline entre cycles.
    """
    if df.empty:
        return []

    ncols = len(df.columns)
    metric_end = ncols - 1  # dernière colonne métrique (avant placettes)
    cline_stat = rf"\cline{{{stat_cline_from_col}-{metric_end}}}"
    cline_pop = rf"\cline{{2-{metric_end}}}"

    work = df.copy()
    work["_cyc"] = pd.to_numeric(work["Cycle"], errors="coerce").ffill()
    if population_col in work.columns:
        work["_pop"] = work[population_col].replace("", pd.NA).ffill()
    else:
        work["_pop"] = pd.NA

    rules: list[str] = []
    n = len(work)
    for i in range(n):
        stat = _stat_label(work.iloc[i].get(" ", ""))
        cyc_i = work.iloc[i]["_cyc"]
        pop_i = work.iloc[i]["_pop"]
        if stat in ("Moyenne", "Erreur relative (%)"):
            rules.append(cline_stat)
            continue
        if stat != "Intervalle de confiance":
            rules.append("")
            continue
        # Fin de bloc population (dernière ligne = IC)
        if i + 1 >= n:
            rules.append(r"\hline")
            continue
        cyc_next = work.iloc[i + 1]["_cyc"]
        pop_next = work.iloc[i + 1]["_pop"]
        if cyc_next != cyc_i:
            rules.append(r"\hline")
        elif pop_next != pop_i:
            rules.append(cline_pop)
        else:
            rules.append("")
    return rules


def _compo_table_row_rules(df: pd.DataFrame) -> list[str]:
    """Séparation entre cycles pour le tableau composition (sans lignes stat)."""
    if df.empty or "Cycle" not in df.columns:
        return []
    work = df.copy()
    work["_cyc"] = pd.to_numeric(work["Cycle"], errors="coerce").ffill()
    rules: list[str] = []
    for i in range(len(work)):
        if i + 1 < len(work) and work.iloc[i + 1]["_cyc"] != work.iloc[i]["_cyc"]:
            rules.append(r"\hline")
        else:
            rules.append("")
    return rules


def _compo_essence_table_row_rules(df: pd.DataFrame) -> list[str]:
    """\\cline{2-N} entre essences ; \\hline entre cycles (tableau composition BM)."""
    if df.empty or "Cycle" not in df.columns:
        return []
    ncols = len(df.columns)
    cline_ess = rf"\cline{{2-{ncols}}}"
    work = df.copy()
    work["_cyc"] = pd.to_numeric(work["Cycle"], errors="coerce").ffill()
    rules: list[str] = []
    for i in range(len(work)):
        if i + 1 >= len(work):
            rules.append(r"\hline")
        elif work.iloc[i + 1]["_cyc"] != work.iloc[i]["_cyc"]:
            rules.append(r"\hline")
        else:
            rules.append(cline_ess)
    return rules


def _inject_evol_table_rules(tex: str, rules: list[str]) -> str:
    """Insère les commandes de séparation après chaque ligne de données."""
    if not rules:
        return tex
    lines = tex.splitlines()
    out_lines: list[str] = []
    in_tab = False
    rule_i = 0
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
        stripped = line.strip()
        if stripped.startswith("Cycle &") or (
            "Cycle" in stripped and "Population" in stripped and " & " in stripped
        ):
            continue
        if rule_i < len(rules) and rules[rule_i]:
            out_lines.append(rules[rule_i])
        rule_i += 1
    return "\n".join(out_lines) + "\n"


def _format_table_cells(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in ("Cycle", "Nombre de placettes"):
        if col in out.columns:
            s = pd.to_numeric(out[col], errors="coerce")
            out[col] = s.map(lambda v: "" if pd.isna(v) else str(int(v)))
    for col in out.columns:
        if col in ("Cycle", "Population", "Essence", " ", "Nombre de placettes"):
            continue
        out[col] = out[col].map(
            lambda v: (
                ""
                if pd.isna(v)
                else v
                if isinstance(v, str)
                else f"{float(v):.1f}"
                if pd.notna(pd.to_numeric(v, errors="coerce"))
                else str(v)
            )
        )
    return out


def evol_table_to_latex(
    df: pd.DataFrame,
    *,
    caption: str,
    label: str,
    column_format: str | None = None,
    add_row_rules: bool = True,
    stat_cline_from_col: int = 3,
) -> str:
    if df.empty:
        return r"\begin{center}\textit{Pas de données inventoriées.}\end{center}" + "\n"
    pop_col = next(
        (c for c in ("Population", "Essence", "Groupes d'essence") if c in df.columns),
        None,
    )
    if add_row_rules:
        if "Groupes d'essence" in df.columns:
            row_rules = _compo_essence_table_row_rules(df)
        elif " " in df.columns:
            row_rules = _evol_table_row_rules(
                df,
                population_col=pop_col or "Population",
                stat_cline_from_col=stat_cline_from_col,
            )
        else:
            row_rules = _compo_table_row_rules(df)
    else:
        row_rules = []

    render = _format_table_cells(df)
    render = _apply_evol_multirow(
        render,
        population_col=pop_col if pop_col is not None else "Population",
    )
    render = render.map(_latex_escape_cell)
    render = render.rename(
        columns={c: _latex_escape_cell(str(c)) for c in render.columns}
    )
    ncols = render.shape[1]
    if column_format is None:
        metric_w = 1.15
        widths = [0.55, 2.0, 2.4] + [metric_w] * max(0, ncols - 4) + [0.95]
        widths = (widths + [metric_w] * ncols)[:ncols]
        column_format = "|" + "|".join(f"M{{{w:.1f}cm}}" for w in widths) + "|"
    tex = (
        render.fillna("")
        .to_latex(
            index=False,
            escape=False,
            caption=caption,
            label=label,
            column_format=column_format,
        )
        .replace(r"\toprule", r"\hline")
        .replace(r"\midrule", r"\hline")
        .replace(r"\bottomrule", r"\hline")
    )
    tex = tex.replace(r"\begin{table}", r"\begin{table}[H]")
    tex = tex.replace(
        r"\begin{table}[H]",
        "\\begin{table}[H]\n\\centering\n\\footnotesize",
    )
    return _inject_evol_table_rules(tex, row_rules)


def _placettes_disp(ctx: CarnetContext) -> pd.DataFrame:
    plac = ctx.donnees.get("Placettes")
    if not isinstance(plac, pd.DataFrame) or plac.empty:
        return pd.DataFrame()
    sub = plac[plac["NumDisp"] == ctx.num_disp].copy()
    if "NumPlac" in sub.columns:
        sub["NumPlac"] = sub["NumPlac"].astype(str)
    return sub


def _warn_evol_fallback(section: str, table: str, detail: str) -> None:
    warnings.warn(
        f"Évolution {section} : « {table} » — {detail}",
        UserWarning,
        stacklevel=3,
    )


def _pick_tableau_or_rebuild(
    ctx: CarnetContext,
    tableaux: dict,
    table_name: str,
    rebuild_fn: Callable[[CarnetContext], pd.DataFrame],
    cycles: Iterable[int],
    *,
    section: str = "BV/BM",
) -> pd.DataFrame:
    """Table élaborée filtrée par cycles, sinon recalcul depuis tables_brutes."""
    raw = tableaux.get(table_name, pd.DataFrame())
    if isinstance(raw, pd.DataFrame) and not raw.empty:
        return _filter_cycles(raw, cycles)
    rebuilt = rebuild_fn(ctx)
    if rebuilt.empty:
        return pd.DataFrame()
    _warn_evol_fallback(section, table_name, "recalcul depuis tables_brutes.")
    return _filter_cycles(rebuilt, cycles)


def latex_evol_data_insufficient_notice(section: str, missing: list[str]) -> str:
    items = ", ".join(missing)
    return (
        f"\\begin{{center}}\\textit{{Jeux de données insuffisants pour la section "
        f"{section} ({items}).}}\\end{{center}}\n\n"
    )


def _weighted_var_stats(values, weights) -> tuple[float, float, float, float, int]:
    """Moyenne pondérée, Er (%), IC95_inf, IC95_sup, n_placettes effectives."""
    try:
        import numpy as np
        from scipy import stats
    except ModuleNotFoundError:
        return float("nan"), float("nan"), float("nan"), float("nan"), 0

    y = np.asarray(values, dtype=float)
    w = np.asarray(weights, dtype=float)
    m = np.isfinite(y) & np.isfinite(w) & (w > 0)
    y = y[m]
    w = w[m]
    n_plac = int(len(y))
    if n_plac == 0:
        return float("nan"), float("nan"), float("nan"), float("nan"), 0

    sum_w = float(w.sum())
    sum_w2 = float((w**2).sum())
    if sum_w <= 0:
        return float("nan"), float("nan"), float("nan"), float("nan"), n_plac

    moy = float((w * y).sum() / sum_w)
    denom = sum_w - (sum_w2 / sum_w if sum_w > 0 else np.nan)
    if not np.isfinite(denom) or denom <= 0:
        return moy, float("nan"), float("nan"), float("nan"), n_plac

    ss = float((w * (y - moy) ** 2).sum())
    sd = float(np.sqrt(max(ss / denom, 0.0)))
    n_eff = float(sum_w**2 / sum_w2) if sum_w2 > 0 else 1.0
    if not np.isfinite(n_eff) or n_eff <= 1:
        return moy, float("nan"), float("nan"), float("nan"), n_plac

    se = sd / np.sqrt(n_eff) if np.isfinite(sd) else np.nan
    tcrit = stats.t.ppf(0.975, df=max(n_eff - 1, 1))
    half = tcrit * se if np.isfinite(se) else np.nan
    if not np.isfinite(half):
        return moy, float("nan"), float("nan"), float("nan"), n_plac
    ic_inf = moy - half
    ic_sup = moy + half
    er = abs(half / moy) * 100 if moy != 0 else float("nan")
    return moy, er, ic_inf, ic_sup, n_plac


def _aggregate_placette_to_disp(
    plac_df: pd.DataFrame,
    placettes: pd.DataFrame,
    *,
    value_cols: tuple[str, ...] = ("Nha", "Vha"),
) -> pd.DataFrame:
    """Agrège placette → dispositif par Cycle et Classe (moyennes pondérées + Er)."""
    if plac_df.empty or "Classe" not in plac_df.columns:
        return pd.DataFrame()

    pt = placettes[["NumDisp", "NumPlac", "Cycle", "PoidsPlacette"]].drop_duplicates()
    df = plac_df.merge(pt, on=["NumDisp", "NumPlac", "Cycle"], how="left")
    df["Classe"] = pd.to_numeric(df["Classe"], errors="coerce")
    df = df.dropna(subset=["Classe"])
    if df.empty:
        return pd.DataFrame()

    rows: list[dict[str, object]] = []
    for (cyc, classe), g in df.groupby(["Cycle", "Classe"], dropna=False):
        w = pd.to_numeric(g["PoidsPlacette"], errors="coerce")
        row: dict[str, object] = {
            "Cycle": int(cyc),
            "Classe": float(classe),
            "NbrePlacettes": int(g["NumPlac"].nunique()),
        }
        for var in value_cols:
            if var not in g.columns:
                continue
            y = pd.to_numeric(g[var], errors="coerce")
            moy, er, ic_inf, ic_sup, _ = _weighted_var_stats(y, w)
            row[var] = moy
            row[f"Er_{var}"] = er
            row[f"IC95_inf_{var}"] = ic_inf
            row[f"IC95_sup_{var}"] = ic_sup
        rows.append(row)
    return pd.DataFrame(rows)


def _aggregate_placette_to_disp_cycle(
    plac_df: pd.DataFrame,
    placettes: pd.DataFrame,
    *,
    value_cols: tuple[str, ...] = ("Nha", "Gha", "Vha", "AcctGper", "AcctVper"),
) -> pd.DataFrame:
    """Agrège placette → dispositif par cycle (moyennes pondérées, Er, CV)."""
    if plac_df.empty:
        return pd.DataFrame()

    pt = placettes[["NumDisp", "NumPlac", "Cycle", "PoidsPlacette"]].drop_duplicates()
    df = plac_df.merge(pt, on=["NumDisp", "NumPlac", "Cycle"], how="left")
    if df.empty:
        return pd.DataFrame()

    rows: list[dict[str, object]] = []
    for cyc, g in df.groupby("Cycle", dropna=False):
        w = pd.to_numeric(g["PoidsPlacette"], errors="coerce")
        row: dict[str, object] = {
            "Cycle": int(cyc),
            "NbrePlacettes": int(g["NumPlac"].nunique()),
        }
        for var in value_cols:
            if var not in g.columns:
                continue
            y = pd.to_numeric(g[var], errors="coerce")
            moy, er, ic_inf, ic_sup, n_plac = _weighted_var_stats(y, w)
            row[var] = moy
            row[f"Er_{var}"] = er
            row[f"IC95_inf_{var}"] = ic_inf
            row[f"IC95_sup_{var}"] = ic_sup
            try:
                import numpy as np

                m = np.asarray(y, dtype=float)
                wt = np.asarray(w, dtype=float)
                ok = np.isfinite(m) & np.isfinite(wt) & (wt > 0)
                if ok.sum() > 1 and moy and np.isfinite(moy) and moy != 0:
                    wm = float(np.average(m[ok], weights=wt[ok]))
                    var_w = float(
                        np.average((m[ok] - wm) ** 2, weights=wt[ok])
                    )
                    sd = float(np.sqrt(max(var_w, 0.0)))
                    row[f"CV_{var}"] = 100.0 * sd / abs(moy)
                else:
                    row[f"CV_{var}"] = float("nan")
            except ModuleNotFoundError:
                row[f"CV_{var}"] = float("nan")
        rows.append(row)
    return pd.DataFrame(rows)


def _disp_pop_from_brutes(ctx: CarnetContext, population: str) -> pd.DataFrame:
    """Reconstruit psdrfDisp*_* (par cycle) si absent des pickles."""
    from python.script.agreg_core import agreg01, prepare_population_tables

    brutes = ctx.tables_brutes
    if not isinstance(brutes, dict) or not brutes:
        return pd.DataFrame()
    pop = prepare_population_tables(brutes, ctx.last_cycle)
    key_map = {
        "den": "tDen",
        "taillis": "tTaillis",
        "tot": "tTot",
    }
    tkey = key_map.get(population)
    if not tkey:
        return pd.DataFrame()
    src = pop.get(tkey, pd.DataFrame())
    if src.empty:
        return pd.DataFrame()
    src = src[src["NumDisp"] == ctx.num_disp].copy()
    metrics = tuple(
        c
        for c in ("Nha", "Gha", "Vha", "AcctGper", "AcctVper")
        if c in src.columns
    )
    if not metrics:
        return pd.DataFrame()
    plac_df = agreg01(src, metrics, ["NumDisp", "NumPlac", "Cycle"])
    out = _aggregate_placette_to_disp_cycle(plac_df, _placettes_disp(ctx))
    if not out.empty:
        out.insert(0, "NumDisp", ctx.num_disp)
    return out


def _classe_from_tableaux(tableaux: dict, name: str) -> pd.DataFrame:
    df = tableaux.get(name, pd.DataFrame())
    if not isinstance(df, pd.DataFrame) or df.empty or "Classe" not in df.columns:
        return pd.DataFrame()
    return df.copy()


def _classe_from_brutes(ctx: CarnetContext, population: str) -> pd.DataFrame:
    """Reconstruit psdrfDisp*_Classe à partir de tables_brutes si absent des pickles."""
    from python.script.agreg_core import agreg01, prepare_population_tables

    brutes = ctx.tables_brutes
    if not isinstance(brutes, dict) or not brutes:
        return pd.DataFrame()
    pop = prepare_population_tables(brutes, ctx.last_cycle)
    key_map = {
        "fpied": "tFpied",
        "taillis": "tTaillis",
        "tot": "tTot",
    }
    tkey = key_map.get(population)
    if not tkey:
        return pd.DataFrame()
    src = pop.get(tkey, pd.DataFrame())
    if src.empty or "Classe" not in src.columns:
        return pd.DataFrame()
    src = src[src["NumDisp"] == ctx.num_disp].copy()
    plac_df = agreg01(
        src,
        ["Nha", "Vha"],
        ["NumDisp", "NumPlac", "Cycle", "Classe"],
    )
    return _aggregate_placette_to_disp(plac_df, _placettes_disp(ctx))


def resolve_evol_bv_classe_data(
    ctx: CarnetContext,
    cycles: Iterable[int],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Tables dispositif pour figures Evolution BV :
    fpied_classe, taillis_classe, tot_classe, tot_cat (cycles = deux derniers).
    """
    cycles = tuple(int(c) for c in cycles)
    tableaux = _load_tableaux(ctx)

    fp = _pick_tableau_or_rebuild(
        ctx,
        tableaux,
        "psdrfDispFpied_Classe",
        lambda c: _classe_from_brutes(c, "fpied"),
        cycles,
        section="BV",
    )
    ta = _classe_from_tableaux(tableaux, "psdrfDispTaillis_Classe")
    if ta.empty and _has_taillis(ctx, cycles):
        ta = _pick_tableau_or_rebuild(
            ctx,
            tableaux,
            "psdrfDispTaillis_Classe",
            lambda c: _classe_from_brutes(c, "taillis"),
            cycles,
            section="BV",
        )
    else:
        ta = _filter_cycles(ta, cycles)
    tot = _pick_tableau_or_rebuild(
        ctx,
        tableaux,
        "psdrfDispTot_Classe",
        lambda c: _classe_from_brutes(c, "tot"),
        cycles,
        section="BV",
    )

    tot_cat = _filter_cycles(
        tableaux.get("psdrfDispTot_Cat", pd.DataFrame()), cycles
    )
    return fp, ta, tot, tot_cat


def _essreg_classe_from_brutes(ctx: CarnetContext) -> pd.DataFrame:
    """psdrfDispTot_EssRegClasse (sommes placette → dispositif)."""
    from python.script.agreg_core import agreg01, prepare_population_tables

    brutes = ctx.tables_brutes
    if not isinstance(brutes, dict) or not brutes:
        return pd.DataFrame()
    pop = prepare_population_tables(brutes, ctx.last_cycle)
    src = pop.get("tTot", pd.DataFrame())
    if src.empty or "EssReg" not in src.columns or "Classe" not in src.columns:
        return pd.DataFrame()
    src = src[src["NumDisp"] == ctx.num_disp].copy()
    plac_df = agreg01(
        src,
        ["Nha", "Vha"],
        ["NumDisp", "NumPlac", "Cycle", "EssReg", "Classe"],
    )
    if plac_df.empty:
        return pd.DataFrame()
    plac_df["Classe"] = pd.to_numeric(plac_df["Classe"], errors="coerce")
    plac_df = plac_df.dropna(subset=["Classe", "EssReg"])
    out = (
        plac_df.groupby(["Cycle", "EssReg", "Classe"], as_index=False)[["Nha", "Vha"]]
        .sum()
    )
    if not out.empty:
        out.insert(0, "NumDisp", ctx.num_disp)
    return out


def resolve_evol_compo_data(
    ctx: CarnetContext,
    cycles: Iterable[int],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Données composition évolution : EssReg, EssReg×Classe, Tot×Classe (IC)."""
    cycles = tuple(int(c) for c in cycles)
    tableaux = _load_tableaux(ctx)
    essreg = _filter_cycles(
        tableaux.get("psdrfDispTot_EssReg", pd.DataFrame()), cycles
    )
    ess_cl = _pick_tableau_or_rebuild(
        ctx,
        tableaux,
        "psdrfDispTot_EssRegClasse",
        _essreg_classe_from_brutes,
        cycles,
        section="BV",
    )
    tot_cl = _pick_tableau_or_rebuild(
        ctx,
        tableaux,
        "psdrfDispTot_Classe",
        lambda c: _classe_from_brutes(c, "tot"),
        cycles,
        section="BV",
    )
    return essreg, ess_cl, tot_cl


def _bm_tbm_src(ctx: CarnetContext) -> pd.DataFrame:
    """Table tBM (bois mort) pour le dispositif."""
    from python.script.agreg_core import prepare_population_tables

    brutes = ctx.tables_brutes
    if not isinstance(brutes, dict) or not brutes:
        return pd.DataFrame()
    pop = prepare_population_tables(brutes, ctx.last_cycle)
    src = pop.get("tBM", pd.DataFrame())
    if src.empty:
        return pd.DataFrame()
    return src[src["NumDisp"] == ctx.num_disp].copy()


def _bm_classe_from_brutes(ctx: CarnetContext) -> pd.DataFrame:
    from python.script.agreg_core import agreg01

    src = _bm_tbm_src(ctx)
    if src.empty or "Classe" not in src.columns:
        return pd.DataFrame()
    plac_df = agreg01(
        src, ["VhaBMT"], ["NumDisp", "NumPlac", "Cycle", "Classe"]
    )
    out = _aggregate_placette_to_disp(
        plac_df, _placettes_disp(ctx), value_cols=("VhaBMT",)
    )
    if not out.empty:
        out.insert(0, "NumDisp", ctx.num_disp)
    return out


def _bm_essreg_classe_from_brutes(ctx: CarnetContext) -> pd.DataFrame:
    from python.script.agreg_core import agreg01

    src = _bm_tbm_src(ctx)
    if src.empty or "EssReg" not in src.columns or "Classe" not in src.columns:
        return pd.DataFrame()
    plac_df = agreg01(
        src,
        ["VhaBMT"],
        ["NumDisp", "NumPlac", "Cycle", "EssReg", "Classe"],
    )
    if plac_df.empty:
        return pd.DataFrame()
    plac_df["Classe"] = pd.to_numeric(plac_df["Classe"], errors="coerce")
    plac_df = plac_df.dropna(subset=["Classe", "EssReg"])
    out = (
        plac_df.groupby(["Cycle", "EssReg", "Classe"], as_index=False)["VhaBMT"]
        .sum()
    )
    if not out.empty:
        out.insert(0, "NumDisp", ctx.num_disp)
    return out


def _bm_essreg_from_brutes(ctx: CarnetContext) -> pd.DataFrame:
    from python.script.agreg_core import agreg01

    src = _bm_tbm_src(ctx)
    if src.empty or "EssReg" not in src.columns:
        return pd.DataFrame()
    plac_df = agreg01(
        src, ["VhaBMT"], ["NumDisp", "NumPlac", "Cycle", "EssReg"]
    )
    pt = _placettes_disp(ctx)
    if plac_df.empty or pt.empty:
        return pd.DataFrame()
    df = plac_df.merge(
        pt[["NumDisp", "NumPlac", "Cycle", "PoidsPlacette"]].drop_duplicates(),
        on=["NumDisp", "NumPlac", "Cycle"],
        how="left",
    )
    rows: list[dict[str, object]] = []
    for (cyc, ess), g in df.groupby(["Cycle", "EssReg"], dropna=False):
        w = pd.to_numeric(g["PoidsPlacette"], errors="coerce")
        y = pd.to_numeric(g["VhaBMT"], errors="coerce")
        moy, er, ic_inf, ic_sup, n_plac = _weighted_var_stats(y, w)
        rows.append(
            {
                "Cycle": int(cyc),
                "EssReg": str(ess),
                "VhaBMT": moy,
                "Er_VhaBMT": er,
                "IC95_inf_VhaBMT": ic_inf,
                "IC95_sup_VhaBMT": ic_sup,
                "NbrePlacettes": n_plac,
            }
        )
    out = pd.DataFrame(rows)
    if not out.empty:
        out.insert(0, "NumDisp", ctx.num_disp)
    return out


def _bm_disp_from_brutes(ctx: CarnetContext) -> pd.DataFrame:
    """Reconstruit psdrfDispBM_ (volumes par type) depuis tBM."""
    from python.script.agreg_core import agreg01

    src = _bm_tbm_src(ctx)
    if src.empty or "Type" not in src.columns:
        return pd.DataFrame()
    plac_df = agreg01(src, ["VhaBMT"], ["NumDisp", "NumPlac", "Cycle", "Type"])
    if plac_df.empty:
        return pd.DataFrame()
    idx_keys = [k for k in ("NumDisp", "NumPlac", "Cycle") if k in plac_df.columns]
    wide = plac_df.pivot(index=idx_keys, columns="Type", values="VhaBMT").reset_index()
    for col in ("BMSinf", "BMSsup", "BMPinf", "BMPsup"):
        if col not in wide.columns:
            wide[col] = 0.0
        else:
            wide[col] = pd.to_numeric(wide[col], errors="coerce").fillna(0.0)
    wide["VhaBMT"] = (
        wide["BMSinf"] + wide["BMSsup"] + wide["BMPinf"] + wide["BMPsup"]
    )
    out = _aggregate_placette_to_disp_cycle(
        wide,
        _placettes_disp(ctx),
        value_cols=("BMPinf", "BMPsup", "BMSinf", "BMSsup", "VhaBMT"),
    )
    if not out.empty:
        out.insert(0, "NumDisp", ctx.num_disp)
    return out


def resolve_evol_bm_summary(
    ctx: CarnetContext,
    cycles: Iterable[int],
) -> pd.DataFrame:
    """psdrfDispBM_ pour le tableau d'évolution bois mort."""
    tableaux = _load_tableaux(ctx)
    return _pick_tableau_or_rebuild(
        ctx,
        tableaux,
        "psdrfDispBM_",
        _bm_disp_from_brutes,
        cycles,
        section="BM",
    )


def resolve_evol_bm_data(
    ctx: CarnetContext,
    cycles: Iterable[int],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """psdrfDispBM_Classe, EssReg, EssReg×Classe (repli tables_brutes)."""
    cycles = tuple(int(c) for c in cycles)
    tableaux = _load_tableaux(ctx)
    bm_cl = _pick_tableau_or_rebuild(
        ctx, tableaux, "psdrfDispBM_Classe", _bm_classe_from_brutes, cycles, section="BM"
    )
    bm_ess = _pick_tableau_or_rebuild(
        ctx, tableaux, "psdrfDispBM_EssReg", _bm_essreg_from_brutes, cycles, section="BM"
    )
    bm_ess_cl = _pick_tableau_or_rebuild(
        ctx,
        tableaux,
        "psdrfDispBM_EssRegClasse",
        _bm_essreg_classe_from_brutes,
        cycles,
        section="BM",
    )
    return bm_cl, bm_ess, bm_ess_cl

_FLUX_OPTIONAL_TABLES = ("BMP", "Perches", "Taillis", "BMSsup30")


def _brute_table_evol(ctx: CarnetContext, name: str) -> pd.DataFrame:
    brutes = ctx.tables_brutes if isinstance(ctx.tables_brutes, dict) else {}
    df = brutes.get(name)
    if not isinstance(df, pd.DataFrame) or df.empty:
        df = ctx.donnees.get(name)
    if not isinstance(df, pd.DataFrame) or df.empty:
        return pd.DataFrame()
    return df[df["NumDisp"] == ctx.num_disp].copy()


def resolve_evol_flux_inventory(
    ctx: CarnetContext,
    c_prev: int,
    c_last: int,
) -> tuple[dict[str, pd.DataFrame], dict[str, list[str]]]:
    """
    Inventaire Flux pour une paire de cycles.

    Obligatoire : Placettes, Arbres.
    Optionnel : BMP, Perches, Taillis, BMSsup30 (absence → cadre vide + avertissement).
    """
    cycles = (int(c_prev), int(c_last))
    report: dict[str, list[str]] = {"missing_required": [], "missing_optional": []}

    plac = _placettes_disp(ctx)
    plac = plac[plac["Cycle"].astype(int).isin(cycles)].copy()
    if plac.empty:
        report["missing_required"].append("Placettes")
        return {}, report

    arbres = _brute_table_evol(ctx, "Arbres")
    if arbres.empty:
        report["missing_required"].append("Arbres")
        return {}, report
    arbres = arbres[arbres["Cycle"].astype(int).isin(cycles)].copy()
    inv_cols = list(arbres.columns)

    tables: dict[str, pd.DataFrame] = {"Placettes": plac, "Arbres": arbres}
    for key in _FLUX_OPTIONAL_TABLES:
        df = _brute_table_evol(ctx, key)
        if df.empty:
            _warn_evol_fallback(
                "Flux",
                key,
                "table brute absente — section partielle (valeurs nulles).",
            )
            report["missing_optional"].append(key)
            tables[key] = pd.DataFrame(columns=inv_cols)
            continue
        filtered = df[df["Cycle"].astype(int).isin(cycles)].copy()
        if filtered.empty:
            _warn_evol_fallback(
                "Flux",
                key,
                f"aucune donnée pour les cycles {cycles} — section partielle.",
            )
            report["missing_optional"].append(key)
            tables[key] = pd.DataFrame(columns=inv_cols)
        else:
            tables[key] = filtered
    return tables, report


def _essreg_disp_from_brutes(ctx: CarnetContext) -> pd.Data.DataFrame:
    """psdrfDispTot_EssReg avec métriques dispositif (repli tables brutes)."""
    from python.script.agreg_core import agreg01, prepare_population_tables

    brutes = ctx.tables_brutes
    if not isinstance(brutes, dict) or not brutes:
        return pd.DataFrame()
    pop = prepare_population_tables(brutes, ctx.last_cycle)
    src = pop.get("tTot", pd.DataFrame())
    if src.empty or "EssReg" not in src.columns:
        return pd.DataFrame()
    src = src[src["NumDisp"] == ctx.num_disp].copy()
    metrics = tuple(
        c
        for c in ("Nha", "Gha", "Vha", "AcctGper", "AcctVper")
        if c in src.columns
    )
    if not metrics:
        return pd.DataFrame()
    plac_df = agreg01(src, metrics, ["NumDisp", "NumPlac", "Cycle", "EssReg"])
    pt = _placettes_disp(ctx)
    if plac_df.empty or pt.empty:
        return pd.DataFrame()
    df = plac_df.merge(
        pt[["NumDisp", "NumPlac", "Cycle", "PoidsPlacette"]].drop_duplicates(),
        on=["NumDisp", "NumPlac", "Cycle"],
        how="left",
    )
    rows: list[dict[str, object]] = []
    for (cyc, ess), g in df.groupby(["Cycle", "EssReg"], dropna=False):
        w = pd.to_numeric(g["PoidsPlacette"], errors="coerce")
        row: dict[str, object] = {
            "Cycle": int(cyc),
            "EssReg": str(ess),
            "NbrePlacettes": int(g["NumPlac"].nunique()),
        }
        for var in metrics:
            y = pd.to_numeric(g[var], errors="coerce")
            moy, er, ic_inf, ic_sup, _ = _weighted_var_stats(y, w)
            row[var] = moy
            row[f"Er_{var}"] = er
            row[f"IC95_inf_{var}"] = ic_inf
            row[f"IC95_sup_{var}"] = ic_sup
        rows.append(row)
    out = pd.DataFrame(rows)
    if not out.empty:
        out.insert(0, "NumDisp", ctx.num_disp)
    return out


def prepare_essreg_evol_sources(
    ctx: CarnetContext,
    tableaux: dict,
    cycles: Iterable[int],
) -> list[tuple[str, pd.DataFrame]]:
    """Sources dendrométriques par groupe d'essence (tableau type Structure)."""
    cycles = tuple(int(c) for c in cycles)
    ess = _pick_tableau_or_rebuild(
        ctx,
        tableaux,
        "psdrfDispTot_EssReg",
        _essreg_disp_from_brutes,
        cycles,
        section="BV",
    )
    if ess.empty or "EssReg" not in ess.columns:
        return []
    sources: list[tuple[str, pd.DataFrame]] = []
    for reg in sorted(ess["EssReg"].astype(str).unique()):
        sub = ess[ess["EssReg"].astype(str) == reg].copy()
        if sub.empty:
            continue
        sources.append((reg, sub.assign(Essence=reg)))
    return sources


def prepare_bv_evol_sources(
    ctx: CarnetContext, tableaux: dict, cycles: Iterable[int]
) -> list[tuple[str, pd.DataFrame]]:
    """Sources dendrométriques BV pour le tableau d'évolution."""
    cycles = tuple(int(c) for c in cycles)
    sources: list[tuple[str, pd.DataFrame]] = []

    fp_cat = _filter_cycles(tableaux.get("psdrfDispFpied_Cat", pd.DataFrame()), cycles)
    if not fp_cat.empty and "Cat" in fp_cat.columns:
        per = fp_cat[fp_cat["Cat"] == "PER"].copy()
        if not per.empty:
            per = per.assign(Population="Perches de franc-pied")
            sources.append(("Perches de franc-pied", per))

    den = _pick_tableau_or_rebuild(
        ctx,
        tableaux,
        "psdrfDispDen_",
        lambda c: _disp_pop_from_brutes(c, "den"),
        cycles,
        section="BV",
    )
    if not den.empty:
        den = den.assign(Population="Précomptables de franc-pied")
        sources.append(("Précomptables de franc-pied", den))

    if _has_taillis(ctx, cycles):
        tai = _pick_tableau_or_rebuild(
            ctx,
            tableaux,
            "psdrfDispTaillis_",
            lambda c: _disp_pop_from_brutes(c, "taillis"),
            cycles,
            section="BV",
        )
        if not tai.empty:
            tai = tai.assign(Population="Taillis")
            sources.append(("Taillis", tai))

    tot = _filter_cycles(tableaux.get("psdrfDispTot_", pd.DataFrame()), cycles)
    if not tot.empty:
        tot = tot.assign(Population="Total")
        sources.append(("Total", tot))

    return sources


def prepare_structure_evol_sources(
    tableaux: dict, cycles: Iterable[int]
) -> list[tuple[str, pd.DataFrame]]:
    cycles = tuple(int(c) for c in cycles)
    tot_cat = _filter_cycles(tableaux.get("psdrfDispTot_Cat", pd.DataFrame()), cycles)
    sources: list[tuple[str, pd.DataFrame]] = []
    if tot_cat.empty or "Cat" not in tot_cat.columns:
        return sources
    for cat in CAT_ORDER:
        sub = tot_cat[tot_cat["Cat"].astype(str) == cat].copy()
        if not sub.empty:
            sources.append((cat, sub.assign(Population=cat)))
    tot = _filter_cycles(tableaux.get("psdrfDispTot_", pd.DataFrame()), cycles)
    if not tot.empty:
        sources.append(("Total", tot.assign(Population="Total", Cat="Total")))
    return sources
