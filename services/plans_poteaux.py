"""Planches « Tableau des poteaux » et « Élévation des files de poteaux ».

Une file = tous les poteaux d'un même axe (A1, B2…), du plus bas au plus haut. Les files identiques (mêmes types à
tous les niveaux, même semelle) forment une famille T1, T2… : une colonne du tableau, une élévation.
Rien n'est recalculé ici : barres, cadres et espacements viennent du calcul en lot et de `cadres_poteau`, comme la
planche de détail 1:10. Un poteau non vérifié est montré (sa géométrie est connue) sans ferraillage : « À REVOIR ».
"""
from __future__ import annotations

import math
import re
from collections import Counter, OrderedDict
from typing import Dict, List, Optional, Sequence, Tuple

from ezdxf.enums import TextEntityAlignment

from common import cote_niveau, indice_file, trier_niveaux
from plans_ferraillage import (A1, BL, CART_H, CART_L, MARGE, MC, ML, Dessin, Planche, _barres, _liste_elements, _segment,
                               _xy_axe, alerte_diametre, coupe_poteau)

TC = TextEntityAlignment.TOP_CENTER
MR = TextEntityAlignment.MIDDLE_RIGHT
HAUTEUR_DEFAUT_M = 3.0          # hauteur d'étage non saisie : valeur déjà retenue par la nomenclature
DEBUT_CADRES_M = 0.05           # premier cadre à 5 cm du nu, comme pour les poutres
TOL_Z = 0.05


# ───────────────────────── files et familles ─────────────────────────

def cle_axe(axe: str) -> tuple:
    """Ordre de la trame : A1, B2, B10, Z1, AA1 ; un nom libre vient après."""
    m = re.match(r"([A-Z]+)(\d+)$", axe or "")
    return (0, indice_file(m.group(1)), int(m.group(2)), "") if m else (1, 0, 0, axe or "")


def _hauteur(l: dict) -> float:
    return (l.get("entree") or {}).get("hauteur_m") or HAUTEUR_DEFAUT_M


def _plus_frequent(valeurs: Sequence[float]) -> float:
    c = Counter(round(v, 3) for v in valeurs)
    return min(c, key=lambda v: (-c[v], v))


def files_poteaux(lot: dict, types: Dict[str, List[dict]]) -> dict:
    """Niveaux de bas en haut et familles de files identiques. `cases[niveau]` : tronçons de la première file de la
    famille, de bas en haut (vide : pas de poteau à ce niveau)."""
    codes = {id(l): t["code"] for fam in ("poteaux", "semelles") for t in types.get(fam) or [] for l in t["lignes"]}
    poteaux = lot.get("poteaux") or []
    axe_de = lambda l: l.get("axe") or (l.get("entree") or {}).get("axe")      # noqa: E731
    z_de = lambda l: (l.get("entree") or {}).get("z_m")                        # noqa: E731
    niv_de = lambda l: l.get("niveau") or "Niveau non précisé"                 # noqa: E731

    par_niveau: "OrderedDict[str, List[dict]]" = OrderedDict()
    for l in poteaux:
        par_niveau.setdefault(niv_de(l), []).append(l)
    deduites = any(z_de(l) is None for l in poteaux)
    z_min = {} if deduites else {n: min(z_de(l) for l in ls) for n, ls in par_niveau.items()}
    niveaux, cumul = [], 0.0
    for nom in trier_niveaux(par_niveau, z_min):
        ls = par_niveau[nom]
        h = _plus_frequent([_hauteur(l) for l in ls])
        if deduites:                                 # aucune altitude dans les données : cumul des hauteurs
            bas, haut = cumul, cumul + h
            cumul = haut
        else:
            bas = _plus_frequent([z_de(l) for l in ls])
            haut = _plus_frequent([z_de(l) + _hauteur(l) for l in ls if abs(z_de(l) - bas) <= TOL_Z])
        niveaux.append({"nom": nom, "z_bas": round(bas, 3), "z_haut": round(haut, 3)})

    files: Dict[str, List[dict]] = {}
    for l in poteaux:
        if axe_de(l):
            files.setdefault(axe_de(l), []).append(l)
    semelles = {}
    for s in lot.get("semelles") or []:
        if axe_de(s):
            semelles.setdefault(axe_de(s), s)

    def marque(l):                                   # ce qui est dessiné : le type, ou la section si non vérifié
        e = l.get("entree") or {}
        z = None if deduites else round(z_de(l), 2)
        return (codes.get(id(l)) or "à revoir", e.get("a_cm"), e.get("b_cm"), _hauteur(l), z)

    groupes: "OrderedDict[tuple, dict]" = OrderedDict()
    for axe in sorted(files, key=cle_axe):
        cases = {n["nom"]: sorted((l for l in files[axe] if niv_de(l) == n["nom"]), key=lambda l: z_de(l) or 0.0)
                 for n in niveaux}
        sem = semelles.get(axe)
        cle = (tuple(tuple(marque(l) for l in ls) for ls in cases.values()),
               None if sem is None else codes.get(id(sem)) or f"à revoir {sem.get('nom')}")
        groupes.setdefault(cle, {"axes": [], "cases": cases, "semelle": sem})["axes"].append(axe)
    familles = [{"code": f"T{i}", **g} for i, g in enumerate(groupes.values(), start=1)]
    return {"niveaux": niveaux, "familles": familles, "altitudes_deduites": deduites,
            "sans_axe": [l for l in poteaux if not axe_de(l)]}


def _types_par_ligne(types: Dict[str, List[dict]], fam: str) -> Dict[int, dict]:
    return {id(l): t for t in types.get(fam) or [] for l in t["lignes"]}


def _section(e: dict) -> str:
    return f"{e['a_cm']:g} × {e['b_cm']:g}" if e.get("a_cm") and e.get("b_cm") else "section non connue"


def _nb_poteaux(axes: Sequence[str]) -> str:
    return f"{len(axes)} file{'s' if len(axes) > 1 else ''}"


# ───────────────────────── tableau ─────────────────────────

K_TABLEAU = 50.0                # 1:20
L_NIVEAU = 38.0


def _troncons_distincts(lignes: List[dict], par_type: Dict[int, dict]) -> List[Tuple[dict, int]]:
    """Tronçons d'une case ; deux tronçons identiques superposés ne sont dessinés qu'une fois, avec leur nombre."""
    vus: "OrderedDict[tuple, list]" = OrderedDict()
    for l in lignes:
        e = l.get("entree") or {}
        t = par_type.get(id(l))
        vus.setdefault((t["code"] if t else None, e.get("a_cm"), e.get("b_cm")), []).append(l)
    return [(ls[0], len(ls)) for ls in vus.values()]


def _case_tableau(D: Dessin, x, y, w, h, l: dict, nb: int, t: Optional[dict], mat: dict):
    """Case (coin haut-gauche x, y) : coupe cotée à gauche, repère et aciers à droite."""
    e = l.get("entree") or {}
    a, b = (e.get("a_cm") or 0) / 100 * K_TABLEAU, (e.get("b_cm") or 0) / 100 * K_TABLEAU
    suffixe = f"  ({nb} tronçons)" if nb > 1 else ""
    ox, oy = x + 12, y - h / 2 - b / 2 + 2
    tx = ox + max(a, 20) + 8
    if a and b:
        if t:
            coupe_poteau(D, ox, oy, t, mat, K_TABLEAU)
        else:
            D.rect(ox, oy, a, b, "COFFRAGE", 50)
        D.cote((ox, oy), (ox + a, oy), f"{e['a_cm']:g}", 5)
        D.cote((ox, oy), (ox, oy + b), f"{e['b_cm']:g}", 4)
    if not t:
        D.texte(f"{_section(e)}{suffixe}", tx, y - 12, 3.4)
        D.texte("À REVOIR", tx, y - 23, 5.0, BL, "ACIER_LONG")
        D.texte("non vérifié : ferraillage non dessiné", tx, y - 29, 2.2, BL, "ACIER_LONG")
        return
    n, d = _barres(t["rep"]["resultat"]["ferraillage"])
    cad = t["cadres"]
    D.texte(f"{t['code']}   {_section(e)}{suffixe}", tx, y - 12, 3.6)
    D.texte(f"{n} HA{d}", tx, y - 20, 3.2, BL, "ACIER_LONG")
    D.texte(f"Cadres HA{cad['diametre_mm']}", tx, y - 28, 2.8, BL, "CADRES")
    D.texte(f"e = {cad['st_critique_m'] * 100:.0f} cm sur {cad['lc_m'] * 100:.0f} cm (pied et tête)", tx, y - 33, 2.2, BL, "CADRES")
    D.texte(f"e = {cad['st_courant_m'] * 100:.0f} cm en partie courante", tx, y - 37.5, 2.2, BL, "CADRES")
    if alerte_diametre(d):
        quoi, reste = alerte_diametre(d).split(" : ", 1)            # sur trois lignes : la case est étroite
        for i, ligne in enumerate([f"{quoi} :"] + reste.split(" — ", 1)):
            D.texte(ligne, tx, y - 43 - 3.4 * i, 2.2, BL, "ACIER_LONG")


def planches_tableau_poteaux(D: Dessin, files: dict, types: Dict[str, List[dict]], mat: dict) -> int:
    """Une ligne par niveau (le plus haut en haut), une colonne par famille ; suites en largeur puis en hauteur."""
    familles, niveaux = files["familles"], files["niveaux"]
    if not familles:
        return 0
    par_type = _types_par_ligne(types, "poteaux")
    cases = {(f["code"], n["nom"]): _troncons_distincts(f["cases"][n["nom"]], par_type) for f in familles for n in niveaux}
    entrees = [l.get("entree") or {} for c in cases.values() for l, _ in c]
    a_max = max([e.get("a_cm") or 0 for e in entrees] + [40]) / 100 * K_TABLEAU
    b_max = max([e.get("b_cm") or 0 for e in entrees] + [40]) / 100 * K_TABLEAU
    larg = 12 + a_max + 8 + 62                                    # coupe, puis textes (62 mm : la plus longue ligne)
    h_case = max(54.0, b_max + 18)
    par_feuille = max(1, int((A1[0] - 2 * MARGE - 20 - L_NIVEAU) // larg))
    haut = A1[1] - MARGE - 32
    bas = MARGE + CART_H + (62 if files["sans_axe"] else 6)       # 62 : encadré « non dessinés » au-dessus du cartouche
    sous = ("Une ligne par niveau, une colonne par famille de files identiques — coupes 1:20 — "
            "espacements : BAEL A.8.1,3 et zones critiques RPS 2011")
    n_planches = 0
    for i0 in range(0, len(familles), par_feuille):
        lot_f = familles[i0:i0 + par_feuille]
        axes = [_liste_elements(f["axes"], int(larg / 1.75)) for f in lot_f]
        h_tete = 11 + 3.4 * max(len(a) for a in axes)
        hauteurs = {n["nom"]: h_case * max([len(cases[f["code"], n["nom"]]) for f in lot_f] + [1]) for n in niveaux}
        paquets, place = [[]], haut - h_tete - bas                # niveaux de bas en haut, répartis par feuille
        for n in niveaux:
            if paquets[-1] and sum(hauteurs[m["nom"]] for m in paquets[-1]) + hauteurs[n["nom"]] > place:
                paquets.append([])
            paquets[-1].append(n)
        for paquet in paquets:
            P = Planche(D, "Tableau des poteaux" + (" (suite)" if n_planches else ""), sous, (0, 0))
            if not n_planches and files["sans_axe"]:
                D.ecartes(P, [{"nom": l.get("nom"), "niveau": l.get("niveau"), "statut": "axe inconnu"} for l in files["sans_axe"]])
            n_planches += 1
            x0, y = P.x0 + MARGE + 10, P.y0 + haut
            D.rect(x0, y - h_tete, L_NIVEAU, h_tete, "NOMENCLATURE", 35)
            D.texte("Niveau", x0 + L_NIVEAU / 2, y - h_tete / 2, 3.0, MC)
            for j, (f, ax) in enumerate(zip(lot_f, axes)):
                x = x0 + L_NIVEAU + j * larg
                D.rect(x, y - h_tete, larg, h_tete, "NOMENCLATURE", 35)
                D.texte(f"{f['code']} — {_nb_poteaux(f['axes'])}", x + 3, y - 6.5, 3.4)
                for m, ligne in enumerate(ax):
                    D.texte(ligne, x + 3, y - 11 - 3.4 * m, 2.2)
            y -= h_tete
            for n in reversed(paquet):
                h = hauteurs[n["nom"]]
                D.rect(x0, y - h, L_NIVEAU, h, "NOMENCLATURE", 35)
                D.texte(n["nom"], x0 + L_NIVEAU / 2, y - h / 2 + 3, 4.0 if len(n["nom"]) <= 10 else 2.4, MC)
                D.texte(f"h = {n['z_haut'] - n['z_bas']:.2f} m" if files["altitudes_deduites"]
                        else f"de {cote_niveau(n['z_bas'], True)} à {cote_niveau(n['z_haut'], True)}",
                        x0 + L_NIVEAU / 2, y - h / 2 - 4, 2.2, MC)
                for j, f in enumerate(lot_f):
                    x = x0 + L_NIVEAU + j * larg
                    D.rect(x, y - h, larg, h, "NOMENCLATURE", 25)
                    contenu = cases[f["code"], n["nom"]]
                    if not contenu:                               # pas de poteau à ce niveau
                        D.ligne((x, y - h), (x + larg, y), "NOMENCLATURE", 13)
                        D.ligne((x, y), (x + larg, y - h), "NOMENCLATURE", 13)
                    for m, (l, nb) in enumerate(contenu):
                        _case_tableau(D, x, y - m * h_case, larg, h_case, l, nb, par_type.get(id(l)), mat)
                y -= h
    return n_planches


# ───────────────────────── élévation ─────────────────────────

ECHELLES_ELEVATION = (50, 100, 200, 500)
AMORCE = 18.0                   # longueur dessinée des amorces de poutre (mm feuille)


def positions_cadres(h_m: float, cad: dict) -> List[float]:
    """Hauteur de chaque cadre depuis le pied : premier et dernier à 5 cm, zones critiques couvertes au pas st critique,
    partie courante divisée en pas égaux ≤ st courant."""
    off = min(DEBUT_CADRES_M, h_m / 4)
    st_z, st_c = cad["st_critique_m"], cad["st_courant_m"]
    n_z = max(math.ceil((cad["lc_m"] - off) / st_z - 1e-9), 0)
    milieu = h_m - 2 * off - 2 * n_z * st_z
    if milieu <= 1e-9:                                            # poteau court : zone critique sur toute la hauteur
        n = max(math.ceil((h_m - 2 * off) / st_z - 1e-9), 1)
        return [off + (h_m - 2 * off) * i / n for i in range(n + 1)]
    n_c = math.ceil(milieu / st_c - 1e-9)
    pied = [off + i * st_z for i in range(n_z + 1)]
    return pied + [pied[-1] + milieu * i / n_c for i in range(1, n_c)] + [h_m - z for z in reversed(pied)]


def _tete(l: dict) -> Optional[float]:
    z = (l.get("entree") or {}).get("z_m")
    return None if z is None else z + _hauteur(l)


def poutres_au_noeud(lot: dict, ligne: dict, trame_x, trame_y) -> Tuple[Optional[float], Optional[float]]:
    """Hauteur (cm) des poutres en tête du poteau, à gauche et à droite dans la vue (sens X du modèle).
    None : pas de poutre de ce côté, ou poutre sans position ni hauteur connues."""
    e = ligne.get("entree") or {}
    xy = (e["x_m"], e["y_m"]) if e.get("x_m") is not None and e.get("y_m") is not None \
        else _xy_axe(ligne.get("axe") or e.get("axe"), trame_x, trame_y)
    if xy is None:
        return None, None
    tol = max(e.get("a_cm") or 0, e.get("b_cm") or 0) / 200 + 0.05          # la poutre touche le poteau
    gauche = droite = None
    for l in lot.get("poutres") or []:
        p = l.get("entree") or {}
        if not p.get("h_cm"):
            continue
        if p.get("z_m") is not None and _tete(ligne) is not None:
            if abs(p["z_m"] - _tete(ligne)) > TOL_Z:
                continue
        elif l.get("niveau") != ligne.get("niveau"):
            continue
        seg = _segment(p, trame_x, trame_y)
        if seg is None or abs(seg[2] - seg[0]) < abs(seg[3] - seg[1]):       # poutre du sens Y : vue en bout, non dessinée
            continue
        (x1, y1), (x2, y2) = sorted([(seg[0], seg[1]), (seg[2], seg[3])])
        if x2 - x1 < 1e-6 or not x1 - tol <= xy[0] <= x2 + tol:
            continue
        if abs(y1 + (y2 - y1) * (xy[0] - x1) / (x2 - x1) - xy[1]) > tol:
            continue
        if xy[0] - x1 > tol:
            gauche = max(gauche or 0, p["h_cm"])
        if x2 - xy[0] > tol:
            droite = max(droite or 0, p["h_cm"])
    return gauche, droite


def _troncons(f: dict, files: dict) -> List[dict]:
    """Tronçons de la file de bas en haut, avec altitudes de dessin et repère de niveau."""
    out = []
    for n in files["niveaux"]:
        z = n["z_bas"]
        for l in f["cases"][n["nom"]]:
            zm = (l.get("entree") or {}).get("z_m")
            z0 = z if files["altitudes_deduites"] else zm
            z = z0 + _hauteur(l)
            out.append({"ligne": l, "niveau": n["nom"], "z0": z0, "z1": z})
    out.sort(key=lambda s: s["z0"])
    for s, suivant in zip(out, out[1:] + [None]):
        s["suivant"] = suivant if suivant and abs(suivant["z0"] - s["z1"]) <= TOL_Z else None
    return out


def _nom_tete(s: dict) -> str:
    fut = ((s["ligne"].get("entree") or {}).get("role")) == "fut"
    return "Plancher bas" if fut or s["niveau"] == "Fondation" else f"Plancher haut {s['niveau']}"


def _dessiner_troncon(D: Dessin, xc: float, y_de, k: float, s: dict, t: Optional[dict], par_type: Dict[int, dict],
                      hp: Tuple[Optional[float], Optional[float]], mat: dict, cotes: bool):
    e = s["ligne"].get("entree") or {}
    a = (e.get("a_cm") or 0) / 100 * k
    y0, y1 = y_de(s["z0"]), y_de(s["z1"])
    # coffrage : nus du poteau jusqu'à la sous-face de la poutre de chaque côté, amorces de poutre
    for sg, h in ((-1, hp[0]), (1, hp[1])):
        x = xc + sg * a / 2
        r = (h or 0) / 100 * k
        D.ligne((x, y0), (x, y1 - r), "COFFRAGE", 50)
        D.ligne((x, y1), (x + sg * AMORCE, y1), "COFFRAGE", 35 if h else 13)
        if h:
            D.ligne((x, y1 - r), (x + sg * AMORCE, y1 - r), "COFFRAGE", 35)
            D.ligne((x + sg * AMORCE, y1 - r - 1.5), (x + sg * AMORCE, y1 + 1.5), "COFFRAGE", 13)
    D.ligne((xc - a / 2, y1), (xc + a / 2, y1), "COFFRAGE", 13)
    nom = _nom_tete(s)
    if not s["suivant"] or s["suivant"]["niveau"] != s["niveau"]:
        D.niveau(xc - a / 2 - AMORCE - 6, y1, f"{nom} {cote_niveau(s['z1'], True)}" if cotes else nom, gauche=True)
    D.cote((xc - a / 2, y0), (xc - a / 2, y1), f"{s['z1'] - s['z0']:.2f}", 10)
    tx, ym = xc + a / 2 + 4, (y0 + y1) / 2
    if not t:
        D.texte("À REVOIR", tx, ym + 1, 3.4, BL, "ACIER_LONG")
        D.texte(f"{_section(e)} — non vérifié", tx, ym - 3, 2.0, BL, "ACIER_LONG")
        return
    n, d = _barres(t["rep"]["resultat"]["ferraillage"])
    cad = t["cadres"]
    c = (mat.get("enrobage_poteau_mm", 30) / 1000) * k
    for z in positions_cadres(s["z1"] - s["z0"], cad):
        D.ligne((xc - a / 2 + c, y0 + z * k), (xc + a / 2 - c, y0 + z * k), "CADRES", 13)
    dedans = max(a / 2 - c - 0.4, 0.5)
    suivant = s["suivant"]
    r = max(hp[0] or 0, hp[1] or 0, 10) / 100 * k
    for sg in (-1, 1):
        x = xc + sg * dedans
        if suivant:                                               # recouvrement 50 Ø au-dessus du plancher
            a2 = ((suivant["ligne"].get("entree") or {}).get("a_cm") or e["a_cm"]) / 100 * k
            x2 = xc + sg * min(dedans, max(a2 / 2 - c - 0.4, 0.5) - 0.5)
            D.msp.add_lwpolyline([(x, y0), (x, y1 - r), (x2, y1), (x2, y1 + 50 * d / 1000 * k)],
                                 dxfattribs={"layer": "ACIER_LONG", "lineweight": 35})
        else:                                                     # tête de file : la barre reste dans le plancher
            D.ligne((x, y0), (x, max(y1 - c, y0)), "ACIER_LONG", 35)
    D.texte(f"{t['code']}  {n} HA{d}", tx, ym + 2, 2.8, BL, "ACIER_LONG")
    D.texte(f"cad. HA{cad['diametre_mm']}  e = {cad['st_critique_m'] * 100:.0f} / {cad['st_courant_m'] * 100:.0f} cm", tx, ym - 2, 2.2, BL, "CADRES")
    if suivant:
        D.texte(f"recouvrement {50 * d / 10:.0f} cm", tx, ym - 5.6, 2.0, BL, "ACIER_LONG")
    else:
        D.texte("ancrage en tête : à définir par l'ingénieur", xc, y1 + 6.5, 2.0, MC, "ACIER_LONG")


def _z_semelle(s: Optional[dict], deduites: bool) -> Optional[float]:
    """Dessus de la semelle : pied du fût s'il est modélisé, sinon pied du poteau relevé par la lecture du modèle."""
    e = (s or {}).get("entree") or {}
    fut = e.get("fut") or {}
    if deduites:                                                  # altitudes cumulées : pas de repère commun
        return None
    return next((z for z in (fut.get("z_bas_m"), fut.get("z_haut_m"), e.get("z_m")) if z is not None), None)


def _dessiner_semelle(D: Dessin, xc: float, y_haut: float, k: float, f: dict, premier: dict, codes_s: Dict[int, dict],
                      verifie: bool, mat: dict, z_sem: Optional[float], raccord: bool):
    """Semelle de la file, dessus à l'ordonnée y_haut. Les attentes ne sont dessinées que si un poteau en part."""
    s = f["semelle"]
    if s is None:
        D.texte("pas de semelle à cet axe dans le modèle", xc, y_haut - 5, 2.2, MC)
        return
    r, t = s.get("resultat") or {}, codes_s.get(id(s))
    if not r.get("A_m") or not r.get("H_m"):
        D.texte(f"{s.get('nom')} : À REVOIR", xc, y_haut - 5, 2.6, MC, "ACIER_LONG")
        return
    A, H = r["A_m"] * k, r["H_m"] * k
    D.rect(xc - A / 2, y_haut - H, A, H, "SEMELLES", 50)
    if z_sem is not None:
        # fût non modélisé : le modèle ne donne que le dessus du fût, pas le niveau d'assise de la semelle
        assise = ((s.get("entree") or {}).get("fut") or {}).get("z_bas_m") is not None
        D.niveau(xc - A / 2 - 6, y_haut, f"{'Dessus semelle' if assise else 'N.S. fût'} {cote_niveau(z_sem, True)}", gauche=True)
    y = y_haut - H - 4
    dims = f"{r['A_m']:.2f} × {r['B_m']:.2f} × {r['H_m']:.2f} m"
    if t:
        c = mat.get("enrobage_semelle_mm", 50) / 1000 * k
        D.ligne((xc - A / 2 + c, y_haut - H + c), (xc + A / 2 - c, y_haut - H + c), "ACIER_LONG", 50)
        if verifie and raccord:                                          # attentes : barres du poteau qui part de la semelle
            a = ((premier["ligne"].get("entree") or {}).get("a_cm") or 0) / 100 * k
            dedans = max(a / 2 - mat.get("enrobage_poteau_mm", 30) / 1000 * k - 0.9, 0.3)
            for sg in (-1, 1):
                D.ligne((xc + sg * dedans, y_haut - H + c), (xc + sg * dedans, y_haut + 50 * t["attentes"][1] / 1000 * k), "ACIER_LONG", 25)
        D.texte(f"{t['code']}   {dims}", xc, y, 2.8, MC)
    else:
        D.texte(f"{s.get('nom')}   {dims} — À REVOIR", xc, y, 2.6, MC, "ACIER_LONG")
    if ((premier["ligne"].get("entree") or {}).get("role")) != "fut":
        y -= 4
        D.texte("fût non modélisé : niveau d'assise à définir", xc, y, 2.0, MC)
    if not raccord:
        D.texte(f"semelle non raccordée au poteau (pied à {cote_niveau(premier['z0'], True)}) : à vérifier", xc, y - 4, 2.0, MC, "ACIER_LONG")


def _parties(niveaux: List[dict], z_bas: float, dispo: float) -> Tuple[int, List[List[dict]]]:
    """Échelle et niveaux de chaque partie : 1:50 si tout tient, sinon 1:100 en parties d'un nombre de niveaux voisin."""
    def hauteur(ns, premier):
        return max(n["z_haut"] for n in ns) - (z_bas if premier else min(n["z_bas"] for n in ns))

    def decoupe(nb):
        q, r = divmod(len(niveaux), nb)
        out, i = [], 0
        for p in range(nb):
            j = i + q + (1 if p < r else 0)
            out.append(niveaux[i:j])
            i = j
        return out

    for ech in ECHELLES_ELEVATION:
        for nb in ([1] if ech == ECHELLES_ELEVATION[0] else range(1, len(niveaux) + 1)):
            parties = decoupe(nb)
            if all(hauteur(ns, p == 0) * 1000 / ech <= dispo for p, ns in enumerate(parties)):
                return ech, parties
    return ECHELLES_ELEVATION[-1], decoupe(len(niveaux))


def planches_elevation_poteaux(D: Dessin, files: dict, types: Dict[str, List[dict]], lot: dict, trame_x, trame_y) -> int:
    """Une élévation par famille, vue suivant le sens X du modèle, files alignées en altitude."""
    familles = files["familles"]
    if not familles:
        return 0
    mat = lot.get("materiaux") or {}
    par_type, codes_s = _types_par_ligne(types, "poteaux"), _types_par_ligne(types, "semelles")
    troncons = {f["code"]: _troncons(f, files) for f in familles}
    # semelle : raccordée si son dessus est au pied de la file (altitude inconnue : si la file part du niveau le plus bas)
    z_sem = {f["code"]: _z_semelle(f["semelle"], files["altitudes_deduites"]) for f in familles}
    raccord = {c: tr[0]["niveau"] == files["niveaux"][0]["nom"] if z_sem[c] is None else abs(z_sem[c] - tr[0]["z0"]) <= TOL_Z
               for c, tr in troncons.items()}
    z_dessus = {c: tr[0]["z0"] if raccord[c] or z_sem[c] is None else z_sem[c] for c, tr in troncons.items()}
    # altitude la plus basse : dessous de la semelle la plus basse
    z_bas = min(z_dessus[f["code"]] - (((f["semelle"] or {}).get("resultat") or {}).get("H_m") or 0) for f in familles)
    # niveaux tels que dessinés (un poteau peut dépasser la cote courante de son niveau)
    etendue = []
    for n in files["niveaux"]:
        ss = [s for tr in troncons.values() for s in tr if s["niveau"] == n["nom"]]
        if ss:
            etendue.append({"nom": n["nom"], "z_bas": min(s["z0"] for s in ss), "z_haut": max(s["z1"] for s in ss)})
    y_bas, y_haut = MARGE + CART_H + 20, A1[1] - MARGE - 62        # textes de semelle dessous, titre de famille dessus
    ech, parties = _parties(etendue, z_bas, y_haut - y_bas)
    k = 1000.0 / ech
    a_max = max([((s["ligne"].get("entree") or {}).get("a_cm") or 0) for tr in troncons.values() for s in tr] + [30]) / 100 * k
    A_max = max([(((f["semelle"] or {}).get("resultat") or {}).get("A_m") or 0) for f in familles]) * k
    pas = max(a_max + 2 * AMORCE + 100, A_max + 100)
    par_feuille = max(1, int((A1[0] - 2 * MARGE - 10) // pas))
    cotes = not files["altitudes_deduites"]
    n_planches = 0
    partie_semelle = {}                                           # partie où dessiner la semelle
    for c, tr in troncons.items():
        if raccord[c] or z_sem[c] is None:
            partie_semelle[c] = next(p for p, ns in enumerate(parties) if tr[0]["niveau"] in {n["nom"] for n in ns})
        else:
            partie_semelle[c] = next((p for p, ns in enumerate(parties) if max(n["z_haut"] for n in ns) > z_sem[c]), 0)
    for p, ns in enumerate(parties):
        noms = {n["nom"] for n in ns}
        base = z_bas if p == 0 else min(n["z_bas"] for n in ns)
        visibles = [f for f in familles if any(s["niveau"] in noms for s in troncons[f["code"]]) or partie_semelle[f["code"]] == p]
        for i0 in range(0, len(visibles), par_feuille):
            sous = f"Vue suivant X — échelle 1:{ech} — zones critiques RPS 2011, recouvrements 50 Ø"
            if len(parties) > 1:
                sous += f" — partie {p + 1}/{len(parties)} : {ns[0]['nom']} à {ns[-1]['nom']}"
            if not cotes:
                sous += " — altitudes non fournies : hauteurs d'étage cumulées"
            P = Planche(D, "Élévation des files de poteaux" + (" (suite)" if n_planches else ""), sous, (0, 0))
            n_planches += 1

            def y_de(z):
                return P.y0 + y_bas + (z - base) * k

            for j, f in enumerate(visibles[i0:i0 + par_feuille]):
                xc = P.x0 + MARGE + 5 + (j + 0.5) * pas
                lignes = _liste_elements(f["axes"], int((pas - 10) / 1.75))
                D.texte(f"{f['code']} — {_nb_poteaux(f['axes'])}", xc, P.y0 + A1[1] - MARGE - 34, 3.8, MC)
                for m, t_ in enumerate(lignes[:2] + (["… liste complète : tableau des poteaux"] if len(lignes) > 2 else [])):
                    D.texte(t_, xc, P.y0 + A1[1] - MARGE - 39.5 - 3.4 * m, 2.2, MC)
                D.texte(f"Poutres : file {f['axes'][0]}", xc, P.y0 + A1[1] - MARGE - 39.5 - 3.4 * min(len(lignes), 3), 2.0, MC)
                tr = troncons[f["code"]]
                for s in tr:
                    if s["niveau"] in noms:
                        _dessiner_troncon(D, xc, y_de, k, s, par_type.get(id(s["ligne"])), par_type,
                                          poutres_au_noeud(lot, s["ligne"], trame_x, trame_y), mat, cotes)
                c = f["code"]
                if partie_semelle[c] != p:
                    continue
                if f["semelle"] and z_sem[c] is None and not raccord[c]:
                    D.texte(f"{f['semelle'].get('nom')} : semelle non dessinée : pas de poteau au niveau {files['niveaux'][0]['nom']}",
                            xc, y_de(tr[0]["z0"]) - 5, 2.0, MC, "ACIER_LONG")
                    continue
                _dessiner_semelle(D, xc, y_de(z_dessus[c]), k, f, tr[0], codes_s, id(tr[0]["ligne"]) in par_type, mat, z_sem[c], raccord[c])
    return n_planches
