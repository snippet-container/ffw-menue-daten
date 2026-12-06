"""Schritt 3 der Validierung: Bereiche, Temperaturen, Einschübe."""

import shutil

from validate import validate

KART = "komponenten/rosmarinkartoffeln.yaml"
BRATEN = "komponenten/krustenbraten.yaml"


def _aendere(daten, lade, schreibe, datei, aenderung):
    pfad = daten / datei
    inhalt = lade(pfad)
    aenderung(inhalt)
    schreibe(pfad, inhalt)


def test_range_von_greater_than_bis(daten, lade, schreibe):
    shutil.copy(daten / KART, daten / "komponenten" / "gulasch.yaml")
    _aendere(
        daten,
        lade,
        schreibe,
        "komponenten/gulasch.yaml",
        lambda d: d.update(id="gulasch", garzeit=[150, 120]),
    )

    assert (
        "komponenten/gulasch.yaml: garzeit – „von“ (150) ist größer als „bis“ (120)"
        in validate(daten)
    )


def test_range_equal_values_allowed(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        KART,
        lambda d: d["garklima"].update(temperatur=[190, 190]),
    )

    assert validate(daten) == []


def test_temperature_range_von_greater_than_bis(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        KART,
        lambda d: d["garklima"].update(temperatur=[200, 180]),
    )

    assert (
        f"{KART}: garklima.temperatur – „von“ (200) ist größer als „bis“ (180)"
        in validate(daten)
    )


def test_phase_range_von_greater_than_bis(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        BRATEN,
        lambda d: d["phasen"][1].update(garzeit=[20, 15]),
    )

    assert (
        f"{BRATEN}: phasen[2].garzeit – „von“ (20) ist größer als „bis“ (15)"
        in validate(daten)
    )


def test_temperature_outside_betriebsart(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        KART,
        lambda d: d.update(garklima={"betriebsart": "dampf", "temperatur": [120, 140]}),
    )

    assert (
        f"{KART}: garklima.temperatur – „bis“ (140 °C) liegt außerhalb des Bereichs"
        " für dampf (30–130 °C)"
    ) in validate(daten)


def test_phase_temperature_outside_betriebsart(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        BRATEN,
        lambda d: d["phasen"][1]["garklima"].update(temperatur=[230, 320]),
    )

    assert (
        f"{BRATEN}: phasen[2].garklima.temperatur – „bis“ (320 °C) liegt außerhalb"
        " des Bereichs für heissluft (30–300 °C)"
    ) in validate(daten)


def test_temperature_at_limit_allowed(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        BRATEN,
        lambda d: d["phasen"][1]["garklima"].update(temperatur=[300, 300]),
    )

    assert validate(daten) == []


def test_regenerieren_komponente_checked(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        BRATEN,
        lambda d: d["regenerieren"].update(temperatur=[140, 310]),
    )

    assert (
        f"{BRATEN}: regenerieren.temperatur – „bis“ (310 °C) liegt außerhalb"
        " des Bereichs für kombi (30–300 °C)"
    ) in validate(daten)


def test_regenerieren_komponente_zeit_range_checked(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        BRATEN,
        lambda d: d["regenerieren"].update(zeit=[40, 30]),
    )

    assert (
        f"{BRATEN}: regenerieren.zeit – „von“ (40) ist größer als „bis“ (30)"
        in validate(daten)
    )


def test_geraet_betriebsart_range_von_greater_than_bis(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "geraet.yaml",
        lambda d: d["betriebsarten"].update(dampf=[130, 30]),
    )

    assert (
        "geraet.yaml: betriebsarten.dampf – „von“ (130) ist größer als „bis“ (30)"
        in validate(daten)
    )


def test_geraet_regenerieren_outside_betriebsart(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "geraet.yaml",
        lambda d: d["regenerieren"].update(
            garklima={"betriebsart": "dampf", "temperatur": [120, 140]}
        ),
    )

    assert (
        "geraet.yaml: regenerieren.garklima.temperatur – „bis“ (140 °C) liegt"
        " außerhalb des Bereichs für dampf (30–130 °C)"
    ) in validate(daten)


def test_behaelter_einschuebe_exceed_geraet(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "geraet.yaml",
        lambda d: d["behaelter"]["gn150"].update(einschuebe=12),
    )

    assert (
        "geraet.yaml: behaelter.gn150.einschuebe – 12 Einschübe sind mehr,"
        " als das Gerät hat (10)"
    ) in validate(daten)


def test_behaelter_einschuebe_equal_geraet_allowed(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "geraet.yaml",
        lambda d: d["behaelter"]["gn150"].update(einschuebe=10),
    )

    assert validate(daten) == []


def test_tropfschale_einschuebe_exceed_geraet(daten, lade, schreibe):
    _aendere(
        daten,
        lade,
        schreibe,
        "geraet.yaml",
        lambda d: d["tropfschale"].update(einschuebe=11),
    )

    assert (
        "geraet.yaml: tropfschale.einschuebe – 11 Einschübe sind mehr,"
        " als das Gerät hat (10)"
    ) in validate(daten)
