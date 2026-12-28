from app import colleges


def test_reads_scored_top_tens_only():
    columns = ["Rank", "Name", "City", "NIRF Score"]
    tables = [
        {"headings": "Latest ranking (2025) > Medical (Top 10)", "columns": columns,
         "rows": [["1", "AIIMS", "New Delhi", "91.80"]]},
        {"headings": "Latest ranking (2025) > Law (Top 10)", "columns": columns[:3], "rows": []},
    ]
    (medical,) = colleges.rankings(tables)
    assert medical["id"] == "india-medical" and "NIRF 2025" in medical["method"]
    assert medical["rows"] == [{"name": "AIIMS", "value": 91.8, "detail": "New Delhi"}]
