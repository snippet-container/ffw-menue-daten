import subprocess
import sys

from validate import main, validate


def test_repo_data_is_valid(repo_root):
    assert validate(repo_root) == []


def test_main_exit_code_0_for_valid_data(daten, capsys):
    assert main([str(daten)]) == 0

    ausgabe = capsys.readouterr().out
    assert "Rezeptdaten gültig – Komponenten: 4, Zutaten: 4, Menüs: 2" in ausgabe


def test_main_exit_code_1_and_prints_all_errors(daten, lade, schreibe, capsys):
    zutaten = lade(daten / "zutaten.yaml")
    zutaten["zutaten"][3]["kategorie"] = "kaese"
    schreibe(daten / "zutaten.yaml", zutaten)
    kartoffeln = lade(daten / "komponenten" / "rosmarinkartoffeln.yaml")
    kartoffeln["garzeit"] = [150, 120]
    schreibe(daten / "komponenten" / "rosmarinkartoffeln.yaml", kartoffeln)
    menues = lade(daten / "menues.yaml")
    menues["menues"][0]["hauptgericht"] = "schnitzel"
    schreibe(daten / "menues.yaml", menues)

    assert main([str(daten)]) == 1

    zeilen = capsys.readouterr().out.strip().splitlines()
    assert (
        "zutaten.yaml: zutaten[4].kategorie – Kategorie „kaese“ gibt es nicht" in zeilen
    )
    assert (
        "komponenten/rosmarinkartoffeln.yaml: garzeit"
        " – „von“ (150) ist größer als „bis“ (120)" in zeilen
    )
    assert (
        "menues.yaml: menues[1].hauptgericht – Komponente „schnitzel“ gibt es nicht"
        in zeilen
    )
    assert zeilen[-1] == "3 Fehler gefunden."


def test_script_runs_from_command_line(daten, lade, schreibe, repo_root):
    kartoffeln = lade(daten / "komponenten" / "rosmarinkartoffeln.yaml")
    kartoffeln["garzeit"] = [150, 120]
    schreibe(daten / "komponenten" / "rosmarinkartoffeln.yaml", kartoffeln)

    ergebnis = subprocess.run(
        [sys.executable, "scripts/validate.py", str(daten)],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    assert ergebnis.returncode == 1
    assert (
        "komponenten/rosmarinkartoffeln.yaml: garzeit"
        " – „von“ (150) ist größer als „bis“ (120)" in ergebnis.stdout
    )
