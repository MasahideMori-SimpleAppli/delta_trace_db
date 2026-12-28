# coding: utf-8
import pytest

from delta_trace_db import *

NODE = {"type": "equals_", "field": "name", "value": "Taro"}


def make(**kwargs):
    return {"className": "Query", "type": "search", "target": "users", "queryNode": NODE, **kwargs}


@pytest.mark.parametrize("query, where, name, first", [
    (make(type="serch"), "Query.type", "serch", "search"),
    (make(type="find"), "Query.type", "find", "add"),
    (make(type=None), "Query.type", None, "add"),
    (make(queryNode={**NODE, "type": "equal"}), "QueryNode.type", "equal", "equals_"),
    (make(queryNode={**NODE, "vType": "strng_"}), "vType", "strng_", "string_"),
    (make(queryNode={"type": "not_", "condition": {**NODE, "type": "greater"}}), "QueryNode.type", "greater",
     "greaterThan_"),
    (make(queryNode={"type": "equals_", "filed": "name", "value": 1}), "QueryNode(equals_)", "field", "filed"),
    (make(type="aggregate", aggregations=[{"type": "sum", "field": "age"}]), "Aggregation.type", "sum", "sum_"),
    (make(sortObj={"className": "SingleSort", "field": "age", "vType": "integer"}), "vType", "integer", "int_"),
    (make(sortObj={"className": "SingleSort", "filed": "age"}), "SingleSort", "field", "filed"),
])
def test_wrong_value(query, where, name, first):
    for f in (DeltaTraceDatabase().execute_query_object, UtilQuery.convert_from_json):
        with pytest.raises(QueryFormatError) as e:
            f(query)
        d = e.value.to_dict()
        # 以前の版は KeyError だったため、どちらでも受けられるようにしている。
        assert isinstance(e.value, ValueError) and isinstance(e.value, KeyError)
        assert str(e.value) == d["errorMessage"]
        assert (d["where"], d["name"], d["candidates"][0], d["isSuccess"]) == (where, name, first, False)


def test_missing_value_and_long_name():
    with pytest.raises(QueryFormatError, match='"value" is required'):
        Query.from_dict(make(queryNode={"type": "equals_", "field": "name"}))
    with pytest.raises(QueryFormatError) as e:
        Query.from_dict(make(type="x" * 1000000))
    assert len(str(e.value)) < 1000


def test_missing_parameter():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="users", raw_add_data=[{"name": "Taro"}]).build())
    r = db.execute_query_object({"className": "Query", "type": "delete", "target": "users"})
    assert not r.is_success and r.error_message == '"queryNode" is required for delete.'



def test_delete_without_a_value_deletes_nothing():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="users", raw_add_data=[{"id": 1}, {"id": 2, "name": None}]).build())
    with pytest.raises(QueryFormatError):
        db.execute_query_object(make(type="delete", queryNode={"type": "equals_", "field": "name"}))
    assert db.collection("users").length == 2


def test_short_query():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="users", raw_add_data=[{"name": "Taro", "age": 3}]).build())
    assert db.execute_query_object(make()).hit_count == 1
    r = db.execute_query_object({"className": "Query", "type": "aggregate", "target": "users",
                                 "aggregations": [{"type": "sum_", "field": "age"}]})
    assert r.result == [{"sum_age": 3.0}]
    # null は、省略した場合と同じ。
    r = db.execute_query_object(make(queryNode={**NODE, "vType": None},
                                     sortObj={"className": "SingleSort", "field": "age", "vType": None}))
    assert r.hit_count == 1
    q = Query.from_dict(make())
    assert q.must_affect_at_least_one is True and q.return_data is False
