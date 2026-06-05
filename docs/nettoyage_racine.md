# Nettoyage de la racine (juin 2026)

La racine ne contient plus que : `docs/`, `data/`, `out/`, `r/`, `python/`, `README.md`, `.gitignore`.

## Déplacé

| Ancien emplacement | Nouveau |
|--------------------|---------|
| `PsdrfListes.xlsx`, `data/PsdrfListes.xlsx` | `data/listes/` |
| `data/*.xlsx` (inventaires) | `data/inventaires/` |
| `data/tables/*-tables/`, pickles de test | `data/reference_r/` |
| `tables/` (racine) : `.Rdata`, `.pkl` | `data/reference_r/snapshot_racine_tables/` |
| `tables/IGN/` | `data/reference_r/IGN/` |
| `template/*.Rnw`, `Figures/` | `r/template/` |
| `template/Archives PSDRF_IGN/` | `r/template/archives/` |
| `template/*.Rmd`, `Script_*.R` | `r/script/` |
| `Archives/` (notes projet) | `docs/archives/` |
| `commande_powershell.txt` | `docs/commande_powershell.txt` (chemins v4) |
| `requirements.txt` | `python/requirements.txt` |

## Supprimé (obsolète ou régénérable)

- `psdrf_Load_V2.R`, `psdrf_load_v2.py` → remplacés par `r/psdrf_Load_V4.R`, `python/psdrf_load_v4.py`
- `PermPSDRF3.Rproj` à la racine → `r/PermPSDRF4.Rproj`
- `.RData`, `.Rhistory` (session R locale)
- `Doublons_BMSsup30.xlsx` (régénéré par les calculs si besoin)
- Dossiers `scripts/`, `template/` (anciens chemins Python/R)
- `.pytest_cache/`

## `out/` non restructuré automatiquement

Les sorties existantes (`out/35-…/carnet/` sans `Campagne{annee}/`) restent en place ; le code les lit encore (mode legacy). Pour la nouvelle convention, créer ou utiliser `out/{disp}/Campagne{annee}/`.
