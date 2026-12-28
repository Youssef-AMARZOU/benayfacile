# Dossier de plans complet et couleurs d'action — conception

Statut : parties 1 et 2 approuvées et codées. Partie 3 : conception séparée, en attente d'accord, rien n'est codé
(`2026-12-28-barres-des-poteaux-design.md`).

## But

- Le DXF s'ouvre comme un vrai dossier de bureau d'études : page de garde, liste des plans, tableau et
  élévation des poteaux (référence : vidéo BIM Skills « Robot »).
- Dans l'application, le rouge ne veut plus dire qu'une chose : « non vérifié ».

Hors périmètre : escaliers, export IFC, explications pas à pas, module électrique (lots suivants).

## 1. Nouvelles planches (`services/plans_ferraillage.py`)

**Planche 00, page de garde.** Projet, site, maître d'ouvrage, architecte, bureau de contrôle, bureau d'études,
matériaux et sol du calcul, tableau des indices (indice courant, puis lignes vides), liste des plans
(n°, titre, échelle, indice) générée à partir des planches réellement dessinées. Un champ non saisi affiche « — ».
Mention « Document préparatoire — à vérifier et valider par un ingénieur structure qualifié ».
Le numéro 00 laisse inchangés les numéros des planches actuelles.

**Tableau des poteaux.** Une ligne par niveau (nom et cotes), une colonne par famille de files identiques
(mêmes types à tous les niveaux et même semelle), avec la liste des axes. Case : coupe cotée 1:20, repère, barres,
cadres et espacements. Une case non vérifiée porte « À REVOIR », sans ferraillage. Une file sans poteau à un niveau
a une case barrée. Suite sur une autre planche au-delà de la largeur ou de la hauteur utile.

**Élévation des files de poteaux.** Une élévation par famille : semelle, fût s'il est modélisé, poteaux, amorces de
poutres (hauteur réelle des poutres du nœud, sinon trait seul), niveaux, cadres resserrés en zones critiques,
recouvrements 50 Ø. Échelle 1:50, 1:100 si le bâtiment ne tient pas. En tête du dernier niveau, les barres s'arrêtent
dans le plancher ; l'ancrage est indiqué « à définir par l'ingénieur ».

Les espacements viennent de `cadres_poteau`, comme pour la planche de détail 1:10, qui est conservée.
Robot, Excel et exemple R+4 : même code ; niveaux triés par `trier_niveaux`, poteau sans axe signalé.

## 2. Couleurs (`gateway/static/style.css`)

| Rôle | Aujourd'hui (Maroc) | Proposé (Maroc, clair / sombre) |
|---|---|---|
| Action : bouton principal, lien, onglet actif, focus | terre cuite `#8a3324` | bleu Majorelle `#2f3fa8` / `#a3b1ff` |
| Identité : nom, frise, dessins d'aciers | terre cuite | terre cuite, inchangée |
| Échec : « à revoir », pastilles, alertes | `#b01e1e` et terre cuite mêlés | `#b01e1e` / `#f07b6c` seulement |
| Incomplet | fond rouge | fond ambre |
| Titres de carte | terre cuite | graphite |

- Quatre variables nouvelles : `--action`, `--action-voile`, `--sur-action`, `--echec-voile`. Même séparation dans les
  styles Plan et Stade.
- Contraste mesuré du bleu : 8,8 (texte du bouton) ; 6,9 au moins sur les fonds du style Maroc, 6,3 sur ceux de Plan.
  Sombre : 7,1 au moins sur les deux. Stade reste à mesurer.
- L'état ne dépend pas que de la couleur : ✓, ✕ ou « ! » devant le libellé.
- Barres latérales colorées des encadrés (relevées par l'audit de style) : remplacées par un fond teinté et un contour.

## 3. Défaut trouvé en chemin

Des poteaux sont affichés « Vérifié » avec 10 HA8, alors que le plan écrit « Ø < 12 mm : non conforme RPS 2011 ».
Le seuil est codé en dur dans le dessin et absent de `referentiels/rps.json`.
Proposition : l'ajouter au référentiel avec son article (à confirmer dans le texte officiel avant de coder), puis faire
choisir au moteur des barres ≥ HA12. Les résultats, le métré et les notes des poteaux concernés changeront.

## Approches examinées

| Sujet | Options | Choix proposé |
|---|---|---|
| Accent | bleu Majorelle ; orange chantier ; graphite | Bleu : opposé à la terre cuite. L'orange se confond avec « incomplet », le graphite n'attire pas l'œil. |
| Poteaux | tableau et élévation ; tableau seul ; fiche par poteau | Les deux : le tableau sert au ferrailleur, l'élévation montre recouvrements et zones critiques. |

## Vérification

- Tests : regroupement des files, liste des plans égale aux planches, case « À REVOIR », bâtiment irrégulier, sous-sols,
  bâtiment haut, import Excel ; seuil HA12 sur un cas calculé à la main.
- Audit ezdxf sans erreur ; rendu de chaque planche relu ; écrans relus en 3 styles, clair et sombre.
- Limite : pas de contrôle sur un vrai `.rtd` tant que Robot n'est pas installé.
