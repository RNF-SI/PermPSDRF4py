# PermPSDRF — version Python

Miroir de `scripts/PermPSDRF2/` (R). Les noms de fichiers et de fonctions reprennent ceux du protocole PSDRF pour faciliter la navigation entre les deux langages.

## Correspondance R ↔ Python

| R (`PermPSDRF2/`) | Python (`PermPSDRF2_py/`) | Rôle |
|-------------------|---------------------------|------|
| `annexes.R` | `annexes.py` | Utilitaires (combinaisons, styles, etc.) |
| `psdrf_Codes.R` | `psdrf_codes.py` | Import `PsdrfListes.xlsx` → `tables/psdrfCodes.pkl` |
| `psdrf_Xls2Rdata.R` | `psdrf_xls2data.py` | Import classeurs inventaire → `psdrfDonneesBrutes.pkl` |
| `psdrf_Verif.R` | `psdrf_verif.py` | Rapport de vérification |
| `psdrf_Calculs.R` | `psdrf_calculs.py` | Nha, Gha, Vha, accroissements, BMS, régen… |
| `psdrf_AgregArbres.R` | `psdrf_agreg_arbres.py` | Agrégation par placette → `psdrfTablesElaboreesPlac.Rdata` |
| `psdrf_AgregPlacettes.R` | `psdrf_agreg_placettes.py` | Agrégation par ensemble → `psdrfTablesElaborees.Rdata` |
| `psdrf_Tables2Xls.R` | `psdrf_tables2xls.py` | Export Excel |
| `psdrf_ShapesPlac.R` | `psdrf_shapes_plac.py` | Shapefiles SIG |
| `psdrf_EditCarnet.R` | `psdrf_edit_carnet.py` | Carnet PDF (`template/psdrf_Carnet_V3.Rnw`) |
| `psdrf_EditFichesRem.R` | `psdrf_edit_fiches_rem.py` | Fiches remesure PDF |
| `psdrf_EditPlansArbres.R` | `psdrf_edit_plans_arbres.py` | Plans d’arbres |
| `psdrf_ClasseurRem.R` | `psdrf_classeur_rem.py` | Classeurs remesure terrain |
| `psdrf_Widgets.R` | *(plus tard : CLI ou GUI)* | Interface graphique R |
| `psdrf_Load_V2.R` (racine) | `psdrf_load_v2.py` (racine) | Point d’entrée |

## Données de test

```
data/
  PsdrfListes.xlsx
  205-Fond Mont Joye.xlsx      # 1 cycle, peu de placettes
  23-Massif du Grand Ventron.xlsx
  tables/
    205-tables/                # sorties R de référence (calculs faits)
      psdrfTablesBrutes.Rdata
      psdrfTablesElaboreesPlac.Rdata
      psdrfTablesElaborees.Rdata
    23-tables/                 # idem, 2 cycles, gros volume
```

En production (comme en R), le répertoire de travail `repPSDRF` contient un sous-dossier `tables/` avec les mêmes noms de fichiers.

### IdArbre (lien permanent inter-cycles)

- **`IdArbre`** : numéro global unique sur tous les classeurs importés dans un même `run_load` (comme `1:n` sur l’ensemble des `IdArbres` en R).
- **`IdArbreLocal`** : numérotation `1..n` **à l’intérieur de chaque `NumDisp`** ; c’est la valeur présente dans les exports R de référence calculés **dispositif par dispositif** (`data/tables/23-tables/`, etc.).
- Si vous importez `205` puis `23`, les `IdArbre` du 23 sont décalés de 775 par rapport à une référence R du 23 seul — les calculs restent corrects ; pour comparer les `.Rdata` de test, utiliser `IdArbreLocal` ou `validate_load.py`.

### Table `Codes` (dendromicrohabitats)

Produite par `calculs_dmh` à partir des champs `CodeEcolo` / `Ref_CodeEcolo` (arbres + perches). Validée contre les références R : **205** (941 lignes) et **23** (7 443 lignes), clés et `Vha` alignés.

**Règle métier (duplication pleine, parité R) :** [docs/regle_metier_dmh_codeecolo.md](../../docs/regle_metier_dmh_codeecolo.md)

### Contrat de données du carnet (templates)

Le carnet Python (`template/carnet/`) attend un ensemble de tables et colonnes (avec règles de fallback) documenté ici :  
[`docs/contrat_donnees_carnet.md`](../../docs/contrat_donnees_carnet.md)

## Mode d’emploi (nouvelles données, pipeline CLI)

Voir **[MODE_EMPLOI.md](MODE_EMPLOI.md)** : installation, structure du répertoire de travail, commandes `run_load` → `run_calculs` → `run_agreg_*`, lecture des pickles, comparaison R optionnelle.

## Installation

```bash
pip install -r requirements.txt
```

## Vérifier les références R (205 / 23)

```bash
python scripts/PermPSDRF2_py/compare_reference.py
```

## Point d’entrée (équivalent `psdrf_Load_V2.R`)

```bash
python psdrf_load_v2.py --rep . --help
```

Ordre du pipeline (identique à l’interface R) :

1. `psdrf_codes`
2. `psdrf_xls2data`
3. `psdrf_verif`
4. `psdrf_calculs`
5. `psdrf_agreg_arbres` — `python scripts/PermPSDRF2_py/run_agreg_arbres.py --rep data --disp 205 23`
6. Comparer `TabPla` vs R : `python scripts/PermPSDRF2_py/compare_agreg_arbres.py --rep data --disp 205` (97 tables, liste `data/tables/205-tables/tabpla_names_r.txt`)
7. `psdrf_agreg_placettes` — `python scripts/PermPSDRF2_py/run_agreg_placettes.py --rep data --disp 205`
8. Comparer `Tableaux` vs R : `python scripts/PermPSDRF2_py/compare_agreg_placettes.py --rep data --disp 205` (97/97 OK si `TabPla` à jour pour le dispositif)
9. sorties : `psdrf_tables2xls`, `psdrf_shapes_plac`, `psdrf_edit_carnet`, outils remesure

## Documentation projet

- [Synthèse des décisions (migration Python)](../../docs/synthese_decisions_migration.md) — OPS, seuils métier, sources listes / dispositif
- [Contrat de données carnet](../../docs/contrat_donnees_carnet.md)
- [Règle DMH / Code écologie](../../docs/regle_metier_dmh_codeecolo.md)
