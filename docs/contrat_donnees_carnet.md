# Contrat de données — Carnet PSDRF (Python)

Ce document définit **quelles tables** (et quelles colonnes minimales) sont attendues par les templates Python du carnet dans `template/carnet/`, ainsi que les **règles de filtrage par cycle** et les **fallbacks**.

Objectif : permettre à l’équipe de diagnostiquer rapidement un carnet incomplet (tables manquantes / colonnes absentes) et de stabiliser les entrées/sorties.

**Décisions générales migration / paramètres métier :** voir [synthese_decisions_migration.md](synthese_decisions_migration.md).

---

## 1) Entrées standard du carnet (context)

Les templates consomment principalement :

- **Tables élaborées (regroupées dispositif)** : `ctx.tables_elab["Tableaux"]` (dict de DataFrame)
- **Tables élaborées (placettes)** : `ctx.tables_elab_plac["TabPla"]` (dict de DataFrame)
- **Tables brutes** : `ctx.tables_brutes` (dict de DataFrame) et/ou `ctx.donnees` (fallback brut)
- **Codes / référentiels** : `ctx.codes` (DataFrame de codes : essences, regroupements, DMH…)
- **Placettes** : `ctx.donnees["Placettes"]` (pour déduire regroupements et comptage placettes)

**Convention tables** : les tables sont nommées `psdrfDisp…` (global dispositif) ou `psdrfDisp{Groupe}…` (par regroupement).

**Filtrage cycle** : la plupart des sections « bilan » filtrent `Cycle == ctx.bilan_cycle` quand la colonne `Cycle` existe.

---

## 2) Chapitre BV — Bois vivant (`template/carnet/psdrf_BV.py`)

### Sources attendues (bilan dispositif)

Tables principales (dans `Tableaux`) :

- `psdrfDispTot_`
- `psdrfDispTot_Cat`
- `psdrfDispFpied_Cat` (**Perches de franc-pied** : `Cat == "PER"`)
- `psdrfDispDen_` (**Précomptables de franc-pied**)
- `psdrfDispTaillis_`
- `psdrfDispTot_Classe`, `psdrfDispFpied_Classe`, `psdrfDispTaillis_Classe`
- `psdrfDispFpied_EssenceCat`, `psdrfDispDen_Essence`, `psdrfDispTaillis_Essence`
- `psdrfDispRege_Essence`
- `psdrfDispTot_EssReg`, `psdrfDispTot_EssRegCat`

Tables placettes (dans `TabPla`) :

- (utilisées pour figures de variabilité) : `psdrfPla…` (voir appels `ctx.tables_elab_plac.get("TabPla", {})`)

### Colonnes minimales (indicatives)

- Identifiants : `NumDisp`, `Cycle` (quand présent)
- Mesures : `Nha`, `Gha`, `Vha`
- Stats : `Er_Nha`, `Er_Gha`, `Er_Vha` et/ou `IC95_inf_*`, `IC95_sup_*`
- Métier : `Cat` (PER/PB/BM/GB/TGB), `Essence`, `EssReg` (selon tables)
- Qualité : `NbrePlacettes`

### Fallbacks et comportements

- **Si `psdrfDispDen_` est absent**, BV reconstruit les « Précomptables » depuis `psdrfDispTot_Cat` en sommant `Cat ∈ {PB,BM,GB,TGB}` (cf. notes « fallback depuis classes PB->TGB »).
- **Si une table attendue est absente**, la section ajoute des notes « … indisponible (table … absente) » ou affiche un bloc « Pas de données inventoriées » selon le contexte.

### Analyse par regroupement (Strate/Habitat/Groupe…)

- Le regroupement est dérivé de `Placettes` (colonne de groupe + `NumPlac`).
- Si `plot_count < 2` : message « Nombre insuffisant de placettes… »
- Si les tables `psdrfDisp{Groupe}…` existent mais **n’ont pas la colonne de groupe**, le carnet **n’affiche pas** l’analyse de groupe et affiche :
  **« Jeux de données insuffisants pour réaliser les calculs. »** (OPS-006)

### Sections PSDRFMA — Hauteurs / État sanitaire (OPS-011, option A)

- Affichées seulement si le dispositif est monitor **PSDRF Alluvial** ou **PFA** (`CyclesCodes.Monitor`, parité `Eval_PSDRFMA` en R) **et** que les données permettent le rendu (`_bv_psdrfma_hauteurs_ready` / `_bv_psdrfma_etat_sanitaire_ready`).
- **Tant que le portage Python n’est pas fait** : les sous-sections sont **absentes** du PDF (pas de figure vide ni de texte « non branché »).
- Futur portage R (réf. `template/psdrf_BV.Rnw`) :
  - **Hauteurs** : `Arbres` avec `Diam`, `Haut`, `HautV`, `Essence` + référentiel couleurs essences ;
  - **État sanitaire** : agrégat précomptables par `CodeSanit` (équivalent `grouped_results_of_Den_by_CodeSanit`).

---

## 3) Chapitre BM — Bois mort (`template/carnet/psdrf_BM.py`)

### Sources attendues (bilan dispositif)

Tables principales (dans `Tableaux`) :

- `psdrfDispBM_`
- `psdrfDispBM_Classe`
- `psdrfDispBM_EssRegClasse`
- `psdrfDispBMP_Classe`, `psdrfDispBMP_ClasseType`
- `psdrfDispTot_Classe`
- `psdrfDispTot_EssenceClasse`
- `psdrfDispBM_StadeDStadeE`
- `psdrfDispBM_Essence`

Tables placettes (dans `TabPla`) :

- `psdrfPlaBM_` (et variantes `psdrfPla{Groupe}BM_` si disponible)

### Colonnes minimales (indicatives)

- Identifiants : `NumDisp`, `Cycle`, (éventuellement `Classe`, `EssReg`, `Essence`)
- Mesures BM : `BMSinf`, `BMSsup`, `BMPinf`, `BMPsup`, `VhaBMT`
- Stats : `Er_*` et/ou `IC95_*`

### Fallbacks et comportements

- `psdrfPla{Groupe}BM_` : si absent pour un groupe, BM retombe sur `TabPla` global (c’est un fallback **placettes**, distinct du fallback « tables groupées »).
- Analyse par regroupement : même règles que BV (placettes < 2 → message ; colonne groupe absente → « Jeux de données insuffisants… »).

### Garde-fou EssReg (OPS-013)

- **Total dispositif** : uniquement `psdrfDispBM_` (`VhaBMT`), pas la somme brute de `psdrfDispBM_EssReg` / `psdrfDispBM_EssRegClasse`.
- **Agrégations autorisées** sur `psdrfDispBM_EssRegClasse` :
  - `groupby("EssReg")` → composition (camembert) ;
  - `groupby("Classe")` → structure / ratio par classe (ou table `psdrfDispBM_Classe`).
- **Interdit** : sommer toutes les lignes EssReg×Classe pour un « total » (double comptage).
- Implémentation : `template/carnet/bm_essreg_guard.py` ; exports Excel annotés via `psdrf_tables2xls.py`.

---

## 4) Chapitre CodeEco / DMH (`template/carnet/psdrf_CodeEco.py`)

### Sources attendues (bilan dispositif)

Tables principales (dans `Tableaux`) :

- `psdrfDispCodes_CodeEcolo` (principal)
- `psdrfDispCodes_CatCodeEcolo`
- `psdrfDispTot_CatCodeEcolo` (fallback robuste)
- `psdrfDispCodes_` (tables annexes éventuelles)

### Colonnes minimales (indicatives)

- Identifiants : `Cycle`
- Métier : `CodeEcolo`, `Cat`
- Mesures : `Nha`, `Er_Nha`, `NbrePlacettes`

### Fallbacks et comportements

- Si `psdrfDispCodes_CodeEcolo` est vide/absent, fallback sur `psdrfDispTot_CatCodeEcolo` (agrégation par `CodeEcolo`).
- Les codes composites sont éclatés selon la règle métier DMH (duplication pleine) via `scripts/PermPSDRF2_py/codeecolo_split.py`.
- Analyse par regroupement : même règles que BV (placettes < 2 → message ; colonne groupe absente → « Jeux de données insuffisants… »).

Référence métier : `docs/regle_metier_dmh_codeecolo.md`.

---

## 5) Chapitre Régénération (`template/carnet/psdrf_Rege.py`)

### Sources attendues (bilan dispositif)

Tables principales (dans `Tableaux`) :

- `psdrfDispRege_`
- `psdrfDispRege_EssReg`
- `psdrfDispRege_EssRegPar`
- `psdrfDispRege_Essence`

Tables brutes (compléments)

- `ctx.tables_brutes["Reges"]` / `ctx.donnees["Reges"]` (abroutissement : si absent, section abroutissement « indisponible »)

### Colonnes minimales (indicatives)

- `EssReg` + `Recouv`, `Classe1Ha`, `Classe2Ha`, `Classe3Ha` (figure stades)
- `NbrePlacettes`, `Er_*` / `IC95_*` selon figures

### Fallbacks et comportements

- Si données stades vides : « Pas de données renseignées. »
- Abroutissement : si données brutes absentes/non calculables : message dédié « sortie abroutissement indisponible ».
- Analyse par regroupement : mêmes règles que BV (placettes < 2 → message ; colonne groupe absente → « Jeux de données insuffisants… »).

---

## 6) Chapitre Conservation (radar) (`template/carnet/psdrf_Conservation.py`)

### Sources attendues (bilan dispositif)

Tables principales (dans `Tableaux`) :

- `psdrfDispFpied_`, `psdrfDispFpied_Classe`
- `psdrfDispTaillis_`, `psdrfDispTaillis_Classe`
- `psdrfDispBMP_`, `psdrfDispBMS_`, `psdrfDispBM_`
- `psdrfDispBM_StadeD`

### Colonnes minimales (indicatives)

Selon axes radar : volumes BM, part BM>30, diversité classes, présence stades pourriture, part TGB, etc.

### Particularité regroupement

`_effective_group_columns()` peut **replier** automatiquement sur `Strate/Habitat/Groupe…` si les colonnes demandées ne sont pas disponibles sur `Placettes`.

### Comportements

Si tables insuffisantes : message « Données insuffisantes pour le radar de conservation. »

---

## 7) Chapitre IGN (optionnel) (`template/carnet/psdrf_IGN.py`)

### Activation

- `ctx.include_ign` doit être vrai
- les fichiers IGN doivent être présents (contrôle `ign_data_files_present`)

### Sources attendues

- Tables PSDRF (dans `Tableaux`) via `_subset_ign_tables(...)`
- Références IFN chargées depuis `ctx.ign_data_dir`

### Comportements

- Si variables site vides : « Données PSDRF insuffisantes pour la comparaison IGN. »
- Si aucune correspondance IFN : message dédié.
- Analyse par regroupement : uniquement seuil placettes (<2 → message). (Pas de fallback OPS-006 ici car `_subset_ign_tables` filtre autrement.)

---

## 8) Partie Évolution (≥ 2 cycles) (`template/carnet/psdrf_Evolution.py` + `psdrf_Evol_*.py`)

### Condition d’affichage

La partie Évolution n’est générée que si le dispositif a **au moins 2 cycles** (`get_disp_cycles`).

### BV évolution / BM évolution

- Consomment `ctx.tables_elab["Tableaux"]` filtré par cycles (`evol_all_cycles`, `_filter_cycles`).
- **Politique de repli homogène** (`template/carnet/psdrf_Evol_common.py`, `_pick_tableau_or_rebuild`) :
  - table élaborée présente → utilisation directe ;
  - table absente ou vide → recalcul depuis `tables_brutes` + `warnings.warn` explicite ;
  - tables concernées : classes BV (`psdrfDispFpied_Classe`, `psdrfDispTot_Classe`, …), composition (`psdrfDispTot_EssRegClasse`), sources dendrométriques BV (`psdrfDispDen_`, `psdrfDispTaillis_`), BM (`psdrfDispBM_`, `psdrfDispBM_Classe`, `psdrfDispBM_EssReg`, …).

### Flux évolution

Consomme **principalement des tables brutes** (`resolve_evol_flux_inventory`) :

- **Obligatoire** : `Placettes`, `Arbres` (sur la paire de cycles) — sinon message PDF *« Jeux de données insuffisants pour la section Flux (…) »*.
- **Optionnel** : `BMP`, `Perches`, `Taillis`, `BMSsup30` — si absent ou vide sur la paire : avertissement journalisé, cadre vide aligné sur les colonnes `Arbres`, note de bas de page *« Données Flux partielles »*, section générée quand même (flux vivants / mortalité arbres ; flux sol à zéro si `BMSsup30` manquant).

---

## 9) Checklist contractuelle (à automatiser)

À terme, ajouter un contrôle “contrat” avant rendu PDF :

- présence des tables requises par chapitre,
- présence des colonnes minimales,
- cohérence des cycles (`Cycle` présent et filtrable),
- détection des fallbacks activés (journaliser + compteur).

