# coding: utf-8
"""仕様として確定した動作のテスト。
「Dart版とは異なる」とあるもの以外は、test/specification_test.dart と同じ結果になる。"""
import re

import pytest

from delta_trace_db import (AndNode, DeltaTraceDatabase, EnumQueryType, EnumValueType, FieldEquals, FieldGreaterThan,
                            FieldMatchesRegex, Permission, QueryBuilder, RawQueryBuilder, SingleSort)


def _db(items):
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="c", raw_add_data=items).build())
    return db


def _values(result, key):
    return [e[key] for e in result.result]


@pytest.mark.parametrize("value, text", [
    (1.5, "1.5"),
    (-0.0, "-0.0"),
    (1e16, "10000000000000000.0"),
    (123456789012345680.0, "123456789012345680.0"),
    (1e21, "1e+21"),
    (1.5e300, "1.5e+300"),
    (0.0001, "0.0001"),
    (0.00001, "0.00001"),
    (0.000001, "0.000001"),
    (1e-7, "1e-7"),
    (-1.5e-10, "-1.5e-10"),
    (["x", 1.0, None, True, float("nan")], "[x, 1.0, null, true, NaN]"),
    ({"a": [1], "b": {}}, "{a: [1], b: {}}"),
])
def test_string_notation(value, text):
    assert FieldEquals("a", text, v_type=EnumValueType.string_).evaluate({"a": value}) is True


def test_regular_expressions():
    def matches(pattern, value):
        return FieldMatchesRegex("a", pattern).evaluate({"a": value})

    # ドキュメントで勧めている、両言語で同じ結果になる書き方。
    assert matches(r"^[0-9]+$", "12") is True
    assert matches(r"^[0-9]+$", "１２") is False
    assert matches(r"^[A-Za-z0-9_]+$", "東京") is False
    assert matches(r"^[^,]+$", "東京") is True
    # Dart版とは異なる。
    assert matches(r"^\w+$", "東京") is True
    assert matches(r"^\d+$", "１２") is True
    assert matches(r"a$", "a\n") is True
    assert matches(r"^.$", "😀") is True
    assert matches(r"\Aab", "ab") is True
    with pytest.raises(re.error):
        matches(r"(?<n>a)", "a")


def test_order_of_strings_and_large_numbers():
    assert FieldGreaterThan("a", "Ａ").evaluate({"a": "😀"}) is True
    # Dart版とは異なる。
    assert FieldEquals("a", 9007199254740992.0).evaluate({"a": 9007199254740993}) is False


def test_update_and_delete_permissions_also_allow_reading():
    a = AndNode([])
    for b in (
            RawQueryBuilder.update(target="c", query_node=a, override_data={}, return_data=True),
            RawQueryBuilder.update_one(target="c", query_node=a, override_data={}, return_data=True),
            RawQueryBuilder.delete(target="c", query_node=a, return_data=True),
            RawQueryBuilder.delete_one(target="c", query_node=a, return_data=True),
            RawQueryBuilder.rename_field(target="c", rename_before="a", rename_after="b", return_data=True),
            RawQueryBuilder.mask(target="c", mask_fields=["a"], mask_value=0, return_data=True)):
        q = b.build()
        r = _db([{"a": 1, "v": "x"}]).execute_query(q, {"c": Permission([q.type])})
        assert _values(r, "v") == ["x"], q.type
    # add は、追加したアイテムだけを返す。
    r = _db([{"a": 1, "v": "x"}]).execute_query(
        RawQueryBuilder.add(target="c", raw_add_data=[{"a": 2, "v": "y"}], return_data=True).build(),
        {"c": Permission([EnumQueryType.add])})
    assert _values(r, "v") == ["y"]


def test_field_name_containing_a_dot_must_be_renamed():
    db = DeltaTraceDatabase()
    db.execute_query(QueryBuilder.add_csv(target="c", csv_text="No.,v\n1,x\n").build())

    def count(field):
        return db.execute_query(RawQueryBuilder.search(target="c", query_node=FieldEquals(field, "1")).build()).hit_count

    assert count("No.") == 0
    assert db.execute_query(
        RawQueryBuilder.rename_field(target="c", rename_before="No.", rename_after="no").build()).is_success
    assert count("no") == 1


def test_from_dict_copies_the_passed_dict():
    src = _db([{"a": [1]}]).to_dict()
    DeltaTraceDatabase.from_dict(src).collection("c").raw[0]["a"].append(2)
    assert DeltaTraceDatabase.from_dict(src).collection("c").raw[0]["a"] == [1]


@pytest.mark.parametrize("items", [[{"a": 1}, {"x": 1}], [{"a": 1}, {"a": 2, "b": 3}]])
def test_rename_field_fails_if_any_item_cannot_be_renamed(items):
    db = _db(items)
    r = db.execute_query(RawQueryBuilder.rename_field(target="c", rename_before="a", rename_after="b").build())
    assert r.is_success is False
    assert db.collection("c").raw == items


def test_conform_to_template_counts_all_items():
    r = _db([{"a": 1}, {"a": 2}]).execute_query(
        RawQueryBuilder.conform_to_template(target="c", template={"a": 0}, must_affect_at_least_one=True).build())
    assert r.is_success is True
    assert r.update_count == 2


def test_priority_of_offset_start_after_and_end_before():
    db = _db([{"i": i} for i in range(5)])

    def page(**kwargs):
        return _values(db.execute_query(RawQueryBuilder.get_all(target="c", end_before={"i": 1}, **kwargs).build()), "i")

    assert page(offset=3, start_after={"i": 0}) == [3, 4]
    assert page(start_after={"i": 2}) == [3, 4]
    assert page() == [0]


def test_sorting_with_int_and_boolean_converts_more_than_conditions():
    def sort(values, t):
        return _values(_db([{"v": v} for v in values]).execute_query(
            RawQueryBuilder.get_all(target="c", sort_obj=SingleSort(field="v", v_type=t)).build()), "v")

    assert sort([2, 1.9, 1, "3"], EnumValueType.int_) == [1.9, 1, 2, "3"]
    assert sort(["yes", False, 1, 0, "x", "no"], EnumValueType.boolean_) == [False, 0, "no", "yes", 1, "x"]
    assert FieldEquals("v", 1, v_type=EnumValueType.int_).evaluate({"v": 1.9}) is False
    assert FieldEquals("v", True, v_type=EnumValueType.boolean_).evaluate({"v": "yes"}) is False
