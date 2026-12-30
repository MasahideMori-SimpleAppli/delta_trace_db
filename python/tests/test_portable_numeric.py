# coding: utf-8
"""Tests for EnumValueType.decimal_ and EnumValueType.rational_ (same cases as the Dart version)."""
from delta_trace_db import (DeltaTraceDatabase, PortableDecimal, PortableRational, EnumValueType, FieldEquals, FieldGreaterThan,
                            FieldGreaterThanOrEqual, FieldIn, FieldLessThan, FieldLessThanOrEqual,
                            FieldNotEquals, FieldStartsWith, MultiSort, QueryNode, RawQueryBuilder,
                            SingleSort)


def _create_db() -> DeltaTraceDatabase:
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="item", raw_add_data=[
        {"id": "a", "v": "10.5"},
        {"id": "b", "v": "9.99999999999999999999"},
        {"id": "c", "v": "10.50"},
        {"id": "d", "v": 2.5},  # numbers are not converted.
        {"id": "e", "v": "abc"},
        {"id": "f", "v": "11"},
        {"id": "g"},
    ]).build())
    return db


def _ids(db: DeltaTraceDatabase, node: QueryNode) -> set:
    r = db.execute_query(RawQueryBuilder.search(target="item", query_node=node).build())
    assert r.is_success is True
    return {e["id"] for e in r.result}


def test_decimal_comparison():
    db = _create_db()
    t = EnumValueType.decimal_
    assert _ids(db, FieldGreaterThan("v", "10", v_type=t)) == {"a", "c", "f"}
    assert _ids(db, FieldEquals("v", "10.5", v_type=t)) == {"a", "c"}
    assert _ids(db, FieldNotEquals("v", "10.5", v_type=t)) == {"b", "f"}
    assert _ids(db, FieldLessThan("v", "10", v_type=t)) == {"b"}
    assert _ids(db, FieldGreaterThanOrEqual("v", "11", v_type=t)) == {"f"}
    assert _ids(db, FieldLessThanOrEqual("v", "10.5", v_type=t)) == {"a", "b", "c"}
    # Beyond double precision: both strings become 10.0 as float.
    q = "9.999999999999999999991"
    assert _ids(db, FieldEquals("v", q, v_type=t)) == set()
    assert _ids(db, FieldLessThan("v", q, v_type=t)) == {"b"}
    assert _ids(db, FieldEquals("v", q, v_type=EnumValueType.floatStrict_)) == {"b"}


def test_rational_comparison():
    db = _create_db()
    t = EnumValueType.rational_
    assert _ids(db, FieldEquals("v", "21/2", v_type=t)) == {"a", "c"}
    assert _ids(db, FieldGreaterThan("v", "32/3", v_type=t)) == {"f"}


def test_numbers_are_not_converted():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="item", raw_add_data=[
        {"id": "a", "v": 12},
        {"id": "b", "v": 12.0},
        {"id": "c", "v": True},
        {"id": "d", "v": "12"},
    ]).build())
    for t in (EnumValueType.decimal_, EnumValueType.rational_):
        assert _ids(db, FieldEquals("v", "12", v_type=t)) == {"d"}
        # A number as the query value is also a conversion failure.
        assert _ids(db, FieldEquals("v", 12, v_type=t)) == set()


def test_v_type_is_inferred():
    db = _create_db()
    n1 = FieldEquals("v", PortableDecimal.parse("10.5"))
    assert n1.v_type == EnumValueType.decimal_
    assert _ids(db, n1) == {"a", "c"}
    n2 = FieldGreaterThan("v", PortableRational.parse("32/3"))
    assert n2.v_type == EnumValueType.rational_
    assert _ids(db, n2) == {"f"}
    d = n1.to_dict()
    assert d["value"] == "10.5"
    assert d["vType"] == "decimal_"
    assert _ids(db, QueryNode.from_dict(d)) == {"a", "c"}


def test_decimal_sort_puts_unconvertible_values_last():
    db = _create_db()
    for reversed_ in (False, True):
        r = db.execute_query(RawQueryBuilder.search(
            target="item", query_node=FieldStartsWith("id", ""),
            sort_obj=SingleSort(field="v", reversed_=reversed_, v_type=EnumValueType.decimal_)).build())
        ids = [e["id"] for e in r.result]
        if reversed_:
            assert set(ids[0:3]) == {"d", "e", "g"}
            assert ids[3] == "f"
            assert set(ids[4:6]) == {"a", "c"}
            assert ids[6] == "b"
        else:
            assert ids[0] == "b"
            assert set(ids[1:3]) == {"a", "c"}
            assert ids[3] == "f"
            assert set(ids[4:]) == {"d", "e", "g"}


def test_rational_multi_sort():
    db = _create_db()
    r = db.execute_query(RawQueryBuilder.search(
        target="item", query_node=FieldIn("id", ["a", "b", "c"]),
        sort_obj=MultiSort([SingleSort(field="v", v_type=EnumValueType.rational_),
                            SingleSort(field="id", reversed_=True)])).build())
    assert [e["id"] for e in r.result] == ["b", "c", "a"]
