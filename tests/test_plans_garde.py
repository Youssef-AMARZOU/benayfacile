"""Page de garde : liste des plans réellement dessinés, champs non saisis visibles, numéros des planches inchangés."""
import pathlib
import re
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "services"))

import dxf_service  # noqa: E402
import plans_ferraillage as pf  # noqa: E402
import plans_garde as pg  # noqa: E402
from test_plans_poteaux import calculer, controler_cadre, modele, poteau  # noqa: E402,F401
from ezdxf import bbox  # noqa: E402

PROJET = {"projet": "Immeuble Atlas", "client": "Société Essai", "site": "Marrakech", "indice": "B",
          "architecte": "Cabinet Essai", "controle": "Contrôle Essai"}


def dessiner(projet=None, bureau=None, modifier=None):
    o, lot = modele(modifier)
    return pf.dessiner_plans(lot, projet or {}, bureau or {}, o["trame_x_m"], o["trame_y_m"])


def garde(doc, rang=0, total=1):
    """(x0, entités) de la page de garde n° `rang` : à gauche des planches numérotées."""
    pas = pf.A1[0] + pf.ESPACE_FEUILLES
    x0 = -(total - rang) * pas
    ents = [(e, bbox.extents([e], fast=True)) for e in doc.modelspace()]
    return x0, [(e, b) for e, b in ents if b.has_data and x0 - 30 <= b.center.x < x0 + pas - 30]


def lignes_tableau(feuille):
    """Textes regroupés par ordonnée, de haut en bas, chacun de gauche à droite."""
    par_y = {}
    for e, _ in feuille[1]:
        if e.dxftype() == "TEXT" and e.dxf.layer == "NOMENCLATURE":
            p = e.dxf.align_point if e.dxf.hasattr("align_point") else e.dxf.insert
            par_y.setdefault(round(p[1], 1), []).append((p[0], e.dxf.text))
    return [[t for _, t in sorted(v)] for _, v in sorted(par_y.items(), reverse=True)]


def textes(feuille):
    return [e.dxf.text for e, _ in feuille[1] if e.dxftype() == "TEXT"]


def test_liste_des_plans_egale_aux_planches_dessinees():
    doc, res = dessiner(PROJET)
    liste = [l for l in lignes_tableau(garde(doc)) if re.match(r"\d\d$", l[0])]
    assert [l[1] for l in liste] == res["planches"] and [l[0] for l in liste] == [f"{i:02d}" for i in range(1, 12)]
    echelles = {l[1]: l[2] for l in liste}
    assert echelles["Ferraillage des semelles"] == "1:25" and echelles["Ferraillage des poteaux"] == "1:10"
    assert echelles["Ferraillage des poutres"] == "1:50 - 1:20" and echelles["Nomenclature des aciers"] == "—"
    assert echelles["Tableau des poteaux"] == "1:20" and echelles["Élévation des files de poteaux"] == "1:50"
    assert {l[3] for l in liste} == {"B"}


def test_onglet_00_en_premier_et_planches_a_leur_place():
    doc, res = dessiner(PROJET)
    noms = doc.layout_names_in_taborder()
    assert noms[:3] == ["Model", "00 Page de garde", "01 Plan de fondation"] and len(noms) == 2 + len(res["planches"])
    assert res["pages_de_garde"] == ["Page de garde"] and "Page de garde" not in res["planches"]
    for i, nom in enumerate(noms[1:]):
        vue = [v for v in doc.layout(nom).query("VIEWPORT") if v.dxf.status != 1 and v.dxf.id != 1][0]
        assert vue.dxf.view_center_point[0] == pytest.approx((i - 1) * (841 + 60) + 841 / 2)
    assert not doc.audit().has_errors


def test_champs_saisis_et_non_saisis():
    t = textes(garde(dessiner(PROJET, {"nom": "BET Essai"})[0]))
    for v in ("Immeuble Atlas", "Société Essai", "Marrakech", "Cabinet Essai", "Contrôle Essai", "BET Essai"):
        assert v in t, v
    assert "fc28 = 25 MPa" in t and "fe = 500 MPa" in t
    assert "2,00 bar — hypothèse de calcul, à confirmer par l'étude géotechnique" in t
    assert "Document préparatoire — à vérifier et valider par un ingénieur structure qualifié" in t
    vide = garde(dessiner({"projet": "", "client": " "})[0])
    assert textes(vide).count("—") >= 6                       # projet, site, client, architecte, contrôle, bureau
    controler_cadre(vide)


def test_sol_non_affiche_sans_semelle():
    """Sans semelle, la contrainte du sol n'a servi à rien : la valeur par défaut n'est pas présentée comme une donnée."""
    t = textes(garde(dessiner(PROJET, modifier=lambda o: o.update(semelles=[]))[0]))
    assert not any("bar" in x and "géotechnique" in x for x in t)


def test_elements_non_verifies_annonces():
    t = textes(garde(dessiner(PROJET, modifier=lambda o: poteau(o, "A1", "R+2").update(mx_knm=400))[0]))
    assert "1 élément non vérifié, non dessiné : à reprendre avant exécution" in t
    assert not any("non vérifié" in x for x in textes(garde(dessiner(PROJET)[0])))


def test_tableau_des_indices():
    lignes = lignes_tableau(garde(dessiner(PROJET)[0]))
    i = next(i for i, l in enumerate(lignes) if l[0] == "Indice")
    assert lignes[i] == ["Indice", "Date", "Modification", "Établi", "Vérifié"]
    assert lignes[i + 1][0] == "B" and re.match(r"\d\d/\d\d/\d{4}$", lignes[i + 1][1]) and len(lignes[i + 1]) == 2


def test_textes_longs_replies_dans_le_cadre():
    long = "Construction d'un immeuble à usage d'habitation et de commerce avec deux sous-sols " * 4
    f = garde(dessiner({**PROJET, "projet": long, "client": long, "site": long})[0])
    controler_cadre(f)
    limite = f[0] + 430                                        # la liste des plans commence ici
    for e, b in f[1]:
        if e.dxftype() == "TEXT" and b.extmin.x < limite and b.center.y > 90:
            assert b.extmax.x <= limite, e.dxf.text
    colle = " ".join(textes(f))
    assert colle.count("deux sous-sols") >= 4


def test_150_planches_sans_perte():
    D = pf.Dessin(PROJET, {})
    for i in range(150):
        pf.Planche(D, f"Coffrage {i + 1}", "échelle 1:50", (0, 0))
    n = pg.page_de_garde(D, {"materiaux": {}}, PROJET, {})
    pf.presentations(D)
    assert n >= 2 and len(D.planches) == 150
    assert D.doc.layout_names_in_taborder()[n + 1] == "01 Coffrage 1"
    vus = []
    for r in range(n):
        f = garde(D.doc, r, n)
        controler_cadre(f)
        vus += [t for t in textes(f) if re.match(r"Coffrage \d+$", t)]
    assert sorted(vus, key=lambda t: int(t.split()[1])) == [f"Coffrage {i + 1}" for i in range(150)]
    assert not D.doc.audit().has_errors


def test_modele_sans_rien_a_dessiner():
    """Aucune planche : pas de page de garde seule."""
    doc, res = pf.dessiner_plans(calculer({}), {}, {}, [], [])
    assert res["planches"] == [] and res["pages_de_garde"] == []


def test_api_transmet_architecte_et_controle(tmp_path, monkeypatch):
    import ezdxf
    monkeypatch.setattr(dxf_service, "OUT", tmp_path)
    o, lot = modele()
    c = TestClient(dxf_service.app)
    r = c.post("/plans", json={**PROJET, "lot": lot, "trame_x_m": o["trame_x_m"], "trame_y_m": o["trame_y_m"], "bureau": {"nom": "BET Essai"}})
    assert r.status_code == 200 and r.json()["pages_de_garde"] == ["Page de garde"]
    t = textes(garde(ezdxf.readfile(tmp_path / r.json()["fichier"])))
    assert "Cabinet Essai" in t and "Contrôle Essai" in t and "BET Essai" in t


def test_executable_embarque_les_nouveaux_modules():
    spec = (pathlib.Path(__file__).resolve().parents[1] / "Benayfacile.spec").read_text(encoding="utf-8")
    assert '"plans_poteaux"' in spec and '"plans_garde"' in spec


def test_ecran_envoie_et_affiche_la_page_de_garde():
    js = (pathlib.Path(__file__).resolve().parents[1] / "gateway/static/app.js").read_text(encoding="utf-8")
    corps = js[js.index("async function dossierPlansDxf"):js.index("function addToSynthesis")]
    assert "architecte: p.architecte" in corps and "controle: p.controle" in corps and "r.pages_de_garde" in corps
