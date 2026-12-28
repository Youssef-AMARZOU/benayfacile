"""Service DXF — dossier de plans de ferraillage (ezdxf), dessiné par plans_ferraillage.py.

Port : 8003
"""
from __future__ import annotations
import datetime
import pathlib
import json
from typing import List, Optional

import re

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

import ezdxf

from common import DonneeManquante
from plans_ferraillage import dessiner_plans

HERE = pathlib.Path(__file__).resolve().parent
# BNAY_DATA : dossier de données inscriptible (fixé par le lanceur .exe)
DATA = pathlib.Path(__import__("os").environ.get("BNAY_DATA", str(HERE.parent)))
REFS = DATA / "referentiels"
OUT = DATA / "output"
OUT.mkdir(exist_ok=True)

app = FastAPI(title="Bénayfacile — Service DXF", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(DonneeManquante)
async def donnee_manquante(request, exc):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


def lire_bureau(inp_bureau: Optional[dict]) -> dict:
    if inp_bureau:
        return inp_bureau
    try:
        return json.loads((REFS / "bureau.json").read_text(encoding="utf-8"))
    except Exception:
        return {"nom": "Bureau d'études", "rc": "", "ice": "", "patente": "", "adresse": "", "telephone": "", "ingenieur": ""}


@app.get("/health")
def health():
    return {"service": "dxf", "status": "ok", "ezdxf": ezdxf.__version__}


class PlansInput(BaseModel):
    projet: str = "Projet"
    client: str = ""
    site: str = ""
    indice: str = "A"
    architecte: str = ""
    controle: str = ""                 # bureau de contrôle
    lot: dict                          # réponse de POST /lot (moteur)
    trame_x_m: List[float] = []
    trame_y_m: List[float] = []
    dalles: List[dict] = []            # panneaux lus dans Robot (géométrie en plan), pour les plans de coffrage
    regroupement: str = "type"         # « type » : un détail par type (dossier d'exécution) ; « element » : un par élément
    bureau: Optional[dict] = None


def _slug(texte: str) -> str:
    t = re.sub(r"[^A-Za-z0-9]+", "_", texte.encode("ascii", "ignore").decode()).strip("_")
    return (t or "Projet")[:40]


@app.post("/plans")
def plans(inp: PlansInput):
    """Dossier de plans de ferraillage de tout le modèle (un DXF, plusieurs planches A1)."""
    projet = {"projet": inp.projet, "client": inp.client, "site": inp.site, "indice": inp.indice,
              "architecte": inp.architecte, "controle": inp.controle}
    doc, resume = dessiner_plans(inp.lot, projet, lire_bureau(inp.bureau), inp.trame_x_m, inp.trame_y_m, inp.dalles,
                                 par_element=inp.regroupement == "element")
    now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    chemin = OUT / f"Plans_Ferraillage_{_slug(inp.projet)}_{now}.dxf"
    doc.saveas(chemin)
    return {"fichier": chemin.name, "octets": chemin.stat().st_size, "dossier": str(OUT), **resume}


@app.get("/download/{nom}")
def download(nom: str):
    # un simple nom de fichier .dxf du dossier output : pas de chemin (« ..\ » sous Windows)
    if nom != pathlib.Path(nom).name or not nom.lower().endswith(".dxf"):
        raise HTTPException(400, "nom de fichier invalide")
    chemin = OUT / nom
    if not chemin.is_file():
        raise HTTPException(404, "fichier introuvable")
    return FileResponse(chemin, media_type="application/dxf", filename=nom)

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8003)
