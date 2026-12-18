"""Vendor the Microsoft Fabric JSON schemas used by PBIP/PBIR files (run rarely, commit result)."""
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

RAW = "https://raw.githubusercontent.com/microsoft/json-schemas/main/"
ID = "https://developer.microsoft.com/json-schemas/"
SCHEMA_REF = re.compile(r'"\$schema"\s*:\s*"' + re.escape(ID) + r'([^"]+/schema\.json)"')
SKIP = {".venv", ".git", "tools", ".superpowers", "node_modules"}


def schemas_used_by(project: Path) -> list[str]:
    """Every Microsoft schema path referenced by a $schema in the project's files."""
    found: set[str] = set()
    for f in project.rglob("*"):
        if f.is_file() and not SKIP & set(f.relative_to(project).parts) and f.stat().st_size < 2_000_000:
            try:
                found.update(SCHEMA_REF.findall(f.read_text(encoding="utf-8")))
            except UnicodeDecodeError:
                continue
    return sorted(found)


def closest_published(rel: str, exists) -> str | None:
    """rel, or the nearest earlier minor version of the same schema that is published.

    Power BI Desktop can write schema versions Microsoft has not published yet.
    """
    head, version, tail = re.match(r"(.*/)(\d+\.\d+\.\d+)(/[^/]+\.json)$", rel).groups()
    major, minor, _ = (int(x) for x in version.split("."))
    for m in range(minor, -1, -1):
        candidate = f"{head}{major}.{m}.0{tail}"
        if exists(candidate):
            return candidate
    return None


def _exists(rel: str) -> bool:
    try:
        urllib.request.urlopen(urllib.request.Request(RAW + rel, method="HEAD"), timeout=60)
        return True
    except urllib.error.HTTPError:
        return False


def main(dest: Path, project: Path) -> None:
    todo, seen = schemas_used_by(project), set()
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        actual = closest_published(rel, _exists)
        if actual is None:
            raise SystemExit(f"no published schema for {rel}")
        if actual != rel:
            print(f"note: {rel} not published; using {actual}")
        text = urllib.request.urlopen(RAW + actual, timeout=60).read().decode()
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        base = ID + rel
        for ref in re.findall(r'"\$ref"\s*:\s*"([^"#][^"]*)"', text):
            todo.append(urljoin(base, ref.split("#")[0])[len(ID):])
    print(f"{len(seen)} schemas written to {dest}")


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else here / "schemas", here.parent)
