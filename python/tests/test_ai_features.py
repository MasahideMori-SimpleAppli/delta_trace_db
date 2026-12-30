# coding: utf-8
import json

import pytest

from delta_trace_db import *

R = RawQueryBuilder
T = EnumQueryType


@pytest.fixture
def db():
    d = DeltaTraceDatabase()
    d.execute_query(R.add(target="users", serial_key="id", raw_add_data=[
        {"id": -1, "name": f"n{i}", "age": 20 + i, "address": {"city": "Tokyo", "zip": None}} for i in range(4)]).build())
    d.execute_query(R.add(target="orders", raw_add_data=[{"price": 1.5, "tags": ["a", 1]}]).build())
    return d


def codes(r):
    return [(w["code"], w["name"], w.get("candidates")) for w in r.warnings or []]


def search(field, value, target="users"):
    return R.search(target=target, query_node=FieldEquals(field, value)).set_with_warnings()


# ---------------------------------------------------------------- warnings
def test_warnings(db):
    run = lambda b, p=None: codes(db.execute_query(b.build(), p))
    assert run(search("age", 20)) == []
    assert run(search("agee", 20)) == [("unknownField", "agee", ["age"])]
    assert run(search("city", "x")) == [("unknownField", "city", ["address.city"])]
    assert run(search("address.zip", 1)) == []  # 値が null だけの項目は、型を比べない
    assert run(search("age", "20")) == [("typeMismatch", "age", None)]
    assert run(search("age", 1, "usres")) == [("unknownCollection", "usres", ["users"])]
    assert db.execute_query(search("job", 1).build()).warnings[0]["available"][:2] == ["id", "name"]
    assert db.execute_query(search("agee", 1).set_with_warnings(False).build()).warnings is None


def test_warnings_are_checked_before_the_change(db):
    q = R.update(target="users", query_node=FieldEquals("age", 20), override_data={"agee": 1}).set_with_warnings()
    assert codes(db.execute_query(q.build())) == [("unknownField", "agee", ["age"])]
    assert codes(db.execute_query(q.build())) == []  # 2回目は、もう存在する
    q = R.update(target="users", query_node=FieldEquals("age", 20), override_data={"job": 1}).set_with_warnings()
    assert codes(db.execute_query(q.build())) == []  # 似た名前が無ければ、新しい項目とみなす


def test_warnings_of_json(db):
    q = {"className": "Query", "target": "users", "withWarnings": True}
    r = db.execute_query_object({**q, "type": "count", "queryNode": FieldEquals("age", 20).to_dict()})
    assert codes(r) == [("ignoredParameter", "queryNode", None)]
    r = db.execute_query_object({**q, "type": "getAll", "sort_obj": {}})
    assert codes(r) == [("unknownKey", "sort_obj", ["sortObj"])]


def test_warnings_do_not_throw_after_the_change(db):
    q = {"className": "Query", "target": "new", "type": "add", "addData": [{"id": 1}], "withWarnings": True}
    r = db.execute_query_object({**q, "maskFields": [1], "limt": 1})
    assert r.is_success and codes(r) == [("unknownKey", "limt", ["limit"])]


def test_warnings_do_not_reveal_what_is_not_permitted(db):
    p = {"users": Permission([T.update]), "secret": Permission([])}
    q = R.update(target="users", query_node=FieldEquals("agee", 1), override_data={"x": 1}).set_with_warnings()
    assert db.execute_query(q.build(), p).warnings is None  # 項目名を読む権限が無い
    p = {"users": Permission([T.search])}
    r1 = db.execute_query(search("a", 1, "orders").build(), p)  # 存在する
    r2 = db.execute_query(search("a", 1, "ordars").build(), p)  # 存在しない
    assert r1.warnings is None and r2.warnings is None and r1.error_message == r2.error_message
    assert codes(db.execute_query(search("a", 1, "user").build(), p)) == [("notPermitted", "user", ["users"])]


# ---------------------------------------------------------------- getSchema
def test_get_schema(db):
    r = db.execute_query(R.get_schema("orders").build())
    assert r.result == [{"collection": "orders", "length": 1, "scanned": 1, "fields": [
        {"name": "price", "count": 1, "types": {"float": 1}, "examples": [1.5], "isAllValues": True},
        {"name": "tags", "count": 1, "types": {"list": 1}, "examples": ["a", 1], "isAllValues": True}],
                         "isFieldsTruncated": False}]
    r = db.execute_query(R.get_schema(limit=2).build())
    assert [(c["collection"], c["length"], c["scanned"]) for c in r.result] == [("users", 4, 2), ("orders", 1, 1)]
    assert r.result[0]["fields"][0]["examples"] == [0, 3] and not r.result[0]["fields"][0]["isAllValues"]
    assert json.dumps(QueryResult.from_dict(json.loads(json.dumps(r.to_dict()))).to_dict()) == json.dumps(r.to_dict())


def test_get_schema_finds_periodic_values():
    d = DeltaTraceDatabase()
    d.execute_query(R.add(target="c", raw_add_data=[{"s": "ab"[i % 2]} for i in range(1000)]).build())
    assert d.execute_query(R.get_schema("c", limit=100).build()).result[0]["fields"][0]["examples"] == ["a", "b"]


def test_get_schema_permissions(db):
    p = {"users": Permission([T.search]), "orders": Permission([T.getSchema])}
    r = db.execute_query(R.get_schema().build(), p)
    assert [c["collection"] for c in r.result] == ["orders"]
    assert all("examples" not in f for f in r.result[0]["fields"])
    assert not db.execute_query(R.get_schema("users").build(), p).is_success


def test_get_schema_limits_the_number_of_fields():
    d = DeltaTraceDatabase()
    d.execute_query(R.add(target="c", raw_add_data=[{"m": {f"id{i}": i for i in range(1000)}}]).build())
    c = d.execute_query(R.get_schema("c").build()).result[0]
    assert len(c["fields"]) == 200 and c["isFieldsTruncated"]


# ---------------------------------------------------------------- dry run
def test_dry_run_changes_nothing(db):
    called, before = [], json.dumps(db.to_dict())
    db.add_listener("users", lambda: called.append(1))
    c = {"className": "Query", "target": "users"}
    node = FieldGreaterThan("age", 21).to_dict()
    for q, expected in [
        ({"type": "update", "queryNode": node, "overrideData": {"age": 0}}, (0, 2, 0)),
        ({"type": "delete", "queryNode": node}, (0, 0, 2)),
        ({"type": "add", "serialKey": "id", "addData": [{"id": -1}]}, (1, 0, 0)),
        ({"type": "mask", "maskFields": ["address.city"], "maskValue": "*"}, (0, 4, 0)),
        ({"type": "removeCollection"}, (0, 0, 4)),
    ]:
        r = db.execute_query_object({"className": "DryRunQuery", "query": {**c, **q}, "exampleLimit": 1})
        assert r.is_success and r.result.update_count == (1 if q["type"] == "removeCollection" else sum(expected))
        x = r.changes[0]
        assert (x["added"], x["changed"], x["deleted"]) == expected and len(x["examples"]) == 1
        assert QueryExecutionResult.from_dict(json.loads(json.dumps(r.to_dict()))).to_dict() == r.to_dict()
    r = db.execute_query_object(DryRunQuery(TransactionQuery([
        R.clear(target="users").build(), R.add(target="new", raw_add_data=[{"a": 1}]).build()])))
    assert [(x["collection"], x["added"], x["deleted"], x["isCreated"]) for x in r.changes] == [
        ("users", 0, 4, False), ("new", 1, 0, True)]
    assert json.dumps(db.to_dict()) == before and called == []


def test_dry_run_from_json(db):
    q = {"className": "Query", "type": "clear", "target": "users"}
    r = db.execute_query_object(UtilQuery.convert_from_json({"className": "DryRunQuery", "query": q}))
    assert r.changes[0]["deleted"] == 4 and db.collection("users").length == 4
    for wrong in [{}, {"query": "clear"}, {"query": q, "exampleLimit": "3"}]:
        with pytest.raises(QueryFormatError):
            UtilQuery.convert_from_json({"className": "DryRunQuery", **wrong})


def test_dry_run_permissions(db):
    q = DryRunQuery(R.clear(target="users").build())
    r = db.execute_dry_run(q, {"users": Permission([T.clear])})
    assert r.is_success and r.changes[0]["deleted"] == 4 and r.changes[0]["examples"] == []
    assert not db.execute_dry_run(q, {"users": Permission([T.search])}).is_success


# ---------------------------------------------------------------- resultFields, maxResultBytes
def test_result_fields(db):
    r = db.execute_query(R.get_all(target="users", limit=1).set_result_fields(["address.city", "id", "none"]).build())
    assert r.result == [{"id": 0, "address": {"city": "Tokyo"}}]
    r = db.execute_query(R.get_all(target="users", limit=1).set_result_fields(["address.city", "address"]).build())
    assert r.result == [{"address": {"city": "Tokyo", "zip": None}}]
    r.result[0]["address"]["city"] = "x"
    assert db.collection("users").raw[0]["address"]["city"] == "Tokyo"
    with pytest.raises(ValueError):
        R.get_all(target="users").set_result_fields([]).build()


def test_max_result_bytes(db):
    d = DeltaTraceDatabase()
    d.execute_query(R.add(target="c", raw_add_data=[{"a": "あ"}] * 5).build())  # {"a":"あ"} は 11 バイト
    run = lambda b: d.execute_query(b.build())
    r = run(R.get_all(target="c").set_max_result_bytes(25))  # [] と、11 + 1 + 11
    assert (len(r.result), r.is_truncated, r.next_offset, r.hit_count) == (2, True, 2, 5)
    assert len(run(R.get_all(target="c").set_max_result_bytes(24)).result) == 1
    r = run(R.get_all(target="c", offset=3).set_max_result_bytes(25))
    assert (len(r.result), r.is_truncated, r.next_offset) == (2, False, None)
    r = run(R.get_all(target="c").set_max_result_bytes(5))
    assert (r.result, r.is_truncated, codes(r)) == ([], True, [("resultTooLarge", "maxResultBytes", None)])
    assert r.to_short_dict() == {"isSuccess": True, "hitCount": 5, "warnings": [r.warnings[0]["message"]],
                                 "isTruncated": True}
    q = {"className": "Query", "type": "aggregate", "target": "c", "groupBy": [{"field": "a"}],
         "aggregations": [{"type": "count_"}], "resultFields": ["a"]}
    assert d.execute_query_object({**q, "maxResultBytes": 25}).result == [{"a": "あ", "count_": 5}]  # 23 バイト
    r = d.execute_query_object({**q, "maxResultBytes": 22})
    assert (r.result, r.is_truncated, r.next_offset) == ([], True, None)
    for wrong in (-1, 50.5, "100"):
        with pytest.raises(ValueError):
            R.get_all(target="c").set_max_result_bytes(wrong).build()


def test_max_result_bytes_counts_as_dart():
    # Dart版のテストと同じ値。
    values = [1e16, 1.5e20, 1e21, 1e-4, 1.5e-5, 1e-6, 1e-7, 1.5e-10, -1e16, 0.0, 1e300, 1.5, "\ud800", "😀"]
    sizes = [19, 23, 5, 6, 8, 8, 4, 7, 20, 3, 6, 3, 8, 6]
    for v, size in zip(values, sizes):
        db = DeltaTraceDatabase()
        db.execute_query(RawQueryBuilder.add("c", [{"v": v}]).build())
        n = lambda b: len(db.execute_query(RawQueryBuilder.get_all("c").set_max_result_bytes(b).build()).result)
        assert (n(size + 7), n(size + 8)) == (0, 1), v  # [{"v":}] は8文字
