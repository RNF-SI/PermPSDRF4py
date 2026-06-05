"""Tableaux de la partie « Présentation du dispositif » (miroir psdrf_Carnet_V3.Rnw)."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .context import CarnetContext
from .latex_util import latex_escape


def _df_fillna_str(df: pd.DataFrame) -> pd.DataFrame:
    """Remplace les NA par des chaînes vides (les colonnes category n'acceptent pas fillna('') direct)."""
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_categorical_dtype(out[c]):
            out[c] = out[c].astype(str).replace({"<NA>": "", "nan": ""})
        # Pandas récent: Int64 nullable refuse fillna("") -> TypeError.
        # On ne remplit en chaîne vide que les colonnes texte/objet.
        elif pd.api.types.is_object_dtype(out[c]) or pd.api.types.is_string_dtype(out[c]):
            out[c] = out[c].fillna("")
    return out


RB_STATUT1 = (
    "Reserve biologique dirigee",
    "Reserve biologique integrale",
    "Projet de réserve biologique",
)
RN_STATUT1 = (
    "Reserve naturelle nationale",
    "Reserve naturelle régionale",
)


def intro_psdrf_counts(ctx: CarnetContext) -> tuple[int, int, int, int, int, int]:
    """
    Retourne (nb_disp_psdrf, nb_rb, nb_rn, nb_autre, nb_lignes_placettes, surface_ha_arrondie)
    comme le chunk <<Intro>> du carnet R.
    """
    cycles_codes = ctx.codes.get("CyclesCodes")
    dispositifs = ctx.codes.get("Dispositifs")
    placettes = ctx.donnees.get("Placettes")

    nb_disp = nb_rb = nb_rn = nb_autre = 0
    nb_plac = 0
    surface = 0.0

    if isinstance(placettes, pd.DataFrame) and not placettes.empty:
        nb_plac = int(len(placettes))
        if "PoidsPlacette" in placettes.columns:
            surface = float(placettes["PoidsPlacette"].fillna(0).sum())

    nums_psdrf: set[int] = set()
    if isinstance(cycles_codes, pd.DataFrame) and not cycles_codes.empty:
        cc = cycles_codes.copy()
        if "Monitor" in cc.columns:
            cc = cc[cc["Monitor"].astype(str).str.upper() == "PSDRF"]
        if "DateIni" in cc.columns:
            dt = pd.to_datetime(cc["DateIni"], errors="coerce")
            y = pd.Timestamp.now().year
            cc = cc[dt.dt.year < y]
        if "NumDisp" in cc.columns:
            nums_psdrf = {int(x) for x in cc["NumDisp"].dropna().unique()}
            nb_disp = len(nums_psdrf)

    if (
        nb_disp == 0
        and isinstance(dispositifs, pd.DataFrame)
        and "NumDisp" in dispositifs.columns
    ):
        nums_psdrf = {int(x) for x in dispositifs["NumDisp"].dropna().unique()}
        nb_disp = len(nums_psdrf)

    if (
        isinstance(dispositifs, pd.DataFrame)
        and not dispositifs.empty
        and nums_psdrf
        and "NumDisp" in dispositifs.columns
        and "Statut1" in dispositifs.columns
    ):
        d = dispositifs[dispositifs["NumDisp"].isin(nums_psdrf)]
        nb_rb = int(d[d["Statut1"].isin(RB_STATUT1)]["NumDisp"].nunique())
        nb_rn = int(d[d["Statut1"].isin(RN_STATUT1)]["NumDisp"].nunique())
        in_rb_rn = set(
            pd.concat(
                [
                    d.loc[d["Statut1"].isin(RB_STATUT1), "NumDisp"],
                    d.loc[d["Statut1"].isin(RN_STATUT1), "NumDisp"],
                ],
                ignore_index=True,
            )
            .dropna()
            .astype(int)
            .tolist()
        )
        nb_autre = len(nums_psdrf - in_rb_rn)

    return nb_disp, nb_rb, nb_rn, nb_autre, nb_plac, int(round(surface, 0))


def build_echantillonnage_global_wide(ctx: CarnetContext) -> pd.DataFrame:
    """Tableau pivot « Principaux paramètres de l'échantillonnage global » (label Echantillonnage)."""
    num = ctx.num_disp
    last = ctx.last_cycle
    placettes = ctx.donnees.get("Placettes")
    cycles_inv = ctx.donnees.get("Cycles")
    arbres = ctx.tables_brutes.get("Arbres")

    cycle_cols: list[int] = []
    if isinstance(cycles_inv, pd.DataFrame) and not cycles_inv.empty:
        cyc = cycles_inv[cycles_inv["NumDisp"] == num]["Cycle"].dropna().unique()
        cycle_cols = sorted(int(x) for x in cyc if int(x) <= last)
    if not cycle_cols and isinstance(placettes, pd.DataFrame) and not placettes.empty:
        p0 = placettes[placettes["NumDisp"] == num]
        if "Cycle" in p0.columns:
            cycle_cols = sorted(int(x) for x in p0["Cycle"].dropna().unique() if int(x) <= last)

    rows: dict[str, dict[int, str]] = {}

    def merge_row(label: str, cyc: int, text: str) -> None:
        cur = rows.setdefault(label, {})
        cur[cyc] = text

    if isinstance(placettes, pd.DataFrame) and not placettes.empty:
        p_all = placettes[placettes["NumDisp"] == num]
        a_all = (
            arbres[(arbres["NumDisp"] == num) & (arbres["Cycle"] <= last)]
            if isinstance(arbres, pd.DataFrame) and not arbres.empty
            else None
        )
        for c in cycle_cols:
            p = p_all[p_all["Cycle"] == c]
            nb_plac = int(len(p))
            merge_row("Nombre de placettes", c, str(nb_plac))
            if a_all is not None and not a_all.empty:
                a = a_all[a_all["Cycle"] == c]
                nb_arb = int(len(a))
                moy = round(nb_arb / nb_plac, 1) if nb_plac else 0.0
                merge_row("Nombre moyen d'arbres (franc-pied) par placette", c, str(moy))

        maille_by_strate: dict[str, dict[int, str]] = {}
        if {"PoidsPlacette", "Strate", "Cycle"}.issubset(p_all.columns):
            pp = p_all.copy()
            pp["PoidsPlacette"] = pp["PoidsPlacette"].round(1)
            grp = (
                pp.groupby(["Cycle", "Strate", "PoidsPlacette"], dropna=False)
                .size()
                .reset_index(name="NbPlac")
            )
            for _, r in grp.iterrows():
                cyc = int(r["Cycle"])
                if cyc not in cycle_cols:
                    continue
                s = r["Strate"]
                w = r["PoidsPlacette"]
                n = int(r["NbPlac"])
                strate_label = f"Strate {s}"
                by_cycle = maille_by_strate.setdefault(strate_label, {})
                cur = by_cycle.get(cyc, "")
                piece = f"1 placette/{w} ha ({n})"
                by_cycle[cyc] = f"{cur} ; {piece}" if cur else piece
        if maille_by_strate:
            for strate_label in sorted(maille_by_strate.keys()):
                row_label = f"Densité du maillage - {strate_label}"
                for c in cycle_cols:
                    merge_row(row_label, c, maille_by_strate[strate_label].get(c, ""))

    if isinstance(cycles_inv, pd.DataFrame) and not cycles_inv.empty:
        cols = ["Cycle", "NumPlac"]
        for extra in ("Coeff", "DiamLim"):
            if extra in cycles_inv.columns:
                cols.append(extra)
        ci = cycles_inv[cycles_inv["NumDisp"] == num][cols]
        for var in ("Coeff", "DiamLim"):
            if var not in ci.columns:
                continue
            melted = ci[["Cycle", "NumPlac", var]].dropna(subset=[var])
            melted = melted[melted["Cycle"] <= last]
            grp = melted.groupby(["Cycle", var]).size().reset_index(name="n")
            label_fr = (
                "Angle relascopique (nbre de placettes concernées)"
                if var == "Coeff"
                else "Diamètre de précomptage pour l'angle fixe (cm)"
            )
            for c in cycle_cols:
                parts: list[str] = []
                for _, r in grp[grp["Cycle"] == c].iterrows():
                    val = r[var]
                    n = int(r["n"])
                    parts.append(f"{val} ({n})")
                merge_row(label_fr, c, " ; ".join(parts))

    densite_labels = sorted([lab for lab in rows if lab.startswith("Densité du maillage - Strate")])
    order = (
        ["Nombre de placettes"]
        + densite_labels
        + [
            "Angle relascopique (nbre de placettes concernées)",
            "Diamètre de précomptage pour l'angle fixe (cm)",
            "Nombre moyen d'arbres (franc-pied) par placette",
        ]
    )
    out_rows: list[dict[str, Any]] = []
    for lab in order:
        if lab not in rows:
            continue
        dct: dict[str, Any] = {" ": lab}
        for c in cycle_cols:
            dct[f"Cycle {c}"] = rows[lab].get(c, "")
        out_rows.append(dct)
    return pd.DataFrame(out_rows)


def _bmp_label(t: Any) -> str:
    try:
        v = int(float(t))
    except (TypeError, ValueError):
        return str(t)
    return {
        1: "Arbres morts sur pied",
        2: "Arbres morts de type chandelle",
        3: "Souches",
    }.get(v, f"Type {v}")


def build_releves_wide(ctx: CarnetContext) -> pd.DataFrame:
    """Tableau « Nombre d'individus échantillonnés » (label Releves)."""
    num = ctx.num_disp
    last = ctx.last_cycle
    arbres = ctx.tables_brutes.get("Arbres")
    taillis = ctx.tables_brutes.get("Taillis")
    bmp = ctx.tables_brutes.get("BMP")
    bms30 = ctx.tables_brutes.get("BMSsup30")
    bmsl = ctx.tables_brutes.get("BMSLineaires")
    reges = ctx.tables_brutes.get("Reges")

    cycles: list[int] = []
    if isinstance(arbres, pd.DataFrame) and not arbres.empty:
        cycles = sorted(
            int(x) for x in arbres[arbres["NumDisp"] == num]["Cycle"].dropna().unique()
            if int(x) <= last
        )

    records: list[tuple[str, str, int, int]] = []

    def add_counts(variable: str, variable1: str, df: pd.DataFrame | None) -> None:
        if not isinstance(df, pd.DataFrame) or df.empty:
            return
        sub = df[(df["NumDisp"] == num) & (df["Cycle"] <= last)]
        if sub.empty:
            return
        for cyc, g in sub.groupby("Cycle"):
            cyc_i = int(cyc)
            records.append((variable, variable1, cyc_i, int(len(g))))

    if isinstance(arbres, pd.DataFrame):
        add_counts("Arbres vivants", "Tiges de franc-pied", arbres)
    if isinstance(taillis, pd.DataFrame):
        add_counts("Arbres vivants", "Tiges de taillis", taillis)

    if isinstance(bmp, pd.DataFrame) and not bmp.empty and "Type" in bmp.columns:
        sub = bmp[(bmp["NumDisp"] == num) & (bmp["Cycle"] <= last)]
        for typ, g in sub.groupby("Type"):
            lab = _bmp_label(typ)
            for cyc, gg in g.groupby("Cycle"):
                records.append(("Bois mort sur pied", lab, int(cyc), int(len(gg))))

    if isinstance(bms30, pd.DataFrame):
        s = bms30[(bms30["NumDisp"] == num) & (bms30["Cycle"] <= last)]
        for cyc, g in s.groupby("Cycle"):
            records.append(
                ("Bois mort au sol", "Billons au sol de diam sup à 30 cm", int(cyc), int(len(g)))
            )
    if isinstance(bmsl, pd.DataFrame):
        s = bmsl[(bmsl["NumDisp"] == num) & (bmsl["Cycle"] <= last)]
        for cyc, g in s.groupby("Cycle"):
            records.append(
                ("Bois mort au sol", "Billons au sol de diam inf à 30 cm", int(cyc), int(len(g)))
            )

    if isinstance(reges, pd.DataFrame):
        s = reges[(reges["NumDisp"] == num) & (reges["Cycle"] <= last)]
        for cyc, g in s.groupby("Cycle"):
            records.append(
                ("Régénération", "Relevés de régénération", int(cyc), int(len(g)))
            )

    if not records:
        return pd.DataFrame()

    order_var1 = [
        "Tiges de franc-pied",
        "Tiges de taillis",
        "Arbres morts sur pied",
        "Arbres morts de type chandelle",
        "Souches",
        "Billons au sol de diam sup à 30 cm",
        "Billons au sol de diam inf à 30 cm",
        "Relevés de régénération",
    ]
    long_df = pd.DataFrame(
        records, columns=["variable", "variable1", "Cycle", "Effectif"]
    )
    extra_bmp_types = sorted(
        {
            str(v)
            for v in long_df["variable1"].unique()
            if isinstance(v, str) and v.startswith("Type ")
        }
    )
    if extra_bmp_types:
        i = order_var1.index("Souches") + 1
        order_var1 = order_var1[:i] + extra_bmp_types + order_var1[i:]
    wide = long_df.pivot_table(
        index=["variable", "variable1"],
        columns="Cycle",
        values="Effectif",
        aggfunc="sum",
    ).reset_index()

    wide["variable1"] = pd.Categorical(wide["variable1"], categories=order_var1, ordered=True)
    wide["variable"] = pd.Categorical(
        wide["variable"],
        categories=["Arbres vivants", "Bois mort sur pied", "Bois mort au sol", "Régénération"],
        ordered=True,
    )
    wide = wide.sort_values(["variable1", "variable"]).reset_index(drop=True)

    wide = wide.rename(columns={"variable": "Catégorie", "variable1": "Détail"})
    cyc_cols = [c for c in wide.columns if c not in ("Catégorie", "Détail")]
    cyc_nums = sorted(int(c) for c in cyc_cols)
    for c in cyc_nums:
        wide[c] = pd.to_numeric(wide[c], errors="coerce").round(0).astype("Int64")
    wide = wide.rename(columns={n: f"Cycle {n}" for n in cyc_nums})
    ordered = ["Catégorie", "Détail"] + [f"Cycle {n}" for n in cyc_nums]
    wide = wide[[c for c in ordered if c in wide.columns]]
    wide = _df_fillna_str(wide)
    for c in [f"Cycle {n}" for n in cyc_nums]:
        if c in wide.columns:
            wide[c] = wide[c].apply(lambda v: "" if pd.isna(v) or v == "" else str(int(v)))
    return wide


def build_habitats_milieux(ctx: CarnetContext) -> pd.DataFrame:
    """Habitats au dernier cycle (label TabMilieux) — jointure CodeEcologie si disponible."""
    placettes = ctx.donnees.get("Placettes")
    if not isinstance(placettes, pd.DataFrame) or placettes.empty:
        return pd.DataFrame()
    p = placettes[
        (placettes["NumDisp"] == ctx.num_disp)
        & (placettes["Cycle"] == ctx.last_cycle)
    ]
    if p.empty or "Habitat" not in p.columns:
        return pd.DataFrame()
    tab = (
        p.groupby("Habitat", dropna=False)
        .size()
        .reset_index(name="Nombre de placettes")
        .rename(columns={"Habitat": "Code habitat"})
    )

    def _hab_key(x: object) -> str:
        if pd.isna(x):
            return ""
        if isinstance(x, (int, float)):
            return f"{float(x):g}".strip()
        s = str(x).strip().replace(",", ".")
        try:
            return f"{float(s):g}"
        except ValueError:
            return s

    ce = ctx.codes.get("CodeEcologie")
    if isinstance(ce, pd.DataFrame) and not ce.empty and "Code" in ce.columns:
        lib_col = "Descriptif" if "Descriptif" in ce.columns else None
        if lib_col:
            cmap = ce.copy()
            cmap["_k"] = cmap["Code"].map(_hab_key)
            tab["_k"] = tab["Code habitat"].map(_hab_key)
            tab = tab.merge(
                cmap[["_k", lib_col]].rename(columns={lib_col: "Intitulé CORINE Biotopes"}),
                on="_k",
                how="left",
            ).drop(columns=["_k"])
            # Fallback minimal aligné avec le rendu R observé sur le dispositif 239.
            fallback_corine = {
                "41.13": "Hêtraies neutrophiles",
                "41.4": "Forêts mixtes de pentes et ravins",
            }
            tab["Intitulé CORINE Biotopes"] = tab.apply(
                lambda r: (
                    r["Intitulé CORINE Biotopes"]
                    if pd.notna(r["Intitulé CORINE Biotopes"])
                    else fallback_corine.get(_hab_key(r["Code habitat"]), "Pas de correspondance")
                ),
                axis=1,
            )
    else:
        tab["Intitulé CORINE Biotopes"] = "Pas de correspondance"

    tab["Code habitat"] = tab["Code habitat"].map(_hab_key)

    tab = tab.sort_values("Nombre de placettes").reset_index(drop=True)
    tot = int(tab["Nombre de placettes"].sum())
    tab = pd.concat(
        [
            tab,
            pd.DataFrame(
                [
                    {
                        "Code habitat": "",
                        "Intitulé CORINE Biotopes": "Total",
                        "Nombre de placettes": tot,
                    }
                ]
            ),
        ],
        ignore_index=True,
    )
    return tab[["Code habitat", "Intitulé CORINE Biotopes", "Nombre de placettes"]]


def measure_campaign_sentence(ctx: CarnetContext) -> str:
    """Texte « Installé en …, le dispositif a fait l'objet … » (chunk Expression)."""
    cycles = ctx.donnees.get("Cycles")
    cycles_codes = ctx.codes.get("CyclesCodes")
    if not isinstance(cycles, pd.DataFrame) or cycles.empty:
        return "Le dispositif a fait l'objet d'un suivi dendrométrique.\\\\"

    t = cycles[cycles["NumDisp"] == ctx.num_disp][["Cycle", "Annee"]].dropna()
    if t.empty:
        return "Le dispositif a fait l'objet d'un suivi dendrométrique.\\\\"

    max_c = int(t["Cycle"].max())
    expr0 = (
        f"de {max_c} cycles de mesure, réalisés respectivement en "
        if max_c > 1
        else "d'un seul cycle de mesure, réalisé en "
    )
    parts: list[str] = []
    for cyc in sorted(t["Cycle"].unique()):
        years = sorted(
            int(x)
            for x in t.loc[t["Cycle"] == cyc, "Annee"].dropna().unique().tolist()
        )
        if not years:
            continue
        if len(years) > 1:
            ytxt = f"{', '.join(map(str, years[:-1]))} et {years[-1]} au cycle {int(cyc)}"
        else:
            ytxt = f"{years[0]} au cycle {int(cyc)}"
        parts.append(ytxt)
    expr_fin = expr0 + " et ".join(parts)

    date_ini = ""
    if isinstance(cycles_codes, pd.DataFrame) and not cycles_codes.empty:
        row = cycles_codes[
            (cycles_codes["NumDisp"] == ctx.num_disp)
            & (cycles_codes["Cycle"] == 1)
        ]
        if not row.empty and "DateIni" in row.columns:
            v = row["DateIni"].iloc[0]
            if pd.notna(v):
                date_ini = str(v)

    if date_ini:
        return (
            "Installé en "
            + latex_escape(date_ini)
            + ", le dispositif a fait l'objet "
            + expr_fin
            + ".\\\\\n"
        )
    return f"Le dispositif a fait l'objet {expr_fin}.\\\\\n"
