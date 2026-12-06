import json

import pytest
from jsonschema import Draft202012Validator
from validate import validate

SCHEMA_DATEIEN = ["geraet.json", "zutaten.json", "komponente.json", "menues.json"]
DRAFT_2020_12 = "https://json-schema.org/draft/2020-12/schema"


@pytest.mark.parametrize("name", SCHEMA_DATEIEN)
def test_schema_files_are_valid_draft_2020_12(repo_root, name):
    schema = json.loads((repo_root / "schema" / name).read_text(encoding="utf-8"))

    assert schema["$schema"] == DRAFT_2020_12
    Draft202012Validator.check_schema(schema)


def test_valid_example_data_has_no_errors(daten):
    assert validate(daten) == []


def test_zutat_and_komponente_may_share_id(daten):
    meldungen = validate(daten)

    assert not [m for m in meldungen if "doppelt" in m or "gibt es schon" in m]
