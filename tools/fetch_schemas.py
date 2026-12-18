"""Vendor the Microsoft Fabric JSON schemas used by PBIP/PBIR files (run rarely, commit result)."""
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

RAW = "https://raw.githubusercontent.com/microsoft/json-schemas/main/"
ID = "https://developer.microsoft.com/json-schemas/"
ROOTS = [
    "fabric/item/report/definition/report/3.0.0/schema.json",
    "fabric/item/report/definition/page/2.0.0/schema.json",
    "fabric/item/report/definition/visualContainer/2.4.0/schema.json",
    "fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
    "fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
    "fabric/pbip/pbipProperties/1.0.0/schema.json",
    "fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "fabric/item/report/definitionProperties/2.0.0/schema.json",
    "fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
]


def main(dest: Path) -> None:
    todo, seen = list(ROOTS), set()
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        text = urllib.request.urlopen(RAW + rel, timeout=60).read().decode()
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        base = ID + rel
        for ref in re.findall(r'"\$ref"\s*:\s*"([^"#][^"]*)"', text):
            todo.append(urljoin(base, ref.split("#")[0])[len(ID):])
    print(f"{len(seen)} schemas written to {dest}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "schemas")
