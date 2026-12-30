# coding: utf-8
from datetime import datetime, timezone

import pytest

from delta_trace_db.query.util_csv import UtilCsv


def cell_of(v):
    """The cell of a single value written by UtilCsv.from_items."""
    return UtilCsv.from_items([{"v": v}]).split("\r\n")[1]


def test_from_items_writes_values_quotes_and_nested_json():
    items = [
        {"id": 1, "name": "Alice", "active": True, "score": 1e16},
        {
            "id": 2,
            "name": 'Bob, "B"\nJr.',
            "note": None,
            "address": {"city": "東京", "geo": {"lat": 35.5, "tags": ["a", "b"]}},
        },
        {"id": 3, "small": 0.00001},
    ]
    csv = UtilCsv.from_items(items)
    assert csv == (
        'id,name,active,score,note,address,small\r\n'
        '1,Alice,true,10000000000000000.0,,,\r\n'
        '2,"Bob, ""B""\nJr.",,,,"{""city"":""東京"",""geo"":{""lat"":35.5,""tags"":[""a"",""b""]}}",\r\n'
        '3,,,,,,0.00001\r\n'
    )
    assert UtilCsv.to_items(csv)[1] == {
        "id": "2",
        "name": 'Bob, "B"\nJr.',
        "active": "",
        "score": "",
        "note": "",
        "address": '{"city":"東京","geo":{"lat":35.5,"tags":["a","b"]}}',
        "small": "",
    }


def test_from_items_writes_floats_without_exponent():
    cases = [
        (0.1, "0.1"),
        (1 / 3, "0.3333333333333333"),
        (1.0, "1.0"),
        (-0.0, "-0.0"),
        (1e16, "10000000000000000.0"),
        (1e21, "1000000000000000000000.0"),
        (1.25e22, "12500000000000000000000.0"),
        (1e-7, "0.0000001"),
        (1.5e-7, "0.00000015"),
        (-1e-5, "-0.00001"),
        (5e-324, "0." + "0" * 323 + "5"),
        (1.7976931348623157e308, "17976931348623157" + "0" * 292 + ".0"),
        (float("inf"), "Infinity"),
        (float("-inf"), "-Infinity"),
        (float("nan"), "NaN"),
    ]
    for v, expected in cases:
        assert cell_of(v) == expected, v
    # dict とリストの中は、データベースの to_dict と同じ形。
    assert cell_of({"a": [1.5, float("nan"), float("-inf")]}) \
        == '"{""a"":[1.5,{""$float"":""NaN""},{""$float"":""-Infinity""}]}"'


def test_from_items_raises_for_values_that_cannot_be_converted():
    with pytest.raises(ValueError):
        cell_of(datetime(2026, 1, 1, tzinfo=timezone.utc))
    with pytest.raises(ValueError):
        cell_of({"a": datetime(2026, 1, 1, tzinfo=timezone.utc)})


def test_from_items_returns_an_empty_text_without_columns():
    assert UtilCsv.from_items([]) == ""
    assert UtilCsv.from_items([{}]) == ""


def test_an_empty_value_in_a_single_column_is_kept_when_read_back():
    csv = UtilCsv.from_items([{"a": "x"}, {"a": ""}, {"a": None}])
    assert csv == 'a\r\nx\r\n""\r\n""\r\n'
    assert UtilCsv.to_items(csv) == [{"a": "x"}, {"a": ""}, {"a": ""}]
    assert UtilCsv.to_items("a\nx\n\n\n") == [{"a": "x"}]
