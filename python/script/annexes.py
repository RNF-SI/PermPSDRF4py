"""

Utilitaires partagés — miroir de annexes.R (combinaisons, noms de tables).

"""



from __future__ import annotations



import unicodedata



import numpy as np

import pandas as pd



POP_TOKENS = [

    ("BMP", "BMP"),

    ("BMS", "BMS"),

    ("BM", "BM"),

    ("Tot", "Tot"),

    ("Fpied", "Fpied"),

    ("Per", "Per"),

    ("Taillis", "Taillis"),

    ("Den", "Den"),

    ("PFutaie", "PFutaie"),

    ("Exploit", "Exploit"),

    ("Codes", "Codes"),

    ("Rege", "Rege"),

]





def create_null(names: list[str]) -> None:

    """Équivalent léger de create_null() en R."""

    del names





def clean_names(string: str) -> str:

    """Miroir de clean_names() — noms de tables TabPla."""

    s = str(string)

    for old, new in [

        (" ", "_"),

        ("'", ""),

        (",", "_"),

        ("ê", "e"),

        ("â", "a"),

        ("é", "e"),

        ("è", "e"),

        ("û", "u"),

        ("î", "i"),

        ("ô", "o"),

    ]:

        s = s.replace(old, new)

    s = unicodedata.normalize("NFKD", s)

    return "".join(c for c in s if not unicodedata.combining(c))





def _detect_population(var: str) -> str | float:

    for token, label in POP_TOKENS:

        if token in var:

            return label

    return np.nan





def _detect_var(var: str, checks: list[tuple[str, str]]) -> str | float:

    """Chaîne ifelse R : le dernier motif présent l’emporte."""

    value = np.nan

    for token, label in checks:

        if token in var:

            value = label

    return value





def build_combination_table(vecteur: list[str] | None = None) -> pd.DataFrame:

    """

    Une ligne par nom de table psdrfPla* — format carnet (annexes.R, psdrf_EditCarnet).

    Colonnes : data, Var1..Var8 (comme en R, pas expand.grid).

    """

    cols = ["data"] + [f"Var{i}" for i in range(1, 9)]

    if not vecteur:

        return pd.DataFrame(columns=cols)



    rows = []

    for var in vecteur:

        v = str(var)

        rows.append(

            {

                "data": _detect_population(v),

                "Var1": _detect_var(

                    v,

                    [("Essence", "Essence"), ("EssReg", "EssReg"), ("EssRegPar", "EssRegPar")],

                ),

                "Var2": _detect_var(v, [("Classe", "Classe"), ("Cat", "Cat")]),

                "Var3": _detect_var(v, [("CodeEcolo", "CodeEcolo")]),

                "Var4": _detect_var(v, [("CodeSanit", "CodeSanit")]),

                "Var5": _detect_var(v, [("Coupe", "Coupe")]),

                "Var6": _detect_var(v, [("StadeD", "StadeD")]),

                "Var7": _detect_var(v, [("StadeE", "StadeE")]),

                "Var8": _detect_var(v, [("Type", "Type")]),

            }

        )

    out = pd.DataFrame(rows)

    return out.dropna(subset=["data"]).drop_duplicates().reset_index(drop=True)





def results_by_plot_from_table_names(table_names: list[str]) -> pd.DataFrame:

    """Entrée psdrf_AgregArbres quand la liste vient du carnet / référence R."""

    return build_combination_table(table_names)





def expand_results_by_plot(combination_table: pd.DataFrame) -> pd.DataFrame:

    """

    Produit toutes les combinaisons d'attributs par population (expand.grid — UI Shiny).

    Colonnes : data, s, t, u, v, w, x, y, z.

    """

    if combination_table.empty or "attribute" not in combination_table.columns:

        return pd.DataFrame()



    dim_names = ["s", "t", "u", "v", "w", "x", "y", "z"]

    parts = []

    for pop in combination_table["data"].dropna().unique():

        attrs = combination_table.loc[

            combination_table["data"] == pop, "attribute"

        ].dropna().unique().tolist()

        s = t = u = v = w = x = y = z = list(attrs)

        s = [np.nan] + [a for a in s if a in ("Essence", "EssReg", "EssRegPar")]

        t = [np.nan] + [a for a in t if a in ("Cat", "Classe")]

        u = [np.nan] + [a for a in u if a in ("CodeEcolo",)]

        v = [np.nan] + [a for a in v if a in ("CodeSanit",)]

        w = [np.nan] + [a for a in w if a in ("Coupe",)]

        x = [np.nan] + [a for a in x if a in ("StadeD",)]

        y = [np.nan] + [a for a in y if a in ("StadeE",)]

        z = [np.nan] + [a for a in z if a in ("Type",)]

        idx = pd.MultiIndex.from_product(

            [s, t, u, v, w, x, y, z], names=dim_names

        )

        grid = idx.to_frame(index=False)

        grid.insert(0, "data", pop)

        parts.append(grid)

    if not parts:

        return pd.DataFrame()

    return pd.concat(parts, ignore_index=True)





def combination_table_long(vecteur: list[str]) -> pd.DataFrame:

    """Format long data + attribute (pour expand.grid Shiny uniquement)."""

    rows = []

    ct = build_combination_table(vecteur)

    for _, row in ct.iterrows():

        for i in range(1, 9):

            v = row.get(f"Var{i}")

            if pd.notna(v):

                rows.append({"data": row["data"], "attribute": v})

    return pd.DataFrame(rows).drop_duplicates().reset_index(drop=True)





DEFAULT_TABLE_VARS = [

    "psdrfPlaTot_",

    "psdrfPlaTot_Cat",

    "psdrfPlaTot_Essence",

    "psdrfPlaTot_EssReg",

    "psdrfPlaFpied_Cat",

    "psdrfPlaFpied_Essence",

    "psdrfPlaBM_",

    "psdrfPlaBM_Essence",

    "psdrfPlaRege_Essence",

]





def default_results_by_plot() -> pd.DataFrame:

    return results_by_plot_from_table_names(DEFAULT_TABLE_VARS)


