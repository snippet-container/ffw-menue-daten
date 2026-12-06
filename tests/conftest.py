"""Gemeinsame Hilfen: Testdaten kopieren, YAML lesen und schreiben."""

import shutil
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
TESTDATEN = Path(__file__).resolve().parent / "daten"

# scripts/validate.py ist kein Paket, aber als Modul importierbar.
sys.path.insert(0, str(REPO_ROOT / "scripts"))


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def daten(tmp_path: Path) -> Path:
    """Kopie des gültigen Testdatensatzes; jeder Test darf sie verfälschen."""
    ziel = tmp_path / "daten"
    shutil.copytree(TESTDATEN, ziel)
    return ziel


@pytest.fixture
def lade():
    def _lade(pfad: Path):
        return yaml.safe_load(pfad.read_text(encoding="utf-8"))

    return _lade


@pytest.fixture
def schreibe():
    def _schreibe(pfad: Path, inhalt) -> None:
        pfad.write_text(
            yaml.safe_dump(inhalt, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )

    return _schreibe
