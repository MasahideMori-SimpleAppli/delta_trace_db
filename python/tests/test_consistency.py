# coding: utf-8
import pytest

from delta_trace_db import *


def _db(values):
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="t", raw_add_data=[
        {"id": i, "a": v} for i, v in enumerate(values)]).build())
    return db


def _ids(db, node):
    """条件に一致した要素の id を返す。Dart版の consistency_test.dart と同じ結果になる。"""
    return [e["id"] for e in db.execute_query(RawQueryBuilder.search(target="t", query_node=node).build()).result]


@pytest.mark.parametrize("values", [[1, "x"], [1, 2.5]])
def test_failed_query_changes_nothing(values):
    db = _db(values)
    before = db.to_dict()
    notified = []
    db.add_listener("t", lambda: notified.append(1))
    node = FieldGreaterThanOrEqual("id", 0)
    sort = SingleSort(field="a")
    for q in [
        RawQueryBuilder.delete(target="t", query_node=node, sort_obj=sort, return_data=True),
        RawQueryBuilder.update(target="t", query_node=node, override_data={"b": 1}, sort_obj=sort, return_data=True),
        RawQueryBuilder.add(target="n", raw_add_data=[]),
        RawQueryBuilder.clear_add(target="n", raw_add_data=[]),
        RawQueryBuilder.add_csv(target="n", csv_text="a,b"),
        RawQueryBuilder.add(target="n", raw_add_data=[{"a": 1}], serial_key="id"),
    ]:
        assert not db.execute_query(q.build()).is_success
        assert db.to_dict() == before
    assert notified == []


def test_update_and_delete_return_sorted_data():
    db = _db([3, 1, 2])
    sort = SingleSort(field="a")
    node = FieldGreaterThanOrEqual("a", 2)
    updated = db.execute_query(RawQueryBuilder.update(
        target="t", query_node=node, override_data={"b": [0]}, sort_obj=sort, return_data=True).build())
    expected = [{"id": 2, "a": 2, "b": [0]}, {"id": 0, "a": 3, "b": [0]}]
    assert updated.result == expected
    # 戻り値や他の要素と、中身のリストを共有しない。
    updated.result[0]["b"].append(1)
    db.collection("t").raw[0]["b"].append(2)
    assert db.collection("t").raw[2]["b"] == [0]
    db.collection("t").raw[0]["b"] = [0]
    deleted = db.execute_query(RawQueryBuilder.delete(
        target="t", query_node=node, sort_obj=sort, return_data=True).build())
    assert deleted.result == expected
    assert db.collection("t").raw == [{"id": 1, "a": 1}]


@pytest.mark.parametrize("return_data", [True, False])
def test_delete_one_return_data(return_data):
    r = _db([1]).execute_query(RawQueryBuilder.delete_one(
        target="t", query_node=FieldEquals("a", 1), return_data=return_data).build())
    assert r.update_count == 1
    assert len(r.result) == (1 if return_data else 0)


def test_auto_comparisons():
    db = _db([True, 1, 1.0, "2025-06-01", [1, 2], [True, 2], {"k": [1]}, None, [[1]]])
    assert _ids(db, FieldEquals("a", True)) == [0]
    assert _ids(db, FieldEquals("a", 1)) == [1, 2]
    assert _ids(db, FieldEquals("a", [1, 2])) == [4]
    assert _ids(db, FieldEquals("a", {"k": [1]})) == [6]
    assert _ids(db, FieldNotEquals("a", [1, 2])) == [0, 1, 2, 3, 5, 6, 7, 8]
    assert _ids(db, FieldIn("a", [True, [1, 2]])) == [0, 4]
    assert _ids(db, FieldNotIn("a", [1, [1, 2]])) == [0, 3, 5, 6, 7, 8]
    assert _ids(db, FieldContains("a", 1)) == [4]
    assert _ids(db, FieldContains("a", [1])) == [8]
    assert _ids(db, FieldGreaterThan("a", "2025-01-01")) == [3]
    assert _ids(db, FieldLessThan("a", "2025-01-01")) == []
    assert _ids(db, FieldGreaterThanOrEqual("a", "2025-06-01")) == [3]
    assert _ids(db, FieldLessThanOrEqual("a", "2025-06-01")) == [3]
    assert _ids(db, FieldGreaterThanOrEqual("a", 1)) == [1, 2]
    assert _ids(db, FieldLessThanOrEqual("a", True)) == []
    assert _ids(db, FieldLessThanOrEqual("a", [1, 2])) == []


def test_bool_and_none_as_strings():
    db = _db([True, "True", None])
    assert _ids(db, FieldStartsWith("a", "t")) == [0]
    assert _ids(db, FieldEndsWith("a", "rue")) == [0, 1]
    assert _ids(db, FieldMatchesRegex("a", "^true$")) == [0]
    v = EnumValueType.string_
    assert _ids(db, FieldEquals("a", "true", v_type=v)) == [0]
    assert _ids(db, FieldEquals("a", "null", v_type=v)) == [2]


def test_start_after_distinguishes_bool():
    db = _db([])
    data = [{"a": 1}, {"a": True}, {"a": 2}]
    db.execute_query(RawQueryBuilder.add(target="t", raw_add_data=data).build())
    r = db.execute_query(RawQueryBuilder.get_all(target="t", start_after={"a": True}).build())
    assert r.result == [{"a": 2}]
    r = db.execute_query(RawQueryBuilder.get_all(target="t", end_before={"a": True}).build())
    assert r.result == [{"a": 1}]


@pytest.mark.parametrize("must", [True, False])
def test_reset_serial_is_ignored_on_failure(must):
    kw = {"target": "t", "reset_serial": True, "must_affect_at_least_one": must}
    for q in [QueryBuilder.clear(**kw), RawQueryBuilder.clear_add(raw_add_data=[], **kw),
              QueryBuilder.clear_add_csv(csv_text="a,b", **kw)]:
        db = DeltaTraceDatabase()
        db.collection_from_dict("t", Collection.from_data([], 3).to_dict())
        notified = []
        db.add_listener("t", lambda: notified.append(1))
        assert db.execute_query(q.build()).is_success is not must
        assert db.collection("t").get_serial_num() == (3 if must else 0)
        assert len(notified) == (0 if must else 1)
