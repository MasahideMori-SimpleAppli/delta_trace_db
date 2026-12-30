# coding: utf-8
import pytest

from delta_trace_db import *

NAN = float("nan")


def _add(db, data, keys, serial_key=None, must=True, permissions=None):
    q = RawQueryBuilder.add(target="t", raw_add_data=data, serial_key=serial_key, return_data=True,
                            must_affect_at_least_one=must, skip_duplicate_keys=keys).build()
    # サーバーに送る場合と同じく、辞書を経由する。
    return db.execute_query(Query.from_dict(q.to_dict()), collection_permissions=permissions)


@pytest.mark.parametrize("existing, values, expected", [
    (["x"], ["x", "y", "y", "X"], [1, 3]),
    ([1], [1.0, True, "1", 2, 2.0], [1, 2, 3]),
    ([True], [True, 1, False, 0], [1, 2, 3]),
    ([[1, 2], {"x": 1, "y": 2}], [[1, 2], [2, 1], [True, 2], {"y": 2, "x": 1}, {"x": True, "y": 2}], [1, 2, 4]),
    ([None], [None, None, ""], [0, 1, 2]),
    ([NAN, [NAN], {"x": NAN}], [NAN, NAN, [NAN], [NAN], {"x": NAN}, {"x": NAN}], [0, 1, 2, 3, 4, 5]),
])
def test_values_are_compared_by_the_auto_rules(existing, values, expected):
    """追加された要素の番号を調べる。Dart版の skip_duplicate_test.dart と同じ結果になる。"""
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="t", raw_add_data=[{"a": v} for v in existing]).build())
    r = _add(db, [{"i": i, "a": v} for i, v in enumerate(values)], ["a"])
    assert [e["i"] for e in r.result] == expected
    assert r.update_count == len(expected)
    assert r.db_length == len(existing) + len(expected)


def test_multiple_nested_and_missing_keys():
    db = DeltaTraceDatabase()
    data = [{"a": 1, "b": {"c": 1}}, {"a": 1, "b": {"c": 2}}, {"a": 1, "b": {"c": 1, "d": 0}}, {"a": 1}, {"a": 1}]
    assert _add(db, data, ["a", "b.c"]).update_count == 4
    assert _add(db, data, ["a", "b.c"]).update_count == 2
    assert _add(db, data, ["a"], must=False).update_count == 0


def test_serial_numbers_and_notifications():
    db = DeltaTraceDatabase()
    data = [{"id": -1, "a": "x"}, {"id": -1, "a": "x"}, {"id": -1, "a": "y"}]
    r = _add(db, data, ["a"], serial_key="id")
    assert [e["id"] for e in r.result] == [0, 1]
    notified = []
    db.add_listener("t", lambda: notified.append(1))
    before = db.to_dict()
    for must in [True, False]:
        assert _add(db, data, ["a"], serial_key="id", must=must).is_success is not must
        assert db.to_dict() == before
    assert notified == []
    for keys in [[], ["id", "a"]]:
        r = _add(db, [{"id": -1, "a": "z"}], keys, serial_key="id")
        assert not r.is_success
        assert "skipDuplicateKeys" in r.error_message
    assert db.to_dict() == before


@pytest.mark.parametrize("keys", ["a", [1], {"a": 1}])
def test_invalid_type(keys):
    with pytest.raises(ValueError):
        RawQueryBuilder.add(target="t", raw_add_data=[], skip_duplicate_keys=keys).build()


def test_add_csv():
    db = DeltaTraceDatabase()
    q = QueryBuilder.add_csv(target="t", csv_text="a,b\nx,1\nx,2\ny,3", skip_duplicate_keys=["a"]).build()
    assert db.execute_query(q).update_count == 2
    assert not db.execute_query(q).is_success
    assert db.collection("t").raw == [{"a": "x", "b": "1"}, {"a": "y", "b": "3"}]


@pytest.mark.parametrize("allows, expected", [
    ([EnumQueryType.add], False),
    ([EnumQueryType.search], False),
    ([EnumQueryType.add, EnumQueryType.search], True),
    ([EnumQueryType.add, EnumQueryType.searchOne], True),
])
def test_read_permission_is_required(allows, expected):
    r = _add(DeltaTraceDatabase(), [{"a": 1}], ["a"], permissions={"t": Permission(allows)})
    assert r.is_success is expected
