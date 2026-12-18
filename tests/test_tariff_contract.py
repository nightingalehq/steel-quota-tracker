"""The tariff M function reads fixed JSON paths; pin them to a real API response."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = json.loads((Path(__file__).parent / "fixtures" / "commodity_7208360000.json").read_text())
M = (ROOT / "SteelQuotas.SemanticModel/definition/expressions.tmdl").read_text()


def test_fixture_has_every_path_the_model_reads():
    inc = FIX["included"]
    m = next(i for i in inc if i["type"] == "measure" and i["relationships"]["measure_type"]["data"]["id"] == "103")
    assert m["attributes"]["import"] is True and "vat" in m["attributes"]
    assert "effective_start_date" in m["attributes"]
    assert {"measure_type", "geographical_area", "duty_expression", "order_number"} <= set(m["relationships"])
    ids = {(i["type"], i["id"]) for i in inc}
    assert ("measure_type", "103") in ids
    assert ("duty_expression", m["relationships"]["duty_expression"]["data"]["id"]) in ids
    assert "description" in next(i for i in inc if i["type"] == "measure_type")["attributes"]
    assert "base" in next(i for i in inc if i["type"] == "duty_expression")["attributes"]


def test_model_filters_to_import_measures_and_spec_measure_types():
    for token in ('[attributes][import] = true', '"103"', '"122"', '"552"', '"554"',
                  "[relationships][measure_type][data][id]", "RelativePath"):
        assert token in M


def test_tariff_row_type_columns_are_all_nullable():
    """Table.FromRecords(..., MissingField.UseNull) rejects non-nullable columns."""
    import re

    body = re.search(r"type table \[(.*?)\],\s*MissingField\.UseNull", M, re.DOTALL).group(1)
    cols = [c.strip() for c in body.replace("\n", " ").split(",") if c.strip()]
    assert len(cols) == 10
    assert [c for c in cols if "nullable" not in c] == []
