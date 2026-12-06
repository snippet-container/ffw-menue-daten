#!/usr/bin/env bash
# Das Gate des Daten-Repos: ruff, pytest, Validierung der echten Daten.
# Aufruf: scripts/check.sh [check|lint|test|validate]   (Standard: check)
set -euo pipefail
cd "$(dirname "$0")/.."

lint() {
    uvx ruff check --no-cache .
    uvx ruff format --check --no-cache .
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
    check) lint; test_; validate ;;
    *) echo "Unbekanntes Ziel: $1 (erlaubt: check, lint, test, validate)" >&2; exit 2 ;;
esac
