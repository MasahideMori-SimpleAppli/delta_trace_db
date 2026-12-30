# coding: utf-8
from delta_trace_db import (
    AggregateGroupKey,
    AggregateJoin,
    Aggregation,
    DeltaTraceDatabase,
    EnumAggregateGroupUnit,
    EnumAggregateType,
    EnumQueryType,
    EnumValueType,
    MultiSort,
    Permission,
    Query,
    QueryBuilder,
    RawQueryBuilder,
    SingleSort,
)


def _sales_db():
    """Creates a database with orders, order_items and products from CSV."""
    db = DeltaTraceDatabase()
    for name, csv in [
        ("orders",
         "orderId,orderedAt\n"
         "o1,2026-09-30T15:30:00Z\n"
         "o2,2026-10-15T10:00:00\n"
         "o3,2026-11-02T09:00:00+09:00\n"),
        ("order_items",
         "orderId,productId,quantity,unitPrice\n"
         "o1,P1,2,100.50\n"
         "o2,P1,1,100.50\n"
         "o2,P2,3,0\n"
         "o3,P2,1,0\n"),
        ("products", "id,name,unitsPerSet\nP1,apple,6\nP2,orange,10\n"),
    ]:
        db.execute_query(QueryBuilder.add_csv(target=name, csv_text=csv).build())
    return db


def _labels(values, key):
    """Groups single date-time values by key and returns the labels."""
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="t", raw_add_data=[{"at": v} for v in values]).build())
    r = db.execute_query(QueryBuilder.aggregate(
        target="t", aggregations=[Aggregation(EnumAggregateType.count_)], group_by=[key]).build())
    assert r.is_success is True, r.error_message
    return [e["at"] for e in r.result]


def test_joins_monthly_groups_products_of_fields_and_sorting():
    db = _sales_db()
    q = QueryBuilder.aggregate(
        target="order_items",
        joins=[
            AggregateJoin(collection="orders", local_key="orderId", foreign_key="orderId", alias="o"),
            AggregateJoin(collection="products", local_key="productId", foreign_key="id", alias="p"),
        ],
        group_by=[
            AggregateGroupKey("o.orderedAt", unit=EnumAggregateGroupUnit.month, utc_offset_minutes=540,
                              alias="month"),
            AggregateGroupKey("productId"),
        ],
        aggregations=[
            Aggregation(EnumAggregateType.sum_, fields=["quantity", "unitPrice"], v_type=EnumValueType.decimal_,
                        alias="sales"),
            Aggregation(EnumAggregateType.sum_, fields=["quantity", "p.unitsPerSet"],
                        v_type=EnumValueType.decimal_, alias="units"),
        ],
        sort_obj=MultiSort([SingleSort(field="month", reversed_=True), SingleSort(field="productId")]),
    ).build()
    r = db.execute_query(Query.from_dict(q.to_dict()))
    assert r.is_success is True, r.error_message
    assert r.hit_count == 4
    assert r.result == [
        {"month": "2026-11", "productId": "P2", "sales": "0", "units": "10"},
        {"month": "2026-10", "productId": "P1", "sales": "301.50", "units": "18"},
        {"month": "2026-10", "productId": "P2", "sales": "0", "units": "30"},
    ]


def test_period_labels():
    def k(unit, offset=None, week_start=None, start_month=None):
        return AggregateGroupKey("at", unit=unit, utc_offset_minutes=offset, week_start=week_start,
                                 start_month=start_month)

    wed = "2026-10-07T12:00:00Z"
    assert _labels([wed], k(EnumAggregateGroupUnit.week)) == ["2026-10-05"]
    assert _labels([wed], k(EnumAggregateGroupUnit.week, week_start=7)) == ["2026-10-04"]
    assert _labels([wed], k(EnumAggregateGroupUnit.week, week_start=3)) == ["2026-10-07"]
    assert _labels(["2026-01-01T00:00:00Z"], k(EnumAggregateGroupUnit.week)) == ["2025-12-29"]
    assert _labels(["2026-01-01T03:00:00Z", None], k(EnumAggregateGroupUnit.day, offset=-300)) == [
        "2025-12-31", None]
    assert _labels(["2026-02-10T00:00:00Z", "2026-11-10T00:00:00Z"],
                   k(EnumAggregateGroupUnit.quarter, start_month=4)) == ["2026-01/2026-03", "2026-10/2026-12"]
    assert _labels(["2026-01-10T00:00:00Z"], k(EnumAggregateGroupUnit.quarter, start_month=2)) == [
        "2025-11/2026-01"]
    assert _labels(["2026-02-10T00:00:00Z"], k(EnumAggregateGroupUnit.year, start_month=4)) == [
        "2025-04/2026-03"]
    assert _labels(["2026-02-10T00:00:00Z"], k(EnumAggregateGroupUnit.year)) == ["2026-01/2026-12"]


def test_errors():
    db = _sales_db()

    def err(joins, group_by=None):
        r = db.execute_query(QueryBuilder.aggregate(
            target="order_items", joins=joins, group_by=group_by,
            aggregations=[Aggregation(EnumAggregateType.count_)]).build())
        assert r.is_success is False
        return r.error_message

    def j(collection, local_key, foreign_key):
        return AggregateJoin(collection=collection, local_key=local_key, foreign_key=foreign_key, alias="x")

    assert err([j("none", "productId", "id")]) == "The joined collection does not exist: 'none'"
    assert err([j("products", "orderId", "id")]) == "No item in 'products' has the same id as 'orderId' (join alias: 'x')."
    assert err([j("order_items", "productId", "productId")]) == \
           "More than one item in 'order_items' has the same productId as 'productId' (join alias: 'x')."
    assert err([j("products", "none", "id")]) == "The value of 'none' is null (join alias: 'x')."
    assert err([AggregateJoin(collection="products", local_key="productId", foreign_key="id",
                              alias="quantity")]) == \
           "The join alias 'quantity' is the same as a field of the item."
    assert err([], group_by=[AggregateGroupKey("orderId", unit=EnumAggregateGroupUnit.month, week_start=1)]) == \
           "weekStart can be used only with week."
    assert err([], group_by=[AggregateGroupKey("orderId", unit=EnumAggregateGroupUnit.month)]) == \
           "Cannot read the value of field 'orderId' as a date-time."


def test_joined_collections_require_the_read_permission():
    db = _sales_db()
    q = QueryBuilder.aggregate(
        target="order_items",
        joins=[AggregateJoin(collection="products", local_key="productId", foreign_key="id", alias="p")],
        aggregations=[Aggregation(EnumAggregateType.count_)],
    ).build()
    aggregate_only = {"order_items": Permission([EnumQueryType.aggregate])}
    assert db.execute_query(q, collection_permissions=aggregate_only).is_success is False
    assert db.execute_query(q, collection_permissions={
        **aggregate_only, "products": Permission([EnumQueryType.search])}).is_success is True
