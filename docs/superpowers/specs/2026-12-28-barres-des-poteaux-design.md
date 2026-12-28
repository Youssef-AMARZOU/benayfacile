# Choix des barres et nombre de cadres des poteaux — conception

Statut : proposé, en attente d'accord. Aucun calcul n'est modifié.

Valeurs réglementaires : le texte officiel du RPS 2000 v2011 n'a pas pu être consulté. Tout ce qui est marqué
*(à vérifier)* doit être lu dans le texte officiel, avec son article, avant de coder.

## Ce qui ne va pas aujourd'hui

**1. Des barres trop fines sont « Vérifié ».** `choisir_barres` essaie les diamètres à partir de HA8. Dans l'exemple
R+4, 27 poteaux 30×30 sur 45 reçoivent 10 HA8, alors que le plan écrit « Ø < 12 mm : non conforme RPS 2011 ».
Le seuil n'existe que dans le dessin (`alerte_diametre`), pas dans `referentiels/rps.json`.

**2. Des barres beaucoup trop grosses.** Pour moins de 4 barres, le moteur garde le diamètre choisi et passe à 4.
Comme il préfère la plus grosse barre, il peut retenir 2 HA32, puis 4 HA32.

| Section | As calculée (cm²) | Aujourd'hui | HA8 et HA10 simplement interdits | Règle proposée |
|---|---|---|---|---|
| 25×25 | 4,00 | 4 HA16 = 8,04 | 4 HA16 = 8,04 | 4 HA12 = 4,52 |
| 30×30 | 4,80 | 10 HA8 = 5,03 | **4 HA32 = 32,17** | 4 HA14 = 6,16 |
| 25×40 | 5,20 | **4 HA32 = 32,17** | **4 HA32 = 32,17** | 4 HA14 = 6,16 |
| 30×40 | 5,60 | 4 HA20 = 12,57 | 4 HA20 = 12,57 | 4 HA14 = 6,16 |
| 40×40 | 6,40 | 6 HA12 = 6,79 | 6 HA12 = 6,79 | 6 HA12 = 6,79 |
| 50×50 | 8,00 | 4 HA16 = 8,04 | 4 HA16 = 8,04 | 4 HA16 = 8,04 |

Interdire seulement HA8 et HA10 aggraverait donc le défaut : les deux points se corrigent ensemble.

**3. Il manque parfois un cadre dans la nomenclature.** `cadres_poteau` compte au plus un cadre de moins que
nécessaire pour respecter les espacements annoncés, premier cadre à 5 cm : 1 977 cas sur 14 872 combinaisons essayées,
jamais plus d'un. L'élévation dessine déjà le nombre qui respecte les espacements.

**4. Le pourcentage minimal d'acier du RPS n'est pas contrôlé.** Le moteur applique les minimums du BAEL (4 cm² par
mètre de périmètre, 0,2 % de la section). Le RPS fixe ses propres limites pour les poteaux *(à vérifier : valeurs et
article)*. Si son minimum est supérieur, il commandera la plupart des poteaux peu chargés.

## Proposition

1. `referentiels/rps.json`, nouvelle entrée `poteau` : diamètre minimal, pourcentages minimal et maximal, chacun avec sa
   `_source`. Le dessin et le moteur lisent la même valeur ; `alerte_diametre` perd sa constante.
2. As retenue = maximum de l'effort, des minimums BAEL et du minimum RPS.
3. Choix des barres d'un poteau : nombre pair, 4 à 16 barres, diamètre du minimum RPS à HA32 ; on retient la plus petite
   section fournie, puis le moins de barres. Fonction propre aux poteaux : semelles et voiles ne changent pas.
4. Si aucun choix ne convient : « à revoir », avec la raison. Jamais de repli silencieux.
5. `cadres_poteau` compte les cadres comme `positions_cadres` les place : une seule fonction, donc plan et métré égaux.

### Exemple à la main : 30×30, fe 500, sans acier exigé par l'effort

- Périmètre 1,20 m : As = 4 × 1,20 = 4,80 cm² ; 0,2 % × 900 = 1,80 cm². As retenue : 4,80 cm².
- HA12 (1,131) : 5 barres, donc 6 pour la symétrie = 6,79 cm². HA14 (1,539) : 4 = 6,16. HA16 (2,011) : 4 = 8,04.
- Retenu : **4 HA14 = 6,16 cm²**, soit 28 % de plus que le calcul. Ce résultat changera si le minimum RPS est supérieur.

## Approches examinées

| Option | Avantage | Inconvénient |
|---|---|---|
| A. Moteur et référentiel ensemble (proposée) | corrige la cause ; plan, note et métré concordent | résultats modifiés |
| B. Garder le choix, classer « à revoir » les Ø < 12 | aucun ferraillage modifié | 27 poteaux sur 45 de l'exemple à reprendre à la main ; les 4 HA32 restent |
| C. Interdire seulement HA8 et HA10 | une ligne | 4 HA32 dans un poteau 30×30 |

## Conséquences

- Ferraillage, taux de travail, note, métré et plans changent, y compris pour des poteaux déjà ≥ HA12.
- Pour les poteaux surdimensionnés aujourd'hui, l'acier diminue : la flexion composée est recalculée avec les nouvelles
  barres, et un poteau peut passer à « à revoir ». C'est le bon résultat, pas une régression.
- Une étude déjà émise doit être recalculée et porter un nouvel indice.

## Vérification prévue

Tests écrits d'abord : les lignes du tableau ci-dessus ; section fournie toujours ≥ As ; nombre pair, 4 barres au moins ;
As croissante donne une section fournie croissante ; aucune barre sous le minimum du référentiel ; aucun choix possible
donne « à revoir » ; cadres du plan = cadres du métré ; semelles et voiles identiques avant et après.

## Limites

L'écartement maximal des barres, les épingles et la longueur de recouvrement sismique ne sont pas traités *(à vérifier)*.

## À fournir avant de coder

Le texte officiel du RPS 2000 v2011 (PDF ou photo des pages sur les poteaux) : diamètre minimal, pourcentages minimal et
maximal, écartement des barres, espacement des cadres en zone critique.

> ⚠️ Document préparatoire — à vérifier et valider par un ingénieur structure qualifié avant toute exécution.
