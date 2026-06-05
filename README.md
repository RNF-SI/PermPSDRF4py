# PermPSDRF v4 (Python + R)

## Arborescence

```
docs/          Documentation
data/          Entrées (listes, inventaires, références test)
out/           Sorties : out/{NumDisp}-{nom}/Campagne{annee}/tables|carnet|remesure
r/             Code R (script/ + template/)
python/        Code Python (script/ + template/)
```

## Python — lancement

Depuis la racine du dépôt (ajouter au `PYTHONPATH` ou lancer depuis ici) :

```powershell
# Import listes + inventaire → campagne
py -3 python/script/run_load.py --project . --disp 35 --cycle 2

# Calculs
py -3 python/script/run_calculs.py --rep out/35-Ballons_Comtois/Campagne2026/

# Carnet PDF
py -3 python/template/carnet/run_edit_carnet.py --project . --disp 35 --out-dir out/35-Ballons_Comtois/Campagne2026/ --pdf
```

```powershell
py -3 -m pip install -r python/requirements.txt
```

Voir `docs/organisation_depot.md`, `docs/commande_powershell.txt` et `python/script/MODE_EMPLOI.md`.
