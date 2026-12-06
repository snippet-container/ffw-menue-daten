"""Schritt 3 der Validierung: ids, Dateinamen und Verweise."""

import shutil

from validate import validate

KART = "komponenten/rosmarinkartoffeln.yaml"
HAEHNCHEN = "komponenten/haehnchenkeulen.yaml"


def _aendere(daten, lade, schreibe, datei, aenderung):
    pfad = daten / datei
    inhalt = lade(pfad)
    aenderung(inhalt)
    schreibe(pfad, inhalt)


# ids und Dateinamen


def test_duplicate_kategorie_id(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "zutaten.yaml",
        lambda d: d["kategorien"].append({"id": "fleisch", "name": "Noch mal"}),
    )

    assert (
        "zutaten.yaml: kategorien[4].id – „fleisch“ ist doppelt"
        " (schon in kategorien[1])"
    ) in validate(daten)


def test_duplicate_zutat_id(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "zutaten.yaml",
        lambda d: d["zutaten"].append(
            {"id": "kartoffeln", "name": "Kartoffeln 2", "kategorie": "beilagen"}
        ),
    )

    assert (
        "zutaten.yaml: zutaten[5].id – „kartoffeln“ ist doppelt (schon in zutaten[2])"
        in validate(daten)
    )


def test_duplicate_menue_id(daten, lade, schreibe):
    def kopieren(d):
        zweites = dict(d["menues"][0])
        d["menues"].append(zweites)

    _aendere(daten, lade, schreibe, "menues.yaml", kopieren)

    assert (
        "menues.yaml: menues[3].id – „haehnchenkeulen_rosmarinkartoffeln“ ist doppelt"
        " (schon in menues[1])"
    ) in validate(daten)


def test_duplicate_komponente_id(daten):
    # Sortiert hinter rosmarinkartoffeln.yaml, damit die Kopie als Duplikat gilt.
    shutil.copy(daten / KART, daten / "komponenten" / "rosmarinkartoffeln_kopie.yaml")

    assert (
        "komponenten/rosmarinkartoffeln_kopie.yaml: id – „rosmarinkartoffeln“"
        " gibt es schon in komponenten/rosmarinkartoffeln.yaml"
    ) in validate(daten)


def test_filename_must_match_id(daten):
    (daten / HAEHNCHEN).rename(daten / "komponenten" / "haehnchen.yaml")

    assert (
        "komponenten/haehnchen.yaml: id – „haehnchenkeulen“ passt nicht zum"
        " Dateinamen (erwartet: haehnchenkeulen.yaml)"
    ) in validate(daten)


# Verweise


def test_unknown_kategorie(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "zutaten.yaml",
        lambda d: d["zutaten"][3].update(kategorie="kaese"),
    )

    assert "zutaten.yaml: zutaten[4].kategorie – Kategorie „kaese“ gibt es nicht" in (
        validate(daten)
    )


def test_unknown_zutat(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        KART,
        lambda d: d["zutaten"][0].update(zutat="suesskartoffeln"),
    )

    assert (
        f"{KART}: zutaten[1].zutat – Zutat „suesskartoffeln“ gibt es nicht"
        in validate(daten)
    )


def test_unknown_passt_zu(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        KART,
        lambda d: d.update(passt_zu=["haehnchenkeulen", "frikadellen"]),
    )

    assert f"{KART}: passt_zu[2] – Komponente „frikadellen“ gibt es nicht" in validate(
        daten
    )


def test_unknown_behaelter_art(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        HAEHNCHEN,
        lambda d: d["behaelter"].update(art="gn200"),
    )

    assert (
        f"{HAEHNCHEN}: behaelter.art – Behälterart „gn200“ gibt es nicht in geraet.yaml"
    ) in validate(daten)


def test_unknown_hauptgericht(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "menues.yaml",
        lambda d: d["menues"][0].update(hauptgericht="schnitzel"),
    )

    assert (
        "menues.yaml: menues[1].hauptgericht – Komponente „schnitzel“ gibt es nicht"
        in validate(daten)
    )


def test_unknown_menue_komponente(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "menues.yaml",
        lambda d: d["menues"][0].update(komponenten=["rosmarinkartoffeln", "pommes"]),
    )

    assert (
        "menues.yaml: menues[1].komponenten[2] – Komponente „pommes“ gibt es nicht"
        in validate(daten)
    )


def test_unknown_vortag(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "menues.yaml",
        lambda d: d["menues"][1].update(vortag=["gulasch"]),
    )

    assert (
        "menues.yaml: menues[2].vortag[1] – Komponente „gulasch“ gibt es nicht"
        in validate(daten)
    )


def test_hauptgericht_needs_rolle_hauptgericht(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "menues.yaml",
        lambda d: d["menues"][0].update(hauptgericht="rosmarinkartoffeln"),
    )

    assert (
        "menues.yaml: menues[1].hauptgericht – „rosmarinkartoffeln“ hat die Rolle"
        " „beilage“, nicht „hauptgericht“"
    ) in validate(daten)


def test_vortag_needs_vorgaren_moeglich(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "menues.yaml",
        lambda d: d["menues"][1].update(vortag=["rosmarinkartoffeln"]),
    )

    assert (
        "menues.yaml: menues[2].vortag[1] – „rosmarinkartoffeln“ hat nicht"
        " vorgaren_moeglich: true"
    ) in validate(daten)


def test_vortag_must_belong_to_menue(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "menues.yaml",
        lambda d: d["menues"][0].update(vortag=["krustenbraten"]),
    )

    assert (
        "menues.yaml: menues[1].vortag[1] – „krustenbraten“ gehört nicht zu diesem Menü"
        in validate(daten)
    )


def test_references_skipped_when_zutaten_invalid(daten, lade, schreibe):
    _aendere(daten, lade, schreibe, "zutaten.yaml", lambda d: d.pop("kategorien"))

    meldungen = validate(daten)

    assert "zutaten.yaml: (Datei) – Pflichtfeld „kategorien“ fehlt" in meldungen
    assert not [m for m in meldungen if "gibt es nicht" in m]
