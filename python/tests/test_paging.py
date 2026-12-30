# coding: utf-8
"""The Dart version (test/paging_test.dart) has the same cases."""
from delta_trace_db import AndNode, DeltaTraceDatabase, MultiSort, Query, RawQueryBuilder, SingleSort

DELETED = [{"i": i, "v": 0} for i in (0, 1, 3, 4)]
UPDATED = [{"i": i, "v": 9 if i == 2 else 0} for i in range(5)]
CURSOR = {"i": 2, "v": 0}


def _page(items, sort=None, after=None, before=None):
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="c", raw_add_data=items).build())
    kwargs = {"target": "c", "sort_obj": sort, "start_after": after, "end_before": before, "limit": 2}
    results = [db.execute_query(Query.from_dict(b.build().to_dict())) for b in (
        RawQueryBuilder.get_all(**kwargs), RawQueryBuilder.search(query_node=AndNode([]), **kwargs))]
    ids = [[e["i"] for e in r.result] if r.is_success else r.error_message for r in results]
    assert ids[0] == ids[1]
    return ids[0] if isinstance(ids[0], list) else None


def test_position_is_determined_by_the_sort_fields():
    asc = SingleSort(field="i")
    desc = SingleSort(field="i", reversed_=True)
    for items in (DELETED, UPDATED):
        assert _page(items, sort=asc, after=CURSOR) == [3, 4]
        assert _page(items, sort=asc, before=CURSOR) == [0, 1]
        assert _page(items, sort=desc, after=CURSOR) == [1, 0]
        assert _page(items, sort=desc, before=CURSOR) == [4, 3]
        assert _page(items, sort=MultiSort([SingleSort(field="x"), asc]), after=CURSOR) == [3, 4]
    assert _page(DELETED, sort=asc, after={"i": 9}) == []
    assert _page(DELETED, sort=asc, before={"i": 9}) == [3, 4]


def test_fails_without_sort_obj():
    assert _page(DELETED, after=CURSOR) is None
    assert _page(DELETED, before=CURSOR) is None
    assert _page([], after=CURSOR) == []
    assert _page(UPDATED, after={"i": 1, "v": 0}) == [2, 3]


def test_item_with_nan_is_found():
    items = [{"i": 0, "v": 1.5}, {"i": 1, "v": float("nan")}, {"i": 2, "v": float("inf")}]
    assert _page(items, after=items[1]) == [2]
    assert _page(items, before=items[1]) == [0]
    assert _page(items, before=items[2]) == [0, 1]
