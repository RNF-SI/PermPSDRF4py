"""Textes et légendes du carnet (alignés sur les templates psdrf_*.Rnw)."""

from __future__ import annotations


def format_label(template: str, label: str) -> str:
    """Substitue {label} sans interpréter les accolades LaTeX (\\ref{fig:...})."""
    return template.replace("{label}", label)


# Pied de page catégories de diamètre (BV, CodeEco, etc.)
CAT_BOIS_FOOTNOTE = (
    "PER (Perches) = diamètre compris entre 7, 5 cm et 17, 5 cm\\\\"
    "PB (Petits Bois) = diamètre compris entre 17, 5 cm et 27, 5 cm\\\\"
    "BM (Bois Moyens) = diamètre compris entre 27, 5 cm et 47, 5 cm\\\\"
    "GB (Gros Bois) = diamètre compris entre 47, 5 cm et 67, 5 cm\\\\"
    "TGB (Très Gros Bois) = diamètre supérieur à 67, 5 cm."
)


def cat_bois_footnote(codes=None, num_disp=None) -> str:
    """Légende catégories : seuils depuis PsdrfListes (Cat) si disponibles."""
    if codes is not None:
        from python.script.metier_params import format_cat_footnote

        return format_cat_footnote(codes, num_disp)
    return CAT_BOIS_FOOTNOTE


def caption_bv_structure(codes=None, num_disp=None) -> str:
    foot = cat_bois_footnote(codes, num_disp)
    return (
        "Structure du peuplement par catégories de bois (toutes tiges confondues)\\\\ "
        "\\vspace{0.2cm}\\footnotesize{" + foot + "}"
    )

IC_CAPTION_OK = "Barres : IC 95 \\% entre placettes"
IC_CAPTION_NC = "Barres : IC 95 \\% entre placettes ; NC : non calculable"

# psdrf_BV.Rnw
CAPTION_BV_DENDRO = (
    "Principales caractéristiques dendrométriques pour les arbres vivants\\\\"
    "\\footnotesize{N = densité de tiges (/ha)\\\\"
    "G = surface terrière (m\\up{2}/ha)\\\\"
    "V = volume (m\\up{3}/ha)}"
)
CAPTION_BV_STRUCTURE = (
    "Structure du peuplement par catégories de bois (toutes tiges confondues)\\\\ "
    "\\vspace{0.2cm}\\footnotesize{"
    + CAT_BOIS_FOOTNOTE
    + "}"
)
CAPTION_BV_GRAPH_DENDRO = (
    "Variabilité entre les placettes des principales caractéristiques "
    "dendrométriques pour les arbres vivants "
)
CAPTION_BV_CLASSE = (
    "Répartition du volume et du nombre de tiges par classes de diamètre "
    "(arbres vivants)."
)
CAPTION_BV_COMPO_GLOBAL = (
    "Répartition de la densité de tiges entre les essences selon les "
    "différents stades de vie de l'arbre (tiges/ha).\\\\"
    "\\footnotesize{"
    "Recouvrement = hauteur semis < 50 cm\\\\"
    "Classe 1 = hauteur semis > 50cm et < 1, 50 m\\\\"
    "Classe 2 = hauteur semis > 1, 50 m et diamètre < 2, 5 cm\\\\"
    "Classe 3 = 2, 5 cm < diamètre < 7, 5 cm\\\\"
    "Taillis = diamètre > 7, 5 cm\\\\"
    "Perches = diamètre compris entre 7, 5 cm et 17, 5 cm\\\\"
    "Précomptables = diamètre supérieur à 17, 5 cm}"
)
CAPTION_BV_COMPO = (
    "Répartition des différentes essences relevées - en nombre de tiges et en volume."
)
CAPTION_BV_TAB_COMPO = (
    "Répartition absolue et relative des différentes essences relevées - "
    "en nombre de tiges et en volume."
)
CAPTION_BV_COMPO_NG = (
    "Composition absolue ou relative en nombre de tiges et en volume, "
    "par catégories de bois.\\\\ \\vspace{0.2cm}\\footnotesize{"
    + CAT_BOIS_FOOTNOTE
    + "}"
)
FOOTNOTE_BV_CV = (
    "Le coefficient de variation (CV) est le rapport de l'écart-type à la moyenne. "
    "Plus la valeur du coefficient de variation est faible, plus les valeurs sont "
    "homogènes et plus l'estimation est meilleure"
)
FOOTNOTE_BV_ER = (
    "L'erreur relative, exprimée en pourcentage, est liée à l'effort d'échantillonnage. "
    "Plus il y a de placettes échantillonnées, plus la précision est meilleure. "
    "La précision souhaitée est, dans le cas de ce protocole, située aux alentours de "
    "10\\% sur le volume vivant."
)
FOOTNOTE_BV_BOX = (
    "Ces figures (boîtes à moustache) permettent d'observer la répartition des données, "
    "la position de la valeur médiane et la dispersion des données. Le rectangle "
    "correspond à l'intervalle contenant la moitié des observations. Lorsqu'une "
    "observation se trouve au-delà des valeurs adjacentes (les « moustaches »), elle "
    "peut être considérée comme extrême."
)

BV_GROUP_QUOTE = {
    "Strate": "cette strate",
    "Habitat": "cet habitat",
    "Station": "cette station",
    "Typologie": "ce type de peuplement",
    "Groupe": "ce groupe",
    "Groupe1": "ce groupe 1",
    "Groupe2": "ce groupe 2",
    "Gestion": "cet ensemble de gestion",
}

# psdrf_CodeEco.Rnw
CODEECO_INTRO = (
    "Les dendromicrohabitats (DMH) constituent une grande part de la complexité de "
    "l'écosystème forestier. Ils offrent des refuges, des lieux de reproduction, "
    "d'hibernation et de nutrition pour de nombreuses espèces. A ce jour, le PSDRF "
    "permet de relever ces DMH selon 2 principales codifications.\n\n"
)

CODEECO_MAIN_FIG_REF = (
    "La figure~\\ref{fig:CodesEco{label}} présente la densité des DMH les plus "
    "représentés (leur densité représente au moins 1\\% de la densité totale de DMH).\n"
)

CODEECO_RARE_FIG_REF = (
    "Les DMH moins représentés peuvent être visualisés à la figure~\\ref{fig:CodesEcoRare{label}}.\n"
)

CODEECO_BY_CAT_FIG_REF = (
    "Dans la figure~\\ref{fig:CodesEco3{label}}, l'histogramme du haut présente la "
    "densité à l'hectare des principaux DMH relevés par catégorie de diamètre. "
    "L'histogramme du bas indique le nombre moyen de DMH par arbre porteur de DMH et "
    "par catégorie de diamètre.\n"
)

CAPTION_CODEECO_MAIN = "Densité à l'hectare des dendromicrohabitats les plus représentés"
CAPTION_CODEECO_RARE = "Densité à l'hectare des dendromicrohabitats les plus rares"
CAPTION_CODEECO_BY_CAT = (
    "Microhabitats par catégories de diamètre.\\\\ \\vspace{0.2cm}\\footnotesize{"
    + CAT_BOIS_FOOTNOTE
    + "}"
)

def codeeco_ylabel_main(seuil_pct: int = 1) -> str:
    return (
        f"Densité à l'hectare\n(Seuil : N/ha > {seuil_pct} % de la densité totale)"
    )


def codeeco_ylabel_rare(seuil_pct: int = 1) -> str:
    return (
        f"Densité à l'hectare\n(Seuil : N/ha inférieur ou égal à\n "
        f"{seuil_pct} % de la densité totale)"
    )


CODEECO_YLABEL_CAT_TOP = "Cumul microhabitats (N/ha)"
CODEECO_YLABEL_CAT_BOTTOM = "Nbre microhabitats/Arbres porteurs"

# psdrf_Rege.Rnw
REGE_STADES_FIG_REF = (
    "La figure~\\ref{fig:Rege1{label}} présente la densité de régénération par essences"
    "\\footnote{Regroupements d'essences à voir en annexe \\ref{Regroupement}} "
    "et par classes de semis.\n"
)

CAPTION_REGE_STADES = (
    "Régénération par stade de développement.\\\\\\footnotesize{"
    "Recouvrement = hauteur semis < 50 cm\\\\ "
    "Classe 1 = hauteur semis > 50cm et < 1, 50 m\\\\ "
    "Classe 2 = hauteur semis > 1, 50 m et diamètre < 2, 5 cm\\\\ "
    "Classe 3 = 2, 5 cm < diamètre < 7, 5 cm}"
)

REGE_ABROUT_FIG_REF = (
    "L'histogramme de la figure~\\ref{fig:Abroutissement{label}} représente le taux "
    "d'abroutissement des semis de hauteur inférieure à 1, 50 m. Ne sont représentées "
    "ici que les 2 classes de semis susceptibles d'être abrouties par le gibier du fait "
    "de leur faible hauteur.\n"
)

CAPTION_REGE_ABROUT = "Abroutissement."
REGE_XLABEL_DENSITY = "Densité de tiges à l'hectare (tiges/ha)"
REGE_XLABEL_PART = "Part de la densité de tiges"
REGE_LEGEND_ESSREG = "Essences\nRegroupées"

# psdrf_BM.Rnw
CAPTION_BM_TABLE = (
    "Volume de bois mort (total et selon la taille et la position)"
    "\\\\ \\vspace{0.2cm}\\footnotesize{Les volumes sont en m\\up{3}/ha}"
)

BM_FOOTNOTE_CV = (
    "Le coefficient de variation (CV) est le rapport de l'écart-type à la moyenne. "
    "Plus la valeur du coefficient de variation est faible, plus les valeurs sont "
    "homogènes et plus l'estimation est meilleure"
)
BM_FOOTNOTE_ER = (
    "L'erreur relative, exprimée en pourcentage, est liée à l'effort d'échantillonnage. "
    "Plus il y a de placettes échantillonnées, plus la précision est meilleure. "
    "La précision souhaitée est, dans le cas de ce protocole, située aux alentours de "
    "10\\% sur le volume vivant"
)
BM_FOOTNOTE_BOX = (
    "Ces figures (boîtes à moustache) permettent d'observer la répartition des données, "
    "la position de la valeur médiane et la dispersion des données. Le rectangle "
    "correspond à l'intervalle contenant la moitié des observations. Lorsqu'une "
    "observation se trouve au-delà des valeurs adjacentes (les « moustaches »), elle "
    "peut être considérée comme extrême."
)

# psdrf_BM.Rnw (intro chapitre)
BM_INTRO = (
    "Le bois mort est impliqué dans le cycle de vie de nombreuses espèces animales "
    "(insectes, oiseaux, mammifères, reptiles, amphibiens, etc...). Ils sont aussi "
    "extrêmement précieux pour d'autres organismes, comme les champignons, les plantes "
    "et les lichens. On estime qu'1/5 de la faune et de la flore de nos forêts ont besoin "
    "de l'habitat et de la nourriture offerts par le bois mort. Une grande diversité de "
    "types de bois mort (catégories de diamètres, stades de décomposition, etc.) est "
    "essentielle à l'accueil de l'ensemble du cortège saproxylique. La décomposition du "
    "bois, par les champignons lignicoles notamment, permet d'autre part de recycler la "
    "matière organique en nutriments essentiels à la régénération naturelle notamment "
    "dans les cas des résineux en montagne). Ce mécanisme entretient de fait la fertilité "
    "des sols forestiers.\n\n"
)

BM_TABLE_INTRO = (
    "Le tableau~\\ref{BoisMortBis{label}} présente la moyenne obtenue pour le volume de "
    "bois mort ainsi que sa répartition selon la taille et la position. Les moyennes sont "
    "accompagnées du coefficient de variation"
    "\\footnote{Le coefficient de variation (CV) est le rapport de l'écart-type à la "
    "moyenne. Plus la valeur du coefficient de variation est faible, plus les valeurs "
    "sont homogènes et plus l'estimation est meilleure} et de la précision"
    "\\footnote{L'erreur relative, exprimée en pourcentage, est liée à l'effort "
    "d'échantillonnage. Plus il y a de placettes échantillonnées, plus la précision est "
    "meilleure. La précision souhaitée est, dans le cas de ce protocole, située aux "
    "alentours de 10\\% sur le volume vivant.} associée.\\\\\n\n"
)

BM_GRAPH_VAR_REF = (
    "La figure~\\ref{fig:GraphBMT2{label}} complète le tableau~\\ref{BoisMortBis{label}} "
    "en illustrant la variabilité des données entre placettes.\\\\\n\n"
)

CAPTION_BM_VAR = "Variabilité des types de bois mort"
CAPTION_BM_CLASSE = "Répartition des volumes de bois mort par classes de diamètre"
CAPTION_BM_BMP_TYPE = (
    "Répartition du bois mort sur pied par type.\\\\\\footnotesize{"
    "Arbre = arbre mort ayant conservé son squelette d'arbre vivant\\\\"
    "Souches = hauteur < 1, 30 m\\\\"
    "Chandelles = arbre mort n'ayant pas conservé son squelette + hauteur > 1, 30 m.}"
)

BM_BMP_TYPOS_TEXT = (
    "La figure~\\ref{fig:BMPtypo{label}} s'intéresse uniquement au bois mort sur pied et "
    "permet de visualiser la répartition, en absolu et en relatif, du volume, selon les "
    "3 types de bois morts sur pied relevés par le PSDRF (types arbres, chandelles et "
    "souches).\n\n"
)

CAPTION_BM_RATIO = "Importance relative du bois mort par classes de diamètre."
CAPTION_BM_STADES3 = (
    "Répartition du volume de bois mort total par stades de pourriture et par stades "
    "écorce"
)
CAPTION_BM_DIV = "Répartition des volumes de bois mort par essence (m3/ha)"
CAPTION_BM_COMPO = "Répartition du volume de bois mort entre les différentes essences relevées."

# psdrf_Conservation.Rnw
CONSERV_CAPTION_DISP = (
    "évaluation de la structure forestière au regard de l'état de conservation "
    "(pour l'ensemble du dispositif)"
)

CONSERV_INTRO_DISP = (
    "Le radar de la figure~\\ref{fig:ConservHabitats1{label}} représente une "
    "'photo' de la structure des peuplements échantillonnées, pour le dispositif "
    "dans son ensemble.\\\\\n\n"
)

# psdrf_IGN.Rnw
IGN_INTRO = (
    "Un travail d'étude de comparabilité entre le PSDRF et l'IFN a été mené afin de "
    "rendre les données issues des deux protocoles directement comparables.\\\\\n"
    "Ce travail a mis en évidence l'existence de biais méthodologiques entre les "
    "dispositifs, liés notamment aux différences de stratégie d'échantillonnage et "
    "méthodologiques.\\\\\n\n"
    "Pour neutraliser ces effets et permettre une comparaison objective, un facteur "
    "correctif adapté a été appliqué aux données IFN lorsque nécéssaire. Cette correction "
    "vise à compenser les différences systématiques d'estimation entre les deux "
    "dispositifs, ce qui permet de mettre en évidence les similitudes ou différences "
    "entre les forêts décrites par l'un ou l'autre des protocoles.\\\\\n"
    "Pour illustrer ce point, on peut prendre l'exemple de l'inventaire du bois mort au "
    "sol. Pour le réaliser l'IFN s'appui sur un transect de 12m, tandis que le PSDRF "
    "s'appui sur 3 transects de 20m pour inventorier le petit bois mort et sur une "
    "placette circulaire de 20m de rayon pour inventorier le gros bois.\\\\\n"
    "Ces différences d'échantillonnages entrainent systématiquement des écart "
    "d'estimations. L'étude menée a permis d'identifier ces écarts et de les corriger "
    "pour permettre une comparaison fiable entre les deux sources de données.\\\\\n\n"
    "Ainsi, une fois les corrections appliquées, l'effet des protocoles est neutralisé: "
    "les caractéristiques des peuplements peuvent être comparées indépendamment du "
    "protocole utilisé pour les mesurer.\\\\\n\n"
    "Dans ce document, les données du site sont comparées aux données IFN agrégées "
    "à l'échelle de la GRECO, ce qui permet de comparer la forêt aux forêts de sa ou "
    "ses GRECO.\\\\\n\n"
    "Dans le cas ou un site PSDRF est comparé à plusieurs GRECO, cela s'explique par "
    "son mode d'affectation géographique : les sites sont rattachés aux GRECO via les "
    "communes qui les accueillent, et certaines communes se situent à cheval sur "
    "plusieurs GRECO.\\\\\n"
    "Ainsi, lorsqu'un site apparaît associé à plusieurs GRECO, cela reflète simplement "
    "sa position administrative et géographique.\\\\\n\n"
)

IGN_GHA_TEXT = (
    "La figure~\\ref{fig:Gha_IGN_PSDRF{label}} compare les valeurs de surface terrière "
    "(G) et de surface terrière de gros bois d'un diamètre supérieur à  47,5 cm  "
    "(Gros bois et Très gros bois ) entre les protocoles PSDRF et IFN. Les valeurs "
    "moyennes sont présentées pour chaque GRECO.\n\n"
    "La couleur associée à la légende PSDRF permet de donner les valeurs moyennes du "
    "site.\n\n"
)

IGN_VHA_TEXT = (
    "La figure~\\ref{fig:VhaBMS_IGN_PSDRF{label}} compare les valeurs de volume de bois "
    "mort au sol par hectare entre les protocoles PSDRF et IFN. "
    "Les valeurs moyennes sont présentées pour chaque GRECO.\n\n"
    "La couleur associée à la légende PSDRF permet de donner les valeurs moyennes du "
    "site.\n\n"
)

CAPTION_IGN_GHA = "Comparaison des surfaces terrières moyennes"
CAPTION_IGN_VHA = "Comparaison des volumes de bois mort au sol"
