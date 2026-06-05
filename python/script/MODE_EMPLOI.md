# Mode d’emploi — PSDRF en Python

Guide pour charger des inventaires, exécuter le pipeline de calculs et tester sur **vos propres données**, en dehors de l’interface R.

---

## 1. Prérequis

| Élément | Détail |
|--------|--------|
| **Python** | 3.10 ou plus récent (testé en 3.14) |
| **Dépôt** | Cloner ou copier `PermPSDRF4py` ; les commandes ci-dessous supposent que vous êtes à la **racine du projet** |
| **Dépendances** | `pip install -r requirements.txt` (`pandas`, `openpyxl`, `numpy`, `scipy`, `pyreadr` optionnel pour comparer au R) |
| **R (optionnel)** | Uniquement pour les scripts `compare_*` qui lisent des `.Rdata` de référence ; **pas nécessaire** pour traiter de nouvelles données en Python seul |

Sous Windows, utilisez de préférence `py -3` si la commande `python` n’est pas configurée :

```powershell
cd K:\chemin\vers\PermPSDRF4py
py -3 -m pip install -r requirements.txt
```

---

## 2. Répertoire de travail (`repPSDRF`)

Comme en R, toute analyse repose sur un **répertoire administrateur** qui contient les classeurs Excel et un sous-dossier `tables/`.

Exemple minimal pour un nouveau site :

```text
mon_projet/
  PsdrfListes.xlsx              # listes administrateur (essences, tarifs, dispositifs…)
  42-Mon massif forestier.xlsx  # inventaire du dispositif 42 (voir nommage §3)
  tables/                       # créé automatiquement par le pipeline
    psdrfCodes.pkl
    psdrfDonneesBrutes.pkl
    psdrfTablesBrutes.pkl
    psdrfTablesElaboreesPlac.pkl
    psdrfTablesElaborees.pkl
```

Vous pouvez réutiliser le dossier `data/` du dépôt comme modèle, ou créer un dossier vide ailleurs et passer son chemin avec `--rep`.

---

## 3. Préparer vos fichiers Excel

### 3.1 `PsdrfListes.xlsx`

Même fichier que pour le protocole R (onglets essences, tarifs, dispositifs, cycles, etc.). Il doit se trouver **à la racine** de `--rep` (ou être indiqué avec `--listes`).

### 3.2 Classeurs d’inventaire

- Un fichier **par dispositif** (forêt / protocole).
- Nom attendu : `{NumDisp}-Libellé.xlsx` (ex. `205-Fond Mont Joye.xlsx`, `42-Forêt test.xlsx`).
- Le numéro avant le tiret est le **`NumDisp`** utilisé partout dans le pipeline (`--disp 42`).

Vous pouvez aussi passer des chemins explicites :

```powershell
py -3 scripts/PermPSDRF2_py/run_load.py --rep D:\mon_projet --inventaires "D:\mon_projet\42-Forêt test.xlsx"
```

Les onglets et colonnes doivent respecter le **même modèle** que les classeurs PSDRF classiques (comme ceux déjà traités en R). En cas d’écart de structure, l’import ou les calculs échoueront ou produiront des tables vides.

---

## 4. Pipeline — ordre des étapes

Schéma (équivalent `psdrf_Load_V2.R` / interface R) :

```mermaid
flowchart LR
  A[PsdrfListes.xlsx] --> B[codes]
  C[Inventaires .xlsx] --> D[xls2data]
  B --> D
  D --> E[calculs]
  E --> F[agreg_arbres]
  F --> G[agreg_placettes]
  G --> H[exports Excel PDF SIG]
```

| Étape | Script CLI | Entrée principale | Sortie principale |
|------|------------|-------------------|-------------------|
| 1–2 | `run_load.py` | Listes + inventaires | `psdrfCodes.pkl`, `psdrfDonneesBrutes.pkl` |
| 3 | *(non porté)* | — | `psdrf_verif` : pas encore en Python |
| 4 | `run_calculs.py` | Données brutes | `psdrfTablesBrutes.pkl` |
| 5 | `run_agreg_arbres.py` | Tables brutes | `psdrfTablesElaboreesPlac.pkl` (`TabPla`) |
| 6 | `run_agreg_placettes.py` | TabPla + placettes | `psdrfTablesElaborees.pkl` (`Tableaux`) |
| 7+ | `psdrf_tables2xls`, carnet, SIG… | — | **Non implémentés** pour l’instant |

---

## 5. Commandes détaillées

Remplacez `D:\mon_projet` par votre `--rep`. Sur le dépôt de test : `--rep data`.

### Étape 1–2 — Charger listes et inventaires

```powershell
# Un dispositif
py -3 scripts/PermPSDRF2_py/run_load.py --rep D:\mon_projet --disp 42

# Plusieurs dispositifs dans le même rep
py -3 scripts/PermPSDRF2_py/run_load.py --rep D:\mon_projet --disp 205 23 42
```

Effet :

- Lit `PsdrfListes.xlsx` → `tables/psdrfCodes.pkl`
- Lit chaque classeur → fusion dans `tables/psdrfDonneesBrutes.pkl` (`Placettes`, `IdArbres`, `ValArbres`, `BMSsup30`, etc.)

**Relancer un import** écrase les pickles : utile après modification d’un classeur.

### Étape 4 — Calculs dendrométriques

```powershell
# Tous les dispositifs présents dans les données brutes
py -3 scripts/PermPSDRF2_py/run_calculs.py --rep D:\mon_projet

# Limiter aux dispositifs listés (filtre avant calcul)
py -3 scripts/PermPSDRF2_py/run_calculs.py --rep D:\mon_projet --disp 42
```

Produit `tables/psdrfTablesBrutes.pkl` avec notamment :

- `Arbres`, `Perches`, `Taillis`, `BMP`, `BMSLineaires`, `BMSsup30`, `Reges`, `Codes`
- tables d’accroissement `acct_bv`, `acct_bmp`, `acct_bms`

**Important :** le fichier de sortie contient **uniquement** les dispositifs passés à `--disp` (ou tous si `--disp` est omis). Pour un projet multi-forêts, lancez une fois avec **tous** les `NumDisp` concernés, par ex. `--disp 205 23 42`.

### Étape 5 — Agrégation par placette (`TabPla`)

```powershell
# Sans --tables : seulement 9 tables (aperçu rapide, pas le carnet)
py -3 scripts/PermPSDRF2_py/run_agreg_arbres.py --rep D:\mon_projet --disp 42

# Carnet / parité R : 97 tables (liste du dépôt, identique pour tous les dispositifs)
$tables = Get-Content data/tables/205-tables/tabpla_names_r.txt
py -3 scripts/PermPSDRF2_py/run_agreg_arbres.py --rep D:\mon_projet --disp 42 --tables @tables
```

Produit `tables/psdrfTablesElaboreesPlac.pkl` : dictionnaire **`TabPla`** (~97 tables nommées `psdrfPlaTot_`, `psdrfPlaDen_Essence`, …).

**Attention :** chaque exécution **remplace tout** le pickle `TabPla`. Si vous traitez plusieurs dispositifs séparément, la dernière exécution ne garde que le(s) `--disp` indiqué(s). Pour plusieurs forêts, utilisez :

```powershell
py -3 scripts/PermPSDRF2_py/run_agreg_arbres.py --rep D:\mon_projet --disp 205 23 42 --tables @tables
```

### Étape 6 — Agrégation par ensemble / dispositif (`Tableaux`)

```powershell
py -3 scripts/PermPSDRF2_py/run_agreg_placettes.py --rep D:\mon_projet --disp 42
```

Produit `tables/psdrfTablesElaborees.pkl` : dictionnaire **`Tableaux`** (~97 tables `psdrfDispTot_`, `psdrfDispDen_CodeEcolo`, … : moyennes pondérées, CV, erreurs relatives par `Disp`).

Prérequis : `TabPla` doit déjà contenir les mêmes dispositifs que `--disp`.

---

## 6. Enchaînement type (nouveau dispositif seul)

```powershell
$REP = "D:\mon_projet"
$DISP = 42

py -3 scripts/PermPSDRF2_py/run_load.py --rep $REP --disp $DISP
py -3 scripts/PermPSDRF2_py/run_calculs.py --rep $REP --disp $DISP
$tables = Get-Content data/tables/205-tables/tabpla_names_r.txt
py -3 scripts/PermPSDRF2_py/run_agreg_arbres.py --rep $REP --disp $DISP --tables @tables
py -3 scripts/PermPSDRF2_py/run_agreg_placettes.py --rep $REP --disp $DISP
```

---

## 7. Enchaînement type (plusieurs dispositifs)

```powershell
$REP = "D:\mon_projet"
$DISPS = 205, 23, 42   # adapter

py -3 scripts/PermPSDRF2_py/run_load.py --rep $REP --disp $DISPS
py -3 scripts/PermPSDRF2_py/run_calculs.py --rep $REP --disp $DISPS

$tables = Get-Content data/tables/205-tables/tabpla_names_r.txt
py -3 scripts/PermPSDRF2_py/run_agreg_arbres.py --rep $REP --disp $DISPS --tables @tables
py -3 scripts/PermPSDRF2_py/run_agreg_placettes.py --rep $REP --disp $DISPS
```

---

## 8. Consulter les résultats en Python

Exemple dans un notebook ou un script :

```python
from pathlib import Path
import pandas as pd

import sys
CODE_ROOT = Path(r"K:\chemin\vers\PermPSDRF4py")  # racine du dépôt (où se trouve scripts/)
sys.path.insert(0, str(CODE_ROOT))

from scripts.PermPSDRF2_py.io_storage import (
    load_psdrf_tables_brutes,
    load_pickle,
)
from scripts.PermPSDRF2_py.psdrf_agreg_arbres import load_psdrf_tables_elab_plac
from scripts.PermPSDRF2_py.psdrf_agreg_placettes import load_psdrf_tables_elab

rep = Path(r"D:\mon_projet")

# Tables brutes (arbres calculés)
brutes = load_psdrf_tables_brutes(rep)
arbres = brutes["Arbres"]
print(arbres.columns)
print(arbres[arbres["NumDisp"] == 42].head())

# Agrégation placette
tab_pla = load_psdrf_tables_elab_plac(rep)
df_pla = tab_pla["psdrfPlaTot_"]  # une des 97 tables
print(df_pla.head())

# Agrégation dispositif (carnet)
tableaux = load_psdrf_tables_elab(rep)
df_disp = tableaux["psdrfDispTot_"]
print(df_disp.head())
```

Export CSV rapide d’une table :

```python
tableaux["psdrfDispDen_Essence"].to_csv("export_Den_Essence.csv", index=False)
```

---

## 9. Comparer au R (jeux de test du dépôt)

Uniquement si vous disposez des archives R dans `data/tables/{NumDisp}-tables/` et de **Rscript** (chemin configuré dans les scripts `compare_*`).

```powershell
# Vue d’ensemble des références 205 / 23
py -3 scripts/PermPSDRF2_py/compare_reference.py

# Après run_calculs
py -3 scripts/PermPSDRF2_py/compare_calculs.py --rep data --disp 205

# Après run_agreg_arbres (export CSV R au premier passage)
py -3 scripts/PermPSDRF2_py/compare_agreg_arbres.py --rep data --disp 205

# Après run_agreg_placettes
py -3 scripts/PermPSDRF2_py/compare_agreg_placettes.py --rep data --disp 205
```

État de parité connu sur les données fournies :

| Dispositif | Calculs | TabPla | Tableaux |
|------------|---------|--------|----------|
| **205** | validé | 97/97 | 97/97 |
| **23** | validé | 96/97 (`BMS_Coupe`) | 96/97 |

Pour **vos** données sans référence R, fiez-vous aux contrôles métier (effectifs, totaux `Nha`/`Gha`/`Vha`, cohérence des cycles) et, si besoin, recalculez une forêt en R pour une comparaison ponctuelle.

---

## 10. Points d’attention

### Identifiants `IdArbre` / `IdArbreLocal`

- **`IdArbre`** : numérotation globale sur **tous** les classeurs importés dans un même `run_load`.
- **`IdArbreLocal`** : numérotation `1…n` **par `NumDisp`** (comme les exports R faits dispositif par dispositif).

Importer d’abord le 205 puis le 23 décale les `IdArbre` du 23 par rapport à une référence R calculée sur le 23 seul ; les **volumes agrégés** restent cohérents.

### Cycles multiples

Si le dispositif a plusieurs cycles d’inventaire (ex. 23), incluez tous les cycles dans le classeur ; `get_last_cycle` détermine automatiquement le dernier cycle pour les accroissements (`AcctG`, `AcctVper`, etc.).

### Fichiers écrasés

| Fichier | Comportement |
|---------|----------------|
| `psdrfDonneesBrutes.pkl` | Cumul des inventaires importés dans un même `run_load` (ré-import = mise à jour) |
| `psdrfTablesBrutes.pkl` | Remplace tout le contenu selon `--disp` de `run_calculs` |
| `psdrfTablesElaboreesPlac.pkl` | Remplace tout `TabPla` selon `--disp` de `run_agreg_arbres` |

### Étapes non disponibles en Python

Ne pas appeler pour l’instant : `psdrf_verif`, `psdrf_tables2xls`, `psdrf_shapes_plac`, `psdrf_edit_carnet`, fiches remesure, etc. (lèvent `NotImplementedError`).

### Depuis le code métier

Les fonctions peuvent aussi être importées directement :

```python
from scripts.PermPSDRF2_py.psdrf_calculs import psdrf_calculs
from scripts.PermPSDRF2_py.psdrf_agreg_arbres import psdrf_agreg_arbres
from scripts.PermPSDRF2_py.psdrf_agreg_placettes import psdrf_agreg_placettes

psdrf_calculs(rep, disp_list=[42])
```

---

## 11. Dépannage rapide

| Symptôme | Piste |
|----------|--------|
| `FileNotFoundError` sur inventaire | Vérifier le nom `{NumDisp}-*.xlsx` dans `--rep` |
| `TabPla absent` | Lancer `run_agreg_arbres` avant `run_agreg_placettes` |
| Tableaux Python vides pour un `disp` | `TabPla` ne contient pas ce dispositif → refaire `run_agreg_arbres --disp …` |
| Totaux incohérents multi-forêts | Relancer `run_calculs` avec **tous** les `NumDisp` ensemble |
| Compare R échoue | Installer R + ajuster le chemin `Rscript` dans les scripts `compare_*`, ou ignorer si vous n’avez pas de référence |

---

## 12. Fichiers utiles dans le dépôt

| Fichier | Rôle |
|---------|------|
| `scripts/PermPSDRF2_py/README.md` | Correspondance R ↔ Python, structure `data/` |
| `scripts/PermPSDRF2_py/MODE_EMPLOI.md` | Ce guide |
| `data/tables/205-tables/tabpla_names_r.txt` | Liste des 97 noms de tables `psdrfPla*` / `psdrfDisp*` |
| `psdrf_load_v2.py` | Point d’entrée racine (`compare-ref`, `load` ; pipeline complet encore partiel) |

Pour toute évolution du protocole, se référer aux scripts R miroirs dans `scripts/PermPSDRF2/`.
