# coding: utf-8
import pytest

from delta_trace_db import *


def _db(**collections):
    db = DeltaTraceDatabase()
    for name, items in collections.items():
        db.execute_query(RawQueryBuilder.add(target=name, raw_add_data=items).build())
    return db


def _add(target):
    return RawQueryBuilder.add(target=target, raw_add_data=[{"a": 2}]).build()


@pytest.mark.parametrize("name", [None, "n"])
def test_listeners_can_be_changed_in_a_listener(name):
    db, calls = _db(x=[{"a": 1}], y=[{"a": 1}]), []

    def added():
        calls.append("added")

    def once():
        calls.append("once")
        db.remove_listener("x", once, name=name)
        db.add_listener("x", added, name="added")

    db.add_listener("x", once, name=name)
    db.add_listener("y", lambda: calls.append("y"))
    r = db.execute_transaction_query(TransactionQuery([_add("x"), _add("y")]))
    assert r.is_success
    assert calls == ["once", "y"]
    assert db.execute_query(_add("x")).is_success
    assert calls == ["once", "y", "added"]


def test_a_listener_removed_during_notification_is_not_called():
    db, calls = _db(x=[{"a": 1}]), []

    def second():
        calls.append("second")

    def first():
        calls.append("first")
        db.remove_listener("x", second, name="second")

    db.add_listener("x", first, name="first")
    db.add_listener("x", second, name="second")
    db.execute_query(_add("x"))
    assert calls == ["first"]


def test_transaction_in_a_listener_keeps_other_notifications():
    db, calls = _db(x=[{"a": 1}], y=[{"a": 1}]), []
    inner = TransactionQuery([RawQueryBuilder.get_all(target="y").build()])
    db.add_listener("x", lambda: (calls.append("x"), db.execute_transaction_query(inner)))
    db.add_listener("y", lambda: calls.append("y"))
    db.execute_transaction_query(TransactionQuery([_add("x"), _add("y")]))
    assert calls == ["x", "y"]


def test_listeners_do_not_recreate_a_removed_collection():
    db = _db(x=[{"a": 1}], y=[{"a": 1}])
    db.remove_listener("none", print)
    assert db.find_collection("none") is None
    db.add_listener("x", lambda: db.remove_collection("y"))
    assert db.execute_transaction_query(TransactionQuery([_add("x"), _add("y")])).is_success
    assert db.find_collection("y") is None


def test_no_notification_if_the_collection_is_empty():
    db, calls = DeltaTraceDatabase(), []
    db.add_listener("x", lambda: calls.append(1))
    db.execute_query(RawQueryBuilder.rename_field(target="x", rename_before="a", rename_after="b").build())
    db.execute_query(RawQueryBuilder.conform_to_template(target="x", template={"a": 1}).build())
    assert calls == []


@pytest.mark.parametrize("end_before, limit, expected", [
    ({"i": 3}, 0, []), ({"i": 3}, 2, [1, 2]), ({"i": 3}, 9, [0, 1, 2]), (None, 0, []),
    ({"i": 3}, -1, None), (None, -1, None),
])
def test_limit(end_before, limit, expected):
    db = _db(x=[{"i": i} for i in range(5)])
    r = db.execute_query(RawQueryBuilder.get_all(target="x", end_before=end_before, limit=limit).build())
    assert r.is_success == (expected is not None)
    assert [e["i"] for e in r.result] == (expected or [])


def test_get_all_returns_a_copy():
    db = _db(x=[{"a": {"b": 1}}])
    for limit in (None, 1):
        r = db.execute_query(RawQueryBuilder.get_all(target="x", limit=limit).build())
        r.result[0]["a"]["b"] = 2
        r.result.clear()
    assert db.collection("x").raw == [{"a": {"b": 1}}]
