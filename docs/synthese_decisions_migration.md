# Synthèse des décisions — migration PSDRF (Python)

Document de clôture des travaux d’alignement et de maintenance menés sur le pipeline Python (`scripts/PermPSDRF2_py/`, `template/carnet/`).  
**Implémentation technique des seuils :** `scripts/PermPSDRF2_py/metier_params.py`.

Voir aussi : [organisation_depot.md](organisation_depot.md), [contrat_donnees_carnet.md](contrat_donnees_carnet.md), [regle_metier_dmh_codeecolo.md](regle_metier_dmh_codeecolo.md).

---

## 1. Sources des paramètres métier

| Donnée | Fichier source | Import Python |
|--------|----------------|---------------|
| Codes et référentiels (`CodeEssence`, `CodeEcologie`, `CodeDurete`, `CodeEcorce`, `CodeTypoArbres`, `Tarifs`, `EssReg`, …) | **PsdrfListes.xlsx** (ex. `PSDRFliste.xls`) | `psdrf_codes.py` → `tables/psdrfCodes.pkl` → `codes[...]` |
| Seuils de **catégories** de diamètre PB, BM, GB, TGB par dispositif | PsdrfListes — onglet **Cat** | `codes["Cat"]` |
| **DiamLim**, **Coeff** (échantillonnage par placette / cycle) | **Classeur Excel du dispositif** — feuille **Cycles** | `psdrf_xls2data.py` → `psdrfDonneesBrutes.pkl` |
| Diamètre minimal perche (7,5 cm), bois mort à 30 cm, rayons 10/20 m, etc. | **Protocole PSDRF** (valeurs fixes, comme en R) | `metier_params.py` |

L’onglet **Suivi** de PsdrfListes peut contenir des copies administratives de `DiamLim` / `Coeff` ; en production le pipeline s’appuie sur la feuille **Cycles** du classeur d’inventaire.

---

## 2. Règles de seuils retenues

### Bois vivant (arbres, perches, précomptables, taillis)

Seuil de passage perches → précomptables et logique d’échantillonnage Nha (angle fixe) :

1. **DiamLim** renseigné → utiliser **DiamLim**
2. sinon **Coeff** renseigné → utiliser **Coeff × 10**
3. sinon → **30 cm** par défaut

Fonction : `living_wood_precomptable_threshold_series()`.

Les **catégories** PER / PB / BM / GB / TGB (tableaux, graphiques) restent basées sur l’onglet **Cat** des listes (avec repli sur les seuils nationaux 17,5 / 27,5 / 47,5 / 67,5 si absent).

### Bois mort (BMP debout, BMS au sol)

- Seuil **toujours 30 cm** pour le découpage inf/sup et les règles associées.
- **DiamLim ne s’applique pas** au bois mort (`DIAM_BM_SPLIT = 30`).

---

## 3. Décisions par chantier (OPS)

### Réalisé et conservé

| Réf. | Décision |
|------|----------|
| OPS-001 | Frontière BMP inf/sup au diamètre **30 cm** (Diam &lt; 30 / ≥ 30). |
| OPS-002 | Légendes perches / précomptables alignées sur le protocole (textes carnet). |
| OPS-003–008 | Corrections ciblées (CodeEco, DMH, contrat carnet, regroupements, messages données insuffisantes, etc.). |
| OPS-010 | Politique de **fallback homogène** pour l’évolution (Placettes + Arbres obligatoires ; BMP, Perches, Taillis, BMSsup30 optionnels). |
| OPS-011 | **Option A** : masquage des sections carnet **Hauteurs** et **État sanitaire** PSDRFMA (pas de placeholders). |
| OPS-013 | Garde-fou **EssReg** sur les exports / BM (éviter essences non regroupées). |
| OPS-021 | Factorisation utilitaires carnet (`carnet_utils.py` : `_pick_cycle`, `_safe_slug`). |
| OPS-023 | Centralisation des paramètres dans **`metier_params.py`** ; branchement calculs, agrégation BMP, annexes, légendes BV. |

### Reporté ou abandonné (choix équipe)

| Réf. | Décision |
|------|----------|
| OPS-009 | **Conserver** le traitement Python **multi-cycles** ; ne pas imposer le mode strict 2 cycles du R. |
| OPS-012 | **Pas de ligne CV** dans les tableaux du carnet. |
| OPS-014–020 | Vérifications **manuelles** préférées (tests auto complémentaires, comparaison campagnes R/Python, golden PDF, etc.). |
| OPS-022 | Factorisation accrétement BV/BMP/BMS dans `calculs_core.py` — **plus tard**. |

---

## 4. Périmètre arrêté

- Pipeline calculs + carnet : alignements ci-dessus **validés** pour cette phase.
- Pas d’engagement sur OPS-022 ni sur une parité PDF stricte R/Python sans campagne de contrôle dédiée.
- Les commits Git ne sont créés **que sur demande explicite**.

---

## 5. Fichiers utiles

| Fichier | Rôle |
|---------|------|
| `scripts/PermPSDRF2_py/metier_params.py` | Seuils, sources, masques perches/précomptables |
| `scripts/PermPSDRF2_py/tests/test_metier_params.py` | Tests unitaires des règles vivant / mort |
| `docs/contrat_donnees_carnet.md` | Contrat tables/colonnes pour le carnet PDF |
| `template/carnet/carnet_texts.py` | Textes ; `cat_bois_footnote()` lit les seuils Cat si disponibles |

*Dernière mise à jour : juin 2026 — clôture session migration.*
