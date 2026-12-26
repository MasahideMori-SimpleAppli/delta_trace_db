# coding: utf-8
import copy

import pytest

from delta_trace_db import *


def _db():
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="u", raw_add_data=[{"id": 0}]).build())
    return db


ADD = RawQueryBuilder.add(target="u", raw_add_data=[{"a": 1}]).build().to_dict()
CLEAR_ADD = RawQueryBuilder.clear_add(target="u", raw_add_data=[{"a": 1}]).build().to_dict()
UPDATE = RawQueryBuilder.update(target="u", query_node=FieldEquals("id", 0), override_data={"a": 1},
                                return_data=False).build().to_dict()
CONFORM = RawQueryBuilder.conform_to_template(target="u", template={"a": 1}).build().to_dict()
RENAME = RawQueryBuilder.rename_field(target="u", rename_before="id", rename_after="x",
                                      return_data=False).build().to_dict()
MERGE = RawQueryBuilder.merge(merge_query_params=MergeQueryParams(
    base="u", source=[], relation_key="id", source_keys=[], output="o", dsl_tmp={"id": "base.id"})).build().to_dict()


def _merge(**kw):
    return {**MERGE, "mergeQueryParams": {**MERGE["mergeQueryParams"], **kw}}


# 型の違うJSONは例外になり、DBは変わらない（失敗時に元のデータが消えることもない）。
@pytest.mark.parametrize("src", [
    *[{**base, "addData": v} for base in (ADD, CLEAR_ADD) for v in ([1], [None], [[]], [{"a": 1}, 1], "ab", {"a": 1})],
    *[{**UPDATE, "overrideData": v} for v in ([["a", 1]], [[1, 1]], "ab")],
    *[{**CONFORM, "template": v} for v in ("ab", ["a"])],
    {**RENAME, "renameAfter": 1},
    {**ADD, "target": 1},
    {**ADD, "target": None},
    _merge(output=1), _merge(output=None), _merge(source="u"), _merge(dslTmp=["id"]),
])
def test_invalid_types_are_rejected(src):
    db = _db()
    before = db.to_dict()
    for s in (src, {**TransactionQuery(queries=[]).to_dict(), "queries": [ADD, src]}):
        with pytest.raises(ValueError):
            UtilQuery.convert_from_json(copy.deepcopy(s))
        with pytest.raises(ValueError):
            db.execute_query_object(copy.deepcopy(s))
        assert db.to_dict() == before


# 必須の値がない場合は失敗し、DBは変わらない。
@pytest.mark.parametrize("src", [
    {**ADD, "addData": None}, {**CLEAR_ADD, "addData": None}, {**UPDATE, "overrideData": None},
    {**CONFORM, "template": None}, {**RENAME, "renameAfter": None}, {**RENAME, "renameBefore": None},
])
def test_missing_values_fail_without_change(src):
    db = _db()
    before = db.to_dict()
    assert db.execute_query_object(src).is_success is False
    assert db.to_dict() == before


def test_valid_queries_still_work():
    for src in (ADD, CLEAR_ADD, UPDATE, CONFORM, RENAME, MERGE):
        assert _db().execute_query_object(src).is_success is True
