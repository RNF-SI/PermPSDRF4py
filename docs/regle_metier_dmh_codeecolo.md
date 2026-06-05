# Règle métier — codes écologiques (DMH / CodeEcolo)

**Statut :** validée pour la migration Python (parité avec le carnet R historique)  
**Date :** juin 2026  
**Périmètre :** calculs, agrégations, chapitre « Dendromicrohabitats » du carnet PDF

---

## 1. De quoi parle-t-on ?

Sur une placette, un arbre peut porter un ou plusieurs **micro-habitats** (codes DMH, colonne `CodeEcolo`).

Parfois, plusieurs codes sont saisis **sur une seule ligne**, par exemple :

- `efi EP11-EP21` → en réalité **deux** habitats : `efi EP11` et `efi EP21`

Le logiciel doit **séparer** ces codes pour les compter et les afficher dans les graphiques du carnet.

---

## 2. Décision retenue (logique historique R)

Nous **conservons la logique initiale du protocole R** :

> **Chaque code unitaire hérite de toutes les mesures de l’arbre d’origine**  
> (densité `Nha`, volume `Vha`, etc.) — on parle de **« duplication pleine »**.

### Exemple simple

Un arbre compte pour **10 tiges/ha** et porte les codes `EP11` et `EP21` sur la même saisie :

| Après découpe | Nha affiché pour ce code |
|---------------|-------------------------|
| `EP11`        | 10                      |
| `EP21`        | 10                      |

Si l’on **additionne** les deux lignes, on obtient **20** — ce n’est **pas** le nombre réel de tiges à l’hectare, mais **deux lectures du même arbre**, une par micro-habitat.

C’est **voulu** : chaque habitat est analysé comme si l’arbre le portait entièrement.

---

## 3. Ce que ce n’est pas

- Ce n’est **pas** une répartition à parts égales (pas de 5 + 5 dans l’exemple ci-dessus).
- Ce n’est **pas** un décompte d’arbres distincts par code dans les totaux bruts.
- Ce n’est **pas** une erreur de double saisie : c’est la **règle métier** du PSDRF historique.

Toute évolution vers une autre logique (partage, décompte unique) devra être **décidée et documentée** avant modification du code ou du carnet.

---

## 4. Où s’applique la règle dans le projet

| Étape | Rôle |
|-------|------|
| **Calculs** (`calculs_core.py`, table `Codes`) | Découpe des codes composites ; une ligne par code unitaire, mesures complètes. |
| **Agrégation placettes** (`agreg_core.py`, population `Codes`) | Même découpe si besoin (garde-fou idempotent). |
| **Carnet PDF** (`template/carnet/psdrf_CodeEco.py`) | Graphiques et tableaux DMH à partir des tables agrégées. |

Module technique commun : `scripts/PermPSDRF2_py/codeecolo_split.py`  
→ une même façon de découper ; **pas de découpe en double** sur un code déjà unitaire (voir § 5).

Références R historiques : `scripts/PermPSDRF2/psdrf_Calculs.R`, `template/psdrf_CodeEco.Rnw`.

---

## 5. Découpe technique (sans changer la règle métier)

- Un code **composite** (`EP11-EP21`, `efi EP11-EP21`, etc.) est **éclaté une fois** en codes unitaires.
- Un code **déjà unitaire** (`efi EP11`) **n’est pas re-découpé** si le traitement repasse dessus.
- Les séparateurs reconnus entre unités : `-`, `+`, `/`, `;`, `|` (et préfixe de codification type `efi`, `prosilva`, etc.).

Cela évite les bugs de **triple comptage** tout en gardant la **duplication pleine** voulue.

---

## 6. Comment lire le carnet PDF

### Graphiques « par code » ou « par catégorie de diamètre »

- Chaque barre ou secteur correspond à un **micro-habitat** (ou une combinaison affichée).
- Les valeurs (`Nha`, parts en %) décrivent la **contribution des arbres porteurs de ce code**, selon la règle duplication pleine.
- **Ne pas** interpréter la somme de toutes les barres comme le total de tiges du peuplement.

### Codes rares (< 1 % du total)

- Seuil d’affichage : codes sous **1 %** peuvent être regroupés ou masqués (comme en R).
- Les intervalles de confiance peuvent être **non calculables** (`NC`) si peu de placettes — comportement normal, pas un défaut du PDF.

### Légendes catégories de diamètre (PER, PB, BM…)

- **Perches (PER)** : 7,5 à 17,5 cm  
- **Précomptables** : au-delà de 17,5 cm (hors taillis)  
- (Distinct du seuil **30 cm**, qui concerne le **bois mort sur pied**, pas les perches de franc-pied.)

---

## 7. Exemples de saisie et résultat attendu

| Saisie terrain / Excel | Codes unitaires retenus | Nha sur chaque code (arbre = 10) |
|------------------------|-------------------------|-----------------------------------|
| `efi EP11`             | `efi EP11`              | 10                                |
| `efi EP11-EP21`        | `efi EP11`, `efi EP21`  | 10 chacun                         |
| `EP11-EP21`            | `EP11`, `EP21`          | 10 chacun                         |

---

## 8. Qui valide une évolution ?

Toute proposition de changement (répartition, décompte unique, autre seuil) doit être :

1. **Validée par le métier** (protocole PSDRF / responsables inventaire)  
2. **Mise à jour dans ce document**  
3. **Accompagnée** de tests de non-régression R/Python et de relecture des chapitres CodeEco du carnet

---

## 9. Résumé en une phrase

**Un arbre avec plusieurs micro-habitats est compté une fois par habitat, avec toute sa densité/volume à chaque fois — comme dans le carnet R historique ; on ne fusionne pas les codes pour faire un total « arbres » sur les graphiques DMH.**
