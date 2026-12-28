from app import cities, hdi


def test_hdi_takes_the_latest_year_for_countries_only():
    text = "iso3,country,hdi_2024,hdi_2025\nIND,India,0.69,0.7\nZZK.WORLD,World,0.7,0.75\n"
    found = hdi.ranking(text, {"IND": "India"})
    assert found["rows"] == [{"name": "India", "value": 0.7, "year": "2025"}]


def test_cities_are_sorted_and_keep_their_country():
    table = {"columns": ["City", "Country", "UN 2025 Population"], "rows": [
        ["Delhi", "India", "30,222,405"], ["Jakarta", "Indonesia", "41,913,860"], ["X", "Y", "—"]]}
    found = cities.ranking(*cities.LISTS[0], [table])
    assert [(r["name"], r["detail"]) for r in found["rows"]] == [("Jakarta", "Indonesia"), ("Delhi", "India")]
