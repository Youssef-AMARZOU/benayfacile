"""Statut d'un élément calculé : la seule source, relue telle quelle par la note, l'Excel, les plans, le métré et l'écran.

« verifie » veut dire que chaque effort connu de l'élément a été pris en compte et que chaque contrôle passe.
Un effort que le calcul ignore donne « a_revoir », même si tous les contrôles faits passent.
"""
from __future__ import annotations

from typing import List, TypedDict

VERIFIE, A_REVOIR = "verifie", "a_revoir"


class Raison(TypedDict):
    code: str
    texte: str


def _raison(code: str, texte: str) -> Raison:
    return {"code": code, "texte": texte}


def _sous(nom) -> str:
    return f" ({nom})" if nom else ""


def _tractions(e: dict) -> List[Raison]:
    c = min(e.get("combinaisons") or [], key=lambda c: c["n_kn"], default=None)
    return [_raison("uplift", f"soulèvement : N = {c['n_kn']:g} kN (traction){_sous(c['nom'])}")] if c and c["n_kn"] < 0 else []


def _poteau(e: dict, r: dict) -> List[Raison]:
    out = []
    if not r.get("applicable_b841", True):
        out.append(_raison("check_failed", "λ > 70 : méthode forfaitaire non applicable"))
    if (r.get("nu_rapport") or 0) > 1.0:
        out.append(_raison("check_failed", f"Nu/Nu,lim = {r['nu_rapport']} > 1"))
    if r.get("section_suffisante") is False:
        out.append(_raison("check_failed", f"As = {r['as_calculee_cm2']} cm² > 5 % B = {r['as_max_5pct_cm2']} cm² : "
                                           "section trop petite"))
    fc = r.get("flexion_composee") or {}
    taux = fc.get("taux_utilisation_moment")
    if fc.get("capacite_insuffisante"):
        out.append(_raison("check_failed", "section insuffisante en flexion composée (aucun moment repris sous Nu)"
                                           + _sous(fc.get("combinaison"))))
    elif isinstance(taux, (int, float)) and taux > 1.0:
        out.append(_raison("check_failed", f"taux d'utilisation en flexion composée = {taux} > 1"
                                           + _sous(fc.get("combinaison"))))
    efforts = [{**e, "nom": None}] + (e.get("combinaisons") or [])
    pire = max(efforts, key=lambda c: abs(c.get("mx_knm") or 0.0) + abs(c.get("my_knm") or 0.0))
    mx, my = pire.get("mx_knm") or 0.0, pire.get("my_knm") or 0.0
    if mx or my:
        out.append(_raison("column_moment_ignored", "le ferraillage ne tient pas compte du moment "
                                                    f"(Mx = {mx:g} kN·m, My = {my:g} kN·m)"))
    if any(c.get("mx_knm") and c.get("my_knm") for c in efforts):
        out.append(_raison("column_biaxial", "flexion déviée (Mx et My non nuls) : à justifier"))
    return out + _tractions(e)


def _poutre(e: dict, r: dict) -> List[Raison]:
    out = []
    if not (r.get("els") or {}).get("sigma_st_ok", True):
        out.append(_raison("check_failed", "σst ELS dépassée"))
    if not (r.get("effort_tranchant") or {}).get("tau_u_ok", True):
        out.append(_raison("check_failed", "τu > τu,lim"))
    if r.get("mode") != "simple":
        out.append(_raison("check_failed", "aciers comprimés nécessaires (μ > μlim)"))
    if e.get("m_appui_knm"):
        out.append(_raison("support_moment_ignored", f"moment sur appui de {e['m_appui_knm']:g} kN·m : "
                                                     "aciers supérieurs non calculés"))
    return out


def _semelle(e: dict, r: dict) -> List[Raison]:
    out = []
    if not r["poinconnement"]["ok"]:
        out.append(_raison("check_failed", "poinçonnement non vérifié"))
    if r["sigma_max_bar"] > r["sigma_sol_bar"]:
        out.append(_raison("check_failed", f"σmax = {r['sigma_max_bar']} bar > σsol = {r['sigma_sol_bar']} bar"))
    if r["sigma_min_bar"] < 0:
        out.append(_raison("uplift", "traction sous la semelle"))
    return out + _tractions(e)


def _voile(e: dict, r: dict) -> List[Raison]:
    out = []
    if not r.get("compression_ok", True):
        out.append(_raison("check_failed", "compression > 0,6 fc28"))
    if not r.get("tau_ok", True):
        out.append(_raison("check_failed", "τu > τu,lim"))
    if e.get("v_kn"):
        out.append(_raison("wall_shear_ignored", "les aciers horizontaux ne tiennent pas compte de l'effort tranchant "
                                                 f"(V = {e['v_kn']:g} kN)"))
    return out


_FAMILLES = {"poteaux": _poteau, "poutres": _poutre, "semelles": _semelle, "voiles": _voile}


def statuer(famille: str, entree: dict, res: dict) -> dict:
    """{"statut", "raisons"} d'un élément calculé, à partir de ses données et de son résultat."""
    raisons = _FAMILLES[famille](entree, res)
    raisons += [_raison("axis_unconfirmed", t) for t in entree.get("a_confirmer") or []]
    if entree.get("cas_non_lus"):
        raisons.append(_raison("combination_unread", "cas de charge non vérifiés : " + ", ".join(entree["cas_non_lus"])))
    return {"statut": A_REVOIR if raisons else VERIFIE, "raisons": raisons}


def avec_statut(famille: str, entree: dict, res: dict) -> dict:
    """Le résultat complété de son statut, de ses raisons et de leurs textes (`problemes`)."""
    s = statuer(famille, entree, res)
    return {**res, **s, "problemes": [r["texte"] for r in s["raisons"]]}


def est_verifie(element: dict) -> bool:
    """Un résultat sans statut n'est pas vérifié."""
    return element.get("statut") == VERIFIE
