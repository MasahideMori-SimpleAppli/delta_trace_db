# coding: utf-8
"""Tests for the aggregate query. The Dart version has the same cases."""
from typing import List, Optional

from delta_trace_db import (Aggregation, DeltaTraceDatabase, EnumAggregateType, EnumQueryType,
                            EnumRoundingMode, EnumValueType, FieldEquals, Permission, Query, QueryBuilder,
                            QueryNode, QueryResult, RawQueryBuilder)

PAID = FieldEquals("status", "paid")


def _create_db() -> DeltaTraceDatabase:
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="order", raw_add_data=[
        {"id": 1, "status": "paid", "price": "10.50", "qty": 2, "memo": "a"},
        {"id": 2, "status": "paid", "price": "3.3", "qty": 1.5, "memo": None},
        {"id": 3, "status": "paid", "price": "30", "qty": "4"},
        {"id": 4, "status": "cancel", "price": "100", "qty": 10, "memo": "b"},
        {"id": 5, "status": "paid", "price": None, "qty": None, "memo": True},
    ]).build())
    return db


def _run(db: DeltaTraceDatabase, aggregations: List[Aggregation], node: Optional[QueryNode] = None,
         target: str = "order") -> QueryResult:
    return db.execute_query(
        RawQueryBuilder.aggregate(target=target, aggregations=aggregations, query_node=node).build())


def test_decimal_aggregation():
    db = _create_db()
    t = EnumValueType.decimal_
    r = _run(db, [
        Aggregation(EnumAggregateType.count_),
        Aggregation(EnumAggregateType.count_, field="price"),
        Aggregation(EnumAggregateType.sum_, field="price", v_type=t),
        Aggregation(EnumAggregateType.min_, field="price", v_type=t),
        Aggregation(EnumAggregateType.max_, field="price", v_type=t),
        Aggregation(EnumAggregateType.mean_, field="price", v_type=t, scale=2,
                    rounding=EnumRoundingMode.halfEven, alias="avg"),
    ], node=PAID)
    assert r.is_success is True
    assert r.hit_count == 4
    assert r.result == [{
        "count_": 4,
        "count_price": 3,
        "sum_price": "43.80",
        "min_price": "3.3",
        "max_price": "30",
        "avg": "14.60",
    }]


def test_rational_aggregation():
    db = _create_db()
    t = EnumValueType.rational_
    r = _run(db, [
        Aggregation(EnumAggregateType.sum_, field="price", v_type=t),
        Aggregation(EnumAggregateType.mean_, field="price", v_type=t),
        Aggregation(EnumAggregateType.min_, field="price", v_type=t),
    ], node=PAID)
    assert r.result[0] == {"sum_price": "219/5", "mean_price": "73/5", "min_price": "33/10"}


def test_float_aggregation():
    db = _create_db()
    r = _run(db, [
        Aggregation(EnumAggregateType.sum_, field="qty"),
        Aggregation(EnumAggregateType.mean_, field="qty"),
        Aggregation(EnumAggregateType.min_, field="qty"),
        Aggregation(EnumAggregateType.max_, field="qty"),
        Aggregation(EnumAggregateType.count_, field="memo"),
    ])
    assert r.result[0] == {"sum_qty": 17.5, "mean_qty": 4.375, "min_qty": 1.5, "max_qty": 10.0,
                           "count_memo": 3}
    assert all(isinstance(r.result[0][k], float) for k in ("sum_qty", "mean_qty", "min_qty", "max_qty"))


def test_float_uses_simple_left_to_right_addition():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="v", raw_add_data=[{"x": 0.1} for _ in range(10)]).build())
    r = _run(db, [Aggregation(EnumAggregateType.sum_, field="x")], target="v")
    # The built-in sum() (3.12+) would return 1.0 here.
    assert r.result[0]["sum_x"] == 0.9999999999999999


def test_float_accepts_only_plain_number_strings():
    for ok in ["1e3", ".5", "1.", "-2.5E-1", "+7"]:
        db = DeltaTraceDatabase()
        db.execute_query(RawQueryBuilder.add(target="v", raw_add_data=[{"x": ok}]).build())
        r = _run(db, [Aggregation(EnumAggregateType.sum_, field="x")], target="v")
        assert r.is_success is True, ok
        assert r.result[0]["sum_x"] == float(ok), ok
    for ng in ["1_000", "inf", "NaN", " 1", "0x10", "1e999", "", True]:
        db = DeltaTraceDatabase()
        db.execute_query(RawQueryBuilder.add(target="v", raw_add_data=[{"x": ng}]).build())
        r = _run(db, [Aggregation(EnumAggregateType.sum_, field="x")], target="v")
        assert r.is_success is False, ng


def test_empty_target():
    db = _create_db()
    r = _run(db, [
        Aggregation(EnumAggregateType.count_),
        Aggregation(EnumAggregateType.sum_, field="qty"),
        Aggregation(EnumAggregateType.sum_, field="price", v_type=EnumValueType.decimal_),
        Aggregation(EnumAggregateType.min_, field="qty"),
        Aggregation(EnumAggregateType.mean_, field="qty"),
    ], node=FieldEquals("status", "none"))
    assert r.is_success is True
    assert r.hit_count == 0
    assert r.result[0] == {"count_": 0, "sum_qty": 0.0, "sum_price": "0", "min_qty": None, "mean_qty": None}


def test_errors():
    db = _create_db()
    errors = [
        # Numbers are not converted with decimal_.
        Aggregation(EnumAggregateType.sum_, field="qty", v_type=EnumValueType.decimal_),
        # mean_ with decimal_ requires scale and rounding.
        Aggregation(EnumAggregateType.mean_, field="price", v_type=EnumValueType.decimal_),
        # scale is limited to 1000.
        Aggregation(EnumAggregateType.mean_, field="price", v_type=EnumValueType.decimal_, scale=1001,
                    rounding=EnumRoundingMode.halfUp),
        # Unsupported vType.
        Aggregation(EnumAggregateType.sum_, field="qty", v_type=EnumValueType.int_),
        # Field is required.
        Aggregation(EnumAggregateType.sum_),
    ]
    for a in errors:
        r = _run(db, [a])
        assert r.is_success is False, a.to_dict()
        assert r.error_message is not None
    # field and fields fail with the same message.
    for a in [Aggregation(EnumAggregateType.sum_, field="qty", v_type=EnumValueType.decimal_),
              Aggregation(EnumAggregateType.sum_, fields=["price", "qty"], v_type=EnumValueType.decimal_)]:
        assert _run(db, [a]).error_message == "Cannot convert the value of field 'qty' to decimal_."
    # Duplicate key.
    r = _run(db, [Aggregation(EnumAggregateType.count_),
                  Aggregation(EnumAggregateType.sum_, field="qty", alias="count_")])
    assert r.is_success is False


def test_serialization_round_trip():
    db = _create_db()
    q = RawQueryBuilder.aggregate(target="order", query_node=PAID, aggregations=[
        Aggregation(EnumAggregateType.mean_, field="price", v_type=EnumValueType.decimal_, scale=3,
                    rounding=EnumRoundingMode.down, alias="avg"),
    ]).build()
    q2 = QueryBuilder.aggregate(target="order", query_node=PAID, aggregations=q.aggregations).build()
    assert q2.to_dict() == q.to_dict()
    restored = Query.from_dict(q.to_dict())
    assert restored.to_dict() == q.to_dict()
    assert db.execute_query(restored).result[0] == {"avg": "14.600"}


def test_permission():
    db = _create_db()
    q = RawQueryBuilder.aggregate(target="order", aggregations=[Aggregation(EnumAggregateType.count_)]).build()
    # search permission does not allow aggregate.
    r = db.execute_query(q, collection_permissions={"order": Permission([EnumQueryType.search])})
    assert r.is_success is False
    r = db.execute_query(q, collection_permissions={"order": Permission([EnumQueryType.aggregate])})
    assert r.is_success is True
    assert r.result[0] == {"count_": 5}


def test_raw_query_builder_return_data_default():
    assert RawQueryBuilder.count(target="order").build().to_dict()["returnData"] is False
