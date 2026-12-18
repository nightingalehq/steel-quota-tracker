import subprocess

from tests.pbip_tree import S, make_valid, visual, write
from tools.check_pbip import check


def test_valid_tree_has_no_errors(tmp_path):
    assert check(make_valid(tmp_path)) == []


def test_invalid_json_reported(tmp_path):
    make_valid(tmp_path)
    (tmp_path / "Demo.Report/definition/pages/p1/page.json").write_text("{nope")
    assert any("page.json" in e and "invalid JSON" in e for e in check(tmp_path))


def test_schema_violation_reported(tmp_path):
    make_valid(tmp_path)
    p = tmp_path / "Demo.Report/definition/pages/p1/page.json"
    write(p, {"$schema": S + "item/report/definition/page/2.0.0/schema.json", "name": "p1",
              "displayOption": "FitToPage"})
    assert any("page.json" in e and "displayName" in e for e in check(tmp_path))


def test_pbip_points_to_missing_folder(tmp_path):
    make_valid(tmp_path)
    (tmp_path / "Demo.pbip").write_text(
        (tmp_path / "Demo.pbip").read_text().replace("Demo.Report", "Gone.Report"))
    assert any("Gone.Report" in e and "does not exist" in e for e in check(tmp_path))


def test_visual_references_unknown_field(tmp_path):
    make_valid(tmp_path)
    write(tmp_path / "Demo.Report/definition/pages/p1/visuals/v1/visual.json", visual(field_prop="Nope"))
    assert any("Quota.Nope" in e for e in check(tmp_path))


def test_relationship_references_unknown_column(tmp_path):
    make_valid(tmp_path)
    rel = tmp_path / "Demo.SemanticModel/definition/relationships.tmdl"
    rel.write_text(rel.read_text().replace("Origin.order_number", "Origin.missing"))
    assert any("Origin.missing" in e and "relationship" in e for e in check(tmp_path))


def test_tracked_cache_abf_reported(tmp_path):
    make_valid(tmp_path)
    (tmp_path / "Demo.SemanticModel/.pbi").mkdir()
    (tmp_path / "Demo.SemanticModel/.pbi/cache.abf").write_bytes(b"x")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "-f", "-A"], cwd=tmp_path, check=True)
    assert any("cache.abf" in e and "tracked" in e for e in check(tmp_path))


def test_hardcoded_url_in_table_partition_reported(tmp_path):
    make_valid(tmp_path)
    t = tmp_path / "Demo.SemanticModel/definition/tables/Quota.tmdl"
    t.write_text(t.read_text() + '\n\tpartition Quota = m\n\t\tsource = Web.Contents("https://example.com/x.csv")\n')
    assert any("Quota.tmdl" in e and "hard-coded URL" in e and "DataPath" in e for e in check(tmp_path))


def test_platform_file_is_schema_checked(tmp_path):
    make_valid(tmp_path)
    good = {"$schema": S + "gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": "Report", "displayName": "Demo"},
            "config": {"version": "2.0", "logicalId": "0d4f49fa-899b-4976-87f9-8dc3f8984a79"}}
    write(tmp_path / "Demo.Report/.platform", good)
    assert check(tmp_path) == []
    write(tmp_path / "Demo.Report/.platform", {k: v for k, v in good.items() if k != "metadata"})
    assert any(".platform" in e and "metadata" in e for e in check(tmp_path))


def test_measure_and_column_with_same_name_reported(tmp_path):
    make_valid(tmp_path)
    t = tmp_path / "Demo.SemanticModel/definition/tables/Quota.tmdl"
    t.write_text(t.read_text() + "\n\tcolumn balance\n\t\tdataType: double\n\t\tsourceColumn: balance\n")
    errs = check(tmp_path)
    assert any("Quota" in e and "Balance" in e and "balance" in e and "case-insensitive" in e for e in errs)


def test_newer_unpublished_schema_version_still_validated_against_closest(tmp_path):
    """Desktop writes schema versions Microsoft has not published; fall back, but keep checking content."""
    make_valid(tmp_path)
    p = tmp_path / "Demo.Report/definition/pages/p1/page.json"
    page = {"$schema": S + "item/report/definition/page/2.0.0/schema.json", "name": "p1",
            "displayName": "Overview", "displayOption": "FitToPage"}
    # same version as vendored but pretend the file's own $schema says it is newer: copy vendored 2.0.0 as 2.99.0
    import shutil

    from tools import check_pbip

    src = check_pbip.SCHEMA_DIR / "fabric/item/report/definition/page/2.0.0"
    dst = check_pbip.SCHEMA_DIR / "fabric/item/report/definition/page/2.99.0"
    shutil.copytree(src, dst)
    try:
        write(p, {**page, "$schema": S + "item/report/definition/page/2.99.0/schema.json"})
        assert check(tmp_path) == []
        bad = {k: v for k, v in page.items() if k != "displayName"}
        write(p, {**bad, "$schema": S + "item/report/definition/page/2.99.0/schema.json"})
        assert any("displayName" in e for e in check(tmp_path))
    finally:
        shutil.rmtree(dst)
