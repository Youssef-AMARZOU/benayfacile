"""Ossature d'un modèle Robot : poteaux, poutres, semelles, voiles avec leurs efforts.

Deux sources produisent le même format (« ossature ») :
  - `ossature_simulation()` : bâtiment R+4 de démonstration, efforts par descente
    de charges (surfaces d'influence) — sert sans Robot et dans les tests ;
  - `extraire_ossature_com(projet)` : lecture d'un projet Robot ouvert via l'API
    COM RobotOM (géométrie, sections, efforts ELU / ELS, réactions d'appui).

Le classement des barres (poteau / poutre), la détection des niveaux et la
lecture des sections sont de simples fonctions Python, testées sans Robot.

Format d'un élément (unités : cm, m, kN, kN.m) :
  poteau  : id, nom, niveau, a_cm, b_cm, hauteur_m, lf_m, nu_kn, ns_kn, mx_knm, my_knm
  poutre  : id, nom, niveau, b_cm, h_cm, portee_m, mu_knm, ms_knm, vu_kn
  semelle : id, nom, axe, a_poteau_cm, b_poteau_cm, ns_kn, nu_kn, mx_knm, my_knm
  voile   : id, nom, niveau, longueur_m, ep_cm, n_kn, m_knm, v_kn
Un champ absent ou None signifie « non extrait » : l'élément porte alors une
remarque et le calcul en lot le signale au lieu d'inventer une valeur.
"""
from __future__ import annotations

import math
import re
from typing import Dict, List, Optional, Sequence, Tuple

# ───────────────────────── outils géométriques ─────────────────────────

TOL_Z = 0.05          # m : deux altitudes plus proches sont le même niveau
VERTICALE = 0.95      # |dz|/L au-delà : barre verticale (poteau)
HORIZONTALE = 0.10    # |dz|/L en deçà : barre horizontale (poutre)
COEF_LF = 0.7         # lf = 0,7·l0 (poteau encastré en pied, bâtiment à étages, BAEL B.8.3,31)


def nom_niveau(i: int) -> str:
    return "RDC" if i == 0 else f"R+{i}"


def niveau_plancher(i: int) -> str:
    """Poutre ou panneau horizontal à l'altitude d'indice i : il appartient au plancher haut du niveau i − 1.
    Au niveau le plus bas (i = 0), c'est le niveau fondation (longrines, dallage)."""
    return "Fondation" if i <= 0 else nom_niveau(i - 1)


def niveaux_depuis_z(altitudes: Sequence[float], tol: float = TOL_Z) -> List[float]:
    """Altitudes distinctes triées (regroupement à `tol` près)."""
    zs: List[float] = []
    for z in sorted(altitudes):
        if not zs or z - zs[-1] > tol:
            zs.append(z)
    return zs


def indice_niveau(z: float, niveaux: Sequence[float], tol: float = TOL_Z) -> int:
    for i, zn in enumerate(niveaux):
        if abs(z - zn) <= tol:
            return i
    return min(range(len(niveaux)), key=lambda i: abs(niveaux[i] - z))


FRACTION_PLANCHER = 0.25   # paramètre de lecture du modèle (non normatif) : en deçà, altitude secondaire


def niveaux_planchers(horizontaux: Sequence[Tuple[float, float]], z_pieds: Sequence[float],
                      z_tetes: Sequence[float] = (), tol: float = TOL_Z) -> Tuple[List[float], List[float]]:
    """(planchers, altitudes secondaires).

    `horizontaux` = (altitude, longueur développée) des poutres et panneaux horizontaux. Un plancher porte
    une part notable de la longueur horizontale du plus grand plancher ; une altitude qui en porte moins de
    FRACTION_PLANCHER (palier d'escalier, poutre isolée de mezzanine, linteau) est secondaire : elle ne crée
    pas d'étage, ses éléments vont au plancher immédiatement inférieur. Le pied le plus bas est toujours un
    plancher. Sans aucun élément horizontal (portique seul), on prend pieds et têtes des éléments verticaux."""
    if not horizontaux:
        return niveaux_depuis_z(list(z_pieds) + list(z_tetes), tol), []
    zs = niveaux_depuis_z([z for z, _ in horizontaux], tol)
    poids = {z: 0.0 for z in zs}
    for z, l in horizontaux:
        zp = min(zs, key=lambda q: abs(q - z))
        poids[zp] += l
    pmax = max(poids.values()) or 1.0
    planchers = [z for z in zs if poids[z] >= FRACTION_PLANCHER * pmax]
    secondaires = [z for z in zs if z not in planchers]
    if z_pieds:
        planchers = niveaux_depuis_z(planchers + [min(z_pieds)], tol)
    return planchers, secondaires


def indice_niveau_sous(z: float, niveaux: Sequence[float], tol: float = TOL_Z) -> int:
    """Indice du plancher sur lequel repose un élément dont le pied est à l'altitude z (le plus haut ≤ z)."""
    i = 0
    for k, zn in enumerate(niveaux):
        if zn <= z + tol:
            i = k
    return i


RAPPORT_FUT_ETAGE = 0.5   # paramètre de lecture du modèle (non normatif) : zone sous le plancher bas ≤ ½ étage → fûts


def zone_futs(planchers_h: Sequence[float], z_pied_min: Optional[float],
              voiles: Sequence[Tuple[float, float]] = (), longrines_nommees: bool = False,
              etages: Sequence[Tuple[str, float]] = (), tol: float = TOL_Z) -> Tuple[bool, str]:
    """(zone de fûts ?, motif). Entre le pied le plus bas et le premier plancher (poutres, longrines, dalles) :
    fûts de poteaux (amorces, sous le plancher bas) ou étage (sous-sol, RDC porté directement par les semelles) ?

    Un étage défini dans Robot au niveau des pieds, ou des voiles dans la zone, en font un étage. Sinon, des
    poutres de ce premier plancher nommées « longrine » dans Robot, ou une zone basse (≤ RAPPORT_FUT_ETAGE ×
    l'étage le plus bas au-dessus), en font une zone de fûts. Le motif est affiché à l'utilisateur."""
    if z_pied_min is None or not planchers_h or planchers_h[0] <= z_pied_min + tol:
        return False, ""
    f0 = planchers_h[0]
    h = f0 - z_pied_min
    if len(planchers_h) < 2:
        return False, f"un seul plancher (z = {f0:.2f} m) : la zone de {h:.2f} m sous ce plancher est un étage"
    if any(abs(ze - z_pied_min) <= 0.30 for _, ze in etages):
        return False, f"étage défini dans Robot au niveau des pieds (z = {z_pied_min:.2f} m) : la zone est un étage"
    if any(zb < f0 - tol and zh > z_pied_min + tol for zb, zh in voiles):
        return False, f"voiles entre z = {z_pied_min:.2f} et {f0:.2f} m : niveau enterré traité comme un étage"
    if longrines_nommees:
        return True, f"poutres du plancher bas (z = {f0:.2f} m) nommées longrines dans Robot"
    h_etage = min(b - a for a, b in zip(planchers_h, planchers_h[1:]))
    if h <= RAPPORT_FUT_ETAGE * h_etage + 1e-9:
        return True, (f"hauteur {h:.2f} m sous le plancher bas, au plus la moitié de l'étage le plus bas "
                      f"({h_etage:.2f} m), sans voile")
    return False, f"hauteur {h:.2f} m sous le premier plancher, plus de la moitié de l'étage le plus bas ({h_etage:.2f} m) : étage"


def categorie_poutre(nom_section: str = "", nom_type: str = "", au_niveau_fondation: bool = False,
                     relie_appuis: bool = False, porte_panneau: Optional[bool] = None) -> Tuple[str, str]:
    """(catégorie, motif) d'un élément horizontal : « poutre », « longrine » ou « chaînage ».

    1. Le nom de la section (ou un type de barre personnalisé « Longrine », « Chaînage ») donné dans Robot ;
    2. au niveau des fondations : longrine si l'élément relie deux semelles, poutre s'il porte une dalle
       du plancher bas, chaînage sinon ;
    3. aux étages : chaînage s'il ne porte aucun des panneaux de dalle modélisés au même niveau, poutre sinon
       (et poutre par défaut quand aucun panneau n'est modélisé à ce niveau)."""
    from common import categorie_par_nom
    cat = categorie_par_nom(nom_section) if nom_section else None
    if cat is None and nom_type:
        c2 = categorie_par_nom(nom_type)
        if c2 and c2[0] != "poutre":          # « Poutre BA » est le type par défaut de Robot : pas une intention
            cat = c2
    if cat:
        return cat
    if au_niveau_fondation:
        if relie_appuis:
            return "longrine", "relie deux semelles au niveau des fondations"
        if porte_panneau:
            return "poutre", "porte un panneau de dalle du plancher bas"
        return "chainage", ("au niveau des fondations, ne relie pas deux semelles et "
                            + ("ne porte aucun panneau de dalle" if porte_panneau is False
                               else "aucune dalle modélisée au plancher bas") + " (à confirmer)")
    if porte_panneau is None:
        return "poutre", "aucun panneau de dalle modélisé à ce niveau : poutre par défaut"
    if porte_panneau:
        return "poutre", "porte un panneau de dalle"
    return "chainage", "ne porte aucun des panneaux de dalle modélisés à ce niveau"


def noms_des_niveaux(niveaux: Sequence[float], etages: Sequence[Tuple[str, float]] = (),
                     tol: float = 0.30) -> List[str]:
    """Nom de l'étage qui part de chaque plancher (le dernier plancher, la toiture, n'en a pas).

    Les étages définis dans Robot (nom, altitude du plancher bas) sont repris quand ils correspondent à un
    plancher du modèle. Sinon : les étages entièrement sous Z = 0 sont des sous-sols (S-1, S-2… ; le ±0,00
    du projet est pris à Z = 0 du modèle, convention signalée), puis RDC, R+1…"""
    n = len(niveaux)
    i_rdc = 0
    for i in range(n - 1):
        if niveaux[i + 1] <= TOL_Z:
            i_rdc = i + 1
    noms = [f"S-{i_rdc - i}" if i < i_rdc else nom_niveau(i - i_rdc) for i in range(n)]
    utilises = set()
    for i, z in enumerate(niveaux):
        proches = [(abs(ze - z), nom) for nom, ze in etages if abs(ze - z) <= tol and nom and nom not in utilises]
        if proches:
            nom = min(proches)[1].strip()
            noms[i] = nom
            utilises.add(nom)
    return noms


def trame_depuis(points_xy: Sequence[Tuple[float, float]], tol: float = 0.10) -> Tuple[List[float], List[float]]:
    """Files de la trame : abscisses et ordonnées distinctes des poteaux et des extrémités de voiles."""
    return (niveaux_depuis_z([p[0] for p in points_xy], tol), niveaux_depuis_z([p[1] for p in points_xy], tol))


def classer_panneau(pts: Sequence[Tuple[float, float, float]]) -> str:
    """'horizontal', 'vertical' ou 'incline' d'après la normale du contour (méthode de Newell),
    indépendamment de la taille du panneau (une rampe longue n'est pas un voile)."""
    nx = ny = nz = 0.0
    for k in range(len(pts)):
        x1, y1, z1 = pts[k]
        x2, y2, z2 = pts[(k + 1) % len(pts)]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    n = math.sqrt(nx * nx + ny * ny + nz * nz)
    if n < 1e-9:
        return "incline"
    c = abs(nz) / n
    if c >= VERTICALE:
        return "horizontal"
    if c <= HORIZONTALE:
        return "vertical"
    return "incline"


def classer_barre(p1: Tuple[float, float, float], p2: Tuple[float, float, float]) -> Optional[str]:
    """'poteau', 'poutre' ou None (barre inclinée : ni l'un ni l'autre)."""
    dx, dy, dz = (p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2])
    longueur = math.sqrt(dx * dx + dy * dy + dz * dz)
    if longueur < 1e-6:
        return None
    r = abs(dz) / longueur
    if r >= VERTICALE:
        return "poteau"
    if r <= HORIZONTALE:
        return "poutre"
    return None


_DIMS = re.compile(r"(\d+(?:[.,]\d+)?)\s*[xX×*]\s*(\d+(?:[.,]\d+)?)")


def dimensions_section(nom: str) -> Optional[Tuple[float, float]]:
    """Lit « B 30x50 », « R30*30 », « BA 25 x 60 »… → (b, h) en cm.

    Les noms Robot en mm (« 300x500 ») sont ramenés en cm.
    """
    if not nom:
        return None
    m = _DIMS.search(nom)
    if not m:
        return None
    b, h = (float(v.replace(",", ".")) for v in m.groups())
    if b > 150 or h > 300:          # vraisemblablement des mm
        b, h = b / 10.0, h / 10.0
    return round(b, 1), round(h, 1)


def epaisseur_depuis_nom(nom: str) -> Optional[float]:
    """« Voile 18 », « BA20 », « ep=0.20 » → épaisseur en cm."""
    if not nom:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)?)", nom)
    if not m:
        return None
    v = float(m.group(1).replace(",", "."))
    if v < 1:            # en m
        v *= 100
    elif v > 100:        # en mm
        v /= 10
    return round(v, 1) if 8 <= v <= 100 else None


def libelle_axe(x: float, y: float, trame_x: Sequence[float], trame_y: Sequence[float]) -> str:
    """Repère de file « B2 » (lettres en Y, chiffres en X) si le point est sur la trame."""
    ix = min(range(len(trame_x)), key=lambda i: abs(trame_x[i] - x)) if trame_x else 0
    iy = min(range(len(trame_y)), key=lambda i: abs(trame_y[i] - y)) if trame_y else 0
    from common import lettre_file
    return f"{lettre_file(iy)}{ix + 1}"


def _resume(oss: dict) -> dict:
    return {k: len(oss.get(k, [])) for k in ("poteaux", "poutres", "semelles", "voiles")}


DEBORD_BALCON = 0.30   # m : panneau débordant de l'emprise des poteaux de plus que cela → porte-à-faux


def classer_dalle(points: Sequence[Tuple[float, float, float]],
                  emprise: Optional[Tuple[float, float, float, float]]) -> dict:
    """Panneau horizontal : dimensions en plan (lx ≤ ly) et porte-à-faux éventuel.

    `emprise` = (xmin, xmax, ymin, ymax) des poteaux. Un panneau qui dépasse cette emprise de plus
    de DEBORD_BALCON est un balcon (ou contient un balcon) : son débord est le porte-à-faux. Ce
    repérage géométrique est à confirmer par l'ingénieur.
    """
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    cotes = sorted((max(xs) - min(xs), max(ys) - min(ys)))
    debord = 0.0
    if emprise:
        x0, x1, y0, y1 = emprise
        debord = max(x0 - min(xs), max(xs) - x1, y0 - min(ys), max(ys) - y1, 0.0)
    balcon = debord > DEBORD_BALCON
    return {"lx_m": round(cotes[0], 2), "ly_m": round(cotes[1], 2),
            "type": "balcon" if balcon else "dalle", "porte_a_faux_m": round(debord, 2) if balcon else None}


# ───────────────────────── simulation R+4 ─────────────────────────

# Hypothèses de charges de la simulation (habitation, BAEL / DTU usuels)
G_PLANCHER = 6.5      # kN/m² : dalle 16 cm (4,0) + revêtements (1,5) + cloisons (1,0)
Q_PLANCHER = 1.5      # kN/m² : habitation
G_TERRASSE = 7.0      # kN/m² : dalle + forme de pente + étanchéité
Q_TERRASSE = 1.0      # kN/m² : terrasse inaccessible
GAMMA_BA = 25.0       # kN/m³


def _pu(g: float, q: float) -> float:
    return 1.35 * g + 1.5 * q


def ossature_simulation(trame_x: Sequence[float] = (0, 6, 12), trame_y: Sequence[float] = (0, 5, 10),
                        hauteur_etage: float = 3.0, nb_niveaux: int = 5) -> dict:
    """R+4 sur trame régulière : descente de charges par surfaces d'influence.

    Niveaux RDC à R+4 (plancher haut de chaque niveau) ; le dernier est la terrasse.
    Poteaux 40×40 aux deux premiers niveaux, 30×30 au-dessus ; poutres 25×50 ;
    deux voiles de 4,00 m × 18 cm sur les pignons ; une semelle par poteau.
    """
    from common import lettre_file
    tx, ty = list(trame_x), list(trame_y)

    def demi(trame: List[float], i: int) -> float:
        g = (trame[i] - trame[i - 1]) / 2 if i > 0 else 0.0
        d = (trame[i + 1] - trame[i]) / 2 if i < len(trame) - 1 else 0.0
        return g + d

    def section_poteau(niv: int) -> Tuple[float, float]:
        return (40.0, 40.0) if niv < 2 else (30.0, 30.0)

    poteaux, poutres, semelles, voiles = [], [], [], []
    for ix, x in enumerate(tx):
        for iy, y in enumerate(ty):
            axe = f"{lettre_file(iy)}{ix + 1}"
            surface = demi(tx, ix) * demi(ty, iy)
            rive = ix in (0, len(tx) - 1) or iy in (0, len(ty) - 1)
            for niv in range(nb_niveaux):
                # planchers portés : du niveau `niv` jusqu'à la terrasse
                n_u = n_s = 0.0
                for k in range(niv, nb_niveaux):
                    terrasse = k == nb_niveaux - 1
                    g = G_TERRASSE if terrasse else G_PLANCHER
                    q = Q_TERRASSE if terrasse else Q_PLANCHER
                    a, b = section_poteau(k)
                    pp = GAMMA_BA * a * b / 1e4 * hauteur_etage
                    n_u += _pu(g, q) * surface + 1.35 * pp
                    n_s += (g + q) * surface + pp
                a, b = section_poteau(niv)
                # moments : excentricité additionnelle (BAEL A.4.3,5 : max(2 cm, l/250)),
                # majorée en rive (poutres non équilibrées)
                e0 = max(0.02, hauteur_etage / 250.0) * (2.0 if rive else 1.0)
                poteaux.append({
                    "id": f"P-{axe}-{niv}", "nom": f"P {axe}", "niveau": nom_niveau(niv), "axe": axe,
                    "x_m": x, "y_m": y, "z_m": niv * hauteur_etage,
                    "a_cm": a, "b_cm": b, "hauteur_m": hauteur_etage,
                    "lf_m": round(COEF_LF * hauteur_etage, 2),
                    "nu_kn": round(n_u, 1), "ns_kn": round(n_s, 1),
                    "mx_knm": round(n_u * e0, 1), "my_knm": round(n_u * e0 * 0.5, 1),
                })
            p_rdc = next(p for p in poteaux if p["axe"] == axe and p["niveau"] == "RDC")
            semelles.append({
                "id": f"S-{axe}", "nom": f"S {axe}", "axe": axe, "x_m": x, "y_m": y, "z_m": 0.0,
                "fut": {"z_bas_m": None, "z_haut_m": 0.0, "hauteur_m": None, "modelise": False,
                        "a_cm": p_rdc["a_cm"], "b_cm": p_rdc["b_cm"], "poteau": p_rdc["id"],
                        "source": "poteau du RDC encastré à Z = 0 : fût non modélisé"},
                "a_poteau_cm": p_rdc["a_cm"], "b_poteau_cm": p_rdc["b_cm"],
                "ns_kn": p_rdc["ns_kn"], "nu_kn": p_rdc["nu_kn"],
                "mx_knm": 0.0, "my_knm": 0.0,
            })

    for niv in range(nb_niveaux):
        terrasse = niv == nb_niveaux - 1
        g = G_TERRASSE if terrasse else G_PLANCHER
        q = Q_TERRASSE if terrasse else Q_PLANCHER
        b, h = 25.0, 50.0
        pp = GAMMA_BA * b * h / 1e4
        # poutres suivant X (portées entre files 1-2, 2-3…) sur chaque file A, B, C…
        for direction, trame, autre in (("X", tx, ty), ("Y", ty, tx)):
            for j, _ in enumerate(autre):
                largeur = demi(list(autre), j)
                for i in range(len(trame) - 1):
                    portee = trame[i + 1] - trame[i]
                    pu = _pu(g, q) * largeur + 1.35 * pp
                    ps = (g + q) * largeur + pp
                    if direction == "X":
                        nom = f"{lettre_file(j)}{i + 1}-{lettre_file(j)}{i + 2}"
                        xy = (trame[i], autre[j], trame[i + 1], autre[j])
                    else:
                        nom = f"{lettre_file(i)}{j + 1}-{lettre_file(i + 1)}{j + 1}"
                        xy = (autre[j], trame[i], autre[j], trame[i + 1])
                    # poutre continue : M ≈ pl²/10 en travée (forfaitaire BAEL annexe E.1 simplifiée)
                    poutres.append({
                        "id": f"B-{direction}-{nom}-{niv}", "nom": f"Pt {nom}", "niveau": nom_niveau(niv),
                        "x1_m": xy[0], "y1_m": xy[1], "x2_m": xy[2], "y2_m": xy[3], "z_m": (niv + 1) * hauteur_etage,
                        "b_cm": b, "h_cm": h, "portee_m": portee,
                        "mu_knm": round(pu * portee ** 2 / 10.0, 1),
                        "ms_knm": round(ps * portee ** 2 / 10.0, 1),
                        "vu_kn": round(1.15 * pu * portee / 2.0, 1),
                    })

    # voiles de pignon : effort sismique repris à parts égales, croissant vers la base
    y_mil = (ty[0] + ty[1]) / 2 if len(ty) > 1 else ty[0]
    for nom, longueur, xv in (("V1", 4.0, tx[0]), ("V2", 4.0, tx[-1])):
        for niv in range(nb_niveaux):
            etages_au_dessus = nb_niveaux - niv
            n = (_pu(G_PLANCHER, Q_PLANCHER) * longueur * 1.5 + 1.35 * GAMMA_BA * 0.18 * longueur * hauteur_etage) * etages_au_dessus
            v = 36.0 * etages_au_dessus                     # kN
            m = v * hauteur_etage * etages_au_dessus / 2.0  # kN.m
            voiles.append({
                "id": f"V-{nom}-{niv}", "nom": nom, "niveau": nom_niveau(niv),
                "x1_m": xv, "y1_m": y_mil - longueur / 2, "x2_m": xv, "y2_m": y_mil + longueur / 2, "z_m": niv * hauteur_etage,
                "longueur_m": longueur, "ep_cm": 18.0, "hauteur_m": hauteur_etage,
                "n_kn": round(n, 1), "m_knm": round(m, 1), "v_kn": round(v, 1),
            })

    oss = {"poteaux": poteaux, "poutres": poutres, "semelles": semelles, "voiles": voiles,
           "niveaux": [nom_niveau(i) for i in range(nb_niveaux)],
           "trame_x_m": tx, "trame_y_m": ty,
           "fondation": {"zone_futs": False, "motif": "", "z_plancher_bas_m": 0.0, "z_dessus_futs_m": 0.0},
           "source": "simulation",
           "hypotheses": [
               f"Planchers : G = {G_PLANCHER} kN/m², Q = {Q_PLANCHER} kN/m² ; terrasse : G = {G_TERRASSE}, Q = {Q_TERRASSE} kN/m².",
               "Poteaux : descente de charges par surfaces d'influence, ELU 1,35G + 1,5Q, lf = 0,7·l0.",
               "Poutres : M = pl²/10 en travée, V = 1,15·pl/2 (continuité forfaitaire).",
               "Semelles : efforts en pied des poteaux du RDC.",
               "Voiles : efforts sismiques forfaitaires de démonstration.",
           ]}
    oss["resume"] = _resume(oss)
    return oss


# ───────────────────────── extraction Robot (COM) ─────────────────────────
# Chemins de l'API RobotOM (Robot Structural Analysis 2020 à 2025) :
#   projet.Structure.Nodes / Bars / Cases / Objects / Labels   (modèle)
#   projet.Structure.Results.Bars.Forces.Value(barre, cas, x)  (efforts, N et N·m)
#   projet.Structure.Results.Nodes.Reactions.Value(noeud, cas) (réactions)
# Avec les classes générées par win32com (makepy), un attribut absent de la
# bibliothèque de types lève une erreur : chaque accès suit donc un chemin
# documenté, avec repli, et une lecture qui échoue est signalée, jamais inventée.

def _const(nom: str, defaut: int) -> int:
    """Constante RobotOM ; lue après connexion, quand la bibliothèque de types est chargée."""
    try:
        from win32com.client import constants  # type: ignore
        return int(getattr(constants, nom))
    except Exception:
        return defaut


POSITIONS = (0.0, 0.25, 0.5, 0.75, 1.0)
MOTS_ELU = ("ELU", "ULS", "STR")
MOTS_ELS = ("ELS", "SLS", "CAR", "SER")
_G = re.compile(r"(^|[^A-Z])(G\d*|PERM\w*|DL|DEAD\w*|PP|POIDS\w*|CP|SELF\w*)([^A-Z]|$)")
_Q = re.compile(r"(^|[^A-Z])(Q\d*|EXPL\w*|LL|LIVE\w*|SURCH\w*|IMPOS\w*)([^A-Z]|$)")

# Actions ni permanentes ni d'exploitation, reconnues au nom même quand la nature du cas est restée celle par défaut.
_AUTRE_ACTION = re.compile(r"SEISM|SISM|SÉISM|VENT|WIND|ACCID|NEIGE|SNOW|TEMP|RETRAIT")

# Situations sismiques et accidentelles : d'autres coefficients et d'autres règles ; jamais lues comme un ELU courant.
_ACCIDENTELLE = re.compile(r"SEISM|SISM|SÉISM|ACCID|(^|[^A-Z])ACC([^A-Z]|$)")

# Une combinaison de calcul : liste de (numéro de cas, coefficient)
Combinaison = List[Tuple[int, float]]


def choisir_cas(cas: Sequence[Tuple[int, str]], cas_elu: Optional[int], cas_els: Optional[int]) -> Tuple[Optional[int], Optional[int]]:
    """Numéros des combinaisons ELU / ELS : imposés, sinon reconnus par leur nom (FR ou EN)."""
    def cherche(mots: Sequence[str]) -> Optional[int]:
        for num, nom in cas:
            n = (nom or "").upper()
            if any(re.search(rf"(^|[^A-Z]){m}([^A-Z]|$)", n) for m in mots):
                return num
        return None
    return (cas_elu or cherche(MOTS_ELU), cas_els or cherche(MOTS_ELS))


def combinaisons_de_calcul(cas: Sequence[Tuple[int, str, Optional[int], Optional[int]]],
                           cas_elu: Optional[int] = None, cas_els: Optional[int] = None
                           ) -> Tuple[Optional[Combinaison], Optional[Combinaison], List[str]]:
    """ELU et ELS à lire. `cas` : (numéro, nom, nature, type) de chaque cas Robot.

    1. combinaisons imposées, ou nommées ELU / ELS (ULS / SLS) dans le projet ;
    2. sinon, reconstituées à partir des cas simples, l'analyse étant linéaire :
       ELU = 1,35 ΣG + 1,5 ΣQ, ELS = ΣG + ΣQ.
    """
    remarques: List[str] = []
    elu, els = choisir_cas([(n, nom) for n, nom, _, _ in cas], cas_elu, cas_els)
    if elu is not None and els is not None:
        return [(elu, 1.0)], [(els, 1.0)], remarques
    permanent, exploitation = _const("I_CN_PERMANENT", 0), _const("I_CN_EXPLOATATION", 1)
    simple = _const("I_CT_SIMPLE", 0)
    g, q = [], []
    for num, nom, nature, typ in cas:
        if typ is not None and typ != simple:
            continue
        n = (nom or "").upper()
        if _G.search(n) or (nature == permanent and not _Q.search(n)):
            g.append(num)
        elif _Q.search(n) or nature == exploitation:
            q.append(num)
    if not g:
        if elu is None:
            remarques.append("Aucune combinaison ELU ni cas permanent G reconnu : indiquez le numéro de la combinaison ELU.")
        if els is None:
            remarques.append("Aucune combinaison ELS ni cas permanent G reconnu : indiquez le numéro de la combinaison ELS.")
        return ([(elu, 1.0)] if elu else None), ([(els, 1.0)] if els else None), remarques
    noms = {n: nom for n, nom, _, _ in cas}
    detail = "G = " + " + ".join(noms[n] for n in g) + ("" if not q else " ; Q = " + " + ".join(noms[n] for n in q))
    if elu is None:
        remarques.append(f"Pas de combinaison ELU dans le projet : 1,35 G + 1,5 Q reconstituée ({detail}).")
    if els is None:
        remarques.append(f"Pas de combinaison ELS dans le projet : G + Q reconstituée ({detail}).")
    elu_c = [(elu, 1.0)] if elu else [(n, 1.35) for n in g] + [(n, 1.5) for n in q]
    els_c = [(els, 1.0)] if els else [(n, 1.0) for n in g] + [(n, 1.0) for n in q]
    return elu_c, els_c, remarques


def _type_nomme(nom: str) -> Optional[str]:
    """ELU ou ELS d'après le nom d'une combinaison ; None pour une enveloppe ou une situation accidentelle.
    Dans une enveloppe Robot (« ELU+ », « ELS- »), N, Mx et My extrêmes ne se produisent pas ensemble."""
    n = (nom or "").upper()
    if _ACCIDENTELLE.search(n) or re.search(r"[+\-]\s*$", n) or re.search(r"(^|[^A-Z])ENV", n):
        return None
    for typ, mots in (("ELU", MOTS_ELU), ("ELS", MOTS_ELS)):
        if any(re.search(rf"(^|[^A-Z]){m}([^A-Z]|$)", n) for m in mots):
            return typ
    return None


def combinaisons_a_verifier(cas: Sequence[Tuple[int, str, Optional[int], Optional[int]]],
                            cas_elu: Optional[int] = None, cas_els: Optional[int] = None
                            ) -> Tuple[List[Tuple[str, str, Combinaison]], List[str]]:
    """Toutes les combinaisons ELU et ELS à lire, (nom, type, cas et coefficients), et les remarques.
    Un type absent du projet est reconstitué à partir des cas simples (voir `combinaisons_de_calcul`)."""
    impose = {n: t for n, t in ((cas_elu, "ELU"), (cas_els, "ELS")) if n is not None}
    noms = {n: nom for n, nom, _, _ in cas}
    lues = [(nom, impose.get(n) or _type_nomme(nom), [(n, 1.0)]) for n, nom, _, _ in cas]
    lues = [c for c in lues if c[1]]
    lues += [(f"cas {n}", t, [(n, 1.0)]) for n, t in impose.items() if n not in noms]
    premier = {t: next((c[2][0][0] for c in lues if c[1] == t), None) for t in ("ELU", "ELS")}
    ecartes = {n for n, nom, _, _ in cas if _type_nomme(nom) is None and (
        _ACCIDENTELLE.search((nom or "").upper()) or choisir_cas([(n, nom)], None, None) != (None, None))}
    elu, els, remarques = combinaisons_de_calcul([c for c in cas if c[0] not in ecartes], premier["ELU"], premier["ELS"])
    for typ, comb, libelle in (("ELU", elu, "1,35 G + 1,5 Q"), ("ELS", els, "G + Q")):
        if premier[typ] is None and comb:
            lues.append((f"{typ} {libelle}", typ, comb))
    return lues, remarques


def cas_non_lus(cas: Sequence[Tuple[int, str, Optional[int], Optional[int]]], lus: Sequence[int]) -> List[str]:
    """Noms des cas du projet qu'aucune combinaison lue ne couvre (séisme, vent, accidentel, autres combinaisons…).
    `lus` : cas et combinaisons lus, avec les cas qui les composent. Un cas simple de charges permanentes ou
    d'exploitation n'est pas une situation à vérifier seule ; tout le reste est signalé, y compris un nom inconnu."""
    gravitaires = (None, _const("I_CN_PERMANENT", 0), _const("I_CN_EXPLOATATION", 1))
    simple = _const("I_CT_SIMPLE", 0)
    sortie = []
    for num, nom, nature, typ in cas:
        n = (nom or "").upper()
        g, q = bool(_G.search(n)), bool(_Q.search(n))
        connu = (g != q if nature is None else True) and not _AUTRE_ACTION.search(n)
        seisme_ou_accident = _ACCIDENTELLE.search(n) or (
            nature is not None and nature in (_const("I_CN_SEISMIC", -1), _const("I_CN_ACCIDENTAL", -1)))
        if (num in lus and not seisme_ou_accident) or (typ in (None, simple) and nature in gravitaires and connu):
            continue
        sortie.append(nom)
    return sortie


def _composants(struct, combinaison: Optional[Combinaison]) -> List[int]:
    """Numéros des cas lus et, si Robot les donne, des cas qui composent ces combinaisons."""
    numeros = [n for n, _ in combinaison or []]
    for n in list(numeros):
        try:
            facteurs = _typer(struct.Cases.Get(n), "IRobotCaseCombination").CaseFactors
            numeros += [int(facteurs.Get(i).CaseNumber) for i in range(1, int(facteurs.Count) + 1)]
        except Exception:                 # cas simple, ou composition illisible : seul le numéro lu est couvert
            pass
    return numeros


def _typer(obj, interface: str):
    """Objet d'une collection RobotOM vu avec son interface (IRobotBar…) ; sinon tel quel."""
    try:
        from win32com.client import CastTo  # type: ignore
        return CastTo(obj, interface)
    except Exception:
        return obj


def _iter_collection(col, interface: Optional[str] = None):
    for i in range(1, int(col.Count) + 1):
        o = col.Get(i)
        yield _typer(o, interface) if interface else o


def _label(objet, type_label: int) -> str:
    try:
        return objet.GetLabelName(type_label) or ""
    except Exception:
        return ""


def serveur_resultats(projet):
    """IRobotResultServer : Structure.Results (l'API n'en expose pas au niveau du projet)."""
    for chemin in (lambda: projet.Structure.Results, lambda: projet.Results):
        try:
            r = chemin()
            if r is not None:
                return r
        except Exception:
            continue
    raise RuntimeError("résultats inaccessibles dans ce projet Robot")


class _Erreurs:
    """Regroupe les lectures en échec : un message par sorte, avec un exemple."""

    def __init__(self):
        self.par_sorte: Dict[str, List[str]] = {}

    def note(self, sorte: str, qui: str, e: Exception):
        self.par_sorte.setdefault(sorte, []).append(f"{qui} ({e})")

    def remarques(self) -> List[str]:
        out = []
        for sorte, l in self.par_sorte.items():
            out.append(f"{sorte} : {len(l)} élément(s) non lu(s), par exemple {l[0]}." if len(l) > 1 else f"{sorte} : {l[0]}.")
        return out


def _combiner(lire, combinaison: Optional[Combinaison], champs: Sequence[str]) -> Optional[Dict[str, float]]:
    """Somme Σ coef · valeur, champ par champ (analyse linéaire)."""
    if not combinaison:
        return None
    total = dict.fromkeys(champs, 0.0)
    for num, coef in combinaison:
        v = lire(num)
        for c in champs:
            total[c] += coef * float(getattr(v, c))
    return total


def _points_panneau(obj) -> List[Tuple[float, float, float]]:
    """Sommets du contour d'un panneau, par les chemins de l'API connus selon les versions."""
    def depuis(col, attr_point=None):
        pts = []
        for i in range(1, int(col.Count) + 1):
            p = col.Get(i)
            if attr_point:
                p = getattr(_typer(p, "IRobotGeoSegment"), attr_point)
            p = _typer(p, "IRobotGeoPoint3D")
            pts.append((float(p.X), float(p.Y), float(p.Z)))
        return pts

    essais = (
        lambda: depuis(_typer(obj.Main.Geometry, "IRobotGeoContour").Segments, "P1"),
        lambda: depuis(_typer(obj.Main.Geometry, "IRobotGeoPolyline").Segments, "P1"),
        lambda: depuis(obj.Main.DefPoints),
    )
    for essai in essais:
        try:
            pts = essai()
            if len(pts) >= 3:
                return pts
        except Exception:
            continue
    return []


def etages_robot(struct) -> List[Tuple[str, float]]:
    """Étages définis dans Robot (nom, altitude du plancher bas), s'ils existent ; liste vide sinon."""
    out: List[Tuple[str, float]] = []
    try:
        mgr = struct.Storeys
        for i in range(1, int(mgr.Count) + 1):
            e = mgr.Get(i)
            out.append((str(e.Name), float(e.Level)))
    except Exception:
        return []
    return out


def _unique(valeurs: Sequence[Optional[float]]) -> Optional[float]:
    """La valeur commune d'une liste (à 1 mm près), sinon None."""
    vs = [v for v in valeurs if v is not None]
    return vs[0] if vs and all(abs(v - vs[0]) <= 0.001 for v in vs) else None


def _perimetre(pts: Sequence[Tuple[float, float, float]]) -> float:
    return sum(math.dist(pts[k], pts[(k + 1) % len(pts)]) for k in range(len(pts)))


def _rectangulaire(pts: Sequence[Tuple[float, float, float]], tol: float = 0.02) -> bool:
    """Contour rectangulaire aligné sur les axes : chaque sommet est sur un bord du rectangle englobant
    et l'aire du polygone égale celle du rectangle."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    aire_rect = (max(xs) - min(xs)) * (max(ys) - min(ys))
    aire = abs(sum(xs[k] * ys[(k + 1) % len(pts)] - xs[(k + 1) % len(pts)] * ys[k] for k in range(len(pts)))) / 2
    return aire_rect > 0 and abs(aire - aire_rect) <= tol * aire_rect


def _section_barre(barre, struct, type_section: int) -> Tuple[str, Optional[Tuple[float, float]]]:
    """Nom de la section et (b, h) en cm : depuis le nom, sinon depuis les données de la section."""
    nom = _label(barre, type_section)
    dims = dimensions_section(nom)
    if dims or not nom:
        return nom, dims
    try:   # section béton nommée librement (« POT1 ») : dimensions lues dans ses données (m)
        lab = struct.Labels.Get(type_section, nom)
        data = _typer(lab.Data, "IRobotBarSectionData")
        conc = _typer(data.Concrete, "IRobotBarSectionConcreteData")
        for b_, h_ in (("I_BSCDV_BEAM_B", "I_BSCDV_BEAM_H"), ("I_BSCDV_COL_B", "I_BSCDV_COL_H")):
            b, h = conc.GetValue(_const(b_, -1)), conc.GetValue(_const(h_, -1))
            if b and h:
                return nom, (round(float(b) * 100, 1), round(float(h) * 100, 1))
    except Exception:
        pass
    return nom, None


def lire_gamma(barre) -> Optional[float]:
    """Angle gamma de la barre (rotation de la section autour de son axe) ; None s'il n'est pas lisible."""
    try:
        return float(barre.Gamma)
    except (AttributeError, TypeError, ValueError):
        return None
    except Exception:       # erreur COM : même conséquence, orientation inconnue
        return None


def orientation_a_confirmer(dims: Optional[Tuple[float, float]], gamma: Optional[float]) -> Optional[str]:
    """Motif de doute sur le sens des côtés du poteau dans le plan, ou None. Aucune cote n'est tournée ici.
    L'unité de gamma n'est pas confirmée : un angle droit est reconnu en degrés comme en radians."""
    if not dims:
        return None
    droit = gamma is None or abs(math.remainder(gamma, 90.0)) < 1e-3 or (
        abs(gamma) < 2 * math.pi + 1e-3 and abs(math.remainder(gamma, math.pi / 2)) < 1e-3)
    if dims[0] == dims[1] and droit:
        return None         # section carrée : identique après un quart de tour
    return ("orientation du poteau à confirmer : angle gamma "
            + ("illisible" if gamma is None else f"= {gamma:g} dans Robot"))


def sens_compression(elements: Sequence[List[dict]]) -> int:
    """Signe (+1 ou −1) de la compression dans les valeurs lues : celui de la charge totale sous le premier ELS
    (à défaut, la première combinaison), puisqu'un bâtiment descend ses charges vers le sol."""
    tous = [p for pts in elements for p in pts]
    ref = next((p for p in tous if p["type"] == "ELS"), tous[0] if tous else None)
    if ref is None:
        return 1
    total = sum(p["n"] for p in tous if (p["nom"], p["position"]) == (ref["nom"], ref["position"]))
    return -1 if total < 0 else 1


def signer(points: Sequence[dict], sens: int) -> List[dict]:
    """Combinaisons d'un élément : N > 0 en compression, moments avec leur signe, points identiques regroupés."""
    vus = {}
    for p in points:
        n, mx, my = (round(v, 1) + 0.0 for v in (sens * p["n"], p["mx"], p["my"]))      # + 0.0 : pas de « -0.0 »
        vus.setdefault((p["nom"], p["type"], n, mx, my), {"nom": p["nom"], "type": p["type"], "position": p["position"],
                                                          "n_kn": n, "mx_knm": mx, "my_knm": my})
    return list(vus.values())


def principale(combinaisons: Sequence[dict], typ: str) -> Optional[dict]:
    """Combinaison de plus grand effort normal ; à égalité, celle de plus grands moments."""
    return max((c for c in combinaisons if c["type"] == typ), default=None,
               key=lambda c: (c["n_kn"], abs(c["mx_knm"]) + abs(c["my_knm"])))


def extraire_ossature_com(projet, cas_elu: Optional[int] = None, cas_els: Optional[int] = None) -> dict:
    """Lit le projet Robot ouvert. Chaque élément illisible est signalé, pas inventé."""
    struct = projet.Structure
    resultats = serveur_resultats(projet)
    t_section = _const("I_LT_BAR_SECTION", 1)
    t_epaisseur = _const("I_LT_PANEL_THICKNESS", 18)
    erreurs = _Erreurs()
    remarques: List[str] = []

    cas = []
    for c in _iter_collection(struct.Cases.GetAll(), "IRobotCase"):
        nature = typ = None
        try:
            nature = int(c.Nature)
        except Exception:
            pass
        try:
            typ = int(c.Type)
        except Exception:
            pass
        cas.append((int(c.Number), str(c.Name), nature, typ))
    combinaisons, rem_cas = combinaisons_a_verifier(cas, cas_elu, cas_els)
    remarques += rem_cas
    non_lus = cas_non_lus(cas, [n for _, _, c in combinaisons for n in _composants(struct, c)])
    if non_lus:
        remarques.append("Cas de charge non vérifiés : " + ", ".join(non_lus)
                         + ". Tous les éléments restent « à revoir » tant qu'ils ne sont pas pris en compte.")

    noeuds: Dict[int, Tuple[float, float, float]] = {}
    for n in _iter_collection(struct.Nodes.GetAll(), "IRobotNode"):
        try:
            noeuds[int(n.Number)] = (float(n.X), float(n.Y), float(n.Z))
        except Exception as e:
            erreurs.note("Nœuds", "nœud ?", e)
    if not noeuds:
        raise RuntimeError("le projet ne contient aucun nœud lisible")

    # 1) géométrie seule : barres et panneaux classés, pour trouver les planchers et la trame
    barres = []
    inclinees = []
    for barre in _iter_collection(struct.Bars.GetAll(), "IRobotBar"):
        try:
            num = int(barre.Number)
            p1, p2 = noeuds[int(barre.StartNode)], noeuds[int(barre.EndNode)]
        except Exception as e:
            erreurs.note("Barres", "barre ?", e)
            continue
        genre = classer_barre(p1, p2)
        if genre is None:
            inclinees.append((num, p1, p2))
            continue
        barres.append((barre, num, p1, p2, genre))
    panneaux = []
    try:
        for obj in _iter_collection(struct.Objects.GetAll(), "IRobotObjObject"):
            pts = _points_panneau(obj)
            if len(pts) >= 3:
                panneaux.append((obj, pts, classer_panneau(pts)))
    except Exception as e:
        remarques.append(f"Panneaux : lecture impossible ({e}).")

    z_horiz = [((p1[2] + p2[2]) / 2, math.dist(p1, p2)) for _, _, p1, p2, g in barres if g == "poutre"] \
        + [(sum(p[2] for p in pts) / len(pts), _perimetre(pts) / 2) for _, pts, sorte in panneaux if sorte == "horizontal"]
    z_pieds = [min(p1[2], p2[2]) for _, _, p1, p2, g in barres if g == "poteau"] \
        + [min(p[2] for p in pts) for _, pts, sorte in panneaux if sorte == "vertical"]
    z_tetes = [max(p1[2], p2[2]) for _, _, p1, p2, g in barres if g == "poteau"]
    niveaux, secondaires = niveaux_planchers(z_horiz, z_pieds, z_tetes)
    niveaux = niveaux or niveaux_depuis_z([p[2] for p in noeuds.values()])
    if secondaires:
        remarques.append(f"{len(secondaires)} altitude(s) secondaire(s) (palier, poutre isolée…) rattachée(s) au plancher "
                         f"inférieur, par exemple z = {secondaires[0]:.2f} m : pas d'étage créé pour elles.")
    etages = etages_robot(struct)
    t_type = _const("I_LT_MEMBER_TYPE", -1)       # type de barre (« Longrine »…) : lu seulement si la constante existe

    def noms_barre(barre) -> Tuple[str, str]:
        return _label(barre, t_section), (_label(barre, t_type) if t_type >= 0 else "")

    # zone entre les pieds et le premier plancher : fûts de poteaux (fondation) ou étage ?
    planchers_h = niveaux_planchers(z_horiz, [])[0] if z_horiz else []
    z_pied_min = min(z_pieds) if z_pieds else None
    longrines_nommees = bool(planchers_h) and any(
        categorie_poutre(*noms_barre(b))[0] == "longrine"
        for b, _, p1, p2, g in barres if g == "poutre" and abs((p1[2] + p2[2]) / 2 - planchers_h[0]) <= TOL_Z)
    voiles_z = [(min(q[2] for q in pts), max(q[2] for q in pts)) for _, pts, sorte in panneaux if sorte == "vertical"]
    futs, motif_futs = zone_futs(planchers_h, z_pied_min, voiles_z, longrines_nommees, etages)
    if futs:
        niveaux = list(planchers_h)          # les étages partent du plancher bas ; dessous : fûts (niveau Fondation)
    if futs:
        remarques.append("Fûts de poteaux : tronçons entre les semelles et le plancher bas (z = "
                         f"{planchers_h[0]:.2f} m), rattachés au niveau Fondation — {motif_futs}.")
    noms = noms_des_niveaux(niveaux, etages)
    if any(n.startswith("S-") for n in noms) and not etages:
        remarques.append("Sous-sols : étages entièrement sous Z = 0, nommés S-1, S-2… (le ±0,00 du projet est pris à "
                         "Z = 0 du modèle) ; définissez les étages dans Robot pour imposer d'autres noms.")
    if etages:
        repris = sum(1 for n in noms if n in {e[0] for e in etages})
        remarques.append(f"Niveaux : {repris} nom(s) repris des étages définis dans Robot, "
                         f"{len(noms) - repris} nommé(s) depuis le plancher le plus bas (RDC, R+1…).")

    def nom_etage(i: int) -> str:
        return noms[i] if 0 <= i < len(noms) else nom_niveau(i)

    def nom_plancher(i: int) -> str:
        return "Fondation" if i <= 0 else nom_etage(i - 1)

    xy_verticaux = [(min(p1, p2, key=lambda q: q[2])[0], min(p1, p2, key=lambda q: q[2])[1])
                    for _, _, p1, p2, g in barres if g == "poteau"] \
        + [(p[0], p[1]) for _, pts, sorte in panneaux if sorte == "vertical" for p in pts]
    trame_x, trame_y = trame_depuis(xy_verticaux or [(p[0], p[1]) for p in noeuds.values()])

    efforts = resultats.Bars.Forces
    reactions = resultats.Nodes.Reactions

    def efforts_barre(num: int) -> List[dict]:
        """Efforts simultanés et signés (kN, kN·m), pour chaque combinaison et chaque section de la barre."""
        points = []
        for nom, typ, comb in combinaisons:
            for pos in POSITIONS:
                f = _combiner(lambda c: efforts.Value(num, c, pos), comb, ("FX", "FZ", "MY", "MZ"))
                points.append({"nom": nom, "type": typ, "position": pos, "n": f["FX"] / 1e3, "v": f["FZ"] / 1e3,
                               "mx": f["MY"] / 1e3, "my": f["MZ"] / 1e3})
        return points

    def enveloppe_poutre(points: List[dict], typ: str) -> Optional[dict]:
        """Poutre : flexion et effort tranchant se vérifient séparément, chacun sous son maximum."""
        p = [x for x in points if x["type"] == typ]
        return {"my": max(abs(x["mx"]) for x in p), "v": max(abs(x["v"]) for x in p),
                "my_appui": min(min(x["mx"] for x in p), 0.0)} if p else None

    poteaux, poutres, pieds = [], [], {}
    points_poteaux: List[Tuple[dict, List[dict]]] = []
    orientations: Dict[str, Optional[str]] = {}
    gammas_illisibles = 0
    infos_poutres = []
    # semelle sous un poteau dont le pied ne repose ni sur la tête d'un autre poteau ni sur un plancher porté
    # (poteau naissant) : fondations à plusieurs altitudes et terrain en pente compris
    tetes = {(round(max(p1, p2, key=lambda q: q[2])[0], 2), round(max(p1, p2, key=lambda q: q[2])[1], 2),
              round(max(p1[2], p2[2]), 2)) for _, _, p1, p2, g in barres if g == "poteau"}
    z_poutres = niveaux_depuis_z([(p1[2] + p2[2]) / 2 for _, _, p1, p2, g in barres if g == "poutre"])
    for barre, num, p1, p2, genre in barres:
        section_nom, dims = _section_barre(barre, struct, t_section)
        bas = p1 if p1[2] <= p2[2] else p2
        niv = indice_niveau_sous(bas[2] if genre == "poteau" else (p1[2] + p2[2]) / 2, niveaux)
        longueur = math.dist(p1, p2)
        try:
            points = efforts_barre(num)
        except Exception as e:
            points = []
            erreurs.note("Efforts des barres", f"barre {num}", e)
        if genre == "poteau":
            axe = libelle_axe(bas[0], bas[1], trame_x, trame_y)
            est_fut = futs and max(p1[2], p2[2]) <= niveaux[0] + TOL_Z
            el = {"id": f"P{num}", "nom": f"{'F' if est_fut else 'P'} {axe}",
                  "niveau": "Fondation" if est_fut else nom_etage(niv), "axe": axe,
                  "role": "fut" if est_fut else "poteau",
                  "x_m": round(bas[0], 3), "y_m": round(bas[1], 3), "z_m": round(bas[2], 3),
                  "a_cm": dims[0] if dims else None, "b_cm": dims[1] if dims else None,
                  "hauteur_m": round(longueur, 2), "lf_m": round(COEF_LF * longueur, 2),
                  "nu_kn": None, "ns_kn": None, "mx_knm": None, "my_knm": None,      # remplis une fois le signe de N connu
                  "cas_non_lus": non_lus,
                  "section_robot": section_nom}
            gamma = lire_gamma(barre)
            gammas_illisibles += gamma is None
            orientations[el["id"]] = orientation_a_confirmer(dims, gamma)
            poteaux.append(el)
            points_poteaux.append((el, points))
            sur_tete = (round(bas[0], 2), round(bas[1], 2), round(bas[2], 2)) in tetes
            sur_poutre = any(abs(bas[2] - z) <= TOL_Z for z in z_poutres) and niv > 0
            if not sur_tete and not sur_poutre:
                pieds[num] = (bas, el)
        else:
            u, s = enveloppe_poutre(points, "ELU"), enveloppe_poutre(points, "ELS")
            el = {"id": f"B{num}", "nom": f"Pt {num}", "niveau": nom_plancher(niv),
                  "x1_m": round(p1[0], 3), "y1_m": round(p1[1], 3), "x2_m": round(p2[0], 3), "y2_m": round(p2[1], 3),
                  "z_m": round((p1[2] + p2[2]) / 2, 3), "z1_m": round(p1[2], 3), "z2_m": round(p2[2], 3),
                  "b_cm": dims[0] if dims else None, "h_cm": dims[1] if dims else None,
                  "portee_m": round(longueur, 2),
                  "mu_knm": round(u["my"], 1) if u else None, "ms_knm": round(s["my"], 1) if s else None,
                  "vu_kn": round(u["v"], 1) if u else None,
                  # moment négatif (fibre supérieure tendue) : signalé, les aciers supérieurs ne sont pas calculés
                  "m_appui_knm": round(u["my_appui"], 1) if u else None, "cas_non_lus": non_lus, "section_robot": section_nom}
            poutres.append(el)
            infos_poutres.append((el, niv, noms_barre(barre)[1], num))
    sens, inverse = sens_compression([p for _, p in points_poteaux]), None
    if sens < 0:       # contraire à la convention documentée de Robot (FX > 0 en compression)
        inverse = ("signe de N : la compression est lue négative, au contraire de la convention Robot ; "
                   "à confirmer dans le modèle")
        remarques.append(inverse[0].upper() + inverse[1:] + ".")
    for el, points in points_poteaux:
        el["combinaisons"] = signer(points, sens)
        el["a_confirmer"] = [m for m in (inverse, orientations[el["id"]]) if m]
        u, s = principale(el["combinaisons"], "ELU"), principale(el["combinaisons"], "ELS")
        if u:
            el.update(nu_kn=u["n_kn"], mx_knm=u["mx_knm"], my_knm=u["my_knm"])
        if s:
            el["ns_kn"] = s["n_kn"]

    if gammas_illisibles:
        remarques.append(f"Orientation : angle gamma illisible pour {gammas_illisibles} poteau(x) ; "
                         "le sens des sections dans le plan est à confirmer dans Robot.")

    autres = [{"id": f"I{num}", "nom": f"Barre {num}", "genre": "barre inclinée",
               "pts": [[round(c, 3) for c in p1], [round(c, 3) for c in p2]]} for num, p1, p2 in inclinees]
    if inclinees:
        remarques.append(f"{len(inclinees)} barre(s) inclinée(s) non calculée(s) (contreventement, rampant…), "
                         f"par exemple la barre {inclinees[0][0]} : affichées dans la vue 3D, à justifier à part.")

    # semelles : réactions aux nœuds d'appui en pied des poteaux du niveau bas
    semelles = []
    noeud_par_point = {v: k for k, v in noeuds.items()}
    points_appuis: Dict[int, List[dict]] = {}
    for num, (bas, _) in pieds.items():
        n_num = noeud_par_point.get(bas)
        try:
            lus = []
            for nom, typ, comb in combinaisons:
                r = _combiner(lambda c: reactions.Value(n_num, c), comb, ("FZ", "MX", "MY"))
                lus.append({"nom": nom, "type": typ, "position": None, "n": r["FZ"] / 1e3, "mx": r["MX"] / 1e3, "my": r["MY"] / 1e3})
            points_appuis[num] = lus
        except Exception as e:
            erreurs.note("Réactions d'appui", f"nœud {n_num}", e)
    # une réaction de compression a le signe de la charge verticale totale ; un appui de signe contraire se soulève
    sens_r = sens_compression(list(points_appuis.values()))
    for num, (bas, pot) in pieds.items():
        n_num = noeud_par_point.get(bas)
        appui = signer(points_appuis.get(num, []), sens_r)
        u, s = principale(appui, "ELU"), principale(appui, "ELS")
        if pot.get("role") == "fut":
            fut = {"z_bas_m": round(bas[2], 3), "z_haut_m": round(niveaux[0], 3),
                   "hauteur_m": round(niveaux[0] - bas[2], 2), "modelise": True,
                   "source": "tronçon de poteau du modèle entre la semelle et le plancher bas"}
        else:
            fut = {"z_bas_m": None, "z_haut_m": round(bas[2], 3), "hauteur_m": None, "modelise": False,
                   "source": "le poteau part de l'appui du modèle à cette altitude : fût (de la semelle à ce niveau) "
                             "non modélisé ; sa hauteur dépend du niveau d'assise des semelles"}
        semelles.append({"id": f"S{n_num}", "nom": f"S {pot['axe']}", "axe": pot["axe"],
                         "x_m": round(bas[0], 3), "y_m": round(bas[1], 3), "z_m": round(bas[2], 3),
                         "fut": {**fut, "a_cm": pot["a_cm"], "b_cm": pot["b_cm"], "poteau": pot["id"]},
                         "a_poteau_cm": pot["a_cm"], "b_poteau_cm": pot["b_cm"],
                         # N, Mx et My de la même combinaison ELS : contrôle de la contrainte du sol
                         "ns_kn": s["n_kn"] if s else None, "mx_knm": s["mx_knm"] if s else None,
                         "my_knm": s["my_knm"] if s else None, "nu_kn": u["n_kn"] if u else None,
                         "combinaisons": appui, "cas_non_lus": non_lus,
                         "a_confirmer": [m for m in (orientations[pot["id"]],) if m]})

    # voiles : panneaux verticaux ; géométrie lue, efforts réduits à saisir (non exposés simplement par l'API)
    # dalles et balcons : panneaux horizontaux ; géométrie et épaisseur lues, charges g et q à saisir
    voiles, dalles, non_rect, panneaux_h = [], [], [], []
    pieds_xy = [(bas[0], bas[1]) for bas, _ in pieds.values()] or [(x, y) for x, y, _ in noeuds.values()]
    emprise = (min(p[0] for p in pieds_xy), max(p[0] for p in pieds_xy),
               min(p[1] for p in pieds_xy), max(p[1] for p in pieds_xy)) if pieds_xy else None
    try:
        for obj, pts, sorte in panneaux:
            zs = [p[2] for p in pts]
            if sorte == "incline":
                autres.append({"id": f"O{obj.Number}", "nom": f"Panneau {obj.Number}", "genre": "panneau incliné",
                               "pts": [[round(c, 3) for c in p] for p in pts]})
                continue
            if sorte == "horizontal":            # dalle ou balcon
                c = classer_dalle(pts, emprise)
                idx = indice_niveau_sous(sum(zs) / len(zs), niveaux)
                fondation = nom_plancher(idx) == "Fondation" and c["type"] == "dalle"
                prefixe = "B" if c["type"] == "balcon" else ("DF" if fondation else "D")
                rect = _rectangulaire(pts)
                if not rect:
                    non_rect.append(obj.Number)
                panneaux_h.append((idx, [(q[0], q[1]) for q in pts]))
                dalles.append({"id": f"{prefixe}{obj.Number}", "nom": f"{prefixe} {obj.Number}",
                               "niveau": nom_plancher(idx), "role": "fondation" if fondation else "plancher",
                               "contour_m": [[round(p[0], 3), round(p[1], 3)] for p in pts], "rectangulaire": rect,
                               "xmin_m": round(min(p[0] for p in pts), 3), "xmax_m": round(max(p[0] for p in pts), 3),
                               "ymin_m": round(min(p[1] for p in pts), 3), "ymax_m": round(max(p[1] for p in pts), 3),
                               "z_m": round(min(zs), 3),
                               "h_cm": epaisseur_depuis_nom(_label(obj, t_epaisseur)), **c,
                               "g_sup_kn_m2": None, "q_kn_m2": None})
                continue
            horiz, (a1, a2) = max(((math.dist(a[:2], b[:2]), (a, b)) for a in pts for b in pts), key=lambda t: t[0])
            voiles.append({"id": f"V{obj.Number}", "nom": f"V {obj.Number}",
                           "niveau": nom_etage(indice_niveau_sous(min(zs), niveaux)),
                           "x1_m": round(a1[0], 3), "y1_m": round(a1[1], 3), "x2_m": round(a2[0], 3), "y2_m": round(a2[1], 3),
                           "z_m": round(min(zs), 3),
                           "longueur_m": round(horiz, 2), "hauteur_m": round(max(zs) - min(zs), 2),
                           "ep_cm": epaisseur_depuis_nom(_label(obj, t_epaisseur)),
                           "n_kn": None, "m_knm": None, "v_kn": None, "cas_non_lus": non_lus})
        if voiles:
            remarques.append("Voiles : géométrie lue dans Robot ; saisissez N, M, V (résultats réduits) avant calcul.")
        if non_rect:
            remarques.append(f"{len(non_rect)} panneau(x) de dalle non rectangulaire(s), par exemple le panneau "
                             f"{non_rect[0]} : lx et ly sont ceux du rectangle englobant, à confirmer.")
        nb_b = sum(1 for d in dalles if d["type"] == "balcon")
        if dalles:
            remarques.append(f"Dalles : {len(dalles) - nb_b} panneau(x) de plancher et {nb_b} balcon(s) en porte-à-faux repérés "
                             "dans Robot (dimensions et épaisseur lues). Calculez-les dans « Dalles et balcons » en saisissant "
                             "les charges g et q ; vérifiez le repérage des balcons (panneaux débordant des poteaux).")
    except Exception as e:
        remarques.append(f"Panneaux : lecture impossible ({e}).")

    from common import CATEGORIES_POUTRE, dans_polygone
    appuis_xy = [(sm["x_m"], sm["y_m"]) for sm in semelles]

    def sur_appui(x, y) -> bool:
        return any(math.hypot(x - ax, y - ay) <= 0.10 for ax, ay in appuis_xy)

    comptes_fond: Dict[str, int] = {}
    for el, idx, nom_type, num in infos_poutres:
        contours = [c for i, c in panneaux_h if i == idx]
        mx, my = (el["x1_m"] + el["x2_m"]) / 2, (el["y1_m"] + el["y2_m"]) / 2
        porte = any(dans_polygone(mx, my, c, 0.05) for c in contours) if contours else None
        fond = el["niveau"] == "Fondation"
        cat, motif = categorie_poutre(el.get("section_robot") or "", nom_type, fond,
                                      fond and sur_appui(el["x1_m"], el["y1_m"]) and sur_appui(el["x2_m"], el["y2_m"]),
                                      porte)
        el["categorie"], el["categorie_motif"] = cat, motif
        el["nom"] = f"{CATEGORIES_POUTRE[cat]['prefixe']} {num}"
        if fond:
            comptes_fond[cat] = comptes_fond.get(cat, 0) + 1
    if comptes_fond:
        remarques.append("Niveau fondation : " + ", ".join(f"{n} {CATEGORIES_POUTRE[c]['libelle'].lower()}(s)"
                                                              for c, n in comptes_fond.items())
                         + " (catégories déduites du nom de section ou de la géométrie, modifiables dans « Fondations »).")
    nb_df = sum(1 for d in dalles if d.get("role") == "fondation")
    if nb_df:
        remarques.append(f"{nb_df} dalle(s) au niveau du plancher bas : dalles pleines de fondation (charges g et q à saisir "
                         "dans « Fondations »).")

    remarques += erreurs.remarques()
    sans_section = [el for el in poteaux + poutres if el.get("a_cm", el.get("b_cm")) is None]
    if sans_section:
        el = sans_section[0]
        remarques.append(f"{len(sans_section)} élément(s) dont la section n'est pas reconnue, par exemple {el['nom']} "
                         f"(« {el.get('section_robot') or '?'} ») : saisissez leurs dimensions.")
    if not (poteaux or poutres or voiles):
        remarques.append("Aucun poteau, poutre ni voile reconnu dans ce modèle.")

    oss = {"poteaux": poteaux, "poutres": poutres, "semelles": semelles, "voiles": voiles, "dalles": dalles,
           "niveaux": [nom_etage(i) for i in range(max(len(niveaux) - 1, 1))],
           "altitudes_m": [round(z, 3) for z in niveaux], "autres": autres,
           "fondation": {"zone_futs": futs, "motif": motif_futs,
                         "z_plancher_bas_m": round(niveaux[0], 3) if niveaux else None,
                         "z_dessus_futs_m": _unique([sm["fut"]["z_haut_m"] for sm in semelles])},
           "trame_x_m": trame_x, "trame_y_m": trame_y,
           "source": "robot", **{f"cas_{t.lower()}": next((c[0][0] for _, typ, c in combinaisons if typ == t and len(c) == 1), None)
                                 for t in ("ELU", "ELS")},
           "combinaisons_lues": [{"nom": nom, "type": typ} for nom, typ, _ in combinaisons],
           "cas_non_lus": non_lus,
           "cas": [{"numero": n, "nom": nom} for n, nom, _, _ in cas],
           "hypotheses": ["Efforts : toutes les combinaisons ELU et ELS lues, sur 5 sections par barre ; N, Mx et My simultanés et signés.",
                          "lf = 0,7·l0 pour les poteaux (à adapter si nécessaire)."],
           "remarques": remarques}
    oss["resume"] = _resume(oss)
    return oss
