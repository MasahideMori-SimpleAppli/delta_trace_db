# coding: utf-8
import json
from datetime import datetime, timezone

import pytest

from delta_trace_db import *

NAN, INF = float("nan"), float("inf")


def _json(v):
    # Dart や JavaScript で読めない表記が含まれていれば例外になる。
    return json.loads(json.dumps(v, allow_nan=False))


def _db(values):
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="t", raw_add_data=[{"a": v} for v in values]).build())
    return db


def test_database_round_trip():
    db = _db([NAN, INF, [-INF, 1.5]])
    encoded = [{"a": {"$float": "NaN"}}, {"a": {"$float": "Infinity"}}, {"a": [{"$float": "-Infinity"}, 1.5]}]
    saved = _json(db.to_dict())
    assert saved["collections"]["t"]["data"] == encoded
    restored = DeltaTraceDatabase.from_dict(saved)
    assert repr(restored.collection("t").raw) == repr(db.collection("t").raw)
    # 復元したDBを変更しても、元の辞書は変わらない。
    restored.execute_query(RawQueryBuilder.update(target="t", query_node=AndNode([]), override_data={"a": 0}).build())
    assert saved["collections"]["t"]["data"] == encoded


def test_only_the_exact_form_is_converted():
    values = [{"$float": "nan"}, {"$float": "NaN", "b": 1}, {"$float": 1}, {"$float": ["NaN"]}, "NaN", None]
    raw = DeltaTraceDatabase.from_dict(_json(_db(values).to_dict())).collection("t").raw
    assert [e["a"] for e in raw] == values


@pytest.mark.parametrize("builder", [
    RawQueryBuilder.add(target="t", raw_add_data=[{"a": INF}]),
    RawQueryBuilder.update(target="t", query_node=FieldIn("a", [INF, 1]), override_data={"b": [NAN]}),
    RawQueryBuilder.conform_to_template(target="t", template={"a": -INF}),
    RawQueryBuilder.mask(target="t", mask_fields=["a"], mask_value=INF),
    RawQueryBuilder.get_all(target="t", start_after={"a": INF}),
    RawQueryBuilder.get_all(target="t", end_before={"a": INF}),
    *[RawQueryBuilder.search(target="t", query_node=node("a", INF)) for node in (
        FieldEquals, FieldNotEquals, FieldGreaterThan, FieldLessThan, FieldGreaterThanOrEqual, FieldLessThanOrEqual,
        FieldContains)],
    RawQueryBuilder.search(target="t", query_node=FieldNotIn("a", [INF])),
])
def test_queries_give_the_same_result_after_json(builder):
    q = builder.build()
    db1, db2 = [_db([1.5, INF, [INF], -INF]) for _ in range(2)]
    r1, r2 = db1.execute_query(q), db2.execute_query(Query.from_dict(_json(q.to_dict())))
    assert r1.is_success and r2.is_success
    assert repr(r1.result) == repr(r2.result)
    assert repr(db1.collection("t").raw) == repr(db2.collection("t").raw)
    assert repr(QueryResult.from_dict(_json(r1.to_dict())).result) == repr(r1.result)


def test_context():
    context = {"a": INF}
    cause = Cause(who=Actor(EnumActorType.human, "1", context=context),
                  when=TemporalTrace([TimestampNode(datetime.now(timezone.utc), "x", context=context)]),
                  what="w", why="y", from_="f", context=context)
    restored = Cause.from_dict(_json(cause.to_dict()))
    assert restored.context == restored.who.context == restored.when.nodes[0].context == context


def test_dsl_tmp_and_confidence_score():
    q = RawQueryBuilder.merge(
        merge_query_params=MergeQueryParams(
            base="a", source=[], relation_key="v", source_keys=[], output="o",
            dsl_tmp={"x": float("nan"), "y": [float("inf")], "z": "base.v"}),
        cause=Cause(who=Actor(EnumActorType.ai, "a"), when=TemporalTrace(nodes=[]), what="", why="", from_="",
                    confidence_score=float("nan"))).build()
    text = json.dumps(q.to_dict(), allow_nan=False)
    restored = Query.from_dict(json.loads(text))
    assert json.dumps(restored.to_dict(), allow_nan=False) == text
    assert restored.cause.confidence_score != restored.cause.confidence_score
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="a", raw_add_data=[{"v": 1}]).build())
    assert db.execute_query(restored).is_success
    item = db.collection("o").raw[0]
    assert item["x"] != item["x"]
    assert item["y"] == [float("inf")]
    assert item["z"] == 1


@pytest.mark.parametrize("v_type", [EnumValueType.auto_, EnumValueType.floatStrict_])
def test_sort(v_type):
    db = _db([NAN, INF, -INF, 1.5])
    for is_reversed, expected in ((False, "[-inf, 1.5, inf, nan]"), (True, None)):
        r = db.execute_query(RawQueryBuilder.get_all(
            target="t", sort_obj=SingleSort("a", v_type=v_type, reversed_=is_reversed)).build())
        assert repr([e["a"] for e in r.result]) == (expected or "[nan, inf, 1.5, -inf]")


@pytest.mark.parametrize("v_type", [EnumValueType.auto_, EnumValueType.floatStrict_, EnumValueType.floatEpsilon12_])
def test_infinity_is_equal_to_itself(v_type):
    nodes = (FieldEquals, FieldNotEquals, FieldGreaterThan, FieldLessThan, FieldGreaterThanOrEqual, FieldLessThanOrEqual)
    for stored, expected in ((INF, [True, False, False, False, True, True]),
                             (-INF, [False, True, False, True, False, True]),
                             (1.5, [False, True, False, True, False, True]),
                             (NAN, [False, True, False, False, False, False])):
        assert [node("a", INF, v_type=v_type).evaluate({"a": stored}) for node in nodes] == expected


def test_string_notation():
    for value, text in ((NAN, "NaN"), (INF, "Infinity"), (-INF, "-Infinity")):
        assert FieldEquals("a", text, v_type=EnumValueType.string_).evaluate({"a": value})


def test_sort_keeps_the_order_of_equal_infinities():
    db = DeltaTraceDatabase()
    values = [INF, 1.5, INF, -INF, INF, -INF]
    db.execute_query(RawQueryBuilder.add(
        target="t", raw_add_data=[{"a": v, "i": i} for i, v in enumerate(values)]).build())
    for is_reversed, expected in ((False, [3, 5, 1, 0, 2, 4]), (True, [0, 2, 4, 1, 3, 5])):
        r = db.execute_query(RawQueryBuilder.get_all(target="t", sort_obj=SingleSort(
            "a", v_type=EnumValueType.floatEpsilon12_, reversed_=is_reversed)).build())
        assert [e["i"] for e in r.result] == expected


def test_group_and_join():
    count = [Aggregation(EnumAggregateType.count_)]
    r = _db([NAN, "NaN", INF, NAN]).execute_query(RawQueryBuilder.aggregate(
        target="t", aggregations=count, group_by=[AggregateGroupKey("a")]).build())
    assert [e["count_"] for e in r.result] == [2, 1, 1]
    db = _db([INF, 1.5])
    db.execute_query(RawQueryBuilder.add(target="s", raw_add_data=[{"k": INF, "n": "i"}, {"k": 1.5, "n": "f"}]).build())
    r = db.execute_query(RawQueryBuilder.aggregate(
        target="t", aggregations=count, joins=[AggregateJoin("s", local_key="a", foreign_key="k", alias="s")],
        group_by=[AggregateGroupKey("s.n")]).build())
    assert r.is_success and len(r.result) == 2
