"""Phase A : N, Mx et My d'une même combinaison restent ensemble, avec leur signe."""
import io
import pathlib
import sys

import pytest
from openpyxl import Workbook, load_workbook

RACINE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "services"))

import engine_service as es  # noqa: E402
import import_excel as ix  # noqa: E402
import note_calcul as nc  # noqa: E402
import robot_ossature as ro  # noqa: E402
from test_phase_a_entrees import ELEMENTS, MATERIAUX  # noqa: E402
from test_projet_robot import NS, faux_projet  # noqa: E402


def comb(nom, typ, n, mx=0.0, my=0.0, position=None):
    return {"nom": nom, "type": typ, "position": position, "n_kn": n, "mx_knm": mx, "my_knm": my}


def codes(r):
    return [x["code"] for x in r["raisons"]]


# ───────────── semelle ─────────────

def semelle(combinaisons, ns=800, mx=0, my=0, nu=1100):
    return es.semelle(es.SemelleInput(ns_kn=ns, nu_kn=nu, Mx_knm=mx, My_knm=my, a_poteau_cm=30, b_poteau_cm=30,
                                      sigma_sol_bar=2, fc28_mpa=25, fe_mpa=500, cover_mm=50, combinaisons=combinaisons))


@pytest.mark.parametrize("m", [100, -100])
def test_semelle_deux_combinaisons(m):
    """À la main, côté 3,05 m : A 800/3,05² = 0,861 bar ; B 200/3,05² ± 6·100/3,05³ = 0,427 / 0,003 bar.
    Mélanger N de A et M de B donne 2,39 m, où B se soulève (−0,089 bar)."""
    r = semelle([comb("A", "ELS", 800), comb("B", "ELS", 200, m)])
    assert r["A_m"] == r["B_m"] == pytest.approx(3.05, abs=0.011)
    par_nom = {c["nom"]: c for c in r["combinaisons_sol"]}
    assert par_nom["A"]["sigma_max_bar"] == pytest.approx(0.861, abs=0.005)
    assert par_nom["B"]["sigma_max_bar"] == pytest.approx(0.427, abs=0.005)
    assert 0 <= par_nom["B"]["sigma_min_bar"] < 0.02
    assert r["sigma_max_bar"] == par_nom["A"]["sigma_max_bar"] and r["sigma_min_bar"] == par_nom["B"]["sigma_min_bar"]


def test_semelle_sans_combinaison_inchangee():
    r = semelle([], mx=120)
    assert (r["A_m"], r["sigma_max_bar"], r["sigma_min_bar"]) == (2.39, 1.932, 0.874)
    assert semelle([comb("A", "ELS", 800, 120)], mx=120)["A_m"] == 2.39          # la ligne principale est cette combinaison


def test_semelle_aciers_depuis_le_plus_grand_nu():
    assert semelle([comb("U", "ELU", 1500)])["nu_kn_utilise"] == 1500
    assert semelle([comb("U", "ELU", 900)])["nu_kn_utilise"] == 1100


def test_semelle_moment_elu_hors_controle_du_sol():
    assert semelle([comb("U", "ELU", 1100, 500)])["A_m"] == semelle([])["A_m"]


# ───────────── poteau ─────────────

def poteau(combinaisons, nu=1500, mx=0, my=0):
    return es.poteau(es.PoteauInput(a_cm=30, b_cm=60, lf_m=2.1, nu_kn=nu, mx_knm=mx, my_knm=my, fc28_mpa=25, fe_mpa=500,
                                    cover_mm=30, combinaisons=combinaisons))


@pytest.mark.parametrize("m", [125, -125])
def test_poteau_petit_effort_normal(m):
    """4 HA16, d' = 46 mm : MRdx = 118,70 kN·m sous 100 kN → 125/118,70 = 1,053. Sous 1500 kN il vaut 256,76 (0,487)."""
    r = poteau([comb("A", "ELU", 1500), comb("B", "ELU", 100, m, position=0.5)])
    fc = r["flexion_composee"]
    assert fc["taux_utilisation_moment"] == pytest.approx(1.053, abs=0.003)
    assert (fc["combinaison"], fc["position"], fc["nu_kn"], fc["mx_knm"]) == ("B", 0.5, 100, m)
    assert any("> 1" in t and "B" in t for t in r["problemes"])
    assert "column_moment_ignored" in codes(r)


def test_poteau_combinaison_els_hors_controle_elu():
    fc = poteau([comb("A", "ELU", 1500), comb("S", "ELS", 100, 125)])["flexion_composee"]
    assert fc["taux_utilisation_moment"] == 0


def test_poteau_moments_de_combinaisons_differentes_pas_deviee():
    r = poteau([comb("A", "ELU", 1500, 20), comb("B", "ELU", 1500, 0, 20)])
    assert "column_moment_ignored" in codes(r) and "column_biaxial" not in codes(r)
    assert "column_biaxial" in codes(poteau([comb("A", "ELU", 1500), comb("B", "ELU", 900, 5, 5)]))


def test_poteau_aciers_depuis_le_plus_grand_effort_normal():
    seul = poteau([], nu=3000)
    r = poteau([comb("A", "ELU", 3000), comb("B", "ELU", 100)], nu=1500)
    assert r["nu_rapport"] == seul["nu_rapport"] and r["as_calculee_cm2"] == seul["as_calculee_cm2"]


# ───────────── soulèvement ─────────────

def test_soulevement_signale():
    r = semelle([comb("A", "ELS", 800), comb("VENT", "ELS", -50)])
    assert "uplift" in codes(r) and r["statut"] == "a_revoir" and "VENT" in " ".join(r["problemes"])
    assert r["A_m"] == semelle([])["A_m"]                                       # pas de semelle géante
    assert "uplift" in codes(poteau([comb("A", "ELU", 1500), comb("V", "ELU", -50)]))


# ───────────── lecture Robot ─────────────

def projet(efforts, reactions=None, sens=1):
    """`efforts` : nom de cas → {barre ou None: (FX, MY, MZ) en kN, kN·m} ; `reactions` : nom → {nœud: (FZ, MX, MY)}."""
    noms = list(efforts)
    p = faux_projet([NS(Number=i, Name=n) for i, n in enumerate(noms, 1)])
    p.Structure.Results.Bars.Forces.Value = lambda num, cas, pos: (lambda v: NS(
        FX=v[0] * 1e3, FZ=0.0, MY=v[1] * 1e3, MZ=v[2] * 1e3))(
            (0, 0, 0) if num == 3 else efforts[noms[cas - 1]].get(num, efforts[noms[cas - 1]].get(None)))
    reac = reactions or {n: {None: (1000, 0, 0)} for n in noms}
    p.Structure.Results.Nodes.Reactions.Value = lambda n, cas: (lambda v: NS(
        FZ=sens * v[0] * 1e3, MX=v[1] * 1e3, MY=v[2] * 1e3))(reac[noms[cas - 1]].get(n, reac[noms[cas - 1]].get(None)))
    return p


def p1(o):
    return next(x for x in o["poteaux"] if x["id"] == "P1")


def test_robot_garde_les_signes():
    o = ro.extraire_ossature_com(projet({"ELU 1": {None: (1000, -30, 0)}, "ELU 2": {1: (-50, 12, -7), None: (900, 0, 0)},
                                         "ELS": {None: (700, -20, 0)}}))
    p = p1(o)
    assert (p["nu_kn"], p["mx_knm"], p["my_knm"], p["ns_kn"]) == (1000, -30, 0, 700)
    c = next(c for c in p["combinaisons"] if c["nom"] == "ELU 2")
    assert (c["n_kn"], c["mx_knm"], c["my_knm"]) == (-50, 12, -7)


def test_robot_efforts_simultanes():
    o = ro.extraire_ossature_com(projet(
        {"ELU 1": {None: (1500, 0, 0)}, "ELU 2": {None: (100, 125, 0)}, "ELS": {None: (1000, 0, 0)}},
        {"ELU 1": {None: (1500, 0, 0)}, "ELU 2": {None: (100, 0, 0)}, "ELS": {None: (800, 7, -3)}}))
    p, s = p1(o), o["semelles"][0]
    assert (p["nu_kn"], p["mx_knm"]) == (1500, 0)
    assert {(c["n_kn"], c["mx_knm"]) for c in p["combinaisons"] if c["type"] == "ELU"} == {(1500, 0), (100, 125)}
    assert (s["nu_kn"], s["ns_kn"], s["mx_knm"], s["my_knm"]) == (1500, 800, 7, -3)     # N, Mx, My de la même ELS


def test_robot_lit_toutes_les_combinaisons():
    noms = ["ELU 1", "ELU 2", "ELU 3", "ELS 1", "ELS 2"]
    o = ro.extraire_ossature_com(projet({n: {None: (1000 + i, 0, 0)} for i, n in enumerate(noms)}))
    assert [c["nom"] for c in o["combinaisons_lues"]] == noms and o["cas_non_lus"] == []
    assert {c["nom"] for c in p1(o)["combinaisons"]} == set(noms)
    assert {c["nom"] for c in o["semelles"][0]["combinaisons"]} == set(noms)


def test_robot_cas_non_lus_signales():
    o = ro.extraire_ossature_com(projet({n: {None: (1000, 0, 0)} for n in
                                         ("ELU", "ELS", "SISMIQUE X", "ELU+", "ELS -", "ELU SISMIQUE")}))
    assert o["cas_non_lus"] == ["SISMIQUE X", "ELU+", "ELS -", "ELU SISMIQUE"]
    r = es.lot(es.LotInput(poteaux=o["poteaux"], materiaux=MATERIAUX))["poteaux"][0]
    assert "combination_unread" in codes(r)


def test_robot_enveloppe_seule_jamais_lue_comme_combinaison():
    o = ro.extraire_ossature_com(projet({n: {None: (1000, 0, 0)} for n in ("ELU+", "ELU-", "ELS+", "ELS-")}))
    assert o["combinaisons_lues"] == [] and p1(o)["nu_kn"] is None


def test_robot_lecture_en_echec():
    p = projet({"ELU": {None: (1000, 0, 0)}, "ELS": {None: (700, 0, 0)}})
    lire_b, lire_r = p.Structure.Results.Bars.Forces.Value, p.Structure.Results.Nodes.Reactions.Value

    def echec(lire, n_cas):
        def f(num, cas, *a):
            if cas == n_cas:
                raise RuntimeError("pas de résultat")
            return lire(num, cas, *a)
        return f
    p.Structure.Results.Bars.Forces.Value, p.Structure.Results.Nodes.Reactions.Value = echec(lire_b, 2), echec(lire_r, 2)
    o = ro.extraire_ossature_com(p)
    assert p1(o)["nu_kn"] is None and o["semelles"][0]["ns_kn"] is None and o["semelles"][0]["mx_knm"] is None
    r = es.lot(es.LotInput(poteaux=o["poteaux"], semelles=o["semelles"], materiaux=MATERIAUX))
    assert {l["statut"] for l in r["poteaux"] + r["semelles"]} == {"incomplet"}


@pytest.mark.parametrize("sens", [1, -1])
def test_robot_soulevement_quel_que_soit_le_signe_des_reactions(sens):
    o = ro.extraire_ossature_com(projet(
        {"ELU": {None: (1000, 0, 0)}, "ELS 1": {None: (700, 0, 0)}, "ELS 2": {None: (700, 0, 0)}},
        {"ELU": {None: (1000, 0, 0)}, "ELS 1": {None: (700, 0, 0)}, "ELS 2": {1: (-40, 0, 0), None: (700, 0, 0)}}, sens))
    s = next(s for s in o["semelles"] if s["id"] == "S1")
    assert s["ns_kn"] == 700 and min(c["n_kn"] for c in s["combinaisons"]) == -40
    r = es.lot(es.LotInput(semelles=o["semelles"], materiaux=MATERIAUX))["semelles"]
    assert ["uplift" in codes(l) for l in r] == [l["id"] == "S1" for l in r]


def test_robot_signe_des_barres_inverse_signale():
    """Compression lue négative, au contraire de la convention Robot : lue comme compression, mais jamais « vérifié »."""
    o = ro.extraire_ossature_com(projet({"ELU": {None: (-1000, 0, 0)}, "ELS": {None: (-700, 0, 0)}}))
    assert p1(o)["nu_kn"] == 1000 and any("convention" in m for m in o["remarques"])
    r = es.lot(es.LotInput(poteaux=o["poteaux"], materiaux=MATERIAUX))["poteaux"][0]
    assert r["statut"] == "a_revoir" and "axis_unconfirmed" in codes(r)
    droit = ro.extraire_ossature_com(projet({"ELU": {None: (1000, 0, 0)}, "ELS": {None: (700, 0, 0)}}))
    assert not p1(droit).get("a_confirmer")


def test_note_nomme_les_combinaisons():
    o = ro.extraire_ossature_com(projet({n: {None: (1000, 10, 0)} for n in ("ELU 1", "ELU 2", "ELS")}))
    r = es.lot(es.LotInput(poteaux=o["poteaux"], materiaux=MATERIAUX))["poteaux"][0]
    note = nc.construire({"poteaux": [{**r["entree"], **r["resultat"], "nom": "P1"}]}, {})
    assert "Combinaison déterminante" in note and "ELU 1" in note


# ───────────── Excel ─────────────

def classeur(lignes, **principale):
    wb = load_workbook(io.BytesIO(ix.creer_modele()))
    for cle, titre, base in (("poteaux", "Poteaux", dict(nom="P1", niveau="RDC", a_cm=30, b_cm=60, hauteur_m=3, nu_kn=1500)),
                             ("semelles", "Semelles", dict(nom="S1", a_poteau_cm=30, b_poteau_cm=30, ns_kn=800, nu_kn=1100))):
        ws = wb[titre]
        col = {c[0]: j for j, c in enumerate(ix.FEUILLES[cle], 1)}
        for k, v in {**base, **principale.get(cle, {})}.items():
            ws.cell(row=2, column=col[k], value=v)
    ws = wb.create_sheet("Combinaisons")
    ws.append(["Famille", "Nom", "Niveau", "Combinaison", "Type", "N (kN)", "Mx (kN.m)", "My (kN.m)"])
    for l in lignes:
        ws.append(l)
    f = io.BytesIO()
    wb.save(f)
    return ix.lire_classeur(f.getvalue())


def test_excel_signes_et_combinaisons():
    o = classeur([["Poteaux", "P1", "RDC", "ELU 1", "ELU", 1500, 0, 0], ["poteau", "P1", None, "ELU 2", "elu", 100, -51.3, 0],
                  ["Semelles", "S1", None, "ELS 1", "ELS", 800, 0, 0], ["Semelles", "S1", None, "ELS 2", "ELS", 200, 100, 0],
                  ["Poteaux", "P9", None, "ELU 1", "ELU", 100, 0, 0]])
    p, s = o["poteaux"][0], o["semelles"][0]
    assert [(c["nom"], c["type"], c["n_kn"], c["mx_knm"]) for c in p["combinaisons"]] == \
        [("ELU 1", "ELU", 1500, 0), ("ELU 2", "ELU", 100, -51.3)]
    assert (p["mx_knm"], p["my_knm"], s["mx_knm"], s["my_knm"]) == (0, 0, 0, 0)     # même N : même combinaison
    assert any("P9" in m for m in o["remarques"])
    r = es.lot(es.LotInput(poteaux=o["poteaux"], semelles=o["semelles"], materiaux=MATERIAUX))
    assert r["semelles"][0]["resultat"]["A_m"] > 3 and r["poteaux"][0]["resultat"]["flexion_composee"]["combinaison"] == "ELU 2"


def test_excel_combinaison_incomplete_ou_ambigue_signalee():
    o = classeur([["Poteaux", "P1", "RDC", "ELU 1", "ELU", 1500, None, 0], ["Poteaux", "P1", "RDC", "ACC 1", "ACC", 1500, 0, 0]])
    assert o["poteaux"][0]["cas_non_lus"] == ["ELU 1", "ACC 1"] and o["poteaux"][0]["combinaisons"] == []
    assert o["poteaux"][0]["mx_knm"] is None                                    # la case vide reste vide


def test_excel_moment_vide_jamais_pris_a_une_autre_combinaison():
    o = classeur([["Poteaux", "P1", "RDC", "ELU 2", "ELU", 100, 125, 0]])
    assert o["poteaux"][0]["mx_knm"] is None


def test_excel_nom_present_a_deux_niveaux():
    wb = Workbook()
    ws = wb.active
    ws.title = "Poteaux"
    ws.append(["Nom", "Niveau", "a (cm)", "b (cm)", "Hauteur d'étage (m)", "Nu ELU (kN)", "Mx ELU (kN.m)", "My ELU (kN.m)"])
    ws.append(["P1", "RDC", 30, 30, 3, 900, 0, 0])
    ws.append(["P1", "R+1", 30, 30, 3, 700, 0, 0])
    ws = wb.create_sheet("Combinaisons")
    ws.append(["Famille", "Nom", "Niveau", "Combinaison", "Type", "N", "Mx", "My"])
    ws.append(["Poteaux", "P1", None, "ELU 2", "ELU", 100, 5, 0])
    ws.append(["Poteaux", "P1", "R+1", "ELU 3", "ELU", 100, 5, 0])
    f = io.BytesIO()
    wb.save(f)
    o = ix.lire_classeur(f.getvalue())
    assert [[c["nom"] for c in p["combinaisons"]] for p in o["poteaux"]] == [[], ["ELU 3"]]
    assert all(p["cas_non_lus"] == ["ELU 2"] for p in o["poteaux"])            # on ne sait pas lequel : les deux à revoir
    assert any("ELU 2" in m and "niveau" in m.lower() for m in o["remarques"])
