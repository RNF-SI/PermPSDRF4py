# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Vue d'ensemble

PermPSDRF v4 traite des inventaires forestiers PSDRF (dendrométrie, bois mort, régénération, dendro-microhabitats) et produit tableaux Excel, carnets PDF et plans d'arbres. Le dépôt contient **deux pipelines en miroir** :

- `r/` — code R d'origine (référence métier, `psdrf_Load_V4.R` + `script/` + `template/`).
- `python/` — portage Python en cours, où se concentre le développement actif.

Les noms de fichiers/fonctions Python reprennent ceux du R (`psdrf_calculs.py` ↔ `psdrf_Calculs.R`, etc.) pour faciliter la navigation croisée ; voir le tableau de correspondance dans `python/script/README.md`. La documentation (code, docstrings, docs/) est en **français** — conserver cette langue.

## Commandes

Installation : `py -3 -m pip install -r python/requirements.txt` (Python ≥ 3.10, testé 3.14).

Tests (depuis la racine du dépôt, qui doit être sur le `sys.path` — c'est ce que font les `conftest.py`) :

```bash
python -m pytest                                   # toute la suite
python -m pytest python/script/tests               # tests pipeline
python -m pytest python/template/carnet/tests      # tests carnet
python -m pytest python/script/tests/test_metier_params.py::test_xxx   # un seul test
```

Pipeline complet (voir `docs/commande_powershell.txt` et `python/script/MODE_EMPLOI.md` pour le détail des options). `--project` = racine du dépôt ; `--rep` = dossier campagne `out/{disp}/Campagne{annee}/` :

```bash
py -3 python/script/run_load.py        --project . --disp 35 --cycle 2   # 1-2 import listes+inventaire → pickles
py -3 python/script/run_calculs.py     --rep $REP --disp 35              # 4 calculs dendrométriques
py -3 python/script/run_agreg_arbres.py    --rep $REP --disp 35 --tables @tables   # 5 agrégation placette (TabPla)
py -3 python/script/run_agreg_placettes.py --rep $REP --disp 35 --groups Strate    # 6 agrégation dispositif
py -3 python/script/run_tables2xls.py  --rep $REP --disp 35              # export Excel
py -3 python/template/carnet/run_edit_carnet.py --project . --disp 35 --out-dir $REP --pdf   # carnet PDF
py -3 python/script/run_pkl2rdata.py   --rep $REP                        # pickles → .Rdata
```

La liste des 97 tables (`@tables`) provient de `data/reference_r/tabpla_names_r.txt` (parité R). Sans `--tables`, seules 9 tables d'aperçu sont produites.

## Architecture

**Flux par pickles.** Chaque étape lit/écrit des pickles dans `{rep}/tables/`, dans l'ordre : `psdrfCodes.pkl` (référentiels) + `psdrfDonneesBrutes.pkl` (inventaire) → `psdrfTablesBrutes.pkl` → `psdrfTablesElaboreesPlac.pkl` (`TabPla`, par placette) → `psdrfTablesElaborees.pkl` (`Tableaux`, par dispositif/regroupement). Les `run_*.py` sont de minces CLI au-dessus des modules `psdrf_*.py` (logique) et `*_core.py` (calculs purs). **Chaque exécution écrase le pickle de sortie** : pour plusieurs dispositifs, les passer tous en une fois (`--disp 205 23 42`).

**Deux conventions de chemins** (`io_paths.py`, `campagne_paths.py`) : `--project` pour le code et `data/` de test ; `--rep` pour le dossier de travail d'une analyse (`out/{NumDisp}-{slug}/Campagne{annee}/`), équivalent du `repPSDRF` / `setwd()` du R. L'année de campagne suit la « règle C » = `max(Annee)` de la feuille `Cycles`.

**Imports en package.** Les modules s'importent en `python.script.X` / `python.template.carnet.X` (la racine du dépôt est ajoutée au `sys.path` par les `run_*.py` et les `conftest.py`). Lancer pytest et les scripts depuis la racine. Attention : certains scripts d'entrée commencent par un BOM UTF-8.

**Paramètres métier — `metier_params.py` est la source unique.** Bois vivant (seuil perche→précomptable) : `DiamLim` sinon `Coeff×10` sinon 30 cm. Bois mort (BMP/BMS) : **toujours 30 cm**, `DiamLim` ne s'applique pas. Catégories PER/PB/BM/GB/TGB issues de l'onglet `Cat` de `PsdrfListes.xlsx` (repli national 17,5/27,5/47,5/67,5). Détail et historique des décisions : `docs/synthese_decisions_migration.md`.

**Identifiants d'arbres.** `IdArbre` est unique sur l'ensemble d'un `run_load` (tous classeurs) ; `IdArbreLocal` numérote `1..n` par `NumDisp` et correspond aux références R calculées dispositif par dispositif. Pour comparer aux `.Rdata` de référence, utiliser `IdArbreLocal` ou `validate_load.py`.

**Carnet PDF** (`python/template/carnet/`) : `psdrf_edit_carnet.py` assemble un contexte (`context.py`) et des chapitres (`chapitres/psdrf_*.py` : BV, BM, Rege, CodeEco, Evolution…) en LaTeX via Jinja2 (`python/template/latex/preambule.tex`). Les tables/colonnes attendues sont spécifiées dans `docs/contrat_donnees_carnet.md`.

## Validation contre le R

Les scripts `compare_*.py` (et `pyreadr`/`rdata`) comparent les sorties Python aux `.Rdata`/pickles de référence dans `data/reference_r/`. Lancer `python python/script/compare_reference.py` pour vérifier la parité (dispositifs 205 et 23). R n'est nécessaire **que** pour ces comparaisons, pas pour traiter de nouvelles données.

## Entrées / sorties

- `data/listes/PsdrfListes.xlsx` — référentiels administrateur (essences, tarifs, dispositifs, `Cat`, `EssReg`…).
- `data/inventaires/{NumDisp}-Libellé.xlsx` — un classeur par dispositif ; le numéro avant le tiret est le `NumDisp` (`--disp`).
- `out/` — toutes les sorties (ignoré par git), par dispositif et campagne.
