"""Phase A : l'orientation d'un poteau que Robot ne confirme pas est signalée ; aucune cote n'est tournée."""
import math

import pytest

from test_phase_a_combinaisons import codes, es, projet, ro
from test_phase_a_entrees import MATERIAUX

EFFORTS = {"ELU": {None: (1000, 0, 0)}, "ELS": {None: (700, 0, 0)}}


def lire(section, gamma=None):
    p = projet(EFFORTS)
    for b in p.Structure.Bars.GetAll().items[:2]:
        b.GetLabelName = lambda t: section
        if gamma is not None:
            b.Gamma = gamma
    o = ro.extraire_ossature_com(p)
    return o, es.lot(es.LotInput(poteaux=o["poteaux"], semelles=o["semelles"], materiaux=MATERIAUX))


def signales(r):
    return {"axis_unconfirmed" in codes(l) for l in r["poteaux"] + r["semelles"]}


@pytest.mark.parametrize("gamma", [90.0, math.pi / 2, 30.0])
def test_gamma_non_nul_signale(gamma):
    o, r = lire("B 30x60", gamma)
    assert signales(r) == {True}
    assert {l["statut"] for l in r["poteaux"] + r["semelles"]} == {"a_revoir"}
    assert (o["poteaux"][0]["a_cm"], o["poteaux"][0]["b_cm"]) == (30, 60)          # rien n'est tourné
    assert (o["semelles"][0]["a_poteau_cm"], o["semelles"][0]["b_poteau_cm"]) == (30, 60)


def test_semelle_poteau_rectangulaire_signalee():
    """Même à gamma nul : le sens du côté b dans le plan reste à confirmer sur un modèle Robot (docs/robot_axes.md)."""
    assert signales(lire("B 30x60", 0.0)[1]) == {True}


def test_gamma_illisible_signale():
    assert signales(lire("B 30x60")[1]) == {True}
    o, r = lire("B 40x40")
    assert signales(r) == {False} and any("orientation" in m.lower() for m in o["remarques"])


@pytest.mark.parametrize("gamma", [0.0, 90.0, -90.0, 180.0, math.pi / 2, math.pi])
def test_poteau_carre_a_angle_droit_non_signale(gamma):
    assert signales(lire("B 40x40", gamma)[1]) == {False}


@pytest.mark.parametrize("gamma", [45.0, math.pi / 4, 355.0])
def test_poteau_carre_tourne_signale(gamma):
    assert signales(lire("B 40x40", gamma)[1]) == {True}
