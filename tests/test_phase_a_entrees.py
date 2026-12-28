"""Phase A : une donnée requise absente bloque le calcul et est nommée ; aucune valeur n'est supposée à sa place."""
import io
import pathlib
import sys

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

RACINE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "services"))

import dxf_service as dx  # noqa: E402
import engine_service as es  # noqa: E402
import import_excel as ix  # noqa: E402
import note_calcul as nc  # noqa: E402
import plans_ferraillage as pf  # noqa: E402

MATERIAUX = {"fc28_mpa": 25, "fe_mpa": 500, "sigma_sol_bar": 2.0, "enrobage_poteau_mm": 30, "enrobage_poutre_mm": 40,
             "enrobage_semelle_mm": 50, "fissuration": "prejudiciable"}
ELEMENTS = {
    "poteaux": {"id": "P", "nom": "P", "niveau": "RDC", "axe": "A1", "a_cm": 30, "b_cm": 30, "hauteur_m": 3.0, "lf_m": 2.1,
                "nu_kn": 500, "mx_knm": 0, "my_knm": 0},
    "poutres": {"id": "Pt", "nom": "Pt", "niveau": "RDC", "b_cm": 25, "h_cm": 50, "portee_m": 5.0, "mu_knm": 80,
                "ms_knm": 58, "vu_kn": 60},
    "semelles": {"id": "S", "nom": "S", "axe": "A1", "a_poteau_cm": 30, "b_poteau_cm": 30, "ns_kn": 360, "nu_kn": 500,
                 "mx_knm": 0, "my_knm": 0},
    "voiles": {"id": "V", "nom": "V", "niveau": "RDC", "longueur_m": 3.0, "ep_cm": 20, "hauteur_m": 3.0, "n_kn": 600,
               "m_knm": 50, "v_kn": 0},
}
REQUIS = {"poteaux": ["a_cm", "b_cm", "lf_m", "nu_kn", "mx_knm", "my_knm"],
          "poutres": ["b_cm", "h_cm", "mu_knm", "ms_knm", "vu_kn"],
          "semelles": ["a_poteau_cm", "b_poteau_cm", "ns_kn", "nu_kn", "mx_knm", "my_knm"],
          "voiles": ["longueur_m", "ep_cm", "n_kn", "m_knm", "v_kn"]}
MATERIAUX_UTILES = {"poteaux": ["fc28_mpa", "fe_mpa", "enrobage_poteau_mm"],
                    "poutres": ["fc28_mpa", "fe_mpa", "enrobage_poutre_mm", "fissuration"],
                    "semelles": ["fc28_mpa", "fe_mpa", "enrobage_semelle_mm", "sigma_sol_bar"], "voiles": ["fc28_mpa", "fe_mpa"]}
SISMIQUE = {"hauteur_m": 15.0, "longueur_contreventement_m": 12.0, "g_kn": 3800, "q_kn": 1200, "usage": "habitation_admin",
            "zone_vitesse": 3, "rapport_za_zv": "za_eq_zv", "site": "S2", "classe": "classe_II", "systeme": "portiques_ba",
            "ductilite": "ND1", "periode_methode": "portique", "amortissement_pct": 5.0}
client = TestClient(es.app)


def lot(elements=None, materiaux=None):
    e = {f: [dict(el)] for f, el in ELEMENTS.items()} if elements is None else elements
    return es.lot(es.LotInput(**e, materiaux=MATERIAUX if materiaux is None else materiaux))


def sans(d, cle):
    return {k: v for k, v in d.items() if k != cle}


def bloque(ligne, cle):
    assert ligne["statut"] == "incomplet" and "resultat" not in ligne
    assert ligne["raisons"] == [{"code": "missing_input", "texte": f"donnée manquante : {cle}"}]
    assert ligne["problemes"] == [f"donnée manquante : {cle}"]


def test_lot_complet_calcule():
    r = lot()
    assert r["resume"]["verifie"] == 4


@pytest.mark.parametrize("famille, cle", [(f, c) for f, cles in REQUIS.items() for c in cles])
def test_chaque_donnee_requise_manquante_bloque(famille, cle):
    bloque(lot({famille: [sans(ELEMENTS[famille], cle)]})[famille][0], cle)
    bloque(lot({famille: [{**ELEMENTS[famille], cle: None}]})[famille][0], cle)


@pytest.mark.parametrize("cle", list(MATERIAUX))
def test_materiau_manquant_bloque_seulement_les_elements_qui_l_utilisent(cle):
    r = lot(materiaux=sans(MATERIAUX, cle))
    for famille, utiles in MATERIAUX_UTILES.items():
        if cle in utiles:
            bloque(r[famille][0], cle)
        else:
            assert r[famille][0]["statut"] == "verifie"
    assert r["materiaux"][cle] is None


def test_dalle_sans_materiau_bloquee():
    d = {"id": "D", "nom": "D", "role": "fondation", "lx_m": 4, "ly_m": 5, "h_cm": 20, "g_sup_kn_m2": 1.5, "q_kn_m2": 2.5}
    for cle in ("fc28_mpa", "fe_mpa", "fissuration", "enrobage_semelle_mm"):
        bloque(lot({"dalles": [d]}, sans(MATERIAUX, cle))["dalles"][0], cle)


def test_ms_poutre_jamais_estime():
    corps = {"b_cm": 25, "h_cm": 50, "enrobage_mm": 40, "fc28_mpa": 25, "fe_mpa": 500, "mu_knm": 80, "vu_kn": 60,
             "fissuration": "prejudiciable"}
    rep = client.post("/poutre", json=corps)
    assert rep.status_code == 422 and [d["loc"][-1] for d in rep.json()["detail"]] == ["ms_knm"]


def test_ms_nul_saisi_est_une_valeur():
    r = es.poutre(es.PoutreInput(b_cm=25, h_cm=50, enrobage_mm=40, fc28_mpa=25, fe_mpa=500, mu_knm=80, vu_kn=60, ms_knm=0,
                                 fissuration="prejudiciable"))
    assert r["els"]["sigma_st_mpa"] == 0


@pytest.mark.parametrize("route", ["semelle", "semelle_filante"])
def test_nu_semelle_jamais_estime(route):
    corps = {"ns_kn": 360, "a_poteau_cm": 30, "b_poteau_cm": 30, "sigma_sol_bar": 2, "fc28_mpa": 25, "fe_mpa": 500, "cover_mm": 50}
    rep = client.post("/" + route, json=corps)
    assert rep.status_code == 422 and [d["loc"][-1] for d in rep.json()["detail"]] == ["nu_kn"]
    assert client.post("/" + route, json={**corps, "nu_kn": 500}).json()["nu_kn_utilise"] == 500


@pytest.mark.parametrize("route, corps", [
    ("poteau", {"a_cm": 30, "b_cm": 30, "lf_m": 2.1, "nu_kn": 500, "mx_knm": 0, "my_knm": 0}),
    ("voile", {"longueur_m": 3, "ep_cm": 20, "n_kn": 600, "m_knm": 0, "v_kn": 0}),
    ("semelle", {"ns_kn": 360, "nu_kn": 500, "a_poteau_cm": 30, "b_poteau_cm": 30})])
def test_materiaux_jamais_supposes_par_les_modules(route, corps):
    manquent = {d["loc"][-1] for d in client.post("/" + route, json=corps).json()["detail"]}
    attendu = {"poteau": {"fc28_mpa", "fe_mpa", "cover_mm"}, "voile": {"fc28_mpa", "fe_mpa"},
               "semelle": {"fc28_mpa", "fe_mpa", "cover_mm", "sigma_sol_bar"}}[route]
    assert manquent == attendu


def test_fissuration_inconnue_refusee():
    r = client.post("/lot", json={"materiaux": {**MATERIAUX, "fissuration": "autre"}})
    assert r.status_code == 422


# ---------- sismique ----------
def test_sismique_complet():
    assert client.post("/sismique", json=SISMIQUE).status_code == 200


@pytest.mark.parametrize("cle", [k for k in SISMIQUE if k not in ("g_kn", "q_kn")])
def test_sismique_donnee_manquante_refusee(cle):
    rep = client.post("/sismique", json=sans(SISMIQUE, cle))
    assert rep.status_code == 422 and [d["loc"][-1] for d in rep.json()["detail"]] == [cle]


@pytest.mark.parametrize("cle, nom", [("g_kn", "G"), ("q_kn", "Q")])
def test_sismique_poids_incomplet_refuse(cle, nom):
    rep = client.post("/sismique", json=sans(SISMIQUE, cle))
    assert rep.status_code == 422 and nom in rep.json()["detail"]


def test_sismique_q_nul_est_une_valeur():
    assert client.post("/sismique", json={**SISMIQUE, "q_kn": 0}).json()["W_kn"] == 3800


@pytest.mark.parametrize("cle, valeur", [("site", "S9"), ("classe", "classe_X"), ("systeme", "bois"), ("ductilite", "ND9"),
                                         ("usage", "inconnu")])
def test_choix_sismique_inconnu_refuse(cle, valeur):
    rep = client.post("/sismique", json={**SISMIQUE, cle: valeur})
    assert rep.status_code == 422 and valeur in rep.json()["detail"]


def test_periode_manuelle_absente_refusee():
    rep = client.post("/sismique", json={**SISMIQUE, "periode_methode": "manuel"})
    assert rep.status_code == 422 and "T manuelle" in rep.json()["detail"]


# ---------- Excel ----------
def test_excel_hauteur_de_voile_vide_reste_vide():
    wb = load_workbook(io.BytesIO(ix.creer_modele()))
    ws = wb["Voiles"]
    cles = [c[0] for c in ix.FEUILLES["voiles"]]
    for cle, v in {"nom": "V1", "longueur_m": 3, "ep_cm": 20, "n_kn": 600}.items():
        ws.cell(row=2, column=cles.index(cle) + 1, value=v)
    flux = io.BytesIO()
    wb.save(flux)
    assert ix.lire_classeur(flux.getvalue())["voiles"][0]["hauteur_m"] is None


# ---------- plans et note ----------
@pytest.mark.parametrize("famille, cle", [("poteaux", "hauteur_m"), ("poutres", "portee_m"), ("voiles", "hauteur_m")])
def test_plan_sans_dimension_refuse(famille, cle):
    l = lot({famille: [sans(ELEMENTS[famille], cle)]})
    rep = TestClient(dx.app).post("/plans", json={"projet": "Essai", "lot": l})
    assert rep.status_code == 422
    assert cle in rep.json()["detail"] and ELEMENTS[famille]["nom"] in rep.json()["detail"]


@pytest.mark.parametrize("cle", ["enrobage_poteau_mm", "enrobage_poutre_mm", "enrobage_semelle_mm"])
def test_plan_sans_enrobage_refuse(cle):
    l = lot()
    l["materiaux"][cle] = None
    with pytest.raises(ValueError, match=cle):
        pf.dessiner_plans(l, {"projet": "Essai"}, {}, [], [])


def test_note_sans_materiaux_ne_les_invente_pas():
    m = nc.materiaux({})
    assert {m[k] for k in ("fc28", "ft28", "fbu", "fe", "fsu", "sigma_st", "fissuration", "sigma_sol", "enrobage_poteau",
                           "enrobage_poutre", "enrobage_semelle")} == {None}
    assert "FeE500" not in nc.construire({"projet": "Vide"}, {})


def test_note_reprend_les_materiaux_des_elements_calcules_un_par_un():
    """fc28 = 30 et fe = 400 saisis dans le module : la note ne doit pas afficher 25 et 500."""
    r = es.poutre(es.PoutreInput(b_cm=25, h_cm=50, enrobage_mm=35, fc28_mpa=30, fe_mpa=400, mu_knm=80, vu_kn=60, ms_knm=58,
                                 fissuration="peu_prejudiciable"))
    m = nc.materiaux({"poutres": [r]})
    assert (m["fc28"], m["fe"], m["enrobage_poutre"], m["fissuration"]) == (30, 400, 35, "peu_prejudiciable")
    p = es.poteau(es.PoteauInput(a_cm=30, b_cm=30, lf_m=2.1, nu_kn=500, fc28_mpa=25, fe_mpa=400, cover_mm=30))
    assert nc.materiaux({"poutres": [r], "poteaux": [p]})["fc28"] is None      # deux bétons : aucune valeur unique à afficher


# ---------------------------------------------------------------- exemple fourni avec l'application
ROUTES_EXEMPLE = {"poteaux": "/poteau", "poutres": "/poutre", "semelles_isolees": "/semelle", "voiles": "/voile"}


def test_exemple_complet_sans_valeur_supposee():
    """Le scénario de démonstration porte toutes ses données : le moteur n'en ajoute aucune."""
    sys.path.insert(0, str(RACINE / "gateway"))
    import app as passerelle
    demo, client = passerelle.demo(), TestClient(es.app)
    for famille, route in ROUTES_EXEMPLE.items():
        for el in demo[famille]:
            assert client.post(route, json=el).status_code == 200, famille
    assert client.post("/sismique", json=demo["sismique"]).status_code == 200
