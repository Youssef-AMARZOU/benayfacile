"""Planche 00 « Page de garde » : identité du projet, hypothèses du calcul, indices et liste des plans.

Dessinée en dernier (la liste vient des planches réellement produites), placée en premier : à gauche des planches
numérotées, dont les numéros et les positions ne changent pas. Un champ non saisi affiche « — ».
"""
from __future__ import annotations

import re
import textwrap
from typing import List, Tuple

from plans_ferraillage import A1, BL, CART_H, ESPACE_FEUILLES, MARGE, Dessin, Planche

LARGEUR_CAR = 0.75              # largeur d'un caractère / hauteur du texte (majorant de la police des plans)
X_LISTE = 430.0                 # bord gauche de la liste des plans
COL_LISTE = ((18.0, "N°"), (255.0, "Titre"), (62.0, "Échelle"), (26.0, "Indice"))
H_LIGNE = 6.5
MENTION = "Document préparatoire — à vérifier et valider par un ingénieur structure qualifié"


def echelle_planche(P: Planche) -> str:
    """Échelles annoncées dans le sous-titre de la planche, sans répétition ; « — » si la planche n'en a pas."""
    return " - ".join(dict.fromkeys(re.findall(r"1:\d+", P.sous_titre))) or "—"


def _fr(v, dec: int = 0) -> str:
    return f"{v:.{dec}f}".replace(".", ",")


def _materiaux(lot: dict) -> List[Tuple[str, str]]:
    m = lot.get("materiaux") or {}
    sols = sorted({s["resultat"]["sigma_sol_bar"] for s in lot.get("semelles") or [] if (s.get("resultat") or {}).get("sigma_sol_bar")})
    sol = "—"                                                     # aucune semelle calculée : contrainte non utilisée
    if sols:
        sol = " à ".join(_fr(v, 2) for v in dict.fromkeys((sols[0], sols[-1]))) \
            + " bar — hypothèse de calcul, à confirmer par l'étude géotechnique"
    enrobages = [f"{nom} {_fr(m[cle])}" for nom, cle in (("poteaux", "enrobage_poteau_mm"), ("poutres", "enrobage_poutre_mm"),
                                                         ("semelles", "enrobage_semelle_mm")) if m.get(cle)]
    return [("Béton", f"fc28 = {_fr(m['fc28_mpa'])} MPa" if m.get("fc28_mpa") else "—"),
            ("Acier", f"fe = {_fr(m['fe_mpa'])} MPa" if m.get("fe_mpa") else "—"),
            ("Enrobages (mm)", ", ".join(enrobages) or "—"),
            ("Contrainte du sol", sol)]


def _rubriques(D: Dessin, P: Planche, x: float, y: float, titre: str, lignes: List[Tuple[str, str]]) -> float:
    """Libellé à gauche, valeur repliée à droite ; renvoie l'ordonnée sous la rubrique."""
    larg, h = X_LISTE - 25 - 65, 3.2
    D.texte(titre, x, y, 4.0)
    D.ligne((x, y - 2.5), (x + X_LISTE - 45, y - 2.5), "CARTOUCHE", 25)
    y -= 10
    for libelle, valeur in lignes:
        D.texte(libelle, x, y, 2.6)
        for i, t in enumerate(textwrap.wrap(valeur, int(larg / (h * LARGEUR_CAR))) or ["—"]):
            y -= 5.0 if i else 0
            D.texte(t, x + 60, y, h)
        y -= 7.5
    return y - 4


def page_de_garde(D: Dessin, lot: dict, projet: dict, bureau: dict, non_dessines: int = 0) -> int:
    """Ajoute la page de garde et ses suites (liste longue) à D.gardes ; renvoie leur nombre."""
    if not D.planches:
        return 0
    champ = lambda v: " ".join(str(v or "").split()) or "—"        # noqa: E731
    indice = projet.get("indice") or "A"                           # même repli que le cartouche
    lignes = [(f"{P.num:02d}", P.titre, echelle_planche(P), indice) for P in D.planches]
    haut, bas = A1[1] - MARGE - 34, MARGE + CART_H + 8
    par_col = int((haut - bas) // H_LIGNE) - 1                    # moins l'en-tête
    colonnes = [lignes[i:i + par_col] for i in range(0, len(lignes), par_col)]
    pages = [colonnes[:1]] + [colonnes[i:i + 2] for i in range(1, len(colonnes), 2)]
    pas = A1[0] + ESPACE_FEUILLES
    largeurs, entetes = [c[0] for c in COL_LISTE], [c[1] for c in COL_LISTE]
    for n, cols in enumerate(pages):
        titre = "Page de garde" if n == 0 else "Liste des plans (suite)" if len(pages) == 2 else f"Liste des plans (suite {n})"
        P = Planche(D, titre, "Dossier de plans de ferraillage — BAEL 91 rév. 99 / RPS 2011", (0, 0), num=0,
                    x0=-(len(pages) - n) * pas)
        y = P.y0 + haut
        for i, col in enumerate(cols):
            x = P.x0 + (X_LISTE if n == 0 else MARGE + 10 + i * (sum(largeurs) + 25))
            D.tableau(x, y, entetes, largeurs, col, H_LIGNE, taille=2.6)
        if n:
            continue
        x = P.x0 + MARGE + 10
        nom = champ(projet.get("projet"))
        h = 9.0 if len(nom) <= 50 else 5.0
        y -= h
        for t in textwrap.wrap(nom, int((X_LISTE - 45) / (h * LARGEUR_CAR))):
            D.texte(t, x, y, h)
            y -= 1.5 * h
        y = _rubriques(D, P, x, y - 6, "Intervenants", [
            ("Site", champ(projet.get("site"))), ("Maître d'ouvrage", champ(projet.get("client"))),
            ("Architecte", champ(projet.get("architecte"))), ("Bureau de contrôle", champ(projet.get("controle"))),
            ("Bureau d'études", champ((bureau or {}).get("nom")))])
        y = _rubriques(D, P, x, y, "Hypothèses du calcul", _materiaux(lot))
        D.texte("Indices", x, y, 4.0)
        D.tableau(x, y - 4, ["Indice", "Date", "Modification", "Établi", "Vérifié"], [22, 34, 189, 70, 70],
                  [[indice, D.date]] + [[]] * 5, H_LIGNE, taille=2.6)
        D.texte(MENTION, x, P.y0 + MARGE + 10, 3.6, BL, "ACIER_LONG")
        if non_dessines:
            s = "s" if non_dessines > 1 else ""
            D.texte(f"{non_dessines} élément{s} non vérifié{s}, non dessiné{s} : à reprendre avant exécution",
                    x, P.y0 + MARGE + 18, 3.6, BL, "ACIER_LONG")
    return len(pages)
