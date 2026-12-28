"""Couleurs de l'application : un rôle par couleur, contrastes WCAG, thème sombre identique par les deux voies."""
import re
from pathlib import Path

import pytest

CSS = (Path(__file__).resolve().parents[1] / "gateway" / "static" / "style.css").read_text(encoding="utf-8")


def _regles(css):
    """[(media, sélecteur, {propriété: valeur})] ; suffisant pour ce fichier (un seul niveau de @media)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    res, media, i = [], "", 0
    while True:
        m = re.compile(r"\s*([^{}]*)([{}])").match(css, i)
        if not m:
            return res
        i, tete = m.end(), " ".join(m.group(1).split())
        if m.group(2) == "}":
            media = ""
        elif tete.startswith("@media"):
            media = tete
        elif tete.startswith("@"):                       # @keyframes : sans couleur de rôle, on saute le bloc
            prof = 1
            while prof:
                prof += {"{": 1, "}": -1}.get(css[i], 0)
                i += 1
        else:
            fin = css.index("}", i)
            # « ; » hors guillemets seulement (images SVG en url("data:...;utf8"))
            decls = re.findall(r'([\w-]+)\s*:\s*((?:"[^"]*"|[^;"])+)', css[i:fin])
            res.append((media, tete, {k: " ".join(v.split()) for k, v in decls}))
            i = fin + 1


REGLES = _regles(CSS)
SOMBRE_AUTO = "@media (prefers-color-scheme: dark)"
STYLES = {"plan": "", "stade": '[data-style="stade"]', "maroc": '[data-style="maroc"]'}


def _bloc(media, selecteur):
    d = {}
    for m, s, decls in REGLES:
        if m == media and s == selecteur:
            d.update({k: v for k, v in decls.items() if k.startswith("--")})
    return d


def _jetons(style, theme):
    """Jetons effectifs : base du style « plan », puis thème, puis style, puis thème du style."""
    a = STYLES[style]
    d = dict(_bloc("", ":root"))
    if theme == "sombre":
        d.update(_bloc("", ':root[data-theme="dark"]'))
    if a:
        d.update(_bloc("", f":root{a}"))
        if theme == "sombre":
            d.update(_bloc("", f':root{a}[data-theme="dark"]'))
    return d


def _rvb(h):
    v = [int(h[i:i + 2], 16) for i in range(1, len(h), 2)]
    return v[:3], (v[3] / 255 if len(v) > 3 else 1.0)


def _pose(couleur, fond):
    """Couleur translucide posée sur un fond opaque."""
    (c, a), (f, _) = _rvb(couleur), _rvb(fond)
    return "#" + "".join(f"{round(a * x + (1 - a) * y):02x}" for x, y in zip(c, f))


def _contraste(a, b):
    def lum(h):
        v = [x / 255 for x in _rvb(h)[0]]
        v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


CAS = [(s, t) for s in STYLES for t in ("clair", "sombre")]


def test_calcul_de_contraste():
    assert _contraste("#000000", "#ffffff") == pytest.approx(21)
    assert _pose("#00000080", "#ffffff") == "#7f7f7f"


@pytest.mark.parametrize("style,theme", CAS)
def test_un_role_par_couleur(style, theme):
    j = _jetons(style, theme)
    assert len({j[k] for k in ("--action", "--armature", "--non-verifie", "--attention", "--verifie")}) == 5


@pytest.mark.parametrize("style,theme", CAS)
def test_contrastes(style, theme):
    j = _jetons(style, theme)
    assert _contraste(j["--sur-action"], j["--action"]) >= 4.5
    assert _contraste(j["--sur-action"], j["--action-fonce"]) >= 4.5
    assert _contraste(j["--sur-action"], j["--non-verifie"]) >= 4.5         # pastille « n à revoir »
    for fond in ("--beton", "--beton-2", "--feuille"):
        for role in ("--action", "--non-verifie", "--attention", "--verifie"):
            assert _contraste(j[role], j[fond]) >= 4.5, (role, fond)
    for role, voile in (("--non-verifie", "--echec-voile"), ("--attention", "--attention-voile"), ("--verifie", "--fond-ok")):
        for fond in ("--beton", "--feuille"):
            teinte = _pose(j[voile], j[fond])
            for texte in (role, "--graphite", "--graphite-2"):
                assert _contraste(j[texte], teinte) >= 4.5, (texte, voile, fond)


def test_rail_du_style_stade_lisible_en_theme_clair():
    """Le rail du style Stade est toujours bleu nuit : il redéfinit les jetons."""
    rail = _bloc("", ':root[data-style="stade"] .rail')
    fond = _jetons("stade", "clair")["--rail-fond"]
    for role in ("--action", "--non-verifie", "--verifie"):
        assert _contraste(rail[role], fond) >= 4.5, role


@pytest.mark.parametrize("style", STYLES)
def test_theme_sombre_identique_par_les_deux_voies(style):
    a = STYLES[style]
    assert _bloc("", f':root{a}[data-theme="dark"]') == _bloc(SOMBRE_AUTO, f':root{a}:not([data-theme="light"])')


def _valeurs(morceau, *props):
    """Valeurs des propriétés demandées dans toutes les règles dont un sélecteur contient « morceau »."""
    return [(s, d[p]) for _, s, d in REGLES if any(morceau in x for x in s.split(",")) for p in props if p in d]


def test_les_actions_utilisent_la_couleur_d_action():
    for morceau in (".btn.gold", ":focus-visible", ".field input:focus", "nav.tabs button.active::before", "main a:not(.btn)", ".filtre input"):
        vals = _valeurs(morceau, "background", "border-color", "outline", "box-shadow", "color", "accent-color")
        assert vals, morceau
        for s, v in vals:
            assert "armature" not in v and "non-verifie" not in v, (s, v)
    assert dict(_valeurs(".btn.gold", "background"))[".btn.gold"] == "var(--action)"
    assert any("--action" in v for _, v in _valeurs("main a:not(.btn)", "color"))


def test_les_echecs_utilisent_la_couleur_d_echec():
    for morceau in (".warn", ".onglet .alerte", "tr.st-a_revoir td", "tr.st-erreur td", ".guide-verdict.ko", ".items-list button:hover"):
        vals = _valeurs(morceau, "background", "border", "border-color", "color")
        assert vals, morceau
        for s, v in vals:
            assert "armature" not in v and "--action" not in v, (s, v)
    assert dict(_valeurs("tr.st-incomplet td", "background")) == {"table.lot tr.st-incomplet td": "var(--attention-voile)"}


def test_plus_de_barre_laterale_coloree():
    for _, s, d in REGLES:
        for p in ("border-left", "border-left-width", "border-left-color"):
            v = d.get(p, "")
            assert not re.search(r"\b[2-9]px", v) or "--trait" in v, (s, v)
            assert not re.search(r"--(armature|action|verifie|non-verifie)", v), (s, v)


def test_etat_lisible_sans_la_couleur():
    """✓, ✕ ou ! avant le libellé ; texte de remplacement vide, l'état étant déjà écrit en toutes lettres."""
    signes = {}
    for _, s, d in REGLES:
        for x in s.split(","):
            m = re.fullmatch(r"\s*\.etat\.(\w+)::before\s*", x)
            if m:
                signes[m.group(1)] = d["content"]
    assert signes == {"verifie": '"✓\\00a0" / ""', "a_revoir": '"✕\\00a0" / ""', "erreur": '"✕\\00a0" / ""', "incomplet": '"!\\00a0" / ""'}


def test_aucune_variable_orpheline():
    definies = {k for _, _, d in REGLES for k in d if k.startswith("--")}
    js = "".join(p.read_text(encoding="utf-8") for p in (Path(__file__).resolve().parents[1] / "gateway" / "static").glob("*.js"))
    for v in set(re.findall(r"var\((--[\w-]+)\)", CSS)):
        assert v in definies or v in js, v
    for v in ("--armature-fonce", "--armature-voile"):
        assert v not in definies and f"var({v}" not in CSS


def test_petit_bouton_garde_la_couleur_de_bouton():
    """La règle du petit texte (.small, gris) ne doit pas s'appliquer aux petits boutons (« Télécharger… »)."""
    fautives = [s for _, sel, d in REGLES if "color" in d for s in map(str.strip, sel.split(",")) if s == ".small"]
    assert fautives == []
