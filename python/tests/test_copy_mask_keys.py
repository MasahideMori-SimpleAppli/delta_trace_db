# coding: utf-8
import json

import pytest

from delta_trace_db import (DeltaTraceDatabase, EnumQueryType, Permission, Query, QueryFormatError, QueryBuilder, RawQueryBuilder,
                            TransactionQuery, UtilQuery)


def _db(items):
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="a", raw_add_data=items, serial_key="id").build())
    return db


def _json(db):
    """キーの順序も含めて比較するため、JSON文字列にする。"""
    return json.dumps(db.collection("a").raw, separators=(",", ":"))


def _mixed():
    """address の形式が揃っていないデータ。"""
    return [
        {"id": -1, "address": {"city": "x", "zip": "1"}, "name": "n"},
        {"id": -1, "address": {"zip": "1"}},
        {"id": -1, "address": "x 1"},
        {"id": -1, "address": [1]},
        {"id": -1, "address": None},
        {"id": -1},
    ]


def test_copy_collection():
    db = _db([{"id": -1, "v": {"x": 1}}])
    q = RawQueryBuilder.copy_collection(target="a", copy_to="b").build()
    r = db.execute_query_object(q.to_dict())
    assert [r.is_success, r.update_count, r.db_length] == [True, 1, 1]
    assert db.collection("b").get_serial_num() == 1
    db.collection("b").raw[0]["v"]["x"] = 2
    assert db.collection("a").raw[0]["v"]["x"] == 1
    # 既存の複製先、存在しない複製元、トランザクションは失敗する。
    assert db.execute_query(q).is_success is False
    q2 = RawQueryBuilder.copy_collection(target="z", copy_to="c").build()
    assert db.execute_query(q2).is_success is False
    assert db.find_collection("c") is None
    q3 = RawQueryBuilder.copy_collection(target="a", copy_to="c").build()
    assert db.execute_transaction_query(TransactionQuery(queries=[q3])).is_success is False
    # 複製元の読み取り権限と、複製先の copyCollection の権限が必要。
    read = Permission([EnumQueryType.search])
    copy = Permission([EnumQueryType.copyCollection])
    assert UtilQuery.check_permissions(q3, {"a": read}) is False
    assert UtilQuery.check_permissions(q3, {"a": copy, "c": copy}) is False
    assert UtilQuery.check_permissions(q3, {"a": read, "c": copy}) is True
    # 空のコレクションも複製できる。
    db.execute_query(RawQueryBuilder.clear(target="a").build())
    assert db.execute_query(q3).is_success is True


def test_mask_with_add_missing_fields():
    db = _db(_mixed())
    notified = []
    db.add_listener("a", lambda: notified.append(1))
    q = QueryBuilder.mask(target="a", mask_fields=["address.city", "name"], mask_value="*").build()
    r = db.execute_query_object(q.to_dict())
    assert [r.is_success, r.update_count, r.result, len(notified)] == [True, 6, [], 1]
    assert _json(db) == (
        '[{"id":0,"address":{"zip":"1","city":"*"},"name":"*"},'
        '{"id":1,"address":{"zip":"1","city":"*"},"name":"*"},'
        '{"id":2,"address":{"city":"*"},"name":"*"},'
        '{"id":3,"address":{"city":"*"},"name":"*"},'
        '{"id":4,"address":{"city":"*"},"name":"*"},'
        '{"id":5,"address":{"city":"*"},"name":"*"}]')


def test_mask_without_add_missing_fields():
    db = _db(_mixed())
    r = db.execute_query(RawQueryBuilder.mask(
        target="a", mask_fields=["address.city"], mask_value=None,
        add_missing_fields=False, return_data=True).build())
    assert [r.update_count, len(r.result)] == [3, 3]
    assert _json(db) == (
        '[{"id":0,"address":{"city":null,"zip":"1"},"name":"n"},'
        '{"id":1,"address":{"zip":"1"}},'
        '{"id":2,"address":{"city":null}},'
        '{"id":3,"address":{"city":null}},'
        '{"id":4,"address":null},'
        '{"id":5}]')


def test_mask_failures_and_nested_duplicates():
    db = _db(_mixed())
    before = _json(db)

    def mask(target, fields):
        return db.execute_query(RawQueryBuilder.mask(target=target, mask_fields=fields, mask_value=0).build())

    # どの要素にも存在しないフィールドがあれば、何も変更しない。
    r = mask("a", ["name", "address.ctiy"])
    assert r.is_success is False
    assert r.error_message.endswith("address.ctiy")
    assert _json(db) == before
    # 存在しないコレクションは更新0件で失敗し、作成もされない。
    assert mask("z", ["name"]).is_success is False
    assert db.find_collection("z") is None
    # 親子の両方を指定した場合は親全体をマスクする。
    assert mask("a", ["address.city", "address"]).is_success is True
    assert all(e["address"] == 0 for e in db.collection("a").raw)


def test_get_keys():
    db = _db([{"a": "1", "b": "2", "id": -1}, {"a": {"x": {"y": 1}}, "c": [{"z": 1}], "id": -1}, {"a": {"w": 1}, "id": -1}])
    r = db.execute_query_object(RawQueryBuilder.get_keys(target="a").build().to_dict())
    assert r.result == [{"keys": ["a", "b", "id", "a.x", "a.x.y", "c", "a.w"]}]
    assert r.hit_count == 3
    r2 = db.execute_query(RawQueryBuilder.get_keys(target="z").build())
    assert r2.is_success is True
    assert r2.result == [{"keys": []}]


def test_mask_rejects_unsafe_input():
    """書き込むとDBを保存できなくなる深さの値や、型の違う指定では、何も変更しない。"""
    def nest(n):
        v = 1
        for _ in range(n):
            v = {"d": v}
        return v

    def mask(**k):
        db = _db(_mixed())
        before = _json(db)
        q = RawQueryBuilder.mask(target="a", mask_fields=["address.city"], mask_value=0).build().to_dict()
        r = db.execute_query_object({**q, **k})
        db.to_dict()
        return r.is_success, _json(db) == before

    assert mask(maskValue=nest(97)) == (True, False)
    assert mask(maskValue=nest(98)) == (False, True)
    with pytest.raises(QueryFormatError):
        mask(maskFields="id")
    # null は安全側（true）として扱う。
    q = RawQueryBuilder.mask(target="a", mask_fields=["id"], mask_value=0).build().to_dict()
    assert Query.from_dict({**q, "addMissingFields": None}).add_missing_fields is True


def test_mask_and_get_keys_permissions():
    """権限がなければ拒否して何も変更せず、エラー文言にDBの値を含めない。"""
    db = _db([{"id": -1, "name": "SECRET"}])
    before = _json(db)
    mask = RawQueryBuilder.mask(target="a", mask_fields=["name"], mask_value="*", return_data=True).build()
    keys = RawQueryBuilder.get_keys(target="a").build()
    for q in (mask, keys):
        for perms in ({}, {"a": Permission([EnumQueryType.search, EnumQueryType.update])}):
            r = db.execute_query(q, collection_permissions=perms)
            assert [r.is_success, r.result, r.error_message] == [False, [], "Operation not permitted."]
        assert db.execute_query(q, collection_permissions={"b": Permission([q.type])}).is_success is False
    assert _json(db) == before
    typo = RawQueryBuilder.mask(target="a", mask_fields=["name", "nmae"], mask_value="*").build()
    assert "SECRET" not in str(db.execute_query(typo).to_dict())
    assert db.execute_query(keys, collection_permissions={"a": Permission([EnumQueryType.getKeys])}).is_success is True
    assert db.execute_query(mask, collection_permissions={"a": Permission([EnumQueryType.mask])}).is_success is True


def test_mask_in_transaction():
    """失敗したトランザクションでは、マスク前の値に戻る。"""
    db = _db(_mixed())
    before = _json(db)
    mask = RawQueryBuilder.mask(target="a", mask_fields=["address"], mask_value="*").build()
    typo = RawQueryBuilder.mask(target="a", mask_fields=["nmae"], mask_value="*").build()
    assert db.execute_transaction_query(TransactionQuery(queries=[mask, typo])).is_success is False
    assert _json(db) == before
    keys = RawQueryBuilder.get_keys(target="a").build()
    r = db.execute_transaction_query(TransactionQuery(queries=[mask, keys]))
    assert r.is_success is True
    assert r.results[1].result == [{"keys": ["id", "name", "address"]}]


def test_mask_deep_path_and_unshared_value():
    """3階層のネストをマスクでき、マスク値は要素間で共有されない。"""
    db = _db([{"id": -1, "x": {"y": {"z": 1, "w": 2}}}, {"id": -1, "x": {"y": 3}}, {"id": -1}])
    q = RawQueryBuilder.mask(target="a", mask_fields=["x.y.z"], mask_value=[0]).build()
    assert db.execute_query(q).is_success is True
    raw = db.collection("a").raw
    raw[0]["x"]["y"]["z"].append(1)
    assert [e["x"] for e in raw] == [{"y": {"w": 2, "z": [0, 1]}}, {"y": {"z": [0]}}, {"y": {"z": [0]}}]
    assert q.mask_value == [0]
