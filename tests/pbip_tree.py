"""Builds a minimal valid PBIP tree for checker tests."""
import json
from pathlib import Path

S = "https://developer.microsoft.com/json-schemas/fabric/"


def write(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data if isinstance(data, str) else json.dumps(data, indent=2), encoding="utf-8")


def visual(field_entity="Quota", field_prop="Balance", name="v1"):
    return {
        "$schema": S + "item/report/definition/visualContainer/2.13.0/schema.json",
        "name": name,
        "position": {"x": 0, "y": 0, "width": 200, "height": 100},
        "visual": {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [{
                "field": {"Measure": {"Expression": {"SourceRef": {"Entity": field_entity}},
                                      "Property": field_prop}},
                "queryRef": f"{field_entity}.{field_prop}"}]}}},
        },
    }


def make_valid(root: Path) -> Path:
    write(root / "Demo.pbip", {
        "$schema": S + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": "Demo.Report"}}]})
    rep = root / "Demo.Report"
    write(rep / "definition.pbir", {
        "$schema": S + "item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
        "datasetReference": {"byPath": {"path": "../Demo.SemanticModel"}}})
    d = rep / "definition"
    write(d / "version.json", {"$schema": S + "item/report/definition/versionMetadata/1.0.0/schema.json",
                               "version": "2.0.0"})
    write(d / "report.json", {"$schema": S + "item/report/definition/report/3.3.0/schema.json",
                              "themeCollection": {}})
    write(d / "pages" / "pages.json", {"$schema": S + "item/report/definition/pagesMetadata/1.1.0/schema.json",
                                       "pageOrder": ["p1"], "activePageName": "p1"})
    write(d / "pages" / "p1" / "page.json", {
        "$schema": S + "item/report/definition/page/2.1.0/schema.json",
        "name": "p1", "displayName": "Overview", "displayOption": "FitToPage",
        "height": 720, "width": 1280})
    write(d / "pages" / "p1" / "visuals" / "v1" / "visual.json", visual())
    sm = root / "Demo.SemanticModel"
    write(sm / "definition.pbism", {
        "$schema": S + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2"})
    write(sm / "definition" / "tables" / "Quota.tmdl",
          "table Quota\n\n\tcolumn order_number\n\t\tdataType: string\n\t\tsourceColumn: order_number\n\n"
          "\tmeasure Balance = SUM ( Quota[balance] )\n")
    write(sm / "definition" / "tables" / "Origin.tmdl",
          "table Origin\n\n\tcolumn order_number\n\t\tdataType: string\n\t\tsourceColumn: order_number\n")
    write(sm / "definition" / "relationships.tmdl",
          "relationship r1\n\tfromColumn: Quota.order_number\n\ttoColumn: Origin.order_number\n")
    return root
