"""Phase A : semelles et voiles ne dépendent plus du signe des efforts (cas calculés à la main)."""
import itertools
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "services"))

import engine_service as es  # noqa: E402


def semelle(mx, my):
    return es.semelle(es.SemelleInput(ns_kn=800, nu_kn=1200, Mx_knm=mx, My_knm=my, a_poteau_cm=30, b_poteau_cm=30,
                                      sigma_sol_bar=2.0, fc28_mpa=25, fe_mpa=500, cover_mm=50))


def coins(r, mx, my):
    """Contraintes aux quatre coins (bar) : N/AB ± 6Mx/(A·B²) ± 6My/(B·A²)."""
    A, B = r["A_m"], r["B_m"]
    return [(800 / (A * B) + s * 6 * mx / (A * B**2) + t * 6 * my / (B * A**2)) / 100
            for s, t in itertools.product((1, -1), repeat=2)]


# À la main, A = B = x : σ = 800/x² ± 6·120/x³ ≤ 200 kPa ; x = 0,90·1,05ⁿ → 2,39 m : 140,3 ± 52,9 kPa
@pytest.mark.parametrize("mx, my", [(120, 0), (-120, 0), (0, 120), (0, -120)])
def test_semelle_insensible_au_signe_un_moment(mx, my):
    r = semelle(mx, my)
    assert (r["A_m"], r["B_m"]) == (2.39, 2.39)
    assert r["sigma_max_bar"] == pytest.approx(1.932, abs=0.002)
    assert r["sigma_min_bar"] == pytest.approx(0.874, abs=0.002)


# Deux moments de 120 : les deux termes s'ajoutent toujours dans un coin → 2,63 m
@pytest.mark.parametrize("mx, my", itertools.product((120, -120), repeat=2))
def test_semelle_insensible_au_signe_deux_moments(mx, my):
    r = semelle(mx, my)
    assert (r["A_m"], r["B_m"]) == (2.63, 2.63)
    assert r["sigma_max_bar"] == pytest.approx(1.943, abs=0.002)
    assert r["sigma_min_bar"] == pytest.approx(0.365, abs=0.002)


@pytest.mark.parametrize("mx, my", [(120, 0), (-120, 0), (0, -120), (120, -120), (-120, -120), (90, -40)])
def test_semelle_contrainte_reelle_sous_la_limite(mx, my):
    r = semelle(mx, my)
    c = coins(r, mx, my)
    assert max(c) <= 2.0 * 1.005 and min(c) >= 0      # 0,5 % : A et B sont arrondis au cm
    assert r["sigma_max_bar"] == pytest.approx(max(c), rel=0.01)


def voile(m=0.0, v=0.0):
    return es.voile(es.VoileInput(longueur_m=3, ep_cm=20, n_kn=600, m_knm=m, v_kn=v, fc28_mpa=25, fe_mpa=500))


# σ = 600/(0,2·3) ± 6·900/(0,2·3²) = 1 ± 3 MPa ; zone tendue 3·2/6 = 1 m ; F = 0,5·2·1·0,2 = 200 kN ; 200/434,8 = 4,60 cm²
@pytest.mark.parametrize("m", [900, -900])
def test_voile_moment_deux_signes(m):
    r = voile(m=m)
    assert (r["sigma_max_mpa"], r["sigma_min_mpa"]) == (4.0, -2.0)
    assert r["as_rive_cm2"] == pytest.approx(4.60, abs=0.01)
    assert r["m_knm"] == m                            # le signe saisi reste affiché


# limite σmin = 0 pour M = N·L/6 = 300 kN·m
@pytest.mark.parametrize("m, comprime", [(290, True), (-290, True), (310, False), (-310, False)])
def test_voile_limite_de_decompression(m, comprime):
    assert (voile(m=m)["mode"] == "section entièrement comprimée") is comprime


# τlim = 0,15·25/1,5 = 2,5 MPa → V = 2,5·0,2·3 = 1500 kN
@pytest.mark.parametrize("v, ok", [(1500, True), (-1500, True), (1501, False), (-1501, False), (-2400, False)])
def test_voile_tranchant_borne(v, ok):
    r = voile(v=v)
    assert r["tau_ok"] is ok
    assert r["v_kn"] == v
    assert any("τu" in a for a in r["attention"]) is (not ok)
