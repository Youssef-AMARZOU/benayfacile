"""Tableau et élévation des files de poteaux : regroupement, cas incomplets, bâtiment haut, dessin dans le cadre."""
import pathlib
import random
import sys

import pytest
from ezdxf import bbox

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "services"))

import engine_service as e  # noqa: E402
import plans_ferraillage as pf  # noqa: E402
import plans_poteaux as pp  # noqa: E402
import robot_ossature as ro  # noqa: E402
from common import lettre_file  # noqa: E402
from donnees import MATERIAUX, sans_moment  # noqa: E402

FAMILLES = ("poteaux", "poutres", "semelles", "voiles")
TABLEAU, ELEVATION = "Tableau des poteaux", "Élévation des files de poteaux"


def calculer(o):
    return e.lot(e.LotInput(**{k: o.get(k) or [] for k in FAMILLES}, materiaux=MATERIAUX))


def modele(modifier=None):
    """Exemple R+4, modifié avant le calcul : le moteur décide lui-même de ce qui est vérifié."""
    o = sans_moment(ro.ossature_simulation())
    if modifier:
        modifier(o)
    return o, calculer(o)


def files_de(lot, par_element=False):
    types = pf.nomenclature(lot, par_element)["types"]
    return pp.files_poteaux(lot, types), types


def codes(types):
    return {id(l): t["code"] for liste in types.values() for t in liste for l in t["lignes"]}


def poteau(o, axe, niveau):
    return next(p for p in o["poteaux"] if p["axe"] == axe and p["niveau"] == niveau)


def dessiner(o, lot):
    return pf.dessiner_plans(lot, {"projet": "Essai"}, {}, o["trame_x_m"], o["trame_y_m"])


def feuilles(doc, res, titre):
    """[(x0, entités)] des planches dont le titre commence par `titre`."""
    pas = pf.A1[0] + pf.ESPACE_FEUILLES
    entites = [(ent, bbox.extents([ent], fast=True)) for ent in doc.modelspace()]
    sorties = []
    for i, t in enumerate(res["planches"]):
        if t.startswith(titre):
            x0 = i * pas
            sorties.append((x0, [(ent, b) for ent, b in entites
                                 if b.has_data and x0 - pf.ESPACE_FEUILLES / 2 <= b.center.x < x0 + pas - pf.ESPACE_FEUILLES / 2]))
    return sorties


def textes(feuille):
    return [ent.dxf.text for ent, _ in feuille[1] if ent.dxftype() == "TEXT"]


def controler_cadre(feuille, tol=0.6):
    """Tout est dans le cadre, et rien du dessin ne mord sur le cartouche."""
    x0, ents = feuille
    W, H = pf.A1
    cx, cy = x0 + W - pf.MARGE - pf.CART_L, pf.MARGE + pf.CART_H
    for ent, b in ents:
        if ent.dxf.layer == "CARTOUCHE":
            continue
        assert b.extmin.x >= x0 + pf.MARGE - tol and b.extmax.x <= x0 + W - pf.MARGE + tol, (ent.dxftype(), ent.dxf.get("text"), b)
        assert b.extmin.y >= pf.MARGE - tol and b.extmax.y <= H - pf.MARGE + tol, (ent.dxftype(), ent.dxf.get("text"), b)
        if ent.dxftype() == "TEXT" and b.extmin.x >= cx and b.extmax.y <= cy:
            continue                                                  # textes du cartouche lui-même
        assert b.extmax.x <= cx + tol or b.extmin.y >= cy - tol, (ent.dxftype(), ent.dxf.get("text"), b)


# ---------- regroupement des files ----------
def test_familles_de_l_exemple_recomptees_a_la_main():
    """9 files, mêmes poteaux partout (P1 aux 2 premiers niveaux, P2 au-dessus) ; seule la semelle change :
    4 angles (S1), 4 milieux de rive (S2), 1 centre (S3)."""
    _, lot = modele()
    f, types = files_de(lot)
    c = codes(types)
    assert [n["nom"] for n in f["niveaux"]] == ["RDC", "R+1", "R+2", "R+3", "R+4"]
    assert [(n["z_bas"], n["z_haut"]) for n in f["niveaux"]] == [(0, 3), (3, 6), (6, 9), (9, 12), (12, 15)]
    assert [(x["code"], x["axes"], c[id(x["semelle"])]) for x in f["familles"]] == [
        ("T1", ["A1", "A3", "C1", "C3"], "S1"), ("T2", ["A2", "B1", "B3", "C2"], "S2"), ("T3", ["B2"], "S3")]
    for x in f["familles"]:
        assert {n: [c[id(l)] for l in ls] for n, ls in x["cases"].items()} == {
            "RDC": ["P1"], "R+1": ["P1"], "R+2": ["P2"], "R+3": ["P2"], "R+4": ["P2"]}
    assert f["sans_axe"] == []


def test_ordre_des_barres_sans_effet_sur_les_familles():
    def melanger(o):
        random.Random(3).shuffle(o["poteaux"])
        random.Random(4).shuffle(o["semelles"])
    f, _ = files_de(modele(melanger)[1])
    assert [x["axes"] for x in f["familles"]] == [["A1", "A3", "C1", "C3"], ["A2", "B1", "B3", "C2"], ["B2"]]
    assert [n["nom"] for n in f["niveaux"]] == ["RDC", "R+1", "R+2", "R+3", "R+4"]


def test_axes_tries_comme_une_trame_et_non_comme_du_texte():
    """B10 après B2 ; AA après Z."""
    assert sorted(["AA1", "B10", "B2", "Z1", "A1", "Poteau 7"], key=pp.cle_axe) == ["A1", "B2", "B10", "Z1", "AA1", "Poteau 7"]


def test_poteau_non_verifie_separe_sa_file():
    _, lot = modele(lambda o: poteau(o, "A1", "R+2").update(mx_knm=400))
    f, types = files_de(lot)
    c = codes(types)
    fam = next(x for x in f["familles"] if "A1" in x["axes"])
    assert fam["axes"] == ["A1"]
    assert fam["cases"]["R+2"][0]["statut"] == "a_revoir" and id(fam["cases"]["R+2"][0]) not in c
    assert sorted(a for x in f["familles"] for a in x["axes"]) == ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3"]


def test_poteau_absent_a_un_niveau():
    _, lot = modele(lambda o: o["poteaux"].remove(poteau(o, "C3", "R+4")))
    f, _ = files_de(lot)
    fam = next(x for x in f["familles"] if "C3" in x["axes"])
    assert fam["axes"] == ["C3"] and fam["cases"]["R+4"] == [] and len(fam["cases"]["R+3"]) == 1


def test_poteau_sans_axe_signale():
    _, lot = modele(lambda o: poteau(o, "A1", "RDC").update(axe=None))
    f, _ = files_de(lot)
    assert [(l["nom"], l["niveau"]) for l in f["sans_axe"]] == [("P A1", "RDC")]


def test_altitudes_absentes_deduites_des_hauteurs_et_signalees():
    """Import Excel : pas d'altitude. Hauteurs 3,50 puis 3,00 : cumul 0 / 3,50 / 6,50 / 9,50…"""
    def excel(o):
        for p in o["poteaux"]:
            for k in ("z_m", "x_m", "y_m"):
                p.pop(k)
            if p["niveau"] == "RDC":
                p["hauteur_m"] = 3.5
    f, _ = files_de(modele(excel)[1])
    assert f["altitudes_deduites"] is True
    assert [(n["z_bas"], n["z_haut"]) for n in f["niveaux"]] == [(0, 3.5), (3.5, 6.5), (6.5, 9.5), (9.5, 12.5), (12.5, 15.5)]
    assert files_de(modele()[1])[0]["altitudes_deduites"] is False


def test_deux_troncons_au_meme_niveau_sont_gardes():
    """Poteau coupé en deux barres dans Robot (nœud à mi-hauteur) : aucun tronçon perdu, du bas vers le haut."""
    def couper(o):
        p = poteau(o, "B2", "RDC")
        haut = {**p, "id": "bis", "z_m": 1.5, "hauteur_m": 1.5, "a_cm": 50.0, "b_cm": 50.0}
        p["hauteur_m"] = 1.5
        o["poteaux"].insert(0, haut)
    f, _ = files_de(modele(couper)[1])
    fam = next(x for x in f["familles"] if x["axes"] == ["B2"])
    assert [l["entree"]["z_m"] for l in fam["cases"]["RDC"]] == [0, 1.5]


# ---------- tableau ----------
def test_tableau_de_l_exemple():
    o, lot = modele()
    doc, res = dessiner(o, lot)
    tab = feuilles(doc, res, TABLEAU)
    assert len(tab) == 1
    t = textes(tab[0])
    for axe in ("A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3"):   # chaque axe une seule fois
        assert sum(axe in x.replace(" ", "").split(",") for x in t) == 1, axe
    assert t.count("6 HA12") == 3 * 2 and t.count("10 HA8") == 3 * 3      # 3 familles × (2 + 3) niveaux
    # espacements de P1 (40×40, HA12) : 9 cm en zone critique, 18 cm en partie courante (test_cadres_poteau_bael_et_rps)
    assert t.count("e = 9 cm sur 50 cm (pied et tête)") == 6 and t.count("e = 18 cm en partie courante") == 6
    assert {"RDC", "R+4"} <= set(t) and "de +12,00 à +15,00" in t
    assert not doc.audit().has_errors
    controler_cadre(tab[0])


def test_case_a_revoir_sans_ferraillage():
    o, lot = modele(lambda o: [p.update(mx_knm=900) for p in o["poteaux"]])
    assert {l["statut"] for l in lot["poteaux"]} == {"a_revoir"}
    doc, res = dessiner(o, lot)
    for titre in (TABLEAU, ELEVATION):
        for feuille in feuilles(doc, res, titre):
            t = textes(feuille)
            assert "À REVOIR" in t and not any("HA" in x for x in t)
            assert not [ent for ent, _ in feuille[1] if ent.dxftype() == "CIRCLE"]        # aucune barre en coupe
            assert not [ent for ent, _ in feuille[1] if ent.dxf.layer == "CADRES"]


def test_sans_axe_cites_sur_la_planche_et_dans_la_reponse():
    o, lot = modele(lambda o: poteau(o, "A1", "RDC").update(axe=None))
    doc, res = dessiner(o, lot)
    assert "P A1 · RDC — axe inconnu" in textes(feuilles(doc, res, TABLEAU)[0])
    assert res["poteaux_sans_axe"] == 1


def test_pas_de_planche_sans_poteau_ni_axe():
    o, lot = modele(lambda o: o.update(poteaux=[]))
    _, res = dessiner(o, lot)
    assert not [t for t in res["planches"] if t.startswith((TABLEAU, ELEVATION))]
    o, lot = modele(lambda o: [p.update(axe="") for p in o["poteaux"]])
    _, res = dessiner(o, lot)
    assert not [t for t in res["planches"] if t.startswith((TABLEAU, ELEVATION))] and res["poteaux_sans_axe"] == 45


def test_nouvelles_planches_apres_la_nomenclature():
    o, lot = modele()
    _, res = dessiner(o, lot)
    assert res["planches"][-3:] == ["Nomenclature des aciers", TABLEAU, ELEVATION]


# ---------- élévation ----------
GEOMETRIES = [(a, b, h, d) for a in (20, 25, 30, 40, 60) for b in (25, 40, 80) for h in (0.5, 1.3, 2.5, 3.0, 3.06, 4.5, 6.0)
              for d in (8, 12, 16, 25)]


def test_cadres_dessines_respectent_les_espacements_annonces():
    for a, b, h, d in GEOMETRIES:
        cad = pf.cadres_poteau(a, b, h, d)
        z = pp.positions_cadres(h, cad)
        assert z[0] <= 0.05 + 1e-9 and z[-1] >= h - 0.05 - 1e-9 and 0 < z[0] and z[-1] < h
        for u, v in zip(z, z[1:]):
            critique = u < cad["lc_m"] - 1e-9 or v > h - cad["lc_m"] + 1e-9
            assert 0 < v - u <= (cad["st_critique_m"] if critique else cad["st_courant_m"]) + 1e-9, (a, b, h, d, u, v)


def test_positions_cadres_a_la_main():
    """40 × 40, h = 3,00 m, HA12 : st 9 et 18 cm, lc 50 cm. Pied : 5 cm puis 5 × 9 = 50 cm. Milieu : 2,00 m / 18 cm → 12 pas.
    Total : 5 + 12 + 5 = 22 intervalles, 23 cadres (24 comptés dans la nomenclature)."""
    cad = pf.cadres_poteau(40, 40, 3.0, 12)
    z = pp.positions_cadres(3.0, cad)
    assert len(z) == 23 <= cad["nombre"]
    assert z[:6] == pytest.approx([0.05, 0.14, 0.23, 0.32, 0.41, 0.50]) and z[-6:] == pytest.approx([2.5, 2.59, 2.68, 2.77, 2.86, 2.95])


def test_poutres_au_noeud():
    o, lot = modele()
    def h(axe, niveau, l=lot, ox=o):
        ligne = next(p for p in l["poteaux"] if p["axe"] == axe and p["niveau"] == niveau)
        return pp.poutres_au_noeud(l, ligne, ox["trame_x_m"], ox["trame_y_m"])
    assert h("A1", "RDC") == (None, 50.0)          # angle gauche : une poutre à droite
    assert h("A2", "R+4") == (50.0, 50.0)          # milieu : deux poutres
    assert h("C3", "RDC") == (50.0, None)

    def retombee(o):
        next(b for b in o["poutres"] if b["nom"] == "Pt A1-A2" and b["niveau"] == "RDC")["h_cm"] = 70.0
    o2, lot2 = modele(retombee)
    assert h("A1", "RDC", lot2, o2) == (None, 70.0) and h("A1", "R+1", lot2, o2) == (None, 50.0)


def test_poutre_continue_au_dessus_du_poteau():
    """Une seule barre Robot passant sur trois poteaux : le poteau du milieu a sa retombée des deux côtés."""
    def continue_(o):
        o["poutres"] = [{**next(b for b in o["poutres"] if b["nom"] == "Pt A1-A2" and b["niveau"] == "RDC"), "x2_m": 12.0}]
    o, lot = modele(continue_)
    l = next(p for p in lot["poteaux"] if p["axe"] == "A2" and p["niveau"] == "RDC")
    assert pp.poutres_au_noeud(lot, l, o["trame_x_m"], o["trame_y_m"]) == (50.0, 50.0)


def _lignes(feuille, calque):
    return [ent for ent, _ in feuille[1] if ent.dxf.layer == calque and ent.dxftype() in ("LINE", "LWPOLYLINE")]


def test_elevation_de_l_exemple():
    o, lot = modele()
    doc, res = dessiner(o, lot)
    el = feuilles(doc, res, ELEVATION)
    assert len(el) == 1
    t = textes(el[0])
    assert any("échelle 1:50" in x for x in t)
    assert t.count("P1  6 HA12") == 6 and t.count("P2  10 HA8") == 9
    assert sum(x.startswith("Plancher haut R+4") and x.endswith("+15,00") for x in t) == 3
    assert t.count("ancrage en tête : à définir par l'ingénieur") == 3
    controler_cadre(el[0])
    # rien ne dépasse du plancher terrasse : les barres s'arrêtent dedans
    y_haut = max(b.extmin.y for ent, b in el[0][1] if ent.dxftype() == "TEXT" and ent.dxf.text.startswith("Plancher haut R+4"))
    aciers = max(b.extmax.y for ent, b in el[0][1] if ent.dxf.layer == "ACIER_LONG" and ent.dxftype() != "TEXT")
    assert aciers < y_haut
    # cadres : 23 par poteau de 40 × 40 (6 poteaux), 34 par poteau de 30 × 30 (9 poteaux), à la main ci-dessus et cadres_poteau
    n30 = len(pp.positions_cadres(3.0, pf.cadres_poteau(30, 30, 3.0, 8)))
    assert len([l for l in _lignes(el[0], "CADRES")]) == 6 * 23 + 9 * n30


def test_elevation_file_interrompue():
    def trou(o):
        o["poteaux"].remove(poteau(o, "B2", "R+2"))
    o, lot = modele(trou)
    doc, res = dessiner(o, lot)
    assert not doc.audit().has_errors
    t = [x for f in feuilles(doc, res, ELEVATION) for x in textes(f)]
    assert t.count("P1  6 HA12") == 6 and t.count("P2  10 HA8") == 8
    assert t.count("ancrage en tête : à définir par l'ingénieur") == 4        # 3 têtes + le poteau sous le vide


def test_sans_position_ni_altitude_pas_de_retombee_inventee():
    def excel(o):
        for p in o["poteaux"]:
            for k in ("z_m", "x_m", "y_m"):
                p.pop(k)
        o.update(poutres=[], trame_x_m=[], trame_y_m=[])
    o, lot = modele(excel)
    doc, res = dessiner(o, lot)
    t = [x for titre in (TABLEAU, ELEVATION) for f in feuilles(doc, res, titre) for x in textes(f)]
    assert any("altitudes non fournies" in x for x in t)
    assert "Plancher haut R+4" in t and not any("+15,00" in x for x in t)     # aucune cote altimétrique inventée
    assert not doc.audit().has_errors


def test_fut_modelise_dans_l_elevation():
    """Plancher bas à −0,20, semelles à −1,50 : le fût de 1,30 m est dessiné entre les deux."""
    def futs(o):
        for p in o["poteaux"]:
            p["z_m"] = round(p["z_m"] - 0.2, 2)
        for s in o["semelles"]:
            s["fut"] = {"z_bas_m": -1.5, "z_haut_m": -0.2, "hauteur_m": 1.3, "modelise": True}
            p = poteau(o, s["axe"], "RDC")
            o["poteaux"].append({**p, "id": "F" + s["axe"], "nom": "F " + s["axe"], "role": "fut", "niveau": "Fondation",
                                 "z_m": -1.5, "hauteur_m": 1.3, "lf_m": 0.91})
    o, lot = modele(futs)
    f, _ = files_de(lot)
    assert f["niveaux"][0] == {"nom": "Fondation", "z_bas": -1.5, "z_haut": -0.2}
    doc, res = dessiner(o, lot)
    t = [x for g in feuilles(doc, res, ELEVATION) for x in textes(g)]
    assert sum(x.startswith("F1  ") for x in t) == 3
    assert sum(x == "Plancher bas -0,20" for x in t) == 3 and sum(x == "Dessus semelle -1,50" for x in t) == 3
    assert not any("fût non modélisé" in x for x in t)
    assert any("fût non modélisé" in x for g in feuilles(*dessiner(*modele()), ELEVATION) for x in textes(g))


# ---------- bâtiment haut et long ----------
@pytest.fixture(scope="module")
def haut():
    """27 niveaux, 4 × 28 files, sections variables, poteaux manquants, ordre mélangé (cf. test_modele_irregulier)."""
    rnd = random.Random(11)
    tx, ty = [0.0, 4.2, 9.35, 13.0], [round(3.7 * j, 2) for j in range(28)]
    pts = [(i, j) for i in range(4) for j in range(28) if rnd.random() > 0.15]
    poteaux = [{"id": f"P{i}-{j}-{n}", "nom": f"P {lettre_file(j)}{i + 1}", "niveau": ro.nom_niveau(n), "axe": f"{lettre_file(j)}{i + 1}",
                "x_m": tx[i], "y_m": ty[j], "z_m": round(3.06 * n, 2), "a_cm": s, "b_cm": s, "hauteur_m": 3.06, "lf_m": 2.14,
                "nu_kn": (60.0 + 25 * (j % 3)) * (27 - n) + 40, "mx_knm": 8.0, "my_knm": 4.0}
               for n in range(27) for s in ((50.0 if n < 6 else 40.0 if n < 15 else 30.0),) for i, j in pts if n < 20 or j % 2]
    rnd.shuffle(poteaux)
    o = {"poteaux": poteaux, "trame_x_m": tx, "trame_y_m": ty}
    lot = calculer(o)
    return o, lot, pts, dessiner(o, lot)


def test_batiment_haut_tout_est_dans_le_cadre(haut):
    o, lot, pts, (doc, res) = haut
    assert not doc.audit().has_errors
    for titre in (TABLEAU, ELEVATION):
        fs = feuilles(doc, res, titre)
        assert len(fs) >= 2
        for feuille in fs:
            controler_cadre(feuille)


def test_batiment_haut_aucun_axe_ni_niveau_perdu(haut):
    o, lot, pts, (doc, res) = haut
    f, _ = files_de(lot)
    axes = sorted(a for x in f["familles"] for a in x["axes"])
    assert axes == sorted(f"{lettre_file(j)}{i + 1}" for i, j in pts)
    t = [set(textes(g)) for g in feuilles(doc, res, TABLEAU)]
    assert {ro.nom_niveau(n) for n in range(27)} <= set().union(*t)
    ecrits = {a.strip() for x in set().union(*t) for a in x.split(",")}
    assert set(axes) <= ecrits


def test_batiment_haut_elevation_au_1_100_en_parties(haut):
    o, lot, pts, (doc, res) = haut
    fs = feuilles(doc, res, ELEVATION)
    assert all(any("échelle 1:100" in x for x in textes(g)) for g in fs)
    t = [x for g in fs for x in textes(g)]
    for n in range(27):
        assert any(x.startswith(f"Plancher haut {ro.nom_niveau(n)} ") for x in t), n


# ---------- défauts vus en regardant les planches ----------
def controler_colonnes(feuille):
    """Aucun texte du tableau ne traverse un trait vertical de la grille."""
    verticales = []
    for ent, b in feuille[1]:
        if ent.dxf.layer == "NOMENCLATURE" and ent.dxftype() == "LWPOLYLINE":
            verticales += [(b.extmin.x, b.extmin.y, b.extmax.y), (b.extmax.x, b.extmin.y, b.extmax.y)]
    assert verticales
    for ent, b in feuille[1]:
        if ent.dxftype() == "TEXT":
            for x, y0, y1 in verticales:
                assert not (b.extmin.x < x - 0.3 and b.extmax.x > x + 0.3 and y0 < b.center.y < y1), ent.dxf.text


def test_textes_du_tableau_dans_leur_case(haut):
    controler_colonnes(feuilles(*dessiner(*modele()), TABLEAU)[0])
    for feuille in feuilles(*haut[3], TABLEAU):
        controler_colonnes(feuille)


def test_semelle_jamais_dessinee_a_une_fausse_altitude():
    """Poteau du RDC sans axe : la file C1 commence à +3,00 mais sa semelle reste à ±0,00, sans attentes dans le vide."""
    o, lot = modele(lambda o: poteau(o, "C1", "RDC").update(axe=None))
    doc, res = dessiner(o, lot)
    t = [x for f in feuilles(doc, res, ELEVATION) for x in textes(f)]
    f, _ = files_de(lot)
    assert not any(x.endswith("+3,00") and x.startswith(("Dessus semelle", "N.S. fût")) for x in t)
    assert t.count("N.S. fût ±0,00") == len(f["familles"])
    assert t.count("semelle non raccordée au poteau (pied à +3,00) : à vérifier") == 1


def test_semelle_sans_altitude_sous_une_file_qui_commence_plus_haut():
    def excel(o):
        poteau(o, "C1", "RDC").update(axe=None)
        for x in o["poteaux"] + o["semelles"]:
            for k in ("z_m", "x_m", "y_m", "fut"):
                x.pop(k, None)
    o, lot = modele(excel)
    doc, res = dessiner(o, lot)
    t = [x for f in feuilles(doc, res, ELEVATION) for x in textes(f)]
    assert sum("semelle non dessinée : pas de poteau au niveau RDC" in x for x in t) == 1


def test_niveau_d_assise_inconnu_jamais_affiche():
    """Fût non modélisé : ±0,00 est le dessus du fût (N.S. fût), pas celui de la semelle, que le modèle ne donne pas."""
    t = [x for g in feuilles(*dessiner(*modele()), ELEVATION) for x in textes(g)]
    assert t.count("N.S. fût ±0,00") == 3 and not any(x.startswith("Dessus semelle") for x in t)
