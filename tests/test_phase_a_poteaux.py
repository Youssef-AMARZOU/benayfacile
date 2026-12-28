"""Poteau : chaque moment vérifié sur son axe, acier compté en MPa, d' avec le cadre réel.

Calculs à la main (fc28 25, fe 500, σbc 14,17 MPa, σs 434,8 MPa, enrobage 30, cadre HA8, 4 HA16 en angle :
d' = 30 + 8 + 16/2 = 46 mm ; 2 HA16 par face = 4,02 cm²). 30×60, N = 1500 kN :
- Mx (hauteur 60, largeur 30) : x = 0,417 m ; béton 14,17 × 0,30 × 0,8 × 0,417 = 1417,8 kN ;
  acier comprimé 4,02 × 434,8 = +174,8 kN ; acier tendu 4,02 × (0,0035 × (0,417 − 0,554) / 0,417 × 200000) = −92,6 kN ;
  somme 1500 kN ; M = 1417,8 × (0,30 − 0,1668) + (174,8 + 92,6) × (0,30 − 0,046) = 256,8 kN·m.
- My (hauteur 30, largeur 60) : 120,0 kN·m. À N = 100 kN : 118,7 et 55,2 kN·m.
"""
import inspect
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "services"))
import common  # noqa: E402
import engine_service as e  # noqa: E402
import plans_ferraillage as pf  # noqa: E402
from donnees import MATERIAUX  # noqa: E402


def flexion(mx, my, a=30, b=60, nu=1500):
    r = e.poteau(e.PoteauInput(a_cm=a, b_cm=b, lf_m=3, nu_kn=nu, mx_knm=mx, my_knm=my, fc28_mpa=25, fe_mpa=500, cover_mm=30))
    return r["flexion_composee"]


def test_acier_compte_dans_la_capacite():
    f = flexion(0, 0)
    assert (f["mrdx_knm"], f["mrdy_knm"]) == (pytest.approx(256.8, abs=0.5), pytest.approx(120.0, abs=0.5))
    f = flexion(0, 0, nu=100)
    assert (f["mrdx_knm"], f["mrdy_knm"]) == (pytest.approx(118.7, abs=0.5), pytest.approx(55.2, abs=0.5))


@pytest.mark.parametrize("signe", [1, -1])
def test_axe_faible_30x60(signe):
    faible, fort = flexion(0, 130 * signe), flexion(130 * signe, 0)
    assert faible["taux_utilisation_moment"] == pytest.approx(130 / 120.0, abs=0.005) and faible["taux_x"] == 0
    assert fort["taux_utilisation_moment"] == pytest.approx(130 / 256.8, abs=0.005) and fort["taux_y"] == 0


def test_borne_axe_faible():
    assert flexion(0, 119.8)["taux_utilisation_moment"] <= 1 < flexion(0, 120.3)["taux_utilisation_moment"]


def test_borne_deux_axes():
    """|Mx|/MRdx + |My|/MRdy, et non (|Mx| + |My|) / une seule hauteur."""
    assert flexion(128.3, 59.9)["taux_utilisation_moment"] == pytest.approx(0.999, abs=0.002)
    assert flexion(129.7, 60.7)["taux_utilisation_moment"] > 1
    f = flexion(100, 40)
    assert f["taux_x"] == pytest.approx(0.389, abs=0.002) and f["taux_y"] == pytest.approx(0.333, abs=0.002)
    assert f["taux_utilisation_moment"] == pytest.approx(0.723, abs=0.003)


def test_rotation_de_la_section():
    f, g = flexion(100, 40), flexion(40, 100, a=60, b=30)
    assert f["taux_utilisation_moment"] == g["taux_utilisation_moment"]
    assert (f["mrdx_knm"], f["mrdy_knm"]) == (g["mrdy_knm"], g["mrdx_knm"])


def test_signes_sans_effet():
    assert len({flexion(100 * i, 40 * j)["taux_utilisation_moment"] for i in (1, -1) for j in (1, -1)}) == 1


def test_barres_intermediaires_non_comptees():
    """30×30, N 950, 10 HA8 : 4 barres d'angle comptées, d' = 42 mm, MRd = 43,94."""
    f = flexion(25, 10, b=30, nu=950)
    assert f["mrdx_knm"] == f["mrdy_knm"] == pytest.approx(43.94, abs=0.1)
    assert f["dprime_mm"] == 42


def test_capacite_nulle_toujours_signalee():
    """20×20 sous 4000 kN : béton seul 567 kN au plus, aucun équilibre avec l'acier."""
    f = flexion(25, 10, a=20, b=20, nu=4000)
    assert f["capacite_insuffisante"] is True and f["taux_utilisation_moment"] is None
    assert flexion(0, 0, a=20, b=20, nu=4000)["capacite_insuffisante"] is True


@pytest.mark.parametrize("d_long, cadre", [(12, 8), (20, 8), (25, 10)])
def test_cadre_de_la_verification_egale_celui_du_plan(d_long, cadre):
    assert common.diametre_cadre_poteau(d_long) == pf.cadres_poteau(50, 50, 3.0, d_long)["diametre_mm"] == cadre


def test_cadre_reel_change_la_capacite():
    kw = dict(as_fournie_cm2=9.82, fc28=25, fe=500, nu_kn=1500, cover_mm=30, bar_mm=25)
    a8, a10 = (e.poteau_moment_capacity(30, 60, cadre_mm=t, **kw) for t in (8, 10))
    assert (a8["dprime_mm"], a10["dprime_mm"]) == (50.5, 52.5) and a10["moment_capable_knm"] < a8["moment_capable_knm"]


def test_cadre_enrobage_barre_sans_defaut():
    p = inspect.signature(e.poteau_moment_capacity).parameters
    assert all(p[k].default is inspect.Parameter.empty for k in ("cover_mm", "bar_mm", "cadre_mm"))
    with pytest.raises(common.DonneeManquante, match="cadre"):
        e.poteau_moment_capacity(30, 30, 5, 25, 500, 800, cover_mm=30, bar_mm=12, cadre_mm=None)
    with pytest.raises(common.DonneeManquante):
        common.diametre_cadre_poteau(None)


def test_cadre_inconnu_rend_le_poteau_incomplet(monkeypatch):
    def inconnu(d):
        raise common.DonneeManquante("Poteau : donnée manquante (diamètre des cadres)")
    monkeypatch.setattr(e, "diametre_cadre_poteau", inconnu)
    l = e.lot(e.LotInput(poteaux=[{"id": "P", "nom": "P", "a_cm": 30, "b_cm": 30, "lf_m": 2.1, "nu_kn": 500,
                                   "mx_knm": 0, "my_knm": 0}], materiaux=MATERIAUX))["poteaux"][0]
    assert l["statut"] == "incomplet" and l["raisons"][0]["code"] == "missing_input" and "cadres" in l["problemes"][0]
    assert "resultat" not in l


def test_note_montre_les_deux_axes():
    import note_calcul as nc
    r = e.poteau(e.PoteauInput(a_cm=30, b_cm=60, lf_m=3, nu_kn=1500, mx_knm=100, my_knm=40, fc28_mpa=25, fe_mpa=500, cover_mm=30))
    html = nc.construire({"poteaux": [r]}, {})
    assert "taux 0,72" in html and "256,8" in html and "120,0" in html and "46 mm" in html
