# coding: utf-8
"""Conversion rules of EnumValueType that must match the Dart version
(test/value_type_consistency_test.dart has the same cases)."""
from datetime import datetime, timezone
from typing import Any, List

import pytest

from delta_trace_db import (DeltaTraceDatabase, EnumValueType, FieldEquals, FieldGreaterThan,
                            FieldGreaterThanOrEqual, FieldLessThanOrEqual, FieldNotEquals, QueryNode,
                            RawQueryBuilder, SingleSort)

UTC2025 = datetime(2025, 1, 1, tzinfo=timezone.utc)


def _sorted(values: List[Any], sort: SingleSort) -> List[int]:
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="x", raw_add_data=[{"i": i, "v": v} for i, v in enumerate(values)]).build())
    r = db.execute_query(RawQueryBuilder.get_all(target="x", sort_obj=sort).build())
    assert r.is_success is True
    return [e["i"] for e in r.result]


def _eq(field_value: Any, value: Any, t: EnumValueType) -> bool:
    return FieldEquals("v", value, v_type=t).evaluate({"v": field_value})


def test_sort_treats_values_that_cannot_be_converted_as_none():
    for t in (EnumValueType.int_, EnumValueType.floatStrict_, EnumValueType.floatEpsilon12_):
        for bad in ("abc", True, "NaN", {"a": 1}):
            assert _sorted(["2", bad, "1"], SingleSort(field="v", v_type=t)) == [2, 0, 1], (t, bad)
            assert _sorted(["2", bad, "1"], SingleSort(field="v", v_type=t, reversed_=True)) == [1, 0, 2], (t, bad)
    assert _sorted(["yes", "maybe", False], SingleSort(field="v", v_type=EnumValueType.boolean_)) == [2, 0, 1]
    assert _sorted(["2025-01-02T00:00:00Z", "abc", "2025-01-01T00:00:00Z"],
                   SingleSort(field="v", v_type=EnumValueType.datetime_)) == [2, 0, 1]


def test_numeric_strings_are_parsed_like_dart():
    assert _eq("0x10", "16", EnumValueType.int_) is True
    assert _eq(" 2 ", "2", EnumValueType.int_) is True
    assert _eq("Infinity", "Infinity", EnumValueType.floatStrict_) is True
    for s in ("1_000", "１２", "99999999999999999999"):
        assert _eq(s, s, EnumValueType.int_) is False, s
    for s in ("1_000", "１２", "inf", "nan"):
        assert _eq(s, s, EnumValueType.floatStrict_) is False, s
    assert _eq(1.5, 1.5, EnumValueType.int_) is False
    assert _eq(True, True, EnumValueType.floatStrict_) is False


def test_boolean_accepts_only_true_false():
    assert _eq("True", True, EnumValueType.boolean_) is True
    assert _eq("yes", "yes", EnumValueType.boolean_) is False


def test_invalid_datetimes_are_conversion_failures():
    for s in ("2025-13-01T00:00:00Z", "2025-02-30T00:00:00Z", "2025-01-01T24:00:00Z",
              "2025-01-01T00:00:00z", "2025-W01-1"):
        assert FieldGreaterThan("v", UTC2025, v_type=EnumValueType.datetime_).evaluate({"v": s}) is False, s
        assert FieldNotEquals("v", UTC2025, v_type=EnumValueType.datetime_).evaluate({"v": s}) is False, s
    assert _eq("2025-01-01T09:00:00+09:00", UTC2025, EnumValueType.datetime_) is True


def test_mixing_naive_and_aware_datetimes_is_a_conversion_failure():
    naive = "2025-01-01T00:00:00"
    assert FieldEquals("v", UTC2025).evaluate({"v": naive}) is False
    assert FieldNotEquals("v", UTC2025).evaluate({"v": naive}) is False
    assert FieldGreaterThanOrEqual("v", UTC2025).evaluate({"v": naive}) is False
    assert FieldLessThanOrEqual("v", UTC2025).evaluate({"v": naive}) is False
    # Naive values are sorted after aware values (treated as None).
    data = ["2025-01-03T00:00:00Z", "2025-01-01T00:00:00", "2025-01-02T00:00:00Z", "2024-01-01T00:00:00", None]
    assert _sorted(data, SingleSort(field="v", v_type=EnumValueType.datetime_)) == [2, 0, 3, 1, 4]
    assert _sorted(data, SingleSort(field="v", v_type=EnumValueType.datetime_, reversed_=True)) == [4, 1, 3, 0, 2]


def test_naive_utc_offset_minutes_resolves_naive_datetimes():
    # "2025-01-01T09:00:00" at UTC+9 is 2025-01-01T00:00:00Z.
    node = FieldEquals("v", UTC2025, v_type=EnumValueType.datetime_, naive_utc_offset_minutes=540)
    assert node.evaluate({"v": "2025-01-01T09:00:00"}) is True
    assert node.evaluate({"v": "2025-01-01T00:00:00Z"}) is True
    assert node.evaluate({"v": "2025-01-01T00:00:00"}) is False
    # A naive compare value is also converted.
    local = FieldGreaterThan("v", datetime(2025, 1, 1, 9), v_type=EnumValueType.datetime_,
                             naive_utc_offset_minutes=540)
    assert local.evaluate({"v": "2025-01-01T00:00:01Z"}) is True
    # Serialization keeps the offset.
    d = node.to_dict()
    assert d["naiveUtcOffsetMinutes"] == 540
    assert QueryNode.from_dict(d).evaluate({"v": "2025-01-01T09:00:00"}) is True
    # Sorting mixed values with an offset. 2025-01-01T00:00:00 at UTC-5 is 05:00Z.
    sort = SingleSort(field="v", v_type=EnumValueType.datetime_, naive_utc_offset_minutes=-300)
    assert _sorted(["2025-01-01T06:00:00Z", "2025-01-01T00:00:00", "2025-01-01T04:00:00Z"], sort) == [2, 1, 0]
    assert SingleSort.from_dict(sort.to_dict()).naive_utc_offset_minutes == -300
    with pytest.raises(ValueError):
        FieldEquals("v", UTC2025, naive_utc_offset_minutes=1440)
    with pytest.raises(ValueError):
        SingleSort(field="v", naive_utc_offset_minutes=-1440)


@pytest.mark.parametrize("value, expected", [
    ("2025-01-01T00:00:00Z", [True, False, True]),
    ("2025-01-01T09:00:00+09:00", [True, False, True]),
    ("2024-12-31T00:00:00Z", [False, True, True]),
    ("2025-01-01", [False, False, False]),
    ("2025-02-29", [False, False, False]),
    ("x", [False, False, False]),
    (None, [False, False, False]),
    (5, [False, False, False]),
])
def test_datetime_compare_value_of_other_types(value, expected):
    """JSON を通しても結果は変わらない。Dart版と同じ結果になる。"""
    item = {"d": "2025-01-01T00:00:00Z"}
    nodes = [n("d", value, v_type=EnumValueType.datetime_)
             for n in (FieldEquals, FieldNotEquals, FieldGreaterThanOrEqual)]
    assert [n.evaluate(item) for n in nodes] == expected
    assert [QueryNode.from_dict(n.to_dict()).evaluate(item) for n in nodes] == expected
