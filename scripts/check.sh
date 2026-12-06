#!/usr/bin/env bash
# Das Gate des Daten-Repos: ruff, pytest, Validierung der echten Daten.
# Bei „check“ laufen alle Schritte; der Exit-Code ist ungleich 0, wenn einer fehlschlug.
# Aufruf: scripts/check.sh [check|lint|test|validate]   (Standard: check)
set -euo pipefail
cd "$(dirname "$0")/.."

lint() {
    # set -e greift in Funktionen links von „||“ nicht: Exit-Codes selbst sammeln.
    local s=0
    uvx ruff check --no-cache . || s=1
    uvx ruff format --check --no-cache . || s=1
    return "$s"
}

test_() {
    uv run --with pytest --with pyyaml --with jsonschema pytest
}

validate() {
    uv run scripts/validate.py
}

case "${1:-check}" in
    lint) lint ;;
    test) test_ ;;
    validate) validate ;;
    check)
        # Alle Schritte laufen immer; die Validierung zuerst, damit bei einem
        # Datenfehler alle Meldungen im Log stehen.
        status=0
        validate || status=1
        lint || status=1
        test_ || status=1
        exit "$status"
        ;;
    *) echo "Unbekanntes Ziel: $1 (erlaubt: check, lint, test, validate)" >&2; exit 2 ;;
esac
