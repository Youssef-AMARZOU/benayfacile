"""Phase A : un seul statut, calculé par le moteur et relu partout ; ce qui n'est pas justifié n'est jamais « vérifié »."""
import pathlib
import sys

import pytest

RACINE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "services"))

import engine_service as es  # noqa: E402
import excel_report as xr  # noqa: E402
import note_calcul as nc  # noqa: E402
import plans_ferraillage as pf  # noqa: E402
import robot_ossature as ro  # noqa: E402
import statuts  # noqa: E402
from metre import metre  # noqa: E402
from test_phase_a_entrees import ELEMENTS, MATERIAUX  # noqa: E402
from test_projet_robot import NS, faux_projet  # noqa: E402

SAIN = {"poteaux": {"mx_knm": 0, "my_knm": 0}, "poutres": {}, "semelles": {}, "voiles": {"v_kn": 0}}


def lot(famille, **valeurs):
    el = {**ELEMENTS[famille], **SAIN[famille], **valeurs}
    return es.lot(es.LotInput(**{famille: [el]}, materiaux=MATERIAUX))


def ligne(famille, **valeurs):
    return lot(famille, **valeurs)[famille][0]


def codes(e):
    return [r["code"] for r in e["raisons"]]


def plans(r):
    return pf.dessiner_plans(r, {}, {}, [0.0, 5.0], [0.0, 5.0])


def poteau(**k):
    return es.poteau(es.PoteauInput(**{"a_cm": 30, "b_cm": 30, "lf_m": 2.1, "nu_kn": 500, "fc28_mpa": 25, "fe_mpa": 500,
                                       "cover_mm": 30, **k}))


@pytest.mark.parametrize("moments", [{"mx_knm": 0.1}, {"mx_knm": -0.1}, {"my_knm": 0.1}, {"my_knm": -0.1}])
def test_poteau_avec_moment_jamais_verifie(moments):
    l = ligne("poteaux", **moments)
    assert l["statut"] == "a_revoir" and codes(l) == ["column_moment_ignored"]
    assert l["problemes"] == [r["texte"] for r in l["raisons"]]


def test_poteau_en_flexion_deviee_signale():
    l = ligne("poteaux", mx_knm=5, my_knm=-3)
    assert l["statut"] == "a_revoir" and codes(l) == ["column_moment_ignored", "column_biaxial"]


def test_poteau_sans_moment_reste_verifie():
    l = ligne("poteaux")
    assert l["statut"] == "verifie" and l["raisons"] == [] and l["problemes"] == []


def test_voile_avec_tranchant_jamais_verifie():
    for v in (1, -1):
        l = ligne("voiles", v_kn=v)
        assert l["statut"] == "a_revoir" and codes(l) == ["wall_shear_ignored"]
    assert ligne("voiles", v_kn=0)["statut"] == "verifie"


def test_poutre_moment_sur_appui_signale():
    l = ligne("poutres", m_appui_knm=-80)
    assert l["statut"] == "a_revoir" and codes(l) == ["support_moment_ignored"]
    assert "80" in l["problemes"][0]
    assert ligne("poutres", m_appui_knm=0)["statut"] == "verifie"


@pytest.mark.parametrize("famille", list(ELEMENTS))
def test_cas_non_lus_signales_sur_chaque_element(famille):
    l = ligne(famille, cas_non_lus=["SISMIQUE X", "VENT"])
    assert l["statut"] == "a_revoir" and codes(l) == ["combination_unread"]
    assert "SISMIQUE X" in l["problemes"][0] and "VENT" in l["problemes"][0]


@pytest.mark.parametrize("sigma, attendu", [(2.0, []), (2.001, ["check_failed"])])
def test_semelle_depassement_signale(sigma, attendu):
    res = {"poinconnement": {"ok": True}, "sigma_min_bar": 1.0, "sigma_max_bar": sigma, "sigma_sol_bar": 2.0}
    assert codes(statuts.statuer("semelles", {}, res)) == attendu


def test_semelle_soulevement_signale():
    res = {"poinconnement": {"ok": True}, "sigma_min_bar": -0.01, "sigma_max_bar": 1.0, "sigma_sol_bar": 2.0}
    assert codes(statuts.statuer("semelles", {}, res)) == ["uplift"]


def test_resultat_sans_statut_n_est_pas_verifie():
    assert statuts.est_verifie({}) is False
    r = {k: v for k, v in poteau().items() if k not in ("statut", "raisons", "problemes")}
    note = nc.construire({"poteaux": [{**r, "nom": "P9"}]}, {})
    assert "Réserves" in note and "P9" in note.split("Réserves")[1]


def test_meme_statut_partout():
    r = lot("poteaux", mx_knm=10)
    l = r["poteaux"][0]
    seul = poteau(mx_knm=10)
    assert (seul["statut"], seul["raisons"]) == (l["statut"], l["raisons"]) == (l["resultat"]["statut"], l["resultat"]["raisons"])
    assert "À reprendre" in nc.construire({"poteaux": [{**l["resultat"], "nom": "P"}]}, {})
    assert plans(r)[1]["elements_non_dessines"] == 1


def test_conclusion_note():
    phrase = "l&#x27;ensemble des éléments étudiés satisfait"
    for mx, attendu in ((0, True), (10, False)):
        texte = nc.construire({"poteaux": [{**poteau(mx_knm=mx), "nom": "P9"}]}, {}).replace("'", "&#x27;")
        assert (phrase in texte) is attendu


def test_note_donne_la_raison_de_chaque_reserve():
    note = nc.construire({"poteaux": [{**poteau(mx_knm=10), "nom": "P9"}]}, {})
    assert "ne tient pas compte du moment" in note.split("Réserves")[1]


def test_elements_a_revoir_nommes_dans_le_metre():
    m = metre(lot("poteaux", mx_knm=10))
    assert m["acier_total_kg"] == 0
    assert any("P (RDC)" in h for h in m["hypotheses"])


@pytest.mark.parametrize("famille, cle", [("poteaux", "mx_knm"), ("poteaux", "my_knm"),
                                          ("poutres", "vu_kn"), ("semelles", "mx_knm"),
                                          ("semelles", "my_knm"), ("voiles", "m_knm"), ("voiles", "v_kn")])
def test_valeur_vide_bloque_et_zero_non(famille, cle):
    l = ligne(famille, **{cle: None})
    assert l["statut"] == "incomplet" and l["raisons"] == [{"code": "missing_input", "texte": f"donnée manquante : {cle}"}]


# ───────────── plans : exclus du ferraillage, listés « NON EXÉCUTABLE » ─────────────

def test_poteau_devie_et_voile_tranchant_exclus_des_plans_et_listes():
    elements = {"poteaux": [{**ELEMENTS["poteaux"], "nom": "PA"},
                            {**ELEMENTS["poteaux"], "id": "2", "nom": "PB", "mx_knm": 12, "my_knm": -7}],
                "voiles": [{**ELEMENTS["voiles"], "nom": "VA", "v_kn": 0},
                           {**ELEMENTS["voiles"], "id": "2", "nom": "VB", "v_kn": -25}]}
    r = es.lot(es.LotInput(**elements, materiaux=MATERIAUX))
    types, _ = pf.grouper(r)
    dessines = [n for f in ("poteaux", "voiles") for g in types[f] for n in g["elements"]]
    assert not any("PB" in n or "VB" in n for n in dessines)
    assert any("PA" in n for n in dessines) and any("VA" in n for n in dessines)
    d = plans(r)[1]
    assert d["elements_non_dessines"] == 2
    lignes = tableau_non_executable(d)
    assert [l[0] for l in lignes] == ["Poteau PB (RDC)", "Voile VB (RDC)"]
    assert "Mx et My" in lignes[0][1] and "V" in lignes[1][1]
    assert all(l[2] == "NON EXÉCUTABLE" for l in lignes)


def tableau_non_executable(d):
    return [[l["element"], l["raison"], l["mention"]] for l in d["non_executables"]]


def test_table_non_executable_complete_dans_le_dxf():
    """Tous les éléments écartés sont écrits sur la planche, même quand il y en a beaucoup."""
    n = 130
    r = es.lot(es.LotInput(poteaux=[{**ELEMENTS["poteaux"], "id": str(i), "nom": f"PX{i:03d}", "mx_knm": 5} for i in range(n)],
                           materiaux=MATERIAUX))
    textes = "\n".join(e.dxf.text for e in plans(r)[0].modelspace().query("TEXT"))
    assert textes.count("NON EXÉCUTABLE") >= n
    assert all(f"PX{i:03d}" in textes for i in range(n))


def test_pas_de_table_quand_tout_est_verifie():
    d = plans(lot("poteaux"))[1]
    assert d["non_executables"] == []


# ───────────── lecture Robot ─────────────

def test_robot_cas_sismique_vent_non_lus():
    cas = [NS(Number=1, Name="G"), NS(Number=2, Name="Q"), NS(Number=7, Name="ELU"), NS(Number=8, Name="ELS"),
           NS(Number=9, Name="SISMIQUE X"), NS(Number=10, Name="VENT 1"), NS(Number=11, Name="ACC")]
    o = ro.extraire_ossature_com(faux_projet(cas))
    assert o["cas_non_lus"] == ["SISMIQUE X", "VENT 1", "ACC"]
    for f in ("poteaux", "poutres", "semelles"):
        assert all(el["cas_non_lus"] == o["cas_non_lus"] for el in o[f])
    assert any("SISMIQUE X" in m for m in o["remarques"])


def test_robot_sans_cas_non_lu():
    o = ro.extraire_ossature_com(faux_projet())
    assert o["cas_non_lus"] == [] and not any(p["cas_non_lus"] for p in o["poteaux"])


def test_robot_moment_sur_appui():
    p = faux_projet()
    lire = p.Structure.Results.Bars.Forces.Value

    def valeur(num, cas, pos):
        f = lire(num, cas, pos)
        if num == 3 and pos in (0.0, 1.0) and cas == 7:
            f.MY = -8e4
        return f
    assert ro.extraire_ossature_com(p)["poutres"][0]["m_appui_knm"] == 0.0
    p.Structure.Results.Bars.Forces.Value = valeur
    assert ro.extraire_ossature_com(p)["poutres"][0]["m_appui_knm"] == -80.0


def test_robot_moments_illisibles_restent_vides():
    p = faux_projet()

    def echec(num, cas, pos):
        raise RuntimeError("pas de résultat")
    p.Structure.Results.Bars.Forces.Value = echec
    o = ro.extraire_ossature_com(p)
    assert o["poteaux"][0]["mx_knm"] is None and o["poteaux"][0]["my_knm"] is None
    assert o["poutres"][0]["m_appui_knm"] is None
