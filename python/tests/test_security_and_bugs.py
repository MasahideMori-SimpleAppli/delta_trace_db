# coding: utf-8
import json
import pytest

from delta_trace_db import *
from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.db.util_schema import UtilSchema
from delta_trace_db.dsl.util_dsl_evaluator import UtilDslEvaluator
from delta_trace_db.query.util_compare import UtilCompare


def _nest(n: int):
    v = 1
    for _ in range(n):
        v = {"d": v}
    return v


def test_aggregate_join_respects_deny_regex():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add("orders", [{"uid": 1}]).build())
    db.execute_query(RawQueryBuilder.add("users", [{"id": 1, "bio": "hello"}]).build())
    q = RawQueryBuilder.aggregate(
        target="orders",
        aggregations=[Aggregation(EnumAggregateType.count_)],
        joins=[AggregateJoin(collection="users", local_key="uid", foreign_key="id", alias="u")],
        query_node=FieldMatchesRegex("u.bio", "hel+o"),
    ).build()

    denied = db.execute_query(
        q,
        collection_permissions={
            "orders": Permission([EnumQueryType.aggregate], deny_regex=False),
            "users": Permission([EnumQueryType.search], deny_regex=True),
        },
    )
    assert not denied.is_success
    assert denied.error_message == "Operation not permitted."

    allowed = db.execute_query(
        q,
        collection_permissions={
            "orders": Permission([EnumQueryType.aggregate], deny_regex=False),
            "users": Permission([EnumQueryType.search], deny_regex=False),
        },
    )
    assert allowed.is_success
    assert allowed.result == [{"count_": 1}]


def test_recursion_depth_limits():
    deep_node = {"type": "equals_", "field": "a", "value": 1}
    for _ in range(105):
        deep_node = {"type": "not_", "condition": deep_node}
    with pytest.raises(QueryFormatError):
        QueryNode.from_dict(deep_node)

    with pytest.raises(ValueError):
        UtilNonFinite.decode(_nest(105))
    with pytest.raises(ValueError):
        UtilNonFinite.encode(_nest(105), strict=False)

    deep_brackets = "[" * 105 + "base.a" + "]" * 105
    with pytest.raises(ValueError):
        UtilDslEvaluator.parse(deep_brackets, {"a": 1}, [])
    with pytest.raises(ValueError):
        UtilDslEvaluator.run(_nest(105), {"a": 1}, [])
    with pytest.raises(ValueError):
        UtilDslEvaluator.parse("popped.base[]", {"a": 1}, [])
    with pytest.raises(ValueError):
        UtilDslEvaluator.parse("popped.base[ , ]", {"a": 1}, [])


def test_field_update_depth_limits():
    for depth, ok in ((98, True), (99, False)):
        db = DeltaTraceDatabase()
        db.execute_query(RawQueryBuilder.add("c", [{"id": 1}]).build())
        before = json.dumps(db.to_dict())
        r = db.execute_query(
            RawQueryBuilder.patch(
                "c",
                FieldEquals("id", 1),
                [FieldUpdate(EnumFieldUpdateType.set_, "x", value=_nest(depth))],
            ).build()
        )
        assert r.is_success is ok
        if ok:
            db.to_dict()
        else:
            assert json.dumps(db.to_dict()) == before

    for depth, ok in ((97, True), (98, False)):
        db = DeltaTraceDatabase()
        db.execute_query(RawQueryBuilder.add("c", [{"id": 1, "x": []}]).build())
        r = db.execute_query(
            RawQueryBuilder.patch(
                "c",
                FieldEquals("id", 1),
                [FieldUpdate(EnumFieldUpdateType.append_, "x", values=[_nest(depth)])],
            ).build()
        )
        assert r.is_success is ok
        db.to_dict()

    for segments, ok in ((99, True), (100, False)):
        db = DeltaTraceDatabase()
        db.execute_query(RawQueryBuilder.add("c", [{"id": 1}]).build())
        path = ".".join(["a"] * segments)
        r = db.execute_query(
            RawQueryBuilder.patch(
                "c",
                FieldEquals("id", 1),
                [FieldUpdate(EnumFieldUpdateType.increment_, path, value=1)],
            ).build()
        )
        assert r.is_success is ok
        db.to_dict()


def test_transaction_clone_failure_does_not_leave_listeners_stuck():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add("a", [{"id": 1}]).build())
    db.execute_query(RawQueryBuilder.add("b", [{"id": 1}]).build())
    db.collection("b").raw[0]["bad"] = object()

    notified = 0

    def on_change():
        nonlocal notified
        notified += 1

    db.add_listener("a", on_change)
    tx = db.execute_transaction_query(
        TransactionQuery(
            queries=[
                RawQueryBuilder.add("a", [{"id": 2}]).build(),
                RawQueryBuilder.add("b", [{"id": 2}]).build(),
            ]
        )
    )
    assert not tx.is_success

    db.execute_query(RawQueryBuilder.add("a", [{"id": 3}]).build())
    assert notified == 1


def test_collection_and_dry_run_validation():
    with pytest.raises(ValueError):
        Collection.from_dict({"data": "not_a_list"})
    with pytest.raises(ValueError):
        Collection.from_dict({"data": [123]})
    with pytest.raises(ValueError):
        Collection.from_dict({"data": [], "serialNum": "0"})
    with pytest.raises(ValueError):
        Collection.from_dict({"data": [], "serialNum": True})
    with pytest.raises(ValueError):
        UtilCopy.jsonable_deep_copy({1: "a"})
    with pytest.raises(ValueError):
        DryRunQuery(DryRunQuery(RawQueryBuilder.count("c").build()))


def test_util_schema_continues_after_long_string():
    items = [
        {"msg": "a" * 50},
        {"msg": "short1"},
        {"msg": "short2"},
        {"msg": "short3"},
        {"msg": "short4"},
        {"msg": "short5"},
    ]
    schema = UtilSchema.collect("c", items, None, True)
    field = schema["fields"][0]
    assert field["examples"] == ["a" * 40 + "…", "short1", "short2", "short3", "short4"]
    assert field["isAllValues"] is False


def test_util_warning_detects_add_csv_typo():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add("c", [{"name": "alice"}]).build())
    r = db.execute_query(
        Query(target="c", type_=EnumQueryType.addCsv, csv_text="nmae\nbob\n", with_warnings=True)
    )
    assert r.is_success
    assert r.warnings is not None
    assert r.warnings[0]["code"] == "unknownField"
    assert r.warnings[0]["where"] == "csvText"
    assert r.warnings[0]["name"] == "nmae"


def test_util_compare_contains_on_generator():
    assert UtilCompare.contains((x for x in [1, 2, 3]), 2) is True
    assert UtilCompare.contains((x for x in [1, 2, 3]), True) is False
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add("c", [{"a": 1}, {"a": 2}, {"a": 3}]).build())
    for node, count in ((FieldIn("a", (x for x in [2, 1])), 2), (FieldNotIn("a", (x for x in [2, 1])), 1)):
        assert db.execute_query(RawQueryBuilder.search("c", node).build()).hit_count == count


def test_date_boundaries_and_map_key_order_in_aggregate():
    db = DeltaTraceDatabase()
    db.execute_query(
        RawQueryBuilder.add(
            "dates",
            [{"ts": "9999-12-31T23:00:00Z"}, {"ts": "0001-01-01"}],
        ).build()
    )
    r1 = db.execute_query(
        RawQueryBuilder.aggregate(
            "dates",
            [Aggregation(EnumAggregateType.count_)],
            query_node=FieldEquals("ts", "9999-12-31T23:00:00Z"),
            group_by=[AggregateGroupKey("ts", unit=EnumAggregateGroupUnit.day, utc_offset_minutes=540)],
        ).build()
    )
    assert not r1.is_success and r1.db_length == 2 and "out of range" in (r1.error_message or "")

    r2 = db.execute_query(
        RawQueryBuilder.aggregate(
            "dates",
            [Aggregation(EnumAggregateType.count_)],
            query_node=FieldEquals("ts", "0001-01-01"),
            group_by=[AggregateGroupKey("ts", unit=EnumAggregateGroupUnit.week, week_start=7)],
        ).build()
    )
    assert not r2.is_success and r2.db_length == 2

    # The UTC value is out of range, but the local date is not.
    for ts, offset in (("0001-01-01T00:00:00+09:00", 540), ("9999-12-31T23:59:59-09:00", -540)):
        db3 = DeltaTraceDatabase()
        db3.execute_query(RawQueryBuilder.add("c", [{"ts": ts}]).build())
        r3 = db3.execute_query(
            RawQueryBuilder.aggregate(
                "c",
                [Aggregation(EnumAggregateType.count_)],
                group_by=[AggregateGroupKey("ts", unit=EnumAggregateGroupUnit.day, utc_offset_minutes=offset)],
            ).build()
        )
        assert r3.is_success and r3.result == [{"ts": ts[:10], "count_": 1}]

    db2 = DeltaTraceDatabase()
    db2.execute_query(RawQueryBuilder.add("a", [{"k": {"x": 1, "y": 2}}, {"k": {"y": 2, "x": 1}}]).build())
    db2.execute_query(RawQueryBuilder.add("b", [{"k": {"y": 2, "x": 1}, "label": "matched"}]).build())
    grouped = db2.execute_query(
        RawQueryBuilder.aggregate(
            "a",
            [Aggregation(EnumAggregateType.count_)],
            joins=[AggregateJoin(collection="b", local_key="k", foreign_key="k", alias="j")],
            group_by=[AggregateGroupKey("k")],
        ).build()
    )
    assert grouped.is_success
    assert len(grouped.result) == 1
    assert grouped.result[0]["count_"] == 2
