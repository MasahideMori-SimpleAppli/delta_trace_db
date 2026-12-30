# coding: utf-8
from delta_trace_db.db.delta_trace_db_core import DeltaTraceDatabase
from delta_trace_db.query.nodes.comparison_node import FieldEquals
from delta_trace_db.query.raw_query_builder import RawQueryBuilder


def test_only_add_queries_create_a_missing_collection():
    db = DeltaTraceDatabase()
    r1 = db.execute_query(
        RawQueryBuilder.search(target="user", query_node=FieldEquals("name", "a")).build()
    )
    assert r1.is_success is True
    assert r1.hit_count == 0
    assert db.find_collection("user") is None
    db.execute_query(
        RawQueryBuilder.add(target="user", raw_add_data=[{"name": "a"}]).build()
    )
    assert db.find_collection("user").length == 1
