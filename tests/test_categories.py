from collect.categories import load_category_map


def test_category_csv_maps_every_order_number_once():
    m = load_category_map()
    assert len(m) == 75
    assert m["058600"] == "1" and m["058604"] == "4" and m["058673"] == "1"
    assert m["058671"] == "28"
    assert len(set(m.values())) == 20
