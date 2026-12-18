"""Structural checks for a PBIP repo: JSON schemas, folder links, field references, hygiene.

Usage: python tools/check_pbip.py [root]   (exit 1 if any problem is found)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft7Validator
from referencing import Registry, Resource

SCHEMA_DIR = Path(__file__).parent / "schemas"
ID_PREFIX = "https://developer.microsoft.com/json-schemas/"
IGNORED_DIRS = {".venv", ".git", "node_modules", ".superpowers"}


def _retrieve(uri: str) -> Resource:
    return Resource.from_contents(json.loads((SCHEMA_DIR / uri[len(ID_PREFIX):]).read_text("utf-8")))


_REGISTRY = Registry(retrieve=_retrieve)


def _walk(root: Path, pattern: str):
    return [p for p in root.rglob(pattern) if not IGNORED_DIRS & set(p.relative_to(root).parts)]


def _load(path: Path, root: Path, errors: list[str]):
    rel = path.relative_to(root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        errors.append(f"{rel}: invalid JSON ({exc})")
        return None
    schema_url = data.get("$schema") if isinstance(data, dict) else None
    if not schema_url or not schema_url.startswith(ID_PREFIX):
        errors.append(f"{rel}: missing or unknown $schema")
        return data
    local = SCHEMA_DIR / schema_url[len(ID_PREFIX):]
    if not local.exists():
        errors.append(f"{rel}: schema not vendored ({schema_url}); run tools/fetch_schemas.py")
        return data
    schema = json.loads(local.read_text("utf-8"))
    # A fallback copy (newer version not yet published) carries its own older $schema URL.
    checked = {**data, "$schema": schema.get("$id", schema_url)}
    for err in sorted(Draft7Validator(schema, registry=_REGISTRY).iter_errors(checked), key=str):
        where = "/".join(str(p) for p in err.absolute_path) or "(root)"
        errors.append(f"{rel}: schema violation at {where}: {err.message[:200]}")
    return data


def _unq(s: str) -> str:
    s = s.strip()
    return s[1:-1].replace("''", "'") if len(s) > 1 and s[0] == s[-1] == "'" else s


def parse_tmdl_tables(model_def: Path) -> dict[str, set[str]]:
    """{table: {column and measure names}} from definition/tables/*.tmdl."""
    tables: dict[str, set[str]] = {}
    for f in sorted((model_def / "tables").glob("*.tmdl")):
        current = None
        for line in f.read_text("utf-8").splitlines():
            m = re.match(r"^table\s+(.+?)\s*$", line)
            if m:
                current = _unq(m.group(1))
                tables[current] = set()
                continue
            m = re.match(r"^(?:\t|    )(column|measure)\s+('(?:[^']|'')+'|[^\s=]+)", line)
            if m and current:
                tables[current].add(_unq(m.group(2)))
    return tables


def duplicate_names(model_def: Path) -> list[str]:
    """Columns and measures of one table that differ only by case (Power BI names are case-insensitive)."""
    problems = []
    for f in sorted((model_def / "tables").glob("*.tmdl")):
        seen: dict[str, str] = {}
        table = f.stem
        for line in f.read_text("utf-8").splitlines():
            m = re.match(r"^table\s+(.+?)\s*$", line)
            if m:
                table = _unq(m.group(1))
            m = re.match(r"^(?:\t|    )(column|measure)\s+('(?:[^']|'')+'|[^\s=]+)", line)
            if not m:
                continue
            name = _unq(m.group(2))
            if name.lower() in seen:
                problems.append(
                    f"{table}: '{seen[name.lower()]}' and '{name}' clash (names are case-insensitive)"
                )
            seen[name.lower()] = name
    return problems


def _field_refs(node, out: set[tuple[str, str]]) -> None:
    if isinstance(node, dict):
        ent = node.get("Expression", {}).get("SourceRef", {}).get("Entity") if isinstance(
            node.get("Expression"), dict) else None
        if ent and "Property" in node:
            out.add((ent, node["Property"]))
        for v in node.values():
            _field_refs(v, out)
    elif isinstance(node, list):
        for v in node:
            _field_refs(v, out)


def _check_model(sm: Path, root: Path, errors: list[str]) -> dict[str, set[str]]:
    pbism = sm / "definition.pbism"
    if pbism.exists():
        _load(pbism, root, errors)
    else:
        errors.append(f"{sm.relative_to(root)}: definition.pbism missing")
    mdef = sm / "definition"
    tables = parse_tmdl_tables(mdef) if mdef.exists() else {}
    for f in sorted((mdef / "tables").glob("*.tmdl")):
        if re.search(r"https?://", f.read_text("utf-8")):
            errors.append(f"{f.relative_to(root)}: hard-coded URL in a table; source data through DataPath")
    errors += [f"{sm.relative_to(root)}: {p}" for p in duplicate_names(mdef)]
    rels = mdef / "relationships.tmdl"
    if rels.exists():
        for line in rels.read_text("utf-8").splitlines():
            m = re.match(r"^\s+(?:from|to)Column:\s*(.+?)\s*$", line)
            if not m:
                continue
            ref = m.group(1)
            mm = re.match(r"^('(?:[^']|'')+'|[^.]+)\.('(?:[^']|'')+'|.+)$", ref)
            t, c = (_unq(mm.group(1)), _unq(mm.group(2))) if mm else ("", "")
            if c not in tables.get(t, set()):
                errors.append(f"relationship references unknown column {ref}")
    return tables


def check(root: Path) -> list[str]:
    root = Path(root)
    errors: list[str] = []
    for pbip in _walk(root, "*.pbip"):
        data = _load(pbip, root, errors)
        for art in (data or {}).get("artifacts", []):
            path = art.get("report", {}).get("path")
            if path and not (pbip.parent / path).is_dir():
                errors.append(f"{pbip.name}: report folder {path} does not exist")

    for platform in _walk(root, ".platform"):
        _load(platform, root, errors)

    tables: dict[str, set[str]] = {}
    for sm in {p.parent for p in _walk(root, "definition.pbism")}:
        tables.update(_check_model(sm, root, errors))

    for pbir in _walk(root, "definition.pbir"):
        data = _load(pbir, root, errors)
        ref = ((data or {}).get("datasetReference") or {}).get("byPath", {}).get("path")
        if ref and not (pbir.parent / ref).is_dir():
            errors.append(f"{pbir.relative_to(root)}: semantic model folder {ref} does not exist")
        d = pbir.parent / "definition"
        for name in ("version.json", "report.json"):
            if (d / name).exists():
                _load(d / name, root, errors)
            else:
                errors.append(f"{pbir.parent.name}/definition/{name} missing")
        if (d / "pages" / "pages.json").exists():
            _load(d / "pages" / "pages.json", root, errors)
        for page in _walk(d / "pages", "page.json") if (d / "pages").exists() else []:
            _load(page, root, errors)
        for vis in _walk(d, "visual.json") if d.exists() else []:
            data = _load(vis, root, errors)
            refs: set[tuple[str, str]] = set()
            _field_refs(data, refs)
            for ent, prop in sorted(refs):
                if prop not in tables.get(ent, set()):
                    errors.append(f"{vis.relative_to(root)}: unknown field {ent}.{prop}")

    if (root / ".git").exists():
        out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=False).stdout
        errors += [f"{f}: tracked file must not be committed" for f in out.splitlines()
                   if f.endswith(("cache.abf", "localSettings.json"))]
    return errors


if __name__ == "__main__":
    problems = check(Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd())
    print("\n".join(problems) or "PBIP checks passed")
    sys.exit(1 if problems else 0)
