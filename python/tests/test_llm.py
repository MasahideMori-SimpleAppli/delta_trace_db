# coding: utf-8
import pytest

from delta_trace_db import *

SCHEMA = [{"collection": "users", "length": 2, "scanned": 2, "isFieldsTruncated": False, "fields": [
    {"name": "age", "count": 2, "types": {"int": 1, "null": 1}, "examples": [30], "isAllValues": True},
    {"name": "tags", "count": 2, "types": {"list": 2}, "examples": ["a"], "isAllValues": False},
    {"name": "mixed", "count": 2, "types": {"int": 1, "string": 1}, "examples": [1, "x"], "isAllValues": True}]}]


def test_schema_text():
    assert UtilLlm.schema_text(SCHEMA) == (
        'users (2 items)\n- age: int/null (only 30)\n- tags: list (e.g. "a")\n- mixed: int/string (only 1, "x")')


def test_query_schema():
    s = UtilLlm.query_schema(SCHEMA, [EnumQueryType.search, EnumQueryType.delete], max_result_bytes=500)
    search, delete = s["properties"]["query"]["anyOf"]
    assert search["properties"]["target"] == {"const": "users"}
    assert search["properties"]["maxResultBytes"] == {"const": 500}
    assert "limit" in search["required"] and "limit" not in delete["properties"]
    conditions = s["$defs"]["condition0"]["anyOf"]
    # 型が混ざる項目は、null との比較（最後）にだけ使える。
    assert [c["properties"]["field"]["enum"] for c in conditions] == [
        ["age"], ["age"], ["tags"], ["age", "tags", "mixed"]]
    assert conditions[0]["properties"]["value"] == {"type": "integer"}


def test_query_schema_of_unusual_collections():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="a", raw_add_data=[{"x": 2, "n": 1}, {"x": 1.5, "n": 2}]).build())
    db.execute_query(RawQueryBuilder.add(target="b", raw_add_data=[{"tags": ["a"]}]).build())
    schema = db.execute_query(RawQueryBuilder.get_schema().build()).result
    types = [EnumQueryType.search, EnumQueryType.aggregate, EnumQueryType.update]
    a, _, _, b, c = UtilLlm.query_schema(schema, types)["properties"]["query"]["anyOf"]
    n, x = a["properties"]["sortObj"]["anyOf"]
    assert (n["properties"]["field"], x["properties"]["field"]) == ({"enum": ["n"]}, {"enum": ["x"]})
    sort = {"className": "SingleSort", "field": "x", "vType": x["properties"]["vType"]["const"]}
    r = db.execute_query_object({"className": "Query", "type": "getAll", "target": "a", "sortObj": sort})
    assert [i["x"] for i in r.result] == [1.5, 2]
    # 選べる項目が無い部分は、書き出さない。
    assert "sortObj" not in b["properties"] and "groupBy" not in c["properties"]
    with pytest.raises(ValueError):
        UtilLlm.query_schema([])
