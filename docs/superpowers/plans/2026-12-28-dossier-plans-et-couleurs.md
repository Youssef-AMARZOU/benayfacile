# Dossier de plans et couleurs — plan de réalisation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ajouter au DXF la page de garde, la liste des plans, le tableau et l'élévation des poteaux, et réserver le rouge aux échecs dans l'application.

**Architecture:** Les nouvelles planches vivent dans deux modules qui utilisent `Dessin` et `Planche` de `plans_ferraillage.py` ; `dessiner_plans` les appelle. Les couleurs sont des variables CSS par rôle, contrôlées par un test de contraste.

**Tech Stack:** Python, ezdxf, FastAPI, CSS/JS sans dépendance, pytest.

**Spec:** `docs/superpowers/specs/2026-12-28-dossier-plans-et-couleurs-design.md` (parties 1 et 2 ; la partie 3, HA12, est seulement conçue).

## Global Constraints

- Aucune valeur inventée : champ non saisi « — », barres d'un élément non vérifié jamais dessinées.
- Aucun changement de calcul dans ce lot : résultats, métré et poids identiques avant et après.
- Les numéros des planches actuelles ne changent pas : page de garde n° 00, nouvelles planches après la nomenclature.
- Aucun appel réseau ; `bureau.json` reste sur le poste.
- Contraste ≥ 4,5 pour les textes, ≥ 3 pour les contours, dans les 3 styles, clair et sombre.
- Pas de commit sans demande de l'utilisateur : les étapes « commit » sont omises.

## Review Focus

1. Poteau absent à un niveau (retrait, poteau planté) : case barrée, élévation interrompue, pas d'erreur (tâche 2, 3).
2. Import Excel sans altitude ni position : altitudes déduites des hauteurs, poutres au trait seul (tâches 2, 3).
3. Bâtiment de 27 niveaux et liste de plans longue : suites de planches, rien hors cadre (tâches 2, 3, 4).
4. Lot sans poteau, ou poteaux sans axe : pas de planche vide ; poteaux sans axe cités (tâche 2).
5. Poteau non vérifié au milieu d'une file : « À REVOIR », aucune barre dans cette case (tâches 2, 3).

### Task 1: Couleurs par rôle

**Files:** Modify `gateway/static/style.css`, `gateway/static/app.js:505` ; Test `tests/test_couleurs.py`

**Interfaces — Produces:** variables `--action`, `--action-fonce`, `--action-voile`, `--sur-action`, `--echec-voile`, `--attention-voile` dans chaque bloc de jetons.

- [ ] Test : lire les blocs de jetons du CSS (clair, `data-theme="dark"`, copie `prefers-color-scheme`) et vérifier que la copie sombre est identique ; contrastes ci-dessus pour action, échec, attention et vérifié ; `--action` ≠ `--non-verifie` ; aucune règle d'action (`.btn.gold`, focus, onglet actif, liens) ni d'échec (`.warn`, `.alerte`, lignes `st-*`, `.guide-verdict.ko`) n'utilise `--armature` ; aucun `border-left` de 3 px.
- [ ] Le test échoue, puis modifier le CSS, puis il passe.
- [ ] Symbole devant l'état : `✓` vérifié, `✕` à revoir / erreur, `!` incomplet (pseudo-élément avec texte de remplacement vide pour les lecteurs d'écran).

### Task 2: Files de poteaux et tableau

**Files:** Create `services/plans_poteaux.py` ; Modify `services/plans_ferraillage.py` (`dessiner_plans`), `Benayfacile.spec` ; Test `tests/test_plans_poteaux.py`

**Interfaces — Produces:**
- `files_poteaux(lot, types) -> dict` : `{"niveaux": [{"nom","z_bas","z_haut"}] de bas en haut, "familles": [{"code": "T1", "axes": [...], "cases": {niveau: [ligne, ...]}, "semelle": ligne|None}], "sans_axe": [ligne, ...]}`.
- `planches_tableau_poteaux(D, files, types, mat) -> int` (nombre de planches).

- [ ] Tests : exemple R+4 → familles, axes et codes recomptés à la main ; ordre des lignes mélangé → même résultat ; échec, niveau absent, sans axe, sans altitude ; 27 niveaux → toutes les entités dans leur cadre, hors cartouche ; chaque axe écrit une fois par tableau.
- [ ] Échec constaté, code, réussite.

### Task 3: Élévation des files

**Files:** Modify `services/plans_poteaux.py`, `services/plans_ferraillage.py` ; Test `tests/test_plans_poteaux.py`

**Interfaces — Produces:** `positions_cadres(h_m, cad) -> List[float]` ; `poutres_au_noeud(lot, ligne, trame_x, trame_y) -> (h_gauche_cm|None, h_droite_cm|None)` ; `planches_elevation_poteaux(D, files, types, lot, trame_x, trame_y) -> int`.

- [ ] Tests : `len(positions_cadres)` = nombre de cadres de la nomenclature pour toutes les sections courantes ; espacements ≤ st critique et ≤ st courant ; hauteur de poutre lue dans le modèle (50 cm pour l'exemple) ; barres arrêtées sous le niveau haut du dernier poteau ; 1:50 pour R+4, 1:100 puis découpage au-delà.
- [ ] Échec constaté, code, réussite.

### Task 4: Page de garde et liste des plans

**Files:** Create `services/plans_garde.py` ; Modify `services/plans_ferraillage.py` (`Planche`, `tableau`, `presentations`, `dessiner_plans`), `services/dxf_service.py` (`PlansInput`), `gateway/static/app.js` (`dossierPlansDxf`), `gateway/static/i18n.js`, `Benayfacile.spec` ; Test `tests/test_plans_garde.py`

**Interfaces — Produces:** `Planche(..., num=None)` ; `echelle_planche(P) -> str` ; `page_de_garde(D, lot, projet, bureau) -> int` ; `resume["pages_de_garde"]: List[str]`. `resume["planches"]` garde les planches numérotées à partir de 01.

- [ ] Tests : liste = planches dessinées, dans l'ordre, avec leur échelle ; onglet « 00 » en premier ; numéros et abscisses des anciennes planches inchangés ; champs vides « — » ; architecte et bureau de contrôle transmis par l'API ; 150 planches → suite de liste sans perte.
- [ ] Échec constaté, code, réussite.

### Task 5: Contrôle complet

- [ ] Tous les tests ; audit ezdxf ; poids total et résultats identiques à la version précédente.
- [ ] Application lancée : exemple calculé, DXF produit depuis l'écran, téléchargé, rouvert et chaque nouvelle planche regardée.
- [ ] Écrans en 3 styles, clair et sombre, regardés.
