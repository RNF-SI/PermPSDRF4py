"""Étape 0 : coquille LaTeX du carnet (page de garde, sommaire, introduction)."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
import importlib.util
from pathlib import Path

import pandas as pd

from python.script.psdrf_dispositif import get_disp_cycles
from python.script.io_paths import PROJECT_ROOT
from python.template.carnet.context import CarnetContext, carnet_output_basename, carnet_title_line
from .latex_util import includegraphics_if_exists, latex_escape
from .presentation_tables import (
    build_echantillonnage_global_wide,
    build_habitats_milieux,
    build_releves_wide,
    intro_psdrf_counts,
    measure_campaign_sentence,
)


_CHAPITRES = Path(__file__).resolve().parent / "chapitres"


def _load_bv_builder(_project: Path):
    module_path = _CHAPITRES / "psdrf_BV.py"
    if not module_path.is_file():
        raise FileNotFoundError(f"Script BV introuvable : {module_path}")
    spec = importlib.util.spec_from_file_location("template_psdrf_bv", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Impossible de charger le module BV : {module_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build_bv_chapter_tex"):
        raise AttributeError(
            f"Le module BV ne définit pas `build_bv_chapter_tex` : {module_path}"
        )
    return mod.build_bv_chapter_tex


def _load_bm_builder(_project: Path):
    module_path = _CHAPITRES / "psdrf_BM.py"
    if not module_path.is_file():
        raise FileNotFoundError(f"Script BM introuvable : {module_path}")
    spec = importlib.util.spec_from_file_location("template_psdrf_bm", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Impossible de charger le module BM : {module_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build_bm_chapter_tex"):
        raise AttributeError(
            f"Le module BM ne définit pas `build_bm_chapter_tex` : {module_path}"
        )
    return mod.build_bm_chapter_tex


def _load_rege_builder(_project: Path):
    module_path = _CHAPITRES / "psdrf_Rege.py"
    if not module_path.is_file():
        raise FileNotFoundError(f"Script Rege introuvable : {module_path}")
    spec = importlib.util.spec_from_file_location("template_psdrf_rege", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Impossible de charger le module Rege : {module_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build_rege_chapter_tex"):
        raise AttributeError(
            f"Le module Rege ne définit pas `build_rege_chapter_tex` : {module_path}"
        )
    return mod.build_rege_chapter_tex


def _load_conservation_builder(_project: Path):
    module_path = _CHAPITRES / "psdrf_Conservation.py"
    if not module_path.is_file():
        raise FileNotFoundError(f"Script Conservation introuvable : {module_path}")
    spec = importlib.util.spec_from_file_location(
        "template_psdrf_conservation", module_path
    )
    if spec is None or spec.loader is None:
        raise ImportError(
            f"Impossible de charger le module Conservation : {module_path}"
        )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build_conservation_chapter_tex"):
        raise AttributeError(
            "Le module Conservation ne définit pas "
            f"`build_conservation_chapter_tex` : {module_path}"
        )
    return mod.build_conservation_chapter_tex


def _load_ign_builder(_project: Path):
    module_path = _CHAPITRES / "psdrf_IGN.py"
    if not module_path.is_file():
        raise FileNotFoundError(f"Script IGN introuvable : {module_path}")
    spec = importlib.util.spec_from_file_location("template_psdrf_ign", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Impossible de charger le module IGN : {module_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build_ign_chapter_tex"):
        raise AttributeError(
            f"Le module IGN ne définit pas `build_ign_chapter_tex` : {module_path}"
        )
    return mod.build_ign_chapter_tex


def _load_annexes_builder(_project: Path):
    module_path = _CHAPITRES / "psdrf_Annexes.py"
    if not module_path.is_file():
        raise FileNotFoundError(f"Script Annexes introuvable : {module_path}")
    spec = importlib.util.spec_from_file_location(
        "template_psdrf_annexes", module_path
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Impossible de charger le module Annexes : {module_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build_annexes_tex"):
        raise AttributeError(
            f"Le module Annexes ne définit pas `build_annexes_tex` : {module_path}"
        )
    return mod.build_annexes_tex


def _load_evolution_builder(_project: Path):
    module_path = _CHAPITRES / "psdrf_Evolution.py"
    if not module_path.is_file():
        raise FileNotFoundError(f"Script Evolution introuvable : {module_path}")
    spec = importlib.util.spec_from_file_location(
        "template_psdrf_evolution", module_path
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Impossible de charger le module Evolution : {module_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build_evolution_part_tex"):
        raise AttributeError(
            "Le module Evolution ne définit pas "
            f"`build_evolution_part_tex` : {module_path}"
        )
    return mod.build_evolution_part_tex


def _load_codeeco_builder(_project: Path):
    module_path = _CHAPITRES / "psdrf_CodeEco.py"
    if not module_path.is_file():
        raise FileNotFoundError(f"Script CodeEco introuvable : {module_path}")
    spec = importlib.util.spec_from_file_location("template_psdrf_codeeco", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Impossible de charger le module CodeEco : {module_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build_codeeco_chapter_tex"):
        raise AttributeError(
            f"Le module CodeEco ne définit pas `build_codeeco_chapter_tex` : {module_path}"
        )
    return mod.build_codeeco_chapter_tex


def _read_preambule(_project: Path) -> str:
    path = PROJECT_ROOT / "python" / "template" / "latex" / "preambule.tex"
    if not path.is_file():
        raise FileNotFoundError(f"Préambule introuvable : {path}")
    return path.read_text(encoding="utf-8")


def _title_page_block(ctx: CarnetContext) -> str:
    logos = ctx.images_dir / "logos"
    photos = ctx.images_dir / "photos"
    fleck = ctx.images_dir / "images_Fleckenstein"
    pnc = ctx.images_dir / "images_PNC"

    edf = includegraphics_if_exists(
        logos / "logoEDF.png", height="1cm"
    )
    rnf = includegraphics_if_exists(
        logos / "logoRNF.png", height="1.5cm"
    )
    onf = includegraphics_if_exists(
        logos / "logoONF.png", height="1cm"
    )
    photo = includegraphics_if_exists(
        photos / "001.png", width="15cm", height="11cm"
    )
    fnadt = includegraphics_if_exists(
        pnc / "Logo_FNADT_2.jpg", height="1.5cm"
    )
    pnrvn = includegraphics_if_exists(
        fleck / "LOGO_PNRVN-Q-2017-grand.jpg", height="1.5cm"
    )
    ge = includegraphics_if_exists(
        fleck / "Grand_Est_logo_RVB.jpg", height="1.5cm"
    )

    title = latex_escape(carnet_title_line(ctx))
    today = date.today().strftime("%d/%m/%Y")

    return f"""
\\thispagestyle{{empty}}
\\begin{{multicols}}{{3}}
{edf}
\\begin{{center}}
{rnf}
\\end{{center}}
\\begin{{flushright}}
{onf}
\\end{{flushright}}
\\end{{multicols}}

\\vspace*{{1.5cm}}
\\begin{{center}}
\\textbf{{SUIVI DENDROMETRIQUE DES RESERVES FORESTIERES}}

\\vspace{{0.5cm}}
{title}\\\\
Carnet d'analyse automatisé

\\vspace{{4cm}}
{photo}

\\vspace{{1cm}}
{today}

\\vspace{{2cm}}
\\end{{center}}

\\begin{{multicols}}{{3}}
{fnadt}
\\begin{{center}}
{pnrvn}
\\end{{center}}
\\begin{{flushright}}
{ge}
\\end{{flushright}}
\\end{{multicols}}
"""


def _to_latex_table(
    table: pd.DataFrame,
    *,
    caption: str,
    label: str,
) -> str:
    if table.empty:
        return (
            r"\begin{center}\textit{Donnée non disponible.}\end{center}" "\n"
        )
    column_format = None
    # Colonnes à largeur contrainte pour éviter les débordements visuels.
    if label == "Echantillonnage" and table.shape[1] == 2:
        # Largeurs fixes (cm) : tableau compact (ne remplit pas toute la page), proche du rendu R.
        column_format = "M{6.6cm}|M{4.4cm}"
    elif label == "Releves" and table.shape[1] >= 3:
        # Catégorie | Cycle(s) | Détail (adaptatif selon le nombre de cycles).
        n_cycles = len([c for c in table.columns if str(c).startswith("Cycle ")])
        detail_w = max(3.0, 8.2 - 1.2 * n_cycles)
        column_format = "M{3.2cm}" + "|M{1.2cm}" * n_cycles + f"|M{{{detail_w:.1f}cm}}"
    elif label == "TabMilieux" and table.shape[1] == 3:
        column_format = "M{1.5cm}|M{9.0cm}|M{1.5cm}"

    render_table = table.fillna("").copy()
    if label == "Releves" and "Catégorie" in render_table.columns:
        cyc_cols = [c for c in render_table.columns if str(c).startswith("Cycle ")]
        if cyc_cols and "Détail" in render_table.columns:
            # Afficher tous les cycles en colonnes : Catégorie | Cycle 1 | Cycle 2 | ... | Détail
            render_table = render_table[["Catégorie", *cyc_cols, "Détail"]]
        # Afficher la catégorie uniquement sur la première ligne du bloc (effet multirow simple).
        render_table["Catégorie"] = render_table["Catégorie"].mask(
            render_table["Catégorie"].eq(render_table["Catégorie"].shift()),
            "",
        )

    tex = (
        render_table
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
    # Forcer le placement "ici" pour limiter les blancs (package float déjà chargé)
    tex = tex.replace(r"\begin{table}", r"\begin{table}[H]")
    # Harmoniser l'apparence (taille et centrage)
    tex = tex.replace(
        r"\begin{table}[H]",
        "\\begin{table}[H]\n\\centering\n\\footnotesize",
    )
    if label == "Echantillonnage":
        tex = tex.replace(
            r"\begin{tabular}{",
            "\\setlength{\\tabcolsep}{4pt}\n\\renewcommand{\\arraystretch}{1.22}\n\\begin{tabular}{",
            1,
        )
    elif label == "Releves":
        tex = tex.replace(
            r"\begin{tabular}{",
            "\\setlength{\\tabcolsep}{4pt}\n\\renewcommand{\\arraystretch}{1.18}\n\\begin{tabular}{",
            1,
        )
    elif label == "TabMilieux":
        tex = tex.replace(
            r"\begin{tabular}{",
            "\\setlength{\\tabcolsep}{4pt}\n\\renewcommand{\\arraystretch}{1.15}\n\\begin{tabular}{",
            1,
        )
    # Le modèle R place les légendes sous les tableaux.
    lines = tex.splitlines()
    cap_i = next((i for i, line in enumerate(lines) if line.startswith(r"\caption{")), None)
    lab_i = next((i for i, line in enumerate(lines) if line.startswith(r"\label{")), None)
    end_tab_i = next((i for i, line in enumerate(lines) if line.startswith(r"\end{tabular}")), None)
    if cap_i is not None and lab_i is not None and end_tab_i is not None and cap_i < end_tab_i:
        cap_line = lines.pop(cap_i)
        # Si le label était après la caption, son index a bougé de -1.
        if lab_i > cap_i:
            lab_i -= 1
        lab_line = lines.pop(lab_i)
        end_tab_i = next((i for i, line in enumerate(lines) if line.startswith(r"\end{tabular}")), None)
        if end_tab_i is not None:
            lines.insert(end_tab_i + 1, lab_line)
            lines.insert(end_tab_i + 1, cap_line)
            tex = "\n".join(lines) + "\n"

    # Ajustements fins pour mimer le rendu R sur les tableaux du chapitre Contexte.
    if label == "Echantillonnage":
        tex = tex.replace("; Strate", "; \\newline Strate")
        echant_hlines = [
            "Nombre de placettes &",
            "Angle relascopique (nbre de placettes concernées) &",
            "Diamètre de précomptage pour l'angle fixe (cm) &",
        ]
        out_lines: list[str] = []
        for line in tex.splitlines():
            out_lines.append(line)
            if any(line.startswith(prefix) for prefix in echant_hlines) or line.startswith(
                "Densité du maillage - Strate"
            ):
                out_lines.append(r"\hline")
        tex = "\n".join(out_lines) + "\n"

    if label == "Releves":
        releves_hlines = [
            "Tiges de taillis",
            "Type 5",
            "Billons au sol de diam inf à 30 cm",
        ]
        out_lines = []
        for line in tex.splitlines():
            out_lines.append(line)
            if any(marker in line for marker in releves_hlines):
                out_lines.append(r"\hline")
        tex = "\n".join(out_lines) + "\n"
    return tex


def _introduction_chapter(ctx: CarnetContext) -> str:
    nb_disp, nb_rb, nb_rn, nb_autre, nb_placettes, surface_ha = intro_psdrf_counts(ctx)
    return (
        "\\chapter*{Introduction}\n"
        "\\addcontentsline{toc}{chapter}{Introduction}\n"
        "Le présent carnet a été réalisé par Réserves naturelles de France (RNF), grâce à la participation de l'Office National des Forêts (ONF) et d'Electricité de France (EDF).\\\\\n"
        "Il est issu du développement d'un certain nombre de scripts d'analyse réalisés sous R Studio et utilise des sources de données diverses (voir ci-dessous).\\\\\n\n"
        "Le carnet est accompagné :\n"
        "\\begin{itemize}\n"
        "\\item d'un tableur excel et d'un shapefile compilant l'ensemble des résultats par placette\n"
        "\\item de documents facilitant la remesure (plan de localisation des arbres, fiche et tableur de remesure).\n"
        "\\end{itemize}\n"
        "Pour plus de renseignements, une notice est disponible sur le site internet de RNF "
        "(www.reserves-naturelles.org/sites/default/files/fichiers/notice\\_psdrf.pdf) "
        "ou sur demande (rnf@espaces-naturels.fr).\\\\\n\n"
        "\\textbf{Données dendrométriques}\\\\\n"
        "Les données dendrométriques sont relevées via l'application du Protocole de Suivi Dendrométrique des Réserves forestières (PSDRF) dont la notice peut être retrouvée sur le site internet de RNF (www.reserves-naturelles.org) ou sur demande (rnf@espaces-naturels.fr).\\\\\n\n"
        "Le PSDRF a été formalisé par AgroParisTech-ENGREF en partenariat avec l'Office National des Forêts (ONF), Réserves Naturelles de France (RNF), l'Institut National de Recherche en Sciences et Technologies pour l'Environnement et l'Agriculture (IRSTEA) et l'Institut Géographique National (IGN), sur financements du ministère de l'environnement en 2005. Il a pour finalité de décrire les peuplements protégés par les réserves forestières (réserves naturelles et biologiques) de manière robuste et harmonisée.\\\\\n\n"
        "Son assise dendrométrique et le recours aux placettes permanentes permettent également de suivre efficacement l'évolution des caractéristiques des peuplements dans le temps (chaque cycle de mesure étant espacé d'une dizaine d'années). Elle facilite la comparaison avec des contextes de forêts diversement gérées, du fait de sa compatibilité avec les dispositifs de suivi utilisés en gestion forestière.\\\\\n\n"
        f"Fin \\the\\year, le PSDRF a été appliqué sur {nb_disp} dispositifs ; soit sur {nb_rb} réserves biologiques (RB), {nb_rn} réserves naturelles (RN), et {nb_autre} dispositifs hors réserves ; soit \\np{{{nb_placettes}}} placettes relevées sur \\np{{{surface_ha}}} ha et couvrant ainsi la majorité des grands types d'habitats forestiers français.\\\\\n\n"
        "\\textbf{Métadonnées}\\\\\n"
        "On appelle ici métadonnées les données non dendrométriques associées au dispositif sur lequel a été installé le PSDRF. On distingue trois types de métadonnées :\\\\\n\n"
        "\\begin{enumerate}\n"
        "\\item Les métadonnées liées à la stratégie d'échantillonnage : taille du maillage et surface échantillonnée, angle relascopique et diamètre précomptable associé, rayons des deux placettes concentriques.\n"
        "\\item Les métadonnées dites contextuelles : date de dernière exploitation, habitats naturels.\n"
        "\\item Les métadonnées liées à la localisation des placettes : coordonnées géographiques, plans de cheminement, repérage du centre des placettes.\n"
        "\\end{enumerate}\n"
        "Il est important de préciser ici que l'absence de certaines métadonnées peut bloquer l'édition de certaines parties de ce carnet de traitement.\n"
    )


def _build_admin_status_table(ctx: CarnetContext) -> pd.DataFrame:
    dispositifs = ctx.codes.get("Dispositifs")
    if not isinstance(dispositifs, pd.DataFrame) or dispositifs.empty:
        return pd.DataFrame()
    sub = dispositifs[dispositifs["NumDisp"] == ctx.num_disp]
    if sub.empty:
        return pd.DataFrame()
    row = sub.iloc[0]
    records: list[dict[str, str]] = []
    for idx in (1, 2):
        statut = row.get(f"Statut{idx}")
        nom = row.get(f"Nom{idx}")
        if pd.isna(statut) and pd.isna(nom):
            continue
        code = row.get(f"Code{idx}")
        surface = row.get(f"Surface{idx}")
        date_creation = row.get(f"DateCreation{idx}")
        surface_str = ""
        if pd.notna(surface):
            surface_str = f"{surface} ha"
        nom_cell = ""
        if pd.notna(statut) and pd.notna(nom):
            nom_cell = f"{statut} : {nom}"
        elif pd.notna(nom):
            nom_cell = str(nom)
        else:
            nom_cell = str(statut) if pd.notna(statut) else ""
        date_creation_str = ""
        if pd.notna(date_creation):
            dt = pd.to_datetime(date_creation, errors="coerce")
            if pd.notna(dt):
                date_creation_str = dt.strftime("%Y-%m-%d")
            else:
                # Garde-fou si la date n'est pas parsable.
                date_creation_str = str(date_creation).split(" ")[0].split("T")[0]
        records.append(
            {
                "Nom": nom_cell,
                "Statut (RB/RN/Autre)": str(statut) if pd.notna(statut) else "",
                "Code INPN": str(code) if pd.notna(code) else "",
                "Surface": surface_str,
                "Date Création": date_creation_str,
            }
        )
    return pd.DataFrame.from_records(records)


def _build_communes_table(ctx: CarnetContext) -> pd.DataFrame:
    communes = ctx.codes.get("Communes")
    if not isinstance(communes, pd.DataFrame) or communes.empty:
        return pd.DataFrame()
    sub = communes[communes["NumDisp"] == ctx.num_disp].copy()
    if sub.empty:
        return pd.DataFrame()
    out = sub.rename(
        columns={
            "CPT": "Code Postal",
            "Ville": "Communes Concernées",
            "Dep": "Département",
        }
    )
    for col in ("Nom", "Code Postal", "Communes Concernées", "Département"):
        if col not in out.columns:
            out[col] = ""
    out["Pays"] = "France"
    out = out[["Nom", "Code Postal", "Communes Concernées", "Département", "Pays"]]
    for col in ("Code Postal", "Département"):
        out[col] = out[col].apply(
            lambda v: ""
            if pd.isna(v)
            else str(int(float(v)))
            if str(v).replace(".", "", 1).isdigit()
            else str(v)
        )
    out = out.sort_values(by=["Nom", "Département", "Code Postal"]).reset_index(drop=True)
    # Miroir rendu R : le nom du dispositif et le pays ne sont affichés qu'une fois.
    if not out.empty:
        out.loc[out.index[1:], "Nom"] = ""
        out.loc[out.index[1:], "Pays"] = ""
    return out


def _build_contacts_table(ctx: CarnetContext) -> pd.DataFrame:
    referents = ctx.codes.get("Referents")
    tiers = ctx.codes.get("Tiers")
    if not isinstance(referents, pd.DataFrame) or not isinstance(tiers, pd.DataFrame):
        return pd.DataFrame()
    sub = referents[
        (referents["NumDisp"] == ctx.num_disp) & (referents["Cycle"] == ctx.last_cycle)
    ]
    if sub.empty:
        return pd.DataFrame()
    ids = pd.concat([sub.get("NumRef1"), sub.get("NumRef2")]).dropna().unique()
    if len(ids) == 0:
        return pd.DataFrame()
    t = tiers[tiers["Id"].isin(ids)].copy()
    if t.empty:
        return pd.DataFrame()
    cols = ["Nom", "Role", "Mail", "Tel", "Ville"]
    for col in cols:
        if col not in t.columns:
            t[col] = ""
    return t[cols].rename(
        columns={
            "Role": "Rôle",
            "Mail": "Email",
            "Tel": "Tél",
            "Ville": "Commune",
        }
    )


def _presentation_chapter(ctx: CarnetContext) -> str:
    admin_table = _to_latex_table(
        _build_admin_status_table(ctx),
        caption="Informations administratives sur le dispositif",
        label="Statuts",
    )
    communes_table = _to_latex_table(
        _build_communes_table(ctx),
        caption="Communes concernées par le dispositif",
        label="Communes",
    )
    contacts_table = _to_latex_table(
        _build_contacts_table(ctx),
        caption="Contacts",
        label="Contacts",
    )
    echant_table = _to_latex_table(
        build_echantillonnage_global_wide(ctx),
        caption="Principaux paramètres de l'échantillonnage global.",
        label="Echantillonnage",
    )
    releves_table = _to_latex_table(
        build_releves_wide(ctx),
        caption="Principaux paramètres de l'échantillonnage global.",
        label="Releves",
    )
    habitats_table = _to_latex_table(
        build_habitats_milieux(ctx),
        caption="Habitats naturels échantillonnés par le PSDRF (et nombre de placettes correspondantes).",
        label="TabMilieux",
    )
    post_releves = (
        "Le tableau~\\ref{Tarifs} situé en annexe~\\ref{AnnexeTarifs} rappelle les tarifs de cubage "
        "retenus par l'opérateur.\\\\\n"
        "La figure~\\ref{fig:DiamDist} également située en annexe~\\ref{AnnexeEchantillon} permet "
        "de vérifier la cohérence du jeu de données (dernier cycle d'inventaire) avec les règles "
        "métiers précisées dans le protocole. Elle permet notamment de détecter les arbres limites"
        "\\footnote{Les arbres limites sont les individus relevés en dehors de la zone "
        "d'échantillonnage. Ils sont soit relevés par erreur, soit relevés dans la perspective "
        "des campagnes d'échantillonnage à venir. Ils ne sont néanmoins jamais pris en compte "
        "dans les calculs.}"
        ".\\\\\n"
    )
    return (
        r"\part{Contexte}" "\n"
        r"\chapter{Présentation du dispositif}" "\n"
        r"\section{Renseignements administratifs}" "\n"
        "La table~\\ref{Statuts} présente les informations administratives liées au dispositif. "
        "Un dispositif peut être intégré au sein d'un ou plusieurs espaces naturels protégés. "
        "Il peut également être rattaché à un projet de réserve, voire n'être rattaché à aucun statut de protection particulier. "
        "Ainsi, les champs ``code INPN'', ``surface'' et ``date de création'' peuvent ne pas être remplis. "
        "Les communes listées sont celles concernées par le périmètre du dispositif et non du ou des statuts auxquels ce dernier peut être rattaché.\n\n"
        + admin_table
        + "\n\\FloatBarrier\n\n"
        + communes_table
        + "\n\\FloatBarrier\n\n"
        + r"\section{Contacts}" "\n"
        + "La table~\\ref{Contacts} présente le ou les contacts des personnes référentes du dispositif. "
        "Les opérateurs ayant participé aux mesures ne sont pas listés ici.\n\n"
        + contacts_table
        + "\n\\FloatBarrier\n\n"
        + r"\section{Echantillonnage}" "\n"
        + r"\subsection{Stratégie d'échantillonnage}" "\n"
        + measure_campaign_sentence(ctx)
        + "Le tableau~\\ref{Echantillonnage} résume les principaux paramètres de l'échantillonnage.\\\\\n\n"
        + echant_table
        + "\n\\FloatBarrier\n\n"
        + r"\subsection{Nombre d'individus échantillonnés}" "\n"
        + "Le tableau~\\ref{Releves} liste les éléments échantillonnés par le PSDRF pour le dispositif considéré. "
        "Sont distingués, selon leur origine végétative, les tiges de franc-pied et les tiges de taillis. "
        "Le nombre de billons au sol ne correspond pas nécessairement à un nombre d'individus ; un chablis pouvant par exemple être découpé en plusieurs billons homogènes, en termes de décomposition et de diamètre.\\\\\n\n"
        + releves_table
        + "\n\n"
        + post_releves
        + "\n\\FloatBarrier\n\\newpage\n\n"
        + r"\subsection{Habitats naturels échantillonnés}" "\n"
        + "Le tableau~\\ref{TabMilieux} présente les habitats naturels échantillonnés sur le dispositif au dernier passage en inventaire. "
        "A noter que la qualité de ces informations est tributaire de la fiabilité des relevés initiaux (ancienneté et méthodologie de réalisation de la cartographie des habitats). "
        "Si aucune cartographie des habitats n'est disponible, ces données peuvent être relevées et transmises \\textit{a posteriori} (\\textit{id est} dans l'intervalle entre deux campagnes par exemples).\n\n"
        + habitats_table
        + "\n\\FloatBarrier\n"
    )


def _build_bilan_parts(
    ctx: CarnetContext,
    *,
    build_bv_chapter_tex,
    build_bm_chapter_tex,
    build_rege_chapter_tex,
    build_codeeco_chapter_tex,
    build_conservation_chapter_tex=None,
    build_ign_chapter_tex=None,
) -> str:
    """Une \\part{Bilan au cycle N} par cycle, avec tous les chapitres analytiques."""
    cycles = get_disp_cycles(ctx.donnees, [ctx.num_disp])
    chunks: list[str] = []
    for cycle in cycles:
        ctx_c = replace(ctx, bilan_cycle=cycle)
        block = f"\\part{{Bilan au cycle {cycle}}}\n\n"
        block += build_bv_chapter_tex(ctx_c)
        block += build_bm_chapter_tex(ctx_c)
        block += build_rege_chapter_tex(ctx_c)
        block += build_codeeco_chapter_tex(ctx_c)
        if build_conservation_chapter_tex is not None and ctx.include_conservation:
            block += build_conservation_chapter_tex(ctx_c)
        if build_ign_chapter_tex is not None and ctx.include_ign:
            block += "\\clearpage\n"
            block += build_ign_chapter_tex(ctx_c)
        chunks.append(block)
    return "".join(chunks)


def _build_evolution_part_shell(
    ctx: CarnetContext, *, build_evolution_part_tex
) -> str:
    """
    Grande partie « Evolution » (miroir psdrf_Carnet_V3.Rnw, chunk Evol).
    Insérée uniquement si le dispositif compte au moins deux cycles d'inventaire.
    """
    return build_evolution_part_tex(ctx)


def build_carnet_shell_tex(ctx: CarnetContext) -> Path:
    """Écrit le fichier .tex de la coquille et retourne son chemin."""
    preambule = _read_preambule(ctx.rep_psdrf)
    build_bv_chapter_tex = _load_bv_builder(ctx.rep_psdrf)
    build_bm_chapter_tex = _load_bm_builder(ctx.rep_psdrf)
    build_rege_chapter_tex = _load_rege_builder(ctx.rep_psdrf)
    build_codeeco_chapter_tex = _load_codeeco_builder(ctx.rep_psdrf)
    build_conservation_chapter_tex = None
    if ctx.include_conservation:
        build_conservation_chapter_tex = _load_conservation_builder(ctx.rep_psdrf)
    build_ign_chapter_tex = None
    if ctx.include_ign:
        build_ign_chapter_tex = _load_ign_builder(ctx.rep_psdrf)
    build_evolution_part_tex = _load_evolution_builder(ctx.rep_psdrf)
    build_annexes_tex = _load_annexes_builder(ctx.rep_psdrf)
    body = (
        _title_page_block(ctx)
        + "\n\\tableofcontents\n"
        + "\\thispagestyle{empty}\n"
        + "\\setcounter{page}{0}\n\n"
        + _introduction_chapter(ctx)
        + _presentation_chapter(ctx)
        + _build_bilan_parts(
            ctx,
            build_bv_chapter_tex=build_bv_chapter_tex,
            build_bm_chapter_tex=build_bm_chapter_tex,
            build_rege_chapter_tex=build_rege_chapter_tex,
            build_codeeco_chapter_tex=build_codeeco_chapter_tex,
            build_conservation_chapter_tex=build_conservation_chapter_tex,
            build_ign_chapter_tex=build_ign_chapter_tex,
        )
        + _build_evolution_part_shell(
            ctx, build_evolution_part_tex=build_evolution_part_tex
        )
        + build_annexes_tex(ctx)
    )
    tex = (
        "\\PassOptionsToPackage{svgnames}{xcolor}\n"
        "\\documentclass[10pt, a4paper, twoside, openright]{book}\n"
        f"{preambule}\n"
        "\\begin{document}\n"
        f"{body}\n"
        "\\end{document}\n"
    )
    out_name = carnet_output_basename(ctx)
    out_path = ctx.carnet_dir / f"{out_name}.tex"
    out_path.write_text(tex, encoding="utf-8", newline="\n")
    return out_path


def compile_carnet_pdf(tex_path: Path) -> Path | None:
    """Compile le .tex avec pdflatex si disponible."""
    import shutil
    import subprocess

    if not shutil.which("pdflatex"):
        return None
    carnet_dir = tex_path.parent
    for _ in range(2):
        proc = subprocess.run(
            [
                "pdflatex",
                "-interaction=nonstopmode",
                "-halt-on-error",
                tex_path.name,
            ],
            cwd=carnet_dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            log = carnet_dir / tex_path.with_suffix(".log").name
            raise RuntimeError(
                f"pdflatex a échoué (code {proc.returncode}). Voir {log}"
            )
    pdf = tex_path.with_suffix(".pdf")
    return pdf if pdf.is_file() else None
