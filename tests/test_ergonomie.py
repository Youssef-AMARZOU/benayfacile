"""Ergonomie de l'interface (gateway/static), vérifiée dans la vraie application.

Partie statique : toujours exécutée (CI comprise).
Partie navigateur : services réels sur des ports libres, données dans un dossier temporaire, page pilotée
par Playwright dans Edge ou Chrome déjà installé ; ignorée si Playwright ou le navigateur manque.
"""
import collections
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
STATIQUE = RACINE / "gateway" / "static"
APP = (STATIQUE / "app.js").read_text(encoding="utf-8")
CSS = (STATIQUE / "style.css").read_text(encoding="utf-8")


# ------------------------------------------------------------------ statique
def test_identifiants_uniques_dans_le_code():
    """Deux écrans avec le même id : $('…') trouve le premier, et le bouton du second ne fait rien."""
    ids = re.findall(r"\b(?:field|select)\('([\w-]+)'", APP) + re.findall(r'\bid="([\w-]+)"', APP)
    doubles = [i for i, n in collections.Counter(ids).items() if n > 1]
    # apercu-* : une seule création ; s-… : semelles isolées / filantes passent par un préfixe calculé
    assert doubles == []


def test_chaque_aide_correspond_a_un_champ():
    guide = (STATIQUE / "guide.js").read_text(encoding="utf-8")
    cles = re.findall(r"^\s+'([a-z]+-[\w-]+)':", guide, flags=re.M)
    assert cles
    prefixes_calcules = ("si-", "sf-")
    orphelines = [c for c in cles if not c.startswith(prefixes_calcules) and f"'{c}'" not in APP and f'"{c}"' not in APP]
    assert orphelines == []


def test_fleche_des_listes_suit_le_theme():
    regle = re.search(r"\.field select \{([^}]*)\}", CSS).group(1)
    assert "%23" not in regle and "var(--" in regle


def test_focus_des_champs_visible_en_contraste_eleve():
    """Windows « contraste élevé » supprime les box-shadow : il faut un contour, même transparent."""
    regle = re.search(r"\.field input:focus[^{]*\{([^}]*)\}", CSS).group(1)
    assert "outline: none" not in regle and re.search(r"outline: 2px solid transparent", regle)


# ---------------------------------------------------------------- navigateur
def _port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def serveur(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    data = tmp_path_factory.mktemp("donnees")
    (data / "referentiels").mkdir()
    for f in ("bael.json", "rps.json"):
        shutil.copy(RACINE / "referentiels" / f, data / "referentiels" / f)
    (data / "referentiels" / "bureau.json").write_text(json.dumps({"nom": "Bureau Essai", "adresse": "1 rue Test"}), encoding="utf-8")
    services = [("services", "robot_service", "ROBOT"), ("services", "engine_service", "ENGINE"),
                ("services", "dxf_service", "DXF"), ("services", "report_service", "REPORT"), ("gateway", "app", None)]
    env = {**os.environ, "BNAY_DATA": str(data), "PYTHONIOENCODING": "utf-8"}
    ports = [_port() for _ in services]
    for (_, _, cle), p in zip(services, ports):
        if cle:
            env[f"BNAY_URL_{cle}"] = f"http://127.0.0.1:{p}"
    procs = [subprocess.Popen([sys.executable, "-m", "uvicorn", f"{m}:app", "--host", "127.0.0.1", "--port", str(p), "--log-level", "error"],
                              cwd=RACINE / d, env=env) for (d, m, _), p in zip(services, ports)]
    url = f"http://127.0.0.1:{ports[-1]}/"
    try:
        for _ in range(150):
            try:
                h = json.load(urllib.request.urlopen(url + "health", timeout=10))
                if all(v == "ok" for v in h["services"].values()):
                    break
            except OSError:
                pass
            time.sleep(0.2)
        else:
            pytest.fail("services non démarrés")
        yield url, data
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            p.wait(10)


@pytest.fixture(scope="module")
def navigateur(serveur):
    from playwright.sync_api import Error, sync_playwright
    with sync_playwright() as pw:
        for canal in ("msedge", "chrome"):
            try:
                b = pw.chromium.launch(channel=canal)
                break
            except Error:
                continue
        else:
            pytest.skip("ni Edge ni Chrome sur ce poste")
        yield b
        b.close()


@pytest.fixture
def ouvrir(serveur, navigateur):
    contextes = []

    def _ouvrir(largeur=1280, hauteur=900, langue="fr", ancre="", style="maroc", theme="clair"):
        c = navigateur.new_context(viewport={"width": largeur, "height": hauteur}, reduced_motion="reduce")
        contextes.append(c)
        prefs = {"style": style, "theme": theme, "taille": "1", "niveau": "guide", "langue": langue, "v": 2}
        c.add_init_script(f"localStorage.setItem('benayfacile.prefs', {json.dumps(json.dumps(prefs))})")
        p = c.new_page()
        p.set_default_timeout(4000)
        p.goto(serveur[0] + ancre)
        p.wait_for_selector(".tab.active")
        return p
    yield _ouvrir
    for c in contextes:
        c.close()


def aller(p, module):
    p.click(f'nav [data-tab="{module}"]')


def remplir(p, valeurs):
    for sel, v in valeurs.items():
        p.fill(sel, str(v))


def poteau(p):
    aller(p, "poteau")
    remplir(p, {"#p-a": 30, "#p-b": 30, "#p-lf": 3, "#p-nu": 950, "#p-mx": 0, "#p-my": 0})
    p.click("#p-calc")
    p.wait_for_selector("#p-res .guide-verdict")


def exemple(p, calcul=True, synthese=False):
    p.click("#rb-demo")
    p.wait_for_selector("#rb-calc:not([disabled])")
    if calcul:
        p.click("#rb-calc")
        p.wait_for_selector("#rb-res table.lot")
    if synthese:
        p.click("#rb-add")
        aller(p, "synthese")


def test_identifiants_uniques_dans_la_page(ouvrir):
    p = ouvrir()
    exemple(p)
    assert p.evaluate("""() => { const n = {}; document.querySelectorAll('[id]').forEach(e => n[e.id] = (n[e.id] || 0) + 1);
        return Object.keys(n).filter(k => n[k] > 1); }""") == []


def test_plancher_se_calcule(ouvrir):
    p = ouvrir()
    aller(p, "plancher")
    champs = p.locator("#tab-plancher input")
    for i, v in enumerate(["PL1", "R+1", "4,00 ; 4,00 ; 3,60", 16, 4, 12, 60, 2.8, 2.2, 1.5, 25]):
        champs.nth(i).fill(str(v))
    p.click("#tab-plancher .btn.gold")
    p.wait_for_selector("#tab-plancher .result .guide-verdict", timeout=8000)
    p.click("#tab-plancher .btn.ghost")
    assert p.evaluate("state.planchers.length") == 1


def test_poteau_ne_touche_que_son_ecran(ouvrir):
    p = ouvrir()
    poteau(p)
    assert p.locator("#tab-plancher .erreur-champ").count() == 0
    assert p.locator("#tab-poteau .erreur-champ").count() == 0


def test_bureau_garde_son_nom_et_confirme_sur_place(ouvrir, serveur):
    p = ouvrir()
    aller(p, "bureau")
    assert p.locator("#tab-bureau input").first.input_value() == "Bureau Essai"
    p.locator("#tab-bureau input").first.fill("Bureau Essai 2")
    p.click("#b-save")
    p.wait_for_selector("#tab-bureau .result p.ok", timeout=5000)
    assert json.loads((serveur[1] / "referentiels" / "bureau.json").read_text(encoding="utf-8"))["nom"] == "Bureau Essai 2"


def test_synthese_actions_accessibles_sans_defiler_la_liste(ouvrir):
    p = ouvrir()
    exemple(p, synthese=True)
    assert p.evaluate("document.querySelector('#sy-note').getBoundingClientRect().bottom") < 1000
    groupes = p.locator("#synthesis-items details")
    assert groupes.count() == 4
    assert "45" in groupes.first.locator("summary").inner_text()
    assert groupes.first.get_attribute("open") is None


def test_synthese_retrait_nomme_et_annulable(ouvrir):
    p = ouvrir()
    exemple(p, synthese=True)
    groupe = p.locator("#synthesis-items details").first
    groupe.locator("summary").click()
    b = groupe.locator("button").first
    assert re.match(r"Retirer P A1", b.get_attribute("aria-label"))
    avant = p.evaluate("state.poteaux.map(x => x.nom + x.niveau)")
    b.click()
    assert p.evaluate("state.poteaux.length") == 44
    assert p.locator("#synthesis-items details").first.get_attribute("open") is not None   # le groupe reste ouvert
    assert p.evaluate("document.activeElement.closest('#synthesis-items') !== null")        # le focus aussi
    p.click(".toast button")
    assert p.evaluate("state.poteaux.map(x => x.nom + x.niveau)") == avant


@pytest.mark.parametrize("style", ["maroc", "stade", "plan"])
@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_focus_visible_sur_le_module_actif(ouvrir, style, theme):
    p = ouvrir(style=style, theme=theme)
    p.keyboard.press("Alt+2")
    r = p.evaluate("""() => { const s = getComputedStyle(document.activeElement), t = document.createElement('i');
        t.style.color = 'var(--action)'; document.activeElement.parentElement.append(t);
        return [document.activeElement.dataset.tab, s.outlineWidth, s.outlineColor === getComputedStyle(t).color]; }""")
    assert r == ["poteau", "2px", True]


def test_apercu_de_la_note_est_un_vrai_dialogue(ouvrir):
    p = ouvrir()
    poteau(p)
    p.click("#p-add")
    aller(p, "synthese")
    p.focus("#sy-note")
    p.keyboard.press("Enter")
    p.wait_for_selector("#apercu-note", state="visible")
    d = p.locator("#apercu-note")
    assert d.evaluate("e => e.tagName === 'DIALOG' ? e.matches(':modal') : e.getAttribute('aria-modal') === 'true'")
    assert d.evaluate("e => !!(e.getAttribute('aria-label') || e.getAttribute('aria-labelledby'))")
    assert d.evaluate("e => e.contains(document.activeElement)")
    p.keyboard.press("Escape")
    p.wait_for_selector("#apercu-note", state="hidden")
    assert p.evaluate("document.activeElement.id") == "sy-note"
    # Échap doit fermer aussi quand on lit la note (focus dans le cadre)
    p.keyboard.press("Enter")
    p.wait_for_selector("#apercu-note", state="visible")
    p.frame_locator("#apercu-cadre").locator("body").click()
    p.keyboard.press("Escape")
    p.wait_for_selector("#apercu-note", state="hidden", timeout=3000)


def test_note_en_erreur_n_est_pas_affichee_comme_une_note(ouvrir):
    p = ouvrir()
    p.route("**/api/report/note", lambda r: r.fulfill(status=500, body='{"detail": "panne de test"}', content_type="application/json"))
    aller(p, "synthese")
    p.click("#sy-note")
    p.wait_for_selector("#sy-log .warn[role=alert]", timeout=5000)
    assert "panne de test" in p.inner_text("#sy-log")
    assert p.locator("#apercu-note:visible").count() == 0


def test_un_seul_calcul_a_la_fois(ouvrir):
    p = ouvrir()
    exemple(p, calcul=False)
    vus = []
    p.on("request", lambda r: vus.append(r.url) if r.url.endswith("/api/engine/lot") else None)
    p.evaluate("() => { const b = document.querySelector('#rb-calc'); b.click(); b.click(); b.click(); }")
    assert p.get_attribute("#rb-calc", "aria-busy") == "true"
    p.wait_for_selector("#rb-res table.lot")
    p.wait_for_timeout(300)
    assert len(vus) == 1
    assert p.get_attribute("#rb-calc", "aria-busy") is None


def test_bilan_a_cote_du_bouton_de_calcul(ouvrir):
    p = ouvrir()
    exemple(p)
    t = p.inner_text("#rb-bilan")
    assert "124" in t
    haut = p.evaluate("[document.querySelector('#rb-bilan'), document.querySelector('#rb-calc')].map(e => e.getBoundingClientRect().top)")
    assert 0 < haut[0] - haut[1] < 260
    p.click("#rb-bilan a")
    assert p.evaluate("document.querySelector('#rb-res').getBoundingClientRect().top") < 900


def test_resultat_perime_signale(ouvrir):
    """Une donnée modifiée après le calcul : le verdict affiché ne correspond plus aux données."""
    p = ouvrir()
    poteau(p)
    assert p.locator("#tab-poteau .perime").count() == 0
    p.fill("#p-nu", "5000")
    assert p.locator("#tab-poteau .perime").is_visible()
    assert p.is_disabled("#p-add")
    p.click("#p-calc")
    p.wait_for_function("!document.querySelector('#tab-poteau .perime') && document.querySelector('#p-res .guide-verdict')")
    assert p.is_enabled("#p-add")


def test_resultat_perime_signale_pour_tout_le_modele(ouvrir):
    p = ouvrir()
    exemple(p)
    p.fill("#rb-sol", "1.2")
    assert p.locator("#tab-projet .perime").first.is_visible()


def test_aide_du_champ_conservee_apres_une_erreur(ouvrir):
    p = ouvrir()
    aller(p, "poteau")
    p.click("#p-calc")
    assert p.get_attribute("#p-a", "aria-describedby").split() == ["p-a-aide", "p-a-erreur"]
    p.fill("#p-a", "30")
    assert p.get_attribute("#p-a", "aria-describedby") == "p-a-aide"
    assert p.get_attribute("#p-a", "aria-invalid") is None


def test_familles_etat_annonce_et_focus_garde(ouvrir):
    p = ouvrir()
    exemple(p)
    p.focus('#rb-res [data-famille="poutres"]')
    p.keyboard.press("Enter")
    assert p.evaluate("[document.activeElement.dataset.famille, document.activeElement.getAttribute('aria-pressed')]") == ["poutres", "true"]
    p.focus("#rb-filtre")
    p.keyboard.press("Space")
    assert p.evaluate("[document.activeElement.id, document.activeElement.checked]") == ["rb-filtre", True]


def test_tableau_defilant_au_clavier(ouvrir):
    p = ouvrir()
    exemple(p)
    assert p.evaluate("""() => { const t = document.querySelector('#rb-res .table-defile');
        return [t.tabIndex, t.getAttribute('role'), !!t.getAttribute('aria-label')]; }""") == [0, "region", True]


def test_fondations_ne_se_referment_pas_a_chaque_modification(ouvrir):
    p = ouvrir()
    exemple(p, calcul=False)
    p.click("#rb-fond details summary")
    p.fill("#fd-h", "15")
    p.click("#fd-ajouter")
    assert p.locator("#rb-fond details").first.get_attribute("open") is not None
    p.focus('#rb-fond select[data-k="appui"]')
    p.select_option('#rb-fond select[data-k="appui"]', "terre_plein")
    assert p.evaluate("document.activeElement.dataset.k") == "appui"


def test_fondations_erreur_garde_les_files_choisies(ouvrir):
    p = ouvrir()
    exemple(p, calcul=False)
    p.select_option("#fd-x2", index=2)
    p.click("#fd-ajouter")                                   # épaisseur manquante
    assert p.locator("#rb-fond [role=alert]").is_visible()
    assert p.input_value("#fd-x2") == "2"


def test_adresse_et_titre_suivent_le_module(ouvrir):
    p = ouvrir()
    aller(p, "poteau")
    assert p.url.endswith("#poteau") and p.title().startswith("Poteau")
    aller(p, "voile")
    p.go_back()
    assert p.evaluate("document.querySelector('.tab.active').id") == "tab-poteau"
    p.reload()
    p.wait_for_selector(".tab.active")
    assert p.evaluate("document.querySelector('.tab.active').id") == "tab-poteau"


def test_lien_aller_au_contenu(ouvrir):
    p = ouvrir(ancre="#poteau")
    p.focus(".aller-contenu")
    p.keyboard.press("Enter")
    assert p.evaluate("[document.activeElement.id, document.querySelector('.tab.active').id]") == ["main", "tab-poteau"]


def test_avertit_avant_de_perdre_les_elements(ouvrir):
    p = ouvrir()
    dialogues = []
    p.on("dialog", lambda d: (dialogues.append(d.type), d.accept()))
    p.reload()
    p.wait_for_selector(".tab.active")
    assert dialogues == []                                    # rien à perdre : pas de question
    poteau(p)
    p.click("#p-add")
    p.reload()
    assert dialogues == ["beforeunload"]


def test_annonce_courte_pour_lecteur_d_ecran(ouvrir):
    p = ouvrir()
    assert p.locator(".result[aria-live]").count() == 0
    poteau(p)
    p.wait_for_function("document.querySelector('#annonce').textContent.includes('Vérifié')")
    aller(p, "projet")
    exemple(p)
    p.wait_for_function("/124/.test(document.querySelector('#annonce').textContent)")
    assert len(p.text_content("#annonce")) < 200


def test_exemple_remplace_toute_l_identite_du_projet(ouvrir):
    """Le nom d'un intervenant réel ne doit pas rester sur la page de garde de l'exemple."""
    p = ouvrir()
    aller(p, "synthese")
    p.fill("#sy-architecte", "Cabinet réel")
    p.click("#sy-loaddemo")
    p.wait_for_selector("#sy-log p.ok")
    assert p.input_value("#sy-architecte") == ""
    assert p.evaluate("[state.project.architecte, state.project.phase, document.querySelector('#sy-phase').value]") == ["", "Exécution", "Exécution"]


def test_ecran_etroit_montre_le_module_choisi(ouvrir):
    p = ouvrir(largeur=735, hauteur=900)
    aller(p, "poteau")
    assert p.evaluate("document.querySelector('#tab-poteau h1').getBoundingClientRect().top") < 300


@pytest.mark.parametrize("largeur", [1280, 900, 375])
def test_cibles_noms_et_debordement(ouvrir, largeur):
    p = ouvrir(largeur=largeur)
    exemple(p)
    p.click("#rb-add")
    p.evaluate("document.querySelectorAll('#rb-fond details').forEach(d => d.open = true)")
    for m in p.evaluate("MODULES.map(m => m.id)"):
        aller(p, m)
        r = p.evaluate("""() => { const petits = [], sansNom = [];
          document.querySelectorAll('.tab.active :is(a[href],button,input,select,textarea,summary)').forEach(e => {
            if (!e.checkVisibility() || e.type === 'file') return;
            const b = (e.closest('label') || e).getBoundingClientRect();
            if (!(e.tagName === 'A' && getComputedStyle(e).display === 'inline') && (b.width < 24 || b.height < 24)) petits.push([e.id || e.textContent.trim().slice(0, 25), b.width, b.height]);
            const nom = e.getAttribute('aria-label') || [...(e.labels || [])].map(l => l.textContent.trim()).join('') || (e.matches('input,select,textarea') ? '' : e.textContent.trim());
            if (!nom || nom === '✕') sansNom.push(e.id || e.outerHTML.slice(0, 80)); });
          const d = document.documentElement; return { petits, sansNom, debord: d.scrollWidth - d.clientWidth }; }""")
        assert r == {"petits": [], "sansNom": [], "debord": 0}, m


def test_aucune_ressource_manquante(ouvrir, serveur):
    p = ouvrir()
    assert p.locator('link[rel="icon"]').count() == 1
    href = p.evaluate("document.querySelector('link[rel=icon]').href")
    assert href.startswith("data:") or urllib.request.urlopen(href).status == 200


def test_textes_nouveaux_traduits(ouvrir):
    p = ouvrir(langue="en")
    aller(p, "projet")
    exemple(p)
    p.fill("#rb-sol", "1.5")
    textes = p.inner_text("#rb-bilan") + p.locator("#tab-projet .perime").first.inner_text()
    p.click("#rb-calc")                                    # un résultat périmé ne s'envoie pas
    p.click("#rb-add")
    aller(p, "synthese")
    p.locator("#synthesis-items summary").first.click()
    textes += p.inner_text("#synthesis-items summary >> nth=0") + p.get_attribute("#synthesis-items li button >> nth=0", "aria-label")
    p.locator("#synthesis-items details button").first.click()
    textes += p.inner_text(".toast >> nth=-1") + p.inner_text(".actions-col") + p.title()
    assert not re.search(r"[éèêà]|Retir|Annuler|Voir|Donn|Poteaux|Synth|lancez|Enregistr", textes.replace("Bénayfacile", "")), textes


def _modele_reel(p, nom):
    """Fait répondre le service comme si Robot était présent, avec l'ossature de l'exemple."""
    def repondre(route):
        r = route.fetch(url=route.request.url + "?demo=true")
        corps = r.json()
        corps.update(mode="robot", nom=nom)
        route.fulfill(status=200, content_type="application/json", body=json.dumps(corps))
    p.unroute_all()
    p.route(re.compile(r"/api/robot/model$"), repondre)


def _titre_du_projet(p, attendu):
    p.wait_for_function("n => state.project.projet === n", arg=attendu)


def test_modele_reel_apres_l_exemple_ne_garde_pas_son_identite(ouvrir):
    """Sans cela, la page de garde d'un vrai projet porterait « Exemple — immeuble R+4 »."""
    p = ouvrir()
    aller(p, "synthese")
    p.fill("#sy-architecte", "Cabinet réel")
    aller(p, "projet")
    exemple(p, calcul=False)
    assert p.evaluate("state.project.architecte") == ""
    _modele_reel(p, "Villa.rtd")
    p.click("#rb-lire")
    _titre_du_projet(p, "Villa")
    assert p.evaluate("[state.project.client, state.project.site, state.project.architecte]") == ["", "", "Cabinet réel"]
    _modele_reel(p, "Riad.rtd")          # le nom repris d'un fichier suit le fichier suivant
    p.click("#rb-lire")
    _titre_du_projet(p, "Riad")
    aller(p, "synthese")
    p.fill("#sy-projet", "Nom choisi")   # un nom saisi n'est jamais remplacé
    aller(p, "projet")
    _modele_reel(p, "Villa.rtd")
    p.click("#rb-lire")
    p.wait_for_function("state.robot.nom === 'Villa.rtd'")
    assert p.evaluate("state.project.projet") == "Nom choisi"


def test_envoi_du_modele_annulable_s_il_remplace_un_calcul(ouvrir):
    p = ouvrir()
    poteau(p)
    p.click("#p-add")
    aller(p, "projet")
    exemple(p)
    p.click("#rb-add")
    assert p.evaluate("state.poteaux.length") == 45
    p.click(".toast button")
    assert p.evaluate("[state.poteaux.length, state.poteaux[0].nu_kn, state.poutres.length, !!state.lot]") == [1, 950, 0, False]


def test_exemple_de_la_synthese_annulable(ouvrir):
    p = ouvrir()
    poteau(p)
    p.click("#p-add")
    aller(p, "synthese")
    p.fill("#sy-projet", "Résidence réelle")
    p.click("#sy-loaddemo")
    p.wait_for_selector("#sy-log p.ok")
    assert p.evaluate("state.voiles.length") == 1
    p.click(".toast button")
    assert p.evaluate("[state.poteaux[0].nu_kn, state.voiles.length, state.sismique]") == [950, 0, None]
    assert p.input_value("#sy-projet") == "Résidence réelle"


def test_exemple_en_echec_ne_detruit_rien(ouvrir):
    p = ouvrir()
    poteau(p)
    p.click("#p-add")
    aller(p, "synthese")
    p.fill("#sy-projet", "Résidence réelle")
    p.route("**/api/engine/voile", lambda r: r.fulfill(status=500, body="x"))
    p.click("#sy-loaddemo")
    p.wait_for_selector("#sy-log .warn")
    assert p.evaluate("[state.poteaux.length, state.poteaux[0].nu_kn, state.project.projet]") == [1, 950, "Résidence réelle"]


def test_dalles_ajoutees_noms_uniques_et_retrait_annulable(ouvrir):
    p = ouvrir()
    exemple(p, calcul=False)
    p.fill("#fd-h", "15")
    for _ in range(3):
        p.click("#fd-ajouter")
    noms = "state.robot.ossature.dalles.filter(d => d.source === 'saisie').map(d => d.nom)"
    assert p.evaluate(noms) == ["DF M1", "DF M2", "DF M3"]
    p.click('button[aria-label="Supprimer DF M2"]')
    p.click("#fd-ajouter")
    assert p.evaluate(noms) == ["DF M1", "DF M3", "DF M4"]
    p.click('button[aria-label="Supprimer DF M3"]')
    p.click(".toast button")
    assert p.evaluate(noms) == ["DF M1", "DF M3", "DF M4"]


# ───────── anglais : aucun texte français ne reste à l'écran ─────────

FRANCAIS = re.compile(r"[éèêàçùîôû]|\b(de|du|des|la|le|les|une?|et|sur|pour|au|aux|en|ou|dalles?|poutres?|poteaux?|voiles?|semelles?"
                      r"|niveaux?|appuis?|armatures?|barres?|chapeaux|rive|hauteur|longueur|section|calcul|plancher|poutrelles?|autres?"
                      r"|dessus|tous|treillis|sens|aciers?|cadres)\b", re.I)
# noms propres, repères et saisies : dans la langue de l'utilisateur
TOLERE = re.compile(r"Bénayfacile|Français|Résidence Al Amal|Caquot|RDC|[Ss]ection")
TEXTES = """(sel) => { const o = [], r = document.querySelector(sel);
  const w = document.createTreeWalker(r, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) if (!w.currentNode.parentElement.closest('script, style, pre, code, [translate="no"]')) o.push(w.currentNode.nodeValue.trim());
  for (const e of r.querySelectorAll('*')) if (!e.closest('[translate="no"]')) for (const a of ['title', 'aria-label', 'placeholder']) if (e.hasAttribute(a)) o.push(e.getAttribute(a));
  return o.filter(Boolean); }"""


def _reste_du_francais(p, sel):
    return [t for t in dict.fromkeys(p.evaluate(TEXTES, sel)) if FRANCAIS.search(TOLERE.sub("", t))]


def test_anglais_fondations_et_vue_3d(ouvrir):
    p = ouvrir(langue="en")
    exemple(p, calcul=False)
    p.click("#fd-ajouter")                                 # refus : épaisseur absente
    p.wait_for_selector("#fd-message")
    reste = _reste_du_francais(p, "#tab-projet")
    p.fill("#fd-h", "15")
    p.click("#fd-ajouter")
    p.select_option("[data-k=armature]", value="treillis")
    reste += _reste_du_francais(p, "#tab-projet")
    p.click("[data-suppr]")
    p.click("#rb-calc")
    p.wait_for_selector("#rb-res table.lot")
    reste += _reste_du_francais(p, "#tab-projet") + _reste_du_francais(p, "#toasts")
    assert reste == []


@pytest.mark.parametrize("portees, hourdis, type_", [("4,00 ; 4,00 ; 3,60", 16, "coulee_en_place"), ("4", 25, "prefabriquee"),
                                                    ("6 ; 3", 12, "coulee_en_place")])
def test_anglais_plancher(ouvrir, portees, hourdis, type_):
    p = ouvrir(langue="en")
    aller(p, "plancher")
    remplir(p, {"#pl-trav": portees, "#pl-hourdis": hourdis, "#pl-h0": 4, "#pl-b0": 12, "#pl-ent": 60, "#pl-gp": 2.8, "#pl-g": 2.2, "#pl-q": 1.5})
    p.select_option("#pl-type", value=type_)
    p.click("#pl-calc")
    p.wait_for_selector("#pl-res table")
    assert _reste_du_francais(p, "#tab-plancher") == []
    # nombres seuls des tableaux : point décimal en anglais, comme dans les phrases
    assert p.evaluate("[...document.querySelectorAll('#pl-res td')].map(c => c.textContent.trim()).filter(t => /\\d,\\d/.test(t))") == []


@pytest.mark.parametrize("lx, ly, h, porte, hb", [(4, 5, 16, 1.5, 18), (6, 20, 9, 2.8, 10)])
def test_anglais_dalle_et_balcon(ouvrir, lx, ly, h, porte, hb):
    p = ouvrir(langue="en")
    aller(p, "dalle")
    remplir(p, {"#d-lx": lx, "#d-ly": ly, "#d-h": h, "#d-g": 1.5, "#d-q": 1.5,
                "#ba-l": porte, "#ba-h": hb, "#ba-g": 1.5, "#ba-q": 3.5, "#ba-p": 1, "#ba-hh": 0.6})
    p.click("#d-calc")
    p.wait_for_selector("#d-res .kv")
    p.click("#ba-calc")
    p.wait_for_selector("#ba-res .kv")
    assert _reste_du_francais(p, "#tab-dalle") == []


def test_anglais_synthese_note_et_exemple(ouvrir):
    p = ouvrir(langue="en")
    exemple(p, synthese=True)
    p.evaluate("document.querySelectorAll('#synthesis-items details').forEach(d => d.open = true)")
    assert _reste_du_francais(p, "#tab-synthese") == []


def test_anglais_messages_du_moteur_et_articles(ouvrir):
    """Messages rares du moteur, et numéros d'article laissés tels quels (B.6.5,2 n'est pas un nombre décimal)."""
    p = ouvrir(langue="en")
    messages = [
        "x_travee : aucune nappe HA à Ø ≤ h/10 et e ≤ espacement maximal ne suffit ; augmentez l'épaisseur.",
        "appuis : σbc > 0,6 fc28 à l'ELS ; augmentez l'épaisseur.",
        "y_travee : μ > μlim, aciers comprimés nécessaires ; augmentez l'épaisseur.",
        "τu > 0,05 fc28 : armatures d'effort tranchant nécessaires ou épaisseur à augmenter (A.5.2,2).",
        "Flèche : condition de dispense non satisfaite (B.7.5 : h/lx ≥ Mtx/(20 M0x), Ax/(b d) ≤ 2/fe) ; calculez la flèche (B.6.5,2) ou augmentez l'épaisseur.",
        "Aucune nappe supérieure HA à Ø ≤ h/10 et e ≤ espacement maximal ne suffit : augmentez l'épaisseur.",
        "μ > μlim : augmentez l'épaisseur du balcon.", "σbc > 0,6 fc28 à l'ELS : augmentez l'épaisseur.",
        "Travée 2 : aucun lit de 1 à 3 HA ≤ 16 ne loge dans la nervure ; augmentez b0 ou la hauteur.",
        "Travée 1 : μ > μlim ; augmentez la hauteur du plancher.", "Travée 1 : σbc > 0,6 fc28 à l'ELS ; augmentez la hauteur.",
        "Travée 1 : σst > σst,lim à l'ELS ; augmentez la section d'acier.",
        "Travée 1 : τu = 1.30 MPa > 1.17 MPa ; augmentez b0 ou la hauteur.", "Appui 1 : chapeaux à revoir.",
        "Entraxe > 80 cm : hors du domaine de B.6.8,423 ; la dalle de compression doit être calculée.",
        "Dalle de compression h0 = 3 cm < 4 cm.",
        "Fûts modélisés entre les semelles et le plancher bas (z = +1,20 m) : poutres du plancher bas (z = 1.20 m) nommées longrines dans Robot.",
        "Fûts modélisés entre les semelles et le plancher bas (z = +1,20 m) : hauteur 1.20 m sous le plancher bas, au plus la moitié de l'étage le plus bas (3.00 m), sans voile.",
        "3 poutre(s) · 4 longrine(s) · 1 chaînage(s) — catégories déduites du nom de section dans Robot ou de la position (une longrine relie deux semelles ; un chaînage ne porte pas de dalle). Corrigez-les si besoin : elles décident du repère (L, Ch, Pt) et du dessin.",
        "relie deux semelles au niveau des fondations", "porte un panneau de dalle du plancher bas",
        "aucun panneau de dalle modélisé à ce niveau : poutre par défaut", "porte un panneau de dalle",
        "ne porte aucun des panneaux de dalle modélisés à ce niveau",
        "4 × 5 m, h 16 cm — travée x HA10 e=15", "16+4, travées 4 ; 4 ; 3.6 m — Caquot minorée", "l = 1.5 m, h 18 cm — nappe sup. à revoir",
        "Voir et modifier les 12 éléments", "Catégorie de L 1", "Chaînage", "Longrine",
    ]
    en = p.evaluate("l => l.map(traduire)", messages)
    assert [t for t in en if FRANCAIS.search(TOLERE.sub("", t))] == []
    assert "(B.6.5,2)" in en[4] and "(A.5.2,2)" in en[3] and "B.6.8,423" in en[14]
    assert "0.6 fc28" in en[1] and "+1.20 m" in en[16]


@pytest.mark.parametrize("module, prefixe, saisie, vide", [
    ("poutre", "pt", {"#pt-b": 25, "#pt-h": 50, "#pt-mu": 120, "#pt-vu": 90}, "#pt-ms"),
    ("semelle", "si", {"#si-ns": 950, "#si-a": 30, "#si-b": 30, "#si-sig": 2}, "#si-nu"),
    ("projet", "rb", {"#rb-enr-ptr": ""}, "#rb-enr-ptr"),
])
def test_formulaire_vide_bloque(ouvrir, module, prefixe, saisie, vide):
    """Ms, Nu ou un enrobage effacé : le champ est signalé et rien n'est envoyé au moteur."""
    p = ouvrir()
    envois = []
    p.on("request", lambda r: envois.append(r.url) if "/api/engine/" in r.url else None)
    aller(p, module)
    if module == "projet":
        p.click("#rb-demo")
        p.wait_for_selector("#rb-calc:not([disabled])")
    remplir(p, saisie)
    p.click(f"#{prefixe}-calc")
    p.wait_for_selector(f"{vide}[aria-invalid='true']")
    assert "est obligatoire" in p.inner_text(f"{vide}-erreur")
    assert envois == []
