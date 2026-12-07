"""Schritt 1 und 2 der Validierung: Datei vorhanden, YAML lesbar, Schema."""

import shutil

import pytest
from validate import validate

KART = "komponenten/rosmarinkartoffeln.yaml"
HAEHNCHEN = "komponenten/haehnchenkeulen.yaml"
BRATEN = "komponenten/krustenbraten.yaml"
QUARK = "komponenten/kraeuterquark.yaml"
FORM = (
    "genau eine Form angeben: garklima und garzeit (eine Phase), phasen (mehrere"
    " Phasen) oder ohne_kombidaempfer: true (ohne behaelter)"
)


def _aendere(daten, lade, schreibe, datei, aenderung):
    pfad = daten / datei
    inhalt = lade(pfad)
    aenderung(inhalt)
    schreibe(pfad, inhalt)


# 1. Datei vorhanden, YAML lesbar


def test_missing_file_is_reported(daten):
    (daten / "menues.yaml").unlink()

    assert "menues.yaml: (Datei) – Datei fehlt" in validate(daten)


def test_missing_komponenten_folder_is_reported(daten):
    shutil.rmtree(daten / "komponenten")

    assert "komponenten/: (Datei) – Ordner fehlt" in validate(daten)


def test_unreadable_yaml_names_file_and_line(daten):
    (daten / KART).write_text("name: [kaputt", encoding="utf-8")

    treffer = [
        m
        for m in validate(daten)
        if m.startswith(f"{KART}: (Datei) – YAML nicht lesbar")
    ]
    assert len(treffer) == 1
    assert "Zeile" in treffer[0]


def test_wrong_file_extension_in_komponenten(daten):
    shutil.copy(daten / KART, daten / "komponenten" / "gulasch.yml")

    assert (
        "komponenten/gulasch.yml: (Datei) – Dateiname muss auf .yaml enden"
        in validate(daten)
    )


def test_empty_file_is_reported(daten):
    (daten / "zutaten.yaml").write_text("", encoding="utf-8")

    treffer = [m for m in validate(daten) if m.startswith("zutaten.yaml: (Datei)")]
    assert len(treffer) == 1
    assert "falscher Typ" in treffer[0]


# 2. Schema


def test_missing_required_field(daten, lade, schreibe):
    _aendere(daten, lade, schreibe, HAEHNCHEN, lambda d: d.pop("warmhaltbar"))

    assert f"{HAEHNCHEN}: (Datei) – Pflichtfeld „warmhaltbar“ fehlt" in validate(daten)


def test_unknown_field_typo(daten, lade, schreibe):
    def umbenennen(d):
        d["garzeiten"] = d.pop("garzeit")

    _aendere(daten, lade, schreibe, KART, umbenennen)

    assert f"{KART}: (Datei) – unbekanntes Feld „garzeiten“ (Tippfehler?)" in validate(
        daten
    )


def test_unknown_nested_field_typo(daten, lade, schreibe):
    def umbenennen(d):
        d["garklima"]["temperature"] = d["garklima"].pop("temperatur")

    _aendere(daten, lade, schreibe, KART, umbenennen)

    assert (
        f"{KART}: garklima – unbekanntes Feld „temperature“ (Tippfehler?)"
        in validate(daten)
    )


def test_wrong_type(daten, lade, schreibe):
    _aendere(daten, lade, schreibe, HAEHNCHEN, lambda d: d.update(ruhezeit="lang"))

    assert f"{HAEHNCHEN}: ruhezeit – falscher Typ – erwartet: ganze Zahl" in validate(
        daten
    )


def test_invalid_enum_value(daten, lade, schreibe):
    _aendere(daten, lade, schreibe, KART, lambda d: d.update(rolle="nachtisch"))

    assert (
        f"{KART}: rolle – „nachtisch“ ist nicht erlaubt –"
        " erlaubt: hauptgericht, beilage, gemuese, sosse, extra"
    ) in validate(daten)


def test_invalid_einheit(daten, lade, schreibe):
    _aendere(
        daten, lade, schreibe, KART, lambda d: d["zutaten"][0].update(einheit="kg")
    )

    treffer = [
        m for m in validate(daten) if m.startswith(f"{KART}: zutaten[1].einheit")
    ]
    assert len(treffer) == 1
    assert "„kg“ ist nicht erlaubt" in treffer[0]


def test_invalid_id_pattern(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "zutaten.yaml",
        lambda d: d["zutaten"][1].update(id="Kartoffeln"),
    )

    assert (
        "zutaten.yaml: zutaten[2].id – „Kartoffeln“ ist keine gültige id"
        " (nur Kleinbuchstaben, Ziffern und Unterstrich)"
    ) in validate(daten)


def test_range_needs_two_values(daten, lade, schreibe):
    _aendere(daten, lade, schreibe, KART, lambda d: d.update(garzeit=[25]))

    assert f"{KART}: garzeit – braucht genau zwei Werte [von, bis]" in validate(daten)


def test_zutaten_must_not_be_empty(daten, lade, schreibe):
    _aendere(daten, lade, schreibe, KART, lambda d: d.update(zutaten=[]))

    assert f"{KART}: zutaten – braucht mindestens 1 Eintrag" in validate(daten)


def test_menge_pro_person_must_be_positive(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        KART,
        lambda d: d["zutaten"][0].update(menge_pro_person=0),
    )

    treffer = [
        m
        for m in validate(daten)
        if m.startswith(f"{KART}: zutaten[1].menge_pro_person")
    ]
    assert len(treffer) == 1
    assert "Wert (0) muss größer als 0 sein" in treffer[0]


def test_form_garklima_and_phasen_together(daten, lade, schreibe):
    def ergaenzen(d):
        d["garklima"] = {"betriebsart": "kombi", "temperatur": [180, 200]}
        d["garzeit"] = [25, 35]

    _aendere(daten, lade, schreibe, BRATEN, ergaenzen)

    assert f"{BRATEN}: (Datei) – {FORM}" in validate(daten)


def test_form_missing_garklima(daten, lade, schreibe):
    def entfernen(d):
        del d["garklima"]
        del d["garzeit"]

    _aendere(daten, lade, schreibe, KART, entfernen)

    assert f"{KART}: (Datei) – {FORM}" in validate(daten)


def test_form_ohne_kombidaempfer_with_behaelter(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        QUARK,
        lambda d: d.update(behaelter={"art": "gn65", "kapazitaet": 2000}),
    )

    assert f"{QUARK}: (Datei) – {FORM}" in validate(daten)


def test_form_phasen_needs_two_entries(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        BRATEN,
        lambda d: d.update(phasen=d["phasen"][:1]),
    )

    assert f"{BRATEN}: phasen – braucht mindestens 2 Einträge" in validate(daten)


def test_geraet_missing_field(daten, lade, schreibe):
    _aendere(daten, lade, schreibe, "geraet.yaml", lambda d: d.pop("umstellzeit"))

    assert "geraet.yaml: (Datei) – Pflichtfeld „umstellzeit“ fehlt" in validate(daten)


def test_menue_unknown_field(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "menues.yaml",
        lambda d: d["menues"][0].update(beilagen=[]),
    )

    assert (
        "menues.yaml: menues[1] – unbekanntes Feld „beilagen“ (Tippfehler?)"
        in validate(daten)
    )


def test_schema_error_skips_reference_checks(daten, lade, schreibe):
    _aendere(daten, lade, schreibe, KART, lambda d: d.update(zutaten="kartoffeln"))

    zu_datei = [m for m in validate(daten) if m.startswith(f"{KART}:")]
    assert len(zu_datei) == 1
    assert "zutaten – falscher Typ" in zu_datei[0]


# Obergrenze für Mengen und Kapazitäten: .inf muss abgelehnt werden


def test_menge_pro_person_infinite_is_rejected(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        KART,
        lambda d: d["zutaten"][0].update(menge_pro_person=float("inf")),
    )

    treffer = [m for m in validate(daten) if m.startswith(f"{KART}:")]
    assert treffer == [
        f"{KART}: zutaten[1].menge_pro_person – Wert (inf) muss höchstens 100000 sein"
    ]


def test_kapazitaet_infinite_is_rejected(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        KART,
        lambda d: d["behaelter"].update(kapazitaet=float("inf")),
    )

    treffer = [m for m in validate(daten) if m.startswith(f"{KART}:")]
    assert treffer == [
        f"{KART}: behaelter.kapazitaet – Wert (inf) muss höchstens 100000 sein"
    ]


# Untergrenze für kapazitaet je Einheit der Hauptzutat (erste Zutat)


@pytest.mark.parametrize(
    ("einheit", "kapazitaet", "gemeldet"),
    [
        ("g", 99, "Wert (99) muss mindestens 100 sein"),
        ("ml", 99, "Wert (99) muss mindestens 100 sein"),
        ("stueck", 0.5, "Wert (0.5) muss mindestens 1 sein"),
    ],
)
def test_kapazitaet_below_minimum_for_unit_is_rejected(
    daten, lade, schreibe, einheit, kapazitaet, gemeldet
):
    def setzen(d):
        d["zutaten"][0]["einheit"] = einheit
        d["behaelter"]["kapazitaet"] = kapazitaet

    _aendere(daten, lade, schreibe, KART, setzen)

    treffer = [m for m in validate(daten) if m.startswith(f"{KART}:")]
    assert treffer == [f"{KART}: behaelter.kapazitaet – {gemeldet}"]


@pytest.mark.parametrize(
    ("einheit", "kapazitaet"), [("g", 100), ("ml", 100), ("stueck", 1)]
)
def test_kapazitaet_at_minimum_for_unit_is_allowed(
    daten, lade, schreibe, einheit, kapazitaet
):
    def setzen(d):
        d["zutaten"][0]["einheit"] = einheit
        d["behaelter"]["kapazitaet"] = kapazitaet

    _aendere(daten, lade, schreibe, KART, setzen)

    assert validate(daten) == []


def test_menge_and_kapazitaet_at_maximum_allowed(daten, lade, schreibe):
    def setzen(d):
        d["zutaten"][0]["menge_pro_person"] = 100000
        d["behaelter"]["kapazitaet"] = 100000

    _aendere(daten, lade, schreibe, KART, setzen)

    assert validate(daten) == []
