# coding: utf-8
import copy

import pytest

from delta_trace_db import DeltaTraceDatabase, FieldEquals, MergeQueryParams, RawQueryBuilder


def _nest(n):
    v = 1
    for _ in range(n):
        v = {"d": v}
    return v


def _merge(value_depth):
    # 出力の x.v に値が入るため、元の値より1階層深くなる。
    return RawQueryBuilder.merge(merge_query_params=MergeQueryParams(
        base="b", source=[], relation_key="n", source_keys=[], output="o",
        dsl_tmp={"x": {"v": "base.v"}}, serial_base="b"))


@pytest.mark.parametrize("build, limit", [
    (lambda n: RawQueryBuilder.update(target="a", query_node=FieldEquals("n", 1), override_data={"x": _nest(n)}), 98),
    (lambda n: RawQueryBuilder.update_one(target="a", query_node=FieldEquals("n", 1), override_data={"x": _nest(n)}),
     98),
    (lambda n: RawQueryBuilder.conform_to_template(target="a", template={"x": _nest(n)}), 98),
    (_merge, 97),
])
def test_too_deep_value_is_rejected_before_writing(build, limit):
    """保存時の深さ上限を超える値は書き込み時に拒否し、何も変更しない。"""
    for depth, ok in ((limit, True), (limit + 1, False)):
        db = DeltaTraceDatabase()
        db.execute_query(RawQueryBuilder.add(target="a", raw_add_data=[{"n": 1}]).build())
        db.execute_query(RawQueryBuilder.add(target="b", raw_add_data=[{"n": 1, "v": _nest(depth)}]).build())
        before = copy.deepcopy(db.to_dict())
        assert db.execute_query(build(depth).build()).is_success is ok
        assert (db.to_dict() == before) is not ok
