# coding: utf-8
"""test_speed.py に無い条件やクエリの速度テスト。Dart版（test/speed_queries_test.dart）と同じ内容。"""
import json
import random
import time
from datetime import datetime, timedelta, timezone

from delta_trace_db import (AggregateGroupKey, AggregateJoin, Aggregation, DeltaTraceDatabase, DryRunQuery, EnumAggregateType,
                            EnumFieldUpdateType, EnumValueType, FieldContains, FieldEquals, FieldGreaterThanOrEqual,
                            FieldMatchesRegex, FieldUpdate, MergeQueryParams, MultiSort, Query, QueryBuilder, RawQueryBuilder, SingleSort,
                            TransactionQuery, UtilCsv)


def test_speed_queries():
    records_count = 100000
    print(f"query speed test for {records_count} records")

    def measure(label, f):
        """Runs the function, then prints the elapsed time."""
        t = time.perf_counter()
        r = f()
        print(f"{label}: {(time.perf_counter() - t) * 1000:.0f} ms")
        return r

    items = [
        {
            "id": i,
            "name": f"sample{i}",
            "group": i % 100,
            "score": i * 0.5,
            "customer": f"C{i % 1000}",
            "date": (datetime(2025, 1, 1) + timedelta(minutes=i)).isoformat(),
        }
        for i in range(records_count)
    ]
    random.Random(0).shuffle(items)
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="items", raw_add_data=items).build())
    db.execute_query(RawQueryBuilder.add(
        target="customers", raw_add_data=[{"id": f"C{i}", "rank": i % 5} for i in range(1000)]).build())
    db.execute_query(RawQueryBuilder.add(
        target="details", raw_add_data=[{"itemId": i, "memo": f"m{i}"} for i in range(records_count)]).build())

    def run(label, builder):
        q = builder.build()
        r = measure(label, lambda: db.execute_query(q))
        assert r.is_success is True, r.error_message
        return r

    # Conditions. The results are limited to exclude the copying of items.
    for label, node, hits in (
            ("FieldEquals", FieldEquals("group", 1), records_count // 100),
            ("FieldContains", FieldContains("name", "sample"), records_count),
            ("FieldMatchesRegex", FieldMatchesRegex("name", r"^sample[0-9]+$"), records_count),
            ("FieldEquals (string_)", FieldEquals("group", "1", v_type=EnumValueType.string_), records_count // 100),
            ("FieldGreaterThanOrEqual (floatEpsilon12_)",
             FieldGreaterThanOrEqual("score", 0, v_type=EnumValueType.floatEpsilon12_), records_count),
            ("FieldGreaterThanOrEqual (datetime_)",
             FieldGreaterThanOrEqual("date", datetime(2025, 1, 1, tzinfo=timezone.utc), naive_utc_offset_minutes=0),
             records_count)):
        r = run(f"search {label}", RawQueryBuilder.search(target="items", query_node=node, limit=1))
        assert r.hit_count == hits

    # Sorting and paging.
    by_id = SingleSort(field="id")
    run("getAll limit 100", RawQueryBuilder.get_all(target="items", limit=100))
    run("getAll with MultiSort, limit 100", RawQueryBuilder.get_all(
        target="items", sort_obj=MultiSort([SingleSort(field="group"), by_id]), limit=100))
    middle = next(e for e in items if e["id"] == records_count // 2)
    for label, cursor in (
            ("getAll with SingleSort and startAfter, limit 100", middle),
            ("getAll with SingleSort and startAfter (updated item), limit 100", {**middle, "name": "old"})):
        r = run(label, RawQueryBuilder.get_all(target="items", sort_obj=by_id, start_after=cursor, limit=100))
        assert r.result[0]["id"] == records_count // 2 + 1

    # Queries that use several collections.
    run("aggregate count_ with join, grouped by a joined field", RawQueryBuilder.aggregate(
        target="items", aggregations=[Aggregation(EnumAggregateType.count_)],
        joins=[AggregateJoin(collection="customers", local_key="customer", foreign_key="id", alias="c")],
        group_by=[AggregateGroupKey("c.rank")]))
    run("merge", RawQueryBuilder.merge(merge_query_params=MergeQueryParams(
        base="items", source=["details"], relation_key="id", source_keys=["itemId"], output="merged",
        dsl_tmp={"id": "base.id", "memo": "0.memo"})))
    assert db.collection("merged").length == records_count
    run("copyCollection", RawQueryBuilder.copy_collection(target="items", copy_to="copied"))

    # Adding.
    r_skip = run("add with skipDuplicateKeys (all duplicates)", RawQueryBuilder.add(
        target="copied", raw_add_data=items, skip_duplicate_keys=["id"], must_affect_at_least_one=False))
    assert r_skip.update_count == 0
    csv = measure("UtilCsv.from_items", lambda: UtilCsv.from_items(items))
    q_csv = QueryBuilder.add_csv(target="csv", csv_text=csv).build()
    assert measure("addCsv", lambda: db.execute_query(q_csv)).is_success is True

    # Changing.
    run("getKeys", RawQueryBuilder.get_keys(target="copied"))
    run("mask", RawQueryBuilder.mask(target="copied", mask_fields=["name"], mask_value="***"))
    run("renameField", RawQueryBuilder.rename_field(target="copied", rename_before="name", rename_after="title"))
    transaction = TransactionQuery([
        RawQueryBuilder.update(target="copied", query_node=FieldEquals("id", i), override_data={"title": "new"}).build()
        for i in (1, 2)])
    assert measure("transaction with 2 updates", lambda: db.execute_transaction_query(transaction)).is_success is True

    # Queries added in 0.11.0.
    run("getSchema", RawQueryBuilder.get_schema(target="items"))
    r = run("searchText, limit 100", RawQueryBuilder.search_text(target="items", text="sample5000", limit=100))
    assert r.result[0]["name"] == "sample5000"
    run("getAll with resultFields and maxResultBytes",
        RawQueryBuilder.get_all(target="items").set_result_fields(["id"]).set_max_result_bytes(10000))
    run("search FieldEquals with warnings",
        RawQueryBuilder.search(target="items", query_node=FieldEquals("group", 1), limit=1).set_with_warnings())
    r = run("patch (1% of the items)", RawQueryBuilder.patch(
        target="copied", query_node=FieldEquals("group", 1), updates=[
            FieldUpdate(EnumFieldUpdateType.increment_, "score", value=1),
            FieldUpdate(EnumFieldUpdateType.append_, "tags", values=["new"])]))
    assert r.update_count == records_count // 100
    r = run("upsert (half of the items exist)", RawQueryBuilder.upsert(
        target="copied", raw_add_data=[{**i, "id": i["id"] + records_count // 2} for i in items], match_keys=["id"]))
    assert (r.update_count, r.hit_count) == (records_count, records_count // 2)
    q_dry = DryRunQuery(RawQueryBuilder.delete(target="items", query_node=FieldEquals("group", 1)).build())
    r_dry = measure("DryRunQuery of delete (1% of the items)", lambda: db.execute_query_object(q_dry))
    assert r_dry.changes[0]["deleted"] == records_count // 100

    # Sending a query as JSON.
    q_add = RawQueryBuilder.add(target="sent", raw_add_data=items).build()
    text = measure("add query to JSON", lambda: json.dumps(q_add.to_dict()))
    restored = measure("add query from JSON", lambda: Query.from_dict(json.loads(text)))
    assert len(restored.add_data) == records_count
