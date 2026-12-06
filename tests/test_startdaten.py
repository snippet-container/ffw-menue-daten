"""Startdaten (Ticket #3): die echten Rezeptdaten im Repo, nachgerechnet.

Die Tests lesen die echten Dateien unter dem Repo-Wurzelordner und prüfen
Inhalt und Rechenfälle (20 Personen) nach den Fachregeln F1–F3 und F6.
Mengen sind Decimal.
"""

import math
from decimal import Decimal

import pytest
import yaml

PERSONEN = 20

ZUORDNUNG = {
    "Pellkartoffeln": ["pellkartoffeln"],
    "Salzkartoffeln": ["salzkartoffeln"],
    "Kartoffelklöße": ["kartoffelkloesse"],
    "Semmelknödel": ["semmelknoedel"],
    "Reis (parboiled)": ["reis"],
    "Sauerkraut": ["sauerkraut"],
    "Rotkohl": ["rotkohl"],
    "Möhren": ["moehren"],
    "Rosenkohl": ["rosenkohl"],
    "Grüne Bohnen": ["gruene_bohnen"],
    "Erbsen-Möhren (TK), Dampf": ["erbsen_moehren"],
    "Brokkoli, Blumenkohl": ["brokkoli", "blumenkohl"],
    "Spätzle": ["spaetzle"],
    "Eier, hart": ["eier"],
    "Kasseler-Scheiben": ["kasseler"],
    "Wiener, Bockwurst, Weißwurst": ["wuerstchen"],
    "Fischfilet": ["fischfilet"],
    "Hähnchenkeulen": ["haehnchenkeulen"],
    "Halbe Hähnchen": ["halbe_haehnchen"],
    "Frikadellen": ["frikadellen"],
    "Leberkäse": ["leberkaese"],
    "Hackbraten": ["hackbraten"],
    "Lasagne, Nudelauflauf": ["lasagne", "nudelauflauf"],
    "Schweinebraten": ["schweinebraten"],
    "Krustenbraten": ["krustenbraten"],
    "Gulasch": ["gulasch"],
    "Rouladen, Rinderschmorbraten": ["rouladen", "rinderschmorbraten"],
    "Ofenkartoffeln, Rosmarinkartoffeln": ["rosmarinkartoffeln"],
    "Ofengemüse": ["ofengemuese"],
    "Bratkartoffeln": ["bratkartoffeln"],
    "Kartoffelgratin": ["kartoffelgratin"],
    "Erbsen-Möhren mit Butter, Kombi": ["erbsen_moehren_butter"],
    "Pommes": ["pommes"],
    "Kartoffelwedges, Kroketten": ["kartoffelwedges", "kroketten"],
    "Schnitzel paniert": ["schnitzel"],
    "Cordon bleu": ["cordon_bleu"],
    "Bratwurst": ["bratwurst"],
    "Chicken Wings": ["chicken_wings"],
    "Brötchen, Baguette": ["broetchen"],
    "Flammkuchen, Blechpizza": ["flammkuchen", "blechpizza"],
}

ZUSATZ = [
    "jaegersosse",
    "bratensosse",
    "gruene_sosse",
    "kraeuterquark",
    "spiegelei",
    "gurkensalat",
    "kartoffelpueree",
    "nudeln",
]

MENUES = {
    "haehnchenkeulen_rosmarinkartoffeln": (
        "haehnchenkeulen",
        ["rosmarinkartoffeln", "ofengemuese", "kraeuterquark"],
    ),
    "schnitzel_pommes": ("schnitzel", ["pommes", "jaegersosse"]),
    "leberkaese_bratkartoffeln": ("leberkaese", ["bratkartoffeln", "spiegelei"]),
    "kasseler_sauerkraut": ("kasseler", ["sauerkraut", "kartoffelpueree"]),
    "gruene_sosse_eier": ("eier", ["salzkartoffeln", "gruene_sosse"]),
    "krustenbraten_kloesse": (
        "krustenbraten",
        ["kartoffelkloesse", "rotkohl", "bratensosse"],
    ),
    "hackbraten_pueree": ("hackbraten", ["kartoffelpueree", "erbsen_moehren_butter"]),
    "gulasch_spaetzle": ("gulasch", ["spaetzle", "gurkensalat"]),
}


def _lade(pfad):
    assert pfad.is_file(), f"{pfad.name} fehlt"
    return yaml.safe_load(pfad.read_text(encoding="utf-8"))


def _komponente(root, id_):
    return _lade(root / "komponenten" / f"{id_}.yaml")


def _komponenten(root):
    ordner = root / "komponenten"
    return {p.stem: _lade(p) for p in sorted(ordner.glob("*.yaml"))}


def _geraet(root):
    return _lade(root / "geraet.yaml")


def _zutaten(root):
    return _lade(root / "zutaten.yaml")


def _menues(root):
    return _lade(root / "menues.yaml")["menues"]


def _menue(root, id_):
    treffer = [m for m in _menues(root) if m["id"] == id_]
    assert treffer, f"Menü {id_} fehlt"
    return treffer[0]


def _behaelter(komp, personen=PERSONEN):
    menge = Decimal(str(komp["zutaten"][0]["menge_pro_person"]))
    kapazitaet = Decimal(str(komp["behaelter"]["kapazitaet"]))
    return math.ceil(menge * personen / kapazitaet)


def _einschuebe(komps, geraet, personen=PERSONEN):
    summe = sum(
        _behaelter(k, personen)
        * geraet["behaelter"][k["behaelter"]["art"]]["einschuebe"]
        for k in komps
    )
    if any(k.get("tropft") for k in komps):
        summe += geraet["tropfschale"]["einschuebe"]
    return summe


def _schnittmenge(bereiche):
    return (max(b[0] for b in bereiche), min(b[1] for b in bereiche))


def _klima_bereiche(komps):
    return [k["garklima"]["temperatur"] for k in komps]


def _durchgang(root, ids):
    return [_komponente(root, i) for i in ids]


# Komponenten


@pytest.mark.parametrize(
    "id_", [i for ids in ZUORDNUNG.values() for i in ids], ids=lambda i: i
)
def test_every_template_row_has_a_component(repo_root, id_):
    assert (repo_root / "komponenten" / f"{id_}.yaml").is_file()


@pytest.mark.parametrize("id_", ZUSATZ)
def test_additional_simple_components_exist(repo_root, id_):
    assert (repo_root / "komponenten" / f"{id_}.yaml").is_file()


def test_component_count_is_53(repo_root):
    erwartet = {i for ids in ZUORDNUNG.values() for i in ids} | set(ZUSATZ)
    vorhanden = set(_komponenten(repo_root))

    assert len(erwartet) == 53
    assert vorhanden == erwartet


def test_krustenbraten_and_gulasch_have_phasen(repo_root):
    def phasen(id_):
        komp = _komponente(repo_root, id_)
        assert "garklima" not in komp
        return [
            (p["garklima"]["betriebsart"], p["garklima"]["temperatur"], p["garzeit"])
            for p in komp["phasen"]
        ]

    assert phasen("krustenbraten") == [
        ("kombi", [160, 160], [120, 150]),
        ("heissluft", [230, 230], [15, 20]),
    ]
    assert phasen("gulasch") == [
        ("heissluft", [230, 230], [15, 20]),
        ("kombi", [140, 150], [120, 150]),
    ]


def test_gulasch_can_be_cooked_the_day_before(repo_root):
    gulasch = _komponente(repo_root, "gulasch")

    assert gulasch["vorgaren_moeglich"] is True
    assert gulasch["regenerieren"] == {"temperatur": [130, 130], "zeit": [30, 40]}


def test_kartoffelpueree_is_steamed(repo_root):
    pueree = _komponente(repo_root, "kartoffelpueree")

    assert pueree["garklima"]["betriebsart"] == "dampf"
    assert pueree["garklima"]["temperatur"] == [100, 100]
    assert pueree["garzeit"] == [25, 35]


def test_jaegersosse_steam_and_gn100(repo_root):
    sosse = _komponente(repo_root, "jaegersosse")

    assert sosse["garklima"]["betriebsart"] == "dampf"
    assert sosse["garklima"]["temperatur"] == [100, 100]
    assert sosse["garzeit"] == [15, 20]
    assert sosse["behaelter"] == {"art": "gn100", "kapazitaet": 5000}
    assert sosse["warmhaltbar"] is True


@pytest.mark.parametrize(
    "id_", ["kraeuterquark", "gruene_sosse", "gurkensalat", "bratensosse", "nudeln"]
)
def test_components_without_kombidaempfer(repo_root, id_):
    komp = _komponente(repo_root, id_)

    assert komp["ohne_kombidaempfer"] is True
    assert not komp.get("behaelter")


@pytest.mark.parametrize(
    ("id_", "menge", "einheit"),
    [
        ("haehnchenkeulen", "300", "g"),
        ("chicken_wings", "300", "g"),
        ("krustenbraten", "250", "g"),
        ("gulasch", "250", "g"),
        ("salzkartoffeln", "300", "g"),
        ("rosmarinkartoffeln", "300", "g"),
        ("sauerkraut", "150", "g"),
        ("ofengemuese", "150", "g"),
        ("reis", "90", "g"),
        ("nudeln", "120", "g"),
        ("pommes", "200", "g"),
        ("jaegersosse", "125", "ml"),
        ("bratensosse", "125", "ml"),
        ("eier", "2", "stueck"),
        ("schnitzel", "1", "stueck"),
        ("kartoffelkloesse", "2", "stueck"),
    ],
)
def test_mengen_pro_person_from_template(repo_root, id_, menge, einheit):
    zutat = _komponente(repo_root, id_)["zutaten"][0]

    assert Decimal(str(zutat["menge_pro_person"])) == Decimal(menge)
    assert zutat["einheit"] == einheit


@pytest.mark.parametrize(
    "id_", ["pommes", "kartoffelwedges", "kroketten", "schnitzel", "cordon_bleu"]
)
def test_fried_and_breaded_not_warmhaltbar(repo_root, id_):
    assert _komponente(repo_root, id_)["warmhaltbar"] is False


# Zutaten und Kategorien


def test_every_kategorie_has_zutaten(repo_root):
    daten = _zutaten(repo_root)
    belegt = {z["kategorie"] for z in daten["zutaten"]}

    assert len(daten["kategorien"]) == 7
    assert {k["id"] for k in daten["kategorien"]} == belegt


def test_every_zutat_is_used(repo_root):
    zutaten = {z["id"] for z in _zutaten(repo_root)["zutaten"]}
    benutzt = {
        z["zutat"] for k in _komponenten(repo_root).values() for z in k["zutaten"]
    }

    assert len(zutaten) == 51
    assert zutaten == benutzt


# Menüs


def test_eight_menues_from_template(repo_root):
    menues = _menues(repo_root)

    assert [m["id"] for m in menues] == list(MENUES)
    for menue in menues:
        hauptgericht, komponenten = MENUES[menue["id"]]
        assert menue["hauptgericht"] == hauptgericht
        assert menue["komponenten"] == komponenten


def test_menue_8_has_gulasch_on_vortag(repo_root):
    for menue in _menues(repo_root):
        if menue["id"] == "gulasch_spaetzle":
            assert menue["vortag"] == ["gulasch"]
        else:
            assert menue["vortag"] == []


# Rechenfälle (20 Personen)


def test_referenz_menue_1(repo_root):
    geraet = _geraet(repo_root)
    keulen, kart, gemuese = _durchgang(
        repo_root, ["haehnchenkeulen", "rosmarinkartoffeln", "ofengemuese"]
    )

    assert {k["garklima"]["betriebsart"] for k in (keulen, kart, gemuese)} == {"kombi"}
    assert _schnittmenge(_klima_bereiche([keulen, kart, gemuese])) == (180, 200)
    assert (_behaelter(keulen), keulen["behaelter"]["art"]) == (3, "rost")
    assert (_behaelter(kart), kart["behaelter"]["art"]) == (2, "blech")
    assert (_behaelter(gemuese), gemuese["behaelter"]["art"]) == (2, "blech")
    assert _einschuebe([keulen, kart, gemuese], geraet) == 8


def test_referenz_menue_2(repo_root):
    geraet = _geraet(repo_root)
    schnitzel, pommes = _durchgang(repo_root, ["schnitzel", "pommes"])

    assert schnitzel["garklima"]["betriebsart"] == "heissluft"
    assert pommes["garklima"]["betriebsart"] == "heissluft"
    assert _schnittmenge(_klima_bereiche([schnitzel, pommes])) == (220, 220)
    assert (_behaelter(schnitzel), schnitzel["behaelter"]["art"]) == (5, "blech")
    assert (_behaelter(pommes), pommes["behaelter"]["art"]) == (4, "korb")
    assert _komponente(repo_root, "jaegersosse")["warmhaltbar"] is True
    assert _einschuebe([schnitzel, pommes], geraet) == 9


def test_referenz_menue_6(repo_root):
    geraet = _geraet(repo_root)
    braten = _komponente(repo_root, "krustenbraten")
    kloesse = _komponente(repo_root, "kartoffelkloesse")
    rotkohl = _komponente(repo_root, "rotkohl")
    phase1, phase2 = braten["phasen"]

    assert phase1["garklima"]["betriebsart"] == "kombi"
    assert phase1["garklima"]["temperatur"] == [160, 160]
    assert phase2["garklima"]["betriebsart"] == "heissluft"
    assert phase2["garklima"]["temperatur"] == [230, 230]
    assert geraet["umstellzeit"] == 5
    assert max(kloesse["garzeit"][1], rotkohl["garzeit"][1]) == 25
    assert braten["ruhezeit"] == 30
    assert braten["ruhezeit"] >= 25 + geraet["umstellzeit"]
    assert (_behaelter(braten), braten["behaelter"]["art"]) == (2, "rost")
    assert (_behaelter(kloesse), kloesse["behaelter"]["art"]) == (2, "gn65_gelocht")
    assert (_behaelter(rotkohl), rotkohl["behaelter"]["art"]) == (1, "gn65")


@pytest.mark.parametrize(
    ("menue", "ids", "erwartet"),
    [
        (
            "haehnchenkeulen_rosmarinkartoffeln",
            ["haehnchenkeulen", "rosmarinkartoffeln", "ofengemuese"],
            8,
        ),
        ("schnitzel_pommes", ["jaegersosse"], 2),
        ("schnitzel_pommes", ["schnitzel", "pommes"], 9),
        ("leberkaese_bratkartoffeln", ["leberkaese", "bratkartoffeln", "spiegelei"], 6),
        ("kasseler_sauerkraut", ["kasseler", "sauerkraut", "kartoffelpueree"], 6),
        ("gruene_sosse_eier", ["eier", "salzkartoffeln"], 3),
        ("krustenbraten_kloesse", ["krustenbraten"], 3),
        ("krustenbraten_kloesse", ["kartoffelkloesse", "rotkohl"], 3),
        ("hackbraten_pueree", ["kartoffelpueree"], 2),
        ("hackbraten_pueree", ["hackbraten", "erbsen_moehren_butter"], 3),
        ("gulasch_spaetzle", ["gulasch"], 4),
        ("gulasch_spaetzle", ["spaetzle"], 2),
    ],
)
def test_menue_durchgang_einschuebe(repo_root, menue, ids, erwartet):
    geraet = _geraet(repo_root)
    komponenten = _menue(repo_root, menue)["komponenten"] + [
        _menue(repo_root, menue)["hauptgericht"]
    ]
    assert set(ids) <= set(komponenten)

    summe = _einschuebe(_durchgang(repo_root, ids), geraet)

    assert summe == erwartet
    assert summe <= geraet["einschuebe"]


@pytest.mark.parametrize(
    ("ids", "erwartet"),
    [
        (["leberkaese", "bratkartoffeln", "spiegelei"], (180, 180)),
        (["kasseler", "sauerkraut", "kartoffelpueree"], (100, 100)),
        (["eier", "salzkartoffeln"], (100, 100)),
        (["hackbraten", "erbsen_moehren_butter"], (160, 160)),
    ],
)
def test_menue_durchgang_temperatur_overlap(repo_root, ids, erwartet):
    komps = _durchgang(repo_root, ids)

    assert _schnittmenge(_klima_bereiche(komps)) == erwartet


@pytest.mark.parametrize(
    ("wartend", "folgende", "erwartet", "grenze"),
    [
        ("jaegersosse", ["schnitzel", "pommes"], 19, "warmhalten"),
        ("krustenbraten", ["kartoffelkloesse", "rotkohl"], 30, "ruhezeit"),
        ("kartoffelpueree", ["hackbraten", "erbsen_moehren_butter"], 75, "warmhalten"),
        ("gulasch", ["spaetzle"], 13, "warmhalten"),
    ],
)
def test_menue_wartezeiten_zulaessig(repo_root, wartend, folgende, erwartet, grenze):
    geraet = _geraet(repo_root)
    komp = _komponente(repo_root, wartend)
    folge = _durchgang(repo_root, folgende)

    wartezeit = geraet["umstellzeit"] + max(k["garzeit"][1] for k in folge)

    assert wartezeit == erwartet
    if grenze == "warmhalten":
        assert komp["warmhaltbar"] is True
        assert wartezeit <= geraet["warmhalten_max"]
    else:
        assert wartezeit <= komp["ruhezeit"]
