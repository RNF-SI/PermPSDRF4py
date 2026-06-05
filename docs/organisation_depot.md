# Organisation du dépôt — PermPSDRF v4

## Racine (5 dossiers)

| Dossier | Rôle |
|---------|------|
| `docs/` | Documentation métier et migration |
| `data/` | Entrées : `listes/PsdrfListes.xlsx`, `inventaires/*.xlsx`, `reference_r/` |
| `out/` | Toutes les sorties par dispositif et campagne |
| `r/` | Pipeline R : `script/` (calculs), `template/` (PDF .Rnw) |
| `python/` | Pipeline Python : `script/` (calculs), `template/` (PDF carnet) |

## Sorties `out/`

```
out/
└── 35-Ballons_Comtois/           # {NumDisp}-{slug} — même règle que les noms PDF
    └── Campagne2026/             # max(Annee) sur Cycles pour le cycle (règle C)
        ├── .campagne_meta.json
        ├── tables/               # pickles, exports intermédiaires
        ├── carnet/               # .tex, figures, PDF
        └── remesure/             # livrables remesure (dossier réservé)
```

- **Un dossier `Campagne{annee}` par cycle** : un recalcul met à jour le même dossier (pas de copie v2).
- **`--rep`** des scripts Python = chemin du dossier campagne (`…/Campagne2026/`).
- **`--project`** = racine du dépôt (`PermPSDRF4py/`).

## Python

- `python/script/` : import, calculs, agrégation, `metier_params.py`, `campagne_paths.py`, `run_*.py`
- `python/template/carnet/` : shell LaTeX, contexte, `chapitres/*.py` (BV, BM, …)
- `python/template/latex/preambule.tex`

## R

- `r/script/` : fichiers `.R` à plat (ex- `scripts/PermPSDRF2/`)
- `r/template/` : fichiers `.Rnw` du carnet R
- `r/psdrf_Load_V4.R` : point d’entrée

## Historique / nettoyage

Voir [nettoyage_racine.md](nettoyage_racine.md) : détail des déplacements depuis l’ancienne racine (`tables/`, `template/`, `scripts/`, etc.).
