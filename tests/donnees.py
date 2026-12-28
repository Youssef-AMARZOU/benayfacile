"""Données de projet explicites pour les tests : le moteur ne suppose plus aucun matériau."""
MATERIAUX = {"fc28_mpa": 25, "fe_mpa": 500, "sigma_sol_bar": 2.0, "enrobage_poteau_mm": 30, "enrobage_poutre_mm": 40,
             "enrobage_semelle_mm": 50, "fissuration": "prejudiciable"}


def sans_moment(o):
    """Exemple R+4 avec Mx = My = 0 (poteaux) et V = 0 (voiles). Cas de synthèse : le calcul n'arme pas encore un poteau
    pour le moment ni un voile pour l'effort tranchant, ces éléments sont donc « à revoir » et hors des plans
    (test_phase_a_statuts.py le vérifie). Sans ces efforts, les tests de dessin et de métré portent sur tout l'exemple."""
    for p in o["poteaux"]:
        p.update(mx_knm=0.0, my_knm=0.0)
    for v in o["voiles"]:
        v["v_kn"] = 0.0
    return o
