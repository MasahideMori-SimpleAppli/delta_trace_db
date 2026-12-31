# coding: utf-8
import json

import pytest

from delta_trace_db import *

B = RawQueryBuilder
F = EnumFieldUpdateType
T = EnumQueryType


def make(*items):
    db = DeltaTraceDatabase()
    db.execute_query(B.add("c", [{"id": -1, **i} for i in items], serial_key="id").build())
    return db


def data(db, target="c"):
    d = db.collection_to_dict(target)
    return None if d is None else d["data"]


def patch(db, node, *updates, **k):
    q = B.patch("c", node, list(updates), **k).build()
    return db.execute_query_object(json.loads(json.dumps(q.to_dict())))


# ------------------------------------------------------------ patch
def test_patch_changes_only_what_it_names():
    db = make({"o": {"x": 1, "y": {"z": 1}}, "l": [1, 2, 1], "n": 1, "s": "t"}, {"n": 5})
    called = []
    db.add_listener("c", lambda: called.append(1))
    r = patch(db, FieldEquals("id", 0), FieldUpdate(F.set_, "o.y.z", [1]), FieldUpdate(F.increment_, "n", 1.5),
              FieldUpdate(F.append_, "l", values=[3, 3]), FieldUpdate(F.appendUnique_, "l", values=[3, 4, 4, True]),
              FieldUpdate(F.removeValues_, "l", values=[1]), FieldUpdate(F.remove_, "s"),
              FieldUpdate(F.append_, "new.list", values=["a"]), FieldUpdate(F.increment_, "new.count", 2),
              return_data=True)
    assert (r.update_count, r.hit_count, called) == (1, 1, [1])
    assert r.result == data(db)[:1] == [{"id": 0, "o": {"x": 1, "y": {"z": [1]}}, "l": [2, 3, 3, 4, True], "n": 2.5,
                                         "new": {"list": ["a"], "count": 2}}]
    assert data(db)[1] == {"id": 1, "n": 5}
    r.result[0]["l"].append(9)
    assert len(data(db)[0]["l"]) == 5


@pytest.mark.parametrize("update,why", [
    (FieldUpdate(F.append_, "n", values=[1]), 'append_: "n" is a number, not a list.'),
    (FieldUpdate(F.increment_, "l", 1), 'increment_: "l" is a list, not a number.'),
    (FieldUpdate(F.increment_, "b", 1), 'increment_: "b" is bool, not a number.'),
    (FieldUpdate(F.increment_, "n", 2 ** 63 - 1), 'increment_: "n" does not fit in 64 bits.'),
    (FieldUpdate(F.set_, "l.x", 1), 'set_: "l" is a list, not a map.'),
])
def test_a_patch_that_cannot_be_applied_changes_nothing(update, why):
    db = make({"x": 1}, {"n": 1, "l": [], "b": True})
    before = db.to_dict()
    r = patch(db, FieldGreaterThanOrEqual("id", 0), FieldUpdate(F.set_, "x", 9), update)
    assert not r.is_success and r.error_message == why and db.to_dict() == before


@pytest.mark.parametrize("src,why", [
    ({"type": "append_", "field": "a", "value": 1}, '"values" is required. Rename "value" to it.'),
    ({"type": "append_", "field": "a", "values": "x"}, '"values" (a list) is required'),
    ({"type": "set_", "field": "a"}, 'FieldUpdate(set_): "value" is required.'),
    ({"type": "increment_", "field": "a", "value": "1"}, "a number"),
    ({"type": "append", "field": "a"}, 'Did you mean "append_"'),
    ({"type": "set_", "field": "a..b", "value": 1}, "must be a field name"),
])
def test_field_update_explains_a_mistake(src, why):
    with pytest.raises(ValueError) as e:
        FieldUpdate.from_dict(src)
    assert why in str(e.value)


def test_patch_one_and_the_optimistic_lock():
    db = make({"rev": 1}, {"rev": 1})
    q = lambda v: B.patch_one("c", FieldEquals("rev", 1), [FieldUpdate(F.set_, "v", v), FieldUpdate(F.increment_, "rev", 1)]).build()
    assert [db.execute_query(q(i)).is_success for i in range(3)] == [True, True, False]
    assert [d["v"] for d in data(db)] == [0, 1]


def test_patch_in_a_transaction_and_in_a_dry_run():
    db = make({"o": {"n": 1}, "s": "x"})
    good = B.patch("c", FieldEquals("id", 0), [FieldUpdate(F.increment_, "o.n", 1)]).build()
    bad = B.patch("c", FieldEquals("id", 0), [FieldUpdate(F.increment_, "s", 1)]).build()
    assert not db.execute_query_object(TransactionQuery([good, bad])).is_success and data(db)[0]["o"] == {"n": 1}
    r = db.execute_query_object(DryRunQuery(good))
    assert r.changes[0]["changed"] == 1 and data(db)[0]["o"] == {"n": 1}
    assert r.changes[0]["examples"][0]["after"]["o"] == {"n": 2}


def test_wrong_kinds_are_explained():
    """Dart版と同じく、使わない項目でも例外にする。"""
    db = make({}, {})
    before = db.to_dict()
    for src, why in (
            ({"type": "getAll", "limit": "5"}, "Query.limit: must be an integer."),
            ({"type": "getAll", "limit": True}, "Query.limit: must be an integer."),
            ({"type": "count", "limit": "5"}, "Query.limit: must be an integer."),
            ({"type": "mask", "maskFields": "id"}, "Query.maskFields: must be a list of strings."),
            ({"type": "clear", "resetSerial": "false"}, "Query.resetSerial: must be true or false."),
            ({"type": "delete", "queryNode": {}}, 'QueryNode: "type" is required.'),
            # 以前は、条件なしとして全件を削除していた。
            ({"type": "delete", "queryNode": {"type": "and_", "conditions": {}}},
             "QueryNode.conditions: must be a list of maps.")):
        with pytest.raises(QueryFormatError) as e:
            db.execute_query_object({"className": "Query", "target": "c", **src})
        assert str(e.value) == why
    assert db.to_dict() == before


def test_missing_parts_are_explained():
    db = make({})
    e = lambda **k: db.execute_query_object({"className": "Query", "target": "c", **k}).error_message
    assert e(type="patch") == '"queryNode", "updates" is required for patch.'
    assert e(type="upsert", addData=[{"a": 1}]) == '"matchKeys" is required for upsert.'
    assert e(type="searchText") == '"text" is required for searchText.'


@pytest.mark.parametrize("src,why", [
    ({"type": "patch", "updates": {"a": 1}}, "Query.updates: must be a list of maps."),
    ({"type": "patch", "updates": [{"type": "append_", "field": "a", "values": "x"}]}, '"values" (a list) is required'),
    ({"type": "getAll", "resultFields": "id"}, "must be a list of strings."),
    ({"type": "getAll", "maxResultBytes": "9"}, "Query.maxResultBytes: must be an integer."),
    ({"type": "searchText", "text": 1}, "Query.text: must be a string."),
    ({"type": "add", "addData": {"a": 1}}, "Query.addData: must be a list of maps."),
    ({"type": "getAll", "sortObj": "a"}, "Query.sortObj: must be a map."),
    ({"type": "getAll", "sortObj": {"field": "a"}}, "sortObj.className: must be"),
])
def test_convert_from_json_keeps_the_reason(src, why):
    with pytest.raises(ValueError) as e:
        UtilQuery.convert_from_json({"className": "Query", "target": "c", **src})
    assert why in str(e.value)


# ------------------------------------------------------------ upsert
def test_upsert():
    db = DeltaTraceDatabase()
    u = lambda items, keys=("k",): db.execute_query(B.upsert("c", items, list(keys), serial_key="id", return_data=True).build())
    r = u([{"id": -1, "k": "a", "v": 1}, {"id": -1, "k": "b", "v": 1}, {"id": -1, "k": "a", "w": 2}])
    assert (r.update_count, r.hit_count, r.db_length) == (2, 0, 2)
    assert r.result == data(db) == [{"id": 0, "k": "a", "v": 1, "w": 2}, {"id": 1, "k": "b", "v": 1}]
    r = u([{"id": -1, "k": "b", "v": 5}, {"id": -1, "k": "c", "v": None}, {"id": -1, "k": "b", "x": 1}])
    assert (r.update_count, r.hit_count) == (2, 1) and r.result[0] == {"id": 1, "k": "b", "v": 5, "x": 1}
    assert db.collection_to_dict("c")["serialNum"] == 3
    before = db.to_dict()
    r = u([{"id": -1, "k": "z"}, {"id": -1, "v": 1}])
    assert not r.is_success and "addData[1]" in r.error_message and "(k)" in r.error_message
    assert not u([{"id": -1, "k": float("nan")}]).is_success and not u([{"id": -1, "k": "a"}], ["id"]).is_success
    assert db.to_dict() == before
    db.execute_query(B.add("c", [{"k": "a"}]).build())
    r = u([{"id": -1, "k": "a"}])
    assert not r.is_success and "Two or more items" in r.error_message


def test_a_failed_upsert_does_not_create_a_collection():
    db = DeltaTraceDatabase()
    assert not db.execute_query(B.upsert("x", [{"a": None}], ["a"]).build()).is_success and data(db, "x") is None


# ------------------------------------------------------------ searchText
def find(db, text, **k):
    r = db.execute_query(B.search_text("c", text, **k).build())
    assert r.is_success, r.error_message
    return [(d["id"], s) for d, s in zip(r.result, r.scores)]


def test_search_text_ignores_okurigana_and_joins_synonyms():
    db = make({"t": "取り消しの手順"}, {"t": "予約の取消"}, {"t": "打合せの記録"}, {"t": "サーバの設定"}, {"t": "消しゴム"}, {"t": "無関係"})
    ids = lambda text: [i for i, _ in find(db, text)]
    assert ids("取消") == [1, 0] and ids("取り消し")[:2] == [0, 1] and ids("打ち合わせ")[0] == 2
    assert find(db, "サーバー") == [(3, 0.9)] and find(db, "undo|取消|キャンセル") == [(1, 1.0), (0, 0.9)]


def test_search_text_in_japanese_and_english():
    db = make({"t": "取り消しの設計と衝突の報告"}, {"t": "サーバーの起動が遅い"}, {"t": "ｻｰﾊﾞｰ ＡＢＣ"}, {"t": "Undo Conflict の扱い"},
              {"t": "メモ", "o": {"l": ["取消のテスト"]}}, {"t": "さーばの", "n": 5}, {"t": "delta_trace_db 0.10.1"})
    ids = lambda text, **k: [i for i, _ in find(db, text, **k)]
    assert find(db, "取り消しの設計")[0] == (0, 1.0) and ids("取り消しの設計")[1] == 4
    assert ids("サーバー") == [2, 1, 5]  # 長音と幅の違いは無視し、近い言葉も見つける
    assert ids("abc") == ids("ＡＢＣ") == [2] and ids("undo CONFLICT") == [3] and ids("conflct") == [3]
    assert ids("0.10.1") == ids("delta_trace_db") == [6]
    assert ids("設計", query_node=FieldEquals("id", 0)) == [0] and ids("取消", text_fields=["o.l"]) == [4]
    assert ids("のの", sort_obj=SingleSort("id")) == []
    assert not db.execute_query(B.search_text("c", "、。").build()).is_success


def test_scores_follow_the_size_limit():
    db = make(*[{"t": f"設計 {i}"} for i in range(5)])
    r = db.execute_query(B.search_text("c", "設計").set_max_result_bytes(50).build())
    assert r.is_truncated and len(r.result) == len(r.scores) == 2 and r.next_offset == 2 and r.hit_count == 5
    assert QueryResult.from_dict(json.loads(json.dumps(r.to_dict()))).to_dict() == r.to_dict()
    assert r.to_short_dict()["scores"] == r.scores


# ------------------------------------------------------------ 権限と警告
def test_permissions():
    db = make({"k": 1})
    ok = lambda b, *t: db.execute_query(b.build(), {"c": Permission(list(t))}).is_success
    up = [FieldUpdate(F.set_, "v", 1)]
    q = B.patch("c", FieldEquals("k", 1), up)
    # update では項目を消せないため、patch には専用の権限が必要。他の新しい種類も同じ。
    assert ok(q, T.patch) and not ok(q, T.update, T.updateOne, T.patchOne)
    q = B.patch_one("c", FieldEquals("k", 1), up)
    assert ok(q, T.patchOne) and not ok(q, T.update, T.updateOne, T.patch)
    q = B.upsert("c", [{"k": 1}], ["k"], return_data=True)
    # upsert は既存データの参照を伴うため、search または searchOne の権限も必要。
    assert not ok(q, T.upsert) and not ok(q, T.search) and not ok(q, T.update, T.add)
    assert ok(q, T.upsert, T.search) and ok(q, T.upsert, T.searchOne)
    q = B.search_text("c", "x")
    assert ok(q, T.searchText) and not ok(q, T.search, T.searchOne, T.getAll)


def test_search_text_with_a_long_text():
    db = make({"t": "漢字"})
    for c in ("漢", "ー", "😀"):  # 絵文字も1文字と数える
        assert db.execute_query(B.search_text("c", c * 1000).build()).is_success
        r = db.execute_query(B.search_text("c", c * 1001).build())
        assert not r.is_success and r.error_message == "text must be 1000 characters or less."


def test_warnings():
    db = make({"name": "a", "o": {"x": 1}})
    w = lambda b: [(i["code"], i["where"], i["name"]) for i in db.execute_query(b.set_with_warnings().build()).warnings or []]
    assert w(B.patch("c", FieldEquals("nmae", 1), [FieldUpdate(F.set_, "o.xx", 1)])) == [
        ("unknownField", "queryNode", "nmae"), ("unknownField", "updates", "o.xx")]
    # 似た名前が無ければ、新しい項目とみなす。消す場合は警告する。
    job = lambda t, **k: w(B.patch("c", FieldEquals("name", "a"), [FieldUpdate(t, "job", **k)]))
    assert job(F.remove_) == [("unknownField", "updates", "job")] and job(F.set_, value=1) == []
    assert w(B.upsert("c", [{"name": "b", "nmae": 1}], ["name"])) == [("unknownField", "addData", "nmae")]
    assert w(B.search_text("c", "a", text_fields=["nam"])) == [("unknownField", "textFields", "nam")]
