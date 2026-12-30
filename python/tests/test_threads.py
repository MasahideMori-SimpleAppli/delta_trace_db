# coding: utf-8
"""1つの DB を複数のスレッドで共有できることのテスト。Dart版には無い（isolate はメモリを共有しないため）。"""
import sys
import threading

import pytest

from delta_trace_db import AndNode, DeltaTraceDatabase, FieldEquals, RawQueryBuilder, TransactionQuery

THREADS = 4
REPEAT = 50


@pytest.fixture
def frequent_switching():
    """スレッドを頻繁に切り替えて、競合を起きやすくする。"""
    interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    yield
    sys.setswitchinterval(interval)


def test_database_can_be_shared_by_threads(frequent_switching):
    db = DeltaTraceDatabase()
    for name in ("x", "y"):
        db.execute_query(RawQueryBuilder.add(target=name, raw_add_data=[{"v": 0} for _ in range(20)]).build())
    errors = []
    barrier = threading.Barrier(THREADS * 3)

    def add(_):
        r = db.execute_query(RawQueryBuilder.add(target="s", raw_add_data=[{"id": -1}], serial_key="id").build())
        assert r.is_success

    def transaction(value):
        queries = [RawQueryBuilder.update(target=name, query_node=AndNode([]), override_data={"v": value}).build()
                   for name in ("x", "y")]
        fails = value % 3 == 0
        if fails:
            queries.append(RawQueryBuilder.update(
                target="y", query_node=FieldEquals("v", -1), override_data={"v": 1}).build())
        assert db.execute_transaction_query(TransactionQuery(queries)).is_success is not fails

    def read(_):
        # トランザクションの途中の状態は見えない。
        collections = db.to_dict()["collections"]
        assert len({e["v"] for name in ("x", "y") for e in collections[name]["data"]}) == 1

    def run(f, thread):
        try:
            barrier.wait(10)
            for i in range(REPEAT):
                f(thread * REPEAT + i)
        except BaseException as e:
            errors.append(repr(e))

    threads = [threading.Thread(target=run, args=(f, t), daemon=True)
               for f in (add, transaction, read) for t in range(THREADS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert errors == []
    assert sorted(e["id"] for e in db.collection("s").raw) == list(range(THREADS * REPEAT))
