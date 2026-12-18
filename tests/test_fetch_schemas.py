from tests.pbip_tree import make_valid
from tools.fetch_schemas import schemas_used_by


def test_schemas_used_by_lists_every_schema_in_the_project(tmp_path):
    make_valid(tmp_path)
    used = schemas_used_by(tmp_path)
    assert "fabric/item/report/definition/visualContainer/2.4.0/schema.json" in used
    assert "fabric/pbip/pbipProperties/1.0.0/schema.json" in used
    assert all(u.startswith("fabric/") and u.endswith("/schema.json") for u in used)
    assert used == sorted(set(used))


def test_closest_published_falls_back_to_earlier_minor_versions():
    from tools.fetch_schemas import closest_published

    published = {"fabric/x/y/3.3.0/schema.json", "fabric/x/y/2.9.0/schema.json"}
    exists = published.__contains__
    assert closest_published("fabric/x/y/3.5.0/schema.json", exists) == "fabric/x/y/3.3.0/schema.json"
    assert closest_published("fabric/x/y/3.3.0/schema.json", exists) == "fabric/x/y/3.3.0/schema.json"
    assert closest_published("fabric/x/y/4.0.0/schema.json", exists) is None
