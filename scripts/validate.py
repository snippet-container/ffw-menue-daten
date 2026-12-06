#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml>=6", "jsonschema>=4.18"]
# ///
"""Prüft die Rezeptdaten: YAML, JSON Schema, Verweise und Bereiche.

Aufruf: uv run scripts/validate.py [ordner]

Ohne Argument wird das Daten-Repo geprüft, in dem das Skript liegt. Alle
Fehler werden gesammelt und deutsch ausgegeben: ``<datei>: <feld> – <text>``.
Listenplätze werden ab 1 gezählt.
"""

import argparse
import json
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = REPO_ROOT / "schema"

FORM_TEXT = (
    "genau eine Form angeben: garklima und garzeit (eine Phase), phasen (mehrere"
    " Phasen) oder ohne_kombidaempfer: true (ohne behaelter)"
)
TYPE_NAMES = {
    "integer": "ganze Zahl",
    "number": "Zahl",
    "string": "Text",
    "array": "Liste",
    "boolean": "Ja/Nein (true/false)",
    "object": "Abschnitt",
}


def _meldung(datei: str, feld: str, text: str) -> str:
    return f"{datei}: {feld} – {text}"


def _feld(pfad: Iterable[Any]) -> str:
    """Pfad mit Punkten; Listenpositionen ab 1 in eckigen Klammern."""
    text = ""
    for teil in pfad:
        if isinstance(teil, int):
            text += f"[{teil + 1}]"
        else:
            text += f".{teil}" if text else str(teil)
    return text or "(Datei)"


def _typ_text(erwartet: str | list[str]) -> str:
    typen = [erwartet] if isinstance(erwartet, str) else list(erwartet)
    namen = [TYPE_NAMES.get(t, t) for t in typen if t != "null"]
    text = " oder ".join(namen)
    if "null" in typen:
        text += " oder leer (null)"
    return text


def _schema_texte(fehler: ValidationError) -> list[str]:
    """Übersetzt einen Schema-Fehler in deutsche Texte (meist einer)."""
    art = fehler.validator
    wert = fehler.validator_value
    if art == "required":
        return [
            f"Pflichtfeld „{name}“ fehlt"
            for name in wert
            if isinstance(fehler.instance, dict) and name not in fehler.instance
        ]
    if art == "additionalProperties":
        bekannt = fehler.schema.get("properties", {})
        return [
            f"unbekanntes Feld „{name}“ (Tippfehler?)"
            for name in fehler.instance
            if name not in bekannt
        ]
    if art == "type":
        return [f"falscher Typ – erwartet: {_typ_text(wert)}"]
    if art == "enum":
        erlaubt = ", ".join(str(w) for w in wert)
        return [f"„{fehler.instance}“ ist nicht erlaubt – erlaubt: {erlaubt}"]
    if art == "pattern":
        return [
            f"„{fehler.instance}“ ist keine gültige id"
            " (nur Kleinbuchstaben, Ziffern und Unterstrich)"
        ]
    if art in ("minItems", "maxItems"):
        if fehler.schema.get("minItems") == 2 and fehler.schema.get("maxItems") == 2:
            return ["braucht genau zwei Werte [von, bis]"]
        if wert == 1:
            return ["braucht mindestens 1 Eintrag"]
        return [f"braucht mindestens {wert} Einträge"]
    if art == "minimum":
        return [f"Wert ({fehler.instance}) muss mindestens {wert} sein"]
    if art == "exclusiveMinimum":
        return [f"Wert ({fehler.instance}) muss größer als {wert} sein"]
    if art == "maximum":
        return [f"Wert ({fehler.instance}) muss höchstens {wert} sein"]
    if art == "oneOf":
        return [FORM_TEXT]
    return [f"ungültiger Wert ({art})"]


def _sortierschluessel(fehler: ValidationError) -> list[tuple[int, Any]]:
    return [(0, p) if isinstance(p, int) else (1, p) for p in fehler.absolute_path]


def _schema_fehler(datei: str, daten: Any, schema: dict) -> list[str]:
    pruefer = Draft202012Validator(schema)
    meldungen: list[str] = []
    for fehler in sorted(pruefer.iter_errors(daten), key=_sortierschluessel):
        feld = _feld(fehler.absolute_path)
        for text in _schema_texte(fehler):
            meldung = _meldung(datei, feld, text)
            if meldung not in meldungen:
                meldungen.append(meldung)
    return meldungen


class _EindeutigerLoader(yaml.SafeLoader):
    """SafeLoader, der doppelte Schlüssel als Fehler meldet."""

    def construct_mapping(self, node, deep=False):
        gesehen = set()
        for key_node, _ in node.value:
            try:
                key = self.construct_object(key_node, deep=True)
                doppelt = key in gesehen
            except (TypeError, yaml.YAMLError):
                continue  # nicht hashbar o. ä.: soll die Standardbehandlung melden
            if doppelt:
                raise yaml.constructor.ConstructorError(
                    None,
                    None,
                    f"Schlüssel „{key}“ ist doppelt",
                    key_node.start_mark,
                )
            gesehen.add(key)
        return super().construct_mapping(node, deep=deep)


def _lade_yaml(text: str) -> Any:
    return yaml.load(text, Loader=_EindeutigerLoader)


def _lies_yaml(root: Path, datei: str) -> tuple[Any, str | None]:
    """Gibt (Inhalt, Fehlermeldung) zurück."""
    pfad = root / datei
    try:
        return _lade_yaml(pfad.read_text(encoding="utf-8")), None
    except yaml.YAMLError as fehler:
        zeile = getattr(getattr(fehler, "problem_mark", None), "line", None)
        problem = getattr(fehler, "problem", None) or "Syntaxfehler"
        ort = f"Zeile {zeile + 1}: " if zeile is not None else ""
        return None, _meldung(datei, "(Datei)", f"YAML nicht lesbar ({ort}{problem})")
    except UnicodeDecodeError:
        return None, _meldung(
            datei, "(Datei)", "YAML nicht lesbar (keine gültige UTF-8-Datei)"
        )


def _bereich_ok(datei: str, feld: str, wert: list[int], fehler: list[str]) -> bool:
    if wert[0] > wert[1]:
        fehler.append(
            _meldung(
                datei,
                feld,
                f"„von“ ({wert[0]}) ist größer als „bis“ ({wert[1]})",
            )
        )
        return False
    return True


def _temperatur_pruefen(
    datei: str,
    feld: str,
    temperatur: list[int],
    betriebsart: str,
    grenzen: dict[str, list[int]],
    fehler: list[str],
) -> None:
    if not _bereich_ok(datei, feld, temperatur, fehler):
        return
    unten, oben = grenzen[betriebsart]
    for name, wert in (("von", temperatur[0]), ("bis", temperatur[1])):
        if not unten <= wert <= oben:
            fehler.append(
                _meldung(
                    datei,
                    feld,
                    f"„{name}“ ({wert} °C) liegt außerhalb des Bereichs für"
                    f" {betriebsart} ({unten}–{oben} °C)",
                )
            )


def _pruefe_ids(
    datei: str, liste: str, eintraege: list[dict], fehler: list[str]
) -> None:
    erste: dict[str, int] = {}
    for nr, eintrag in enumerate(eintraege):
        if eintrag["id"] in erste:
            fehler.append(
                _meldung(
                    datei,
                    f"{liste}[{nr + 1}].id",
                    f"„{eintrag['id']}“ ist doppelt (schon in"
                    f" {liste}[{erste[eintrag['id']] + 1}])",
                )
            )
        else:
            erste[eintrag["id"]] = nr


def _pruefe_geraet(datei: str, geraet: dict, fehler: list[str]) -> None:
    for art, bereich in geraet["betriebsarten"].items():
        _bereich_ok(datei, f"betriebsarten.{art}", bereich, fehler)
    standard = geraet["regenerieren"]
    _temperatur_pruefen(
        datei,
        "regenerieren.garklima.temperatur",
        standard["garklima"]["temperatur"],
        standard["garklima"]["betriebsart"],
        geraet["betriebsarten"],
        fehler,
    )
    _bereich_ok(datei, "regenerieren.zeit", standard["zeit"], fehler)
    arten = [("tropfschale", geraet["tropfschale"])]
    arten += [(f"behaelter.{art}", wert) for art, wert in geraet["behaelter"].items()]
    for feld, wert in arten:
        if wert["einschuebe"] > geraet["einschuebe"]:
            fehler.append(
                _meldung(
                    datei,
                    f"{feld}.einschuebe",
                    f"{wert['einschuebe']} Einschübe sind mehr, als das Gerät hat"
                    f" ({geraet['einschuebe']})",
                )
            )


def _pruefe_zutaten(datei: str, zutaten: dict, fehler: list[str]) -> None:
    _pruefe_ids(datei, "kategorien", zutaten["kategorien"], fehler)
    _pruefe_ids(datei, "zutaten", zutaten["zutaten"], fehler)
    kategorien = {k["id"] for k in zutaten["kategorien"]}
    for nr, zutat in enumerate(zutaten["zutaten"]):
        if zutat["kategorie"] not in kategorien:
            fehler.append(
                _meldung(
                    datei,
                    f"zutaten[{nr + 1}].kategorie",
                    f"Kategorie „{zutat['kategorie']}“ gibt es nicht",
                )
            )


def _pruefe_komponente(
    datei: str,
    komp: dict,
    geraet: dict | None,
    zutaten_ids: set[str] | None,
    komponenten_ids: set[str],
    fehler: list[str],
) -> None:
    grenzen = geraet["betriebsarten"] if geraet else None

    def klima(feld: str, garklima: dict) -> None:
        if grenzen:
            _temperatur_pruefen(
                datei,
                feld,
                garklima["temperatur"],
                garklima["betriebsart"],
                grenzen,
                fehler,
            )
        else:
            _bereich_ok(datei, feld, garklima["temperatur"], fehler)

    if "garklima" in komp:
        klima("garklima.temperatur", komp["garklima"])
    if "garzeit" in komp:
        _bereich_ok(datei, "garzeit", komp["garzeit"], fehler)
    for nr, phase in enumerate(komp.get("phasen", [])):
        klima(f"phasen[{nr + 1}].garklima.temperatur", phase["garklima"])
        _bereich_ok(datei, f"phasen[{nr + 1}].garzeit", phase["garzeit"], fehler)
    regenerieren = komp.get("regenerieren")
    if regenerieren:
        klima(
            "regenerieren.temperatur",
            {
                "temperatur": regenerieren["temperatur"],
                "betriebsart": geraet["regenerieren"]["garklima"]["betriebsart"]
                if geraet
                else None,
            },
        )
        _bereich_ok(datei, "regenerieren.zeit", regenerieren["zeit"], fehler)
    if zutaten_ids is not None:
        for nr, eintrag in enumerate(komp["zutaten"]):
            if eintrag["zutat"] not in zutaten_ids:
                fehler.append(
                    _meldung(
                        datei,
                        f"zutaten[{nr + 1}].zutat",
                        f"Zutat „{eintrag['zutat']}“ gibt es nicht",
                    )
                )
    for nr, ziel in enumerate(komp.get("passt_zu", [])):
        if ziel not in komponenten_ids:
            fehler.append(
                _meldung(
                    datei,
                    f"passt_zu[{nr + 1}]",
                    f"Komponente „{ziel}“ gibt es nicht",
                )
            )
    art = komp.get("behaelter", {}).get("art")
    if geraet and art is not None and art not in geraet["behaelter"]:
        fehler.append(
            _meldung(
                datei,
                "behaelter.art",
                f"Behälterart „{art}“ gibt es nicht in geraet.yaml",
            )
        )


def _pruefe_menues(
    datei: str,
    menues: dict,
    komponenten: dict[str, dict],
    komponenten_ids: set[str],
    fehler: list[str],
) -> None:
    _pruefe_ids(datei, "menues", menues["menues"], fehler)
    for nr, menue in enumerate(menues["menues"], start=1):
        haupt = menue["hauptgericht"]
        if haupt not in komponenten_ids:
            fehler.append(
                _meldung(
                    datei,
                    f"menues[{nr}].hauptgericht",
                    f"Komponente „{haupt}“ gibt es nicht",
                )
            )
        elif haupt in komponenten and komponenten[haupt]["rolle"] != "hauptgericht":
            fehler.append(
                _meldung(
                    datei,
                    f"menues[{nr}].hauptgericht",
                    f"„{haupt}“ hat die Rolle „{komponenten[haupt]['rolle']}“,"
                    " nicht „hauptgericht“",
                )
            )
        for pos, ziel in enumerate(menue["komponenten"], start=1):
            if ziel not in komponenten_ids:
                fehler.append(
                    _meldung(
                        datei,
                        f"menues[{nr}].komponenten[{pos}]",
                        f"Komponente „{ziel}“ gibt es nicht",
                    )
                )
        for pos, ziel in enumerate(menue.get("vortag", []), start=1):
            feld = f"menues[{nr}].vortag[{pos}]"
            if ziel not in komponenten_ids:
                fehler.append(
                    _meldung(datei, feld, f"Komponente „{ziel}“ gibt es nicht")
                )
                continue
            if ziel != haupt and ziel not in menue["komponenten"]:
                fehler.append(
                    _meldung(datei, feld, f"„{ziel}“ gehört nicht zu diesem Menü")
                )
            if ziel in komponenten and not komponenten[ziel].get("vorgaren_moeglich"):
                fehler.append(
                    _meldung(datei, feld, f"„{ziel}“ hat nicht vorgaren_moeglich: true")
                )


def _lade_schema(schema_dir: Path, name: str) -> dict:
    return json.loads((schema_dir / f"{name}.json").read_text(encoding="utf-8"))


def _lese_und_pruefe(
    root: Path, datei: str, schema: dict, fehler: list[str]
) -> Any | None:
    """Liest eine Datei und prüft sie gegen das Schema; None bei Fehlern."""
    if not (root / datei).is_file():
        fehler.append(_meldung(datei, "(Datei)", "Datei fehlt"))
        return None
    daten, problem = _lies_yaml(root, datei)
    if problem:
        fehler.append(problem)
        return None
    meldungen = _schema_fehler(datei, daten, schema)
    fehler.extend(meldungen)
    return None if meldungen else daten


def validate(root: Path, schema_dir: Path = SCHEMA_DIR) -> list[str]:
    """Prüft den Ordner ``root`` und gibt alle Fehlermeldungen zurück."""
    root = Path(root)
    fehler: list[str] = []

    geraet = _lese_und_pruefe(
        root, "geraet.yaml", _lade_schema(schema_dir, "geraet"), fehler
    )
    zutaten = _lese_und_pruefe(
        root, "zutaten.yaml", _lade_schema(schema_dir, "zutaten"), fehler
    )

    komp_schema = _lade_schema(schema_dir, "komponente")
    komponenten: dict[str, dict] = {}  # gültige Komponenten nach id
    komp_dateien: dict[str, str] = {}  # id -> Datei (erste gewinnt)
    komponenten_ids: set[str] = set()  # alle bekannten ids, auch ungültige Dateien
    gueltige: list[tuple[str, dict]] = []
    ordner = root / "komponenten"
    if not ordner.is_dir():
        fehler.append(_meldung("komponenten/", "(Datei)", "Ordner fehlt"))
    else:
        for pfad in sorted(ordner.iterdir()):
            if pfad.name.startswith("."):
                continue
            datei = f"komponenten/{pfad.name}"
            if pfad.is_dir():
                fehler.append(
                    _meldung(f"{datei}/", "(Datei)", "Unterordner sind nicht erlaubt")
                )
                continue
            if pfad.suffix != ".yaml":
                fehler.append(
                    _meldung(datei, "(Datei)", "Dateiname muss auf .yaml enden")
                )
                continue
            komponenten_ids.add(pfad.stem)
            komp = _lese_und_pruefe(root, datei, komp_schema, fehler)
            if komp is None:
                continue
            komponenten_ids.add(komp["id"])
            gueltige.append((datei, komp))

    menues = _lese_und_pruefe(
        root, "menues.yaml", _lade_schema(schema_dir, "menues"), fehler
    )

    # Schritt 3: Verweise und Bereiche, nur für gültige Dateien.
    if geraet:
        _pruefe_geraet("geraet.yaml", geraet, fehler)
    if zutaten:
        _pruefe_zutaten("zutaten.yaml", zutaten, fehler)
    zutaten_ids = {z["id"] for z in zutaten["zutaten"]} if zutaten else None
    for datei, komp in gueltige:
        pfad_id = Path(datei).stem
        if komp["id"] in komp_dateien:
            fehler.append(
                _meldung(
                    datei,
                    "id",
                    f"„{komp['id']}“ gibt es schon in {komp_dateien[komp['id']]}",
                )
            )
        else:
            komp_dateien[komp["id"]] = datei
            komponenten[komp["id"]] = komp
        if komp["id"] != pfad_id:
            fehler.append(
                _meldung(
                    datei,
                    "id",
                    f"„{komp['id']}“ passt nicht zum Dateinamen"
                    f" (erwartet: {komp['id']}.yaml)",
                )
            )
        _pruefe_komponente(datei, komp, geraet, zutaten_ids, komponenten_ids, fehler)
    if menues:
        _pruefe_menues("menues.yaml", menues, komponenten, komponenten_ids, fehler)

    return fehler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prüft die Rezeptdaten.")
    parser.add_argument(
        "ordner",
        nargs="?",
        type=Path,
        default=REPO_ROOT,
        help="Ordner mit den Rezeptdaten (Standard: dieses Daten-Repo)",
    )
    args = parser.parse_args(argv)
    ordner: Path = args.ordner

    fehler = validate(ordner)
    if fehler:
        for zeile in fehler:
            print(zeile)
        print(f"{len(fehler)} Fehler gefunden.")
        return 1

    anzahl_komp = len(list((ordner / "komponenten").glob("*.yaml")))
    zutaten = yaml.safe_load((ordner / "zutaten.yaml").read_text(encoding="utf-8"))
    menues = yaml.safe_load((ordner / "menues.yaml").read_text(encoding="utf-8"))
    print(
        f"Rezeptdaten gültig – Komponenten: {anzahl_komp},"
        f" Zutaten: {len(zutaten['zutaten'])}, Menüs: {len(menues['menues'])}"
    )
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
