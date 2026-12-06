"""Zusätzliche Fälle: Unterordner in komponenten/ und doppelte YAML-Schlüssel."""

from validate import validate

KART = "komponenten/rosmarinkartoffeln.yaml"


def test_subfolder_in_komponenten_is_reported(daten):
    (daten / "komponenten" / "alt").mkdir()
    (daten / "komponenten" / "alt" / "x.yaml").write_text("id: x\n", encoding="utf-8")

    assert "komponenten/alt/: (Datei) – Unterordner sind nicht erlaubt" in validate(
        daten
    )


def test_duplicate_yaml_key_is_reported(daten):
    pfad = daten / KART
    pfad.write_text(
        pfad.read_text(encoding="utf-8") + "garzeit: [99, 100]\n", encoding="utf-8"
    )

    fehler = validate(daten)

    treffer = [
        f for f in fehler if f.startswith(f"{KART}: (Datei) – YAML nicht lesbar")
    ]
    assert len(treffer) == 1
    assert "Schlüssel „garzeit“ ist doppelt" in treffer[0]
    assert "Zeile " in treffer[0]


def test_duplicate_key_in_nested_mapping_is_reported(daten):
    pfad = daten / "geraet.yaml"
    pfad.write_text("a: 1\nb: {x: 1, x: 2}\n", encoding="utf-8")

    assert any("Schlüssel „x“ ist doppelt" in f for f in validate(daten))
