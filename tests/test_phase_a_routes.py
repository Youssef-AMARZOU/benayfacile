"""Phase A : les quatre routes sans appelant sont supprimées, avec leurs valeurs de démonstration."""
import pathlib
import sys

import pytest

RACINE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "services"))

import dxf_service  # noqa: E402
import engine_service  # noqa: E402
import robot_service  # noqa: E402


def chemins(service):
    return {r.path for r in service.app.routes}


@pytest.mark.parametrize("service, chemin", [
    (dxf_service, "/generate"), (engine_service, "/referentiels"),
    (engine_service, "/bars"), (robot_service, "/extract")])
def test_routes_supprimees(service, chemin):
    assert chemin not in chemins(service)


def test_aucune_semelle_de_demonstration_dans_dxf():
    source = (RACINE / "services" / "dxf_service.py").read_text(encoding="utf-8")
    assert "2.27" not in source and "13 HA14" not in source


def test_routes_utilisees_conservees():
    assert {"/lot", "/poteau", "/poutre", "/semelle", "/semelle_filante", "/voile", "/sismique"} <= chemins(engine_service)
    assert {"/model", "/ouvrir"} <= chemins(robot_service)
    assert any(c.startswith("/download") for c in chemins(dxf_service))
