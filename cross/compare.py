# coding: utf-8
"""
同じクエリを Python 版と Dart 版で実行し、結果とデータベースの中身が同じことを確かめる。

    python cross/compare.py <Dart の driver> <最初の種> <秒数>

driver は check.py が作る。違いが見つかると、種と、そこまでのクエリを表示して終わる。
"""
import json
import logging
import os
import random
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))

from delta_trace_db import *
from delta_trace_db import AggregateGroupKey, Aggregation, EnumAggregateType

logging.disable(logging.CRITICAL)
B, U = RawQueryBuilder, EnumFieldUpdateType
MESSAGES = {"executeQuery": "execute_query", "(mustAffectAtLeastOne=true)": "(mustAffectAtLeastOne=True)"}
# 絵文字と、全角英数・半角カナ（U+E000 から U+FFFF）は、UTF-16 の順とコードポイントの順で大小が逆になる
WORDS = ["apple", "Banana", "りんご", "東京タワー", "カタカナ", "", "a b", "😀", "ｱｲｳ", "ＡＢＣ", "ｱ😀", "😀ｱ",
         "10", "2.5"]


def value(r, depth=0):
    k = r.randrange(9 if depth < 2 else 7)
    if k == 7:
        return [value(r, depth + 1) for _ in range(r.randrange(4))]
    if k == 8:
        return {x: value(r, depth + 1) for x in r.sample("xyz", r.randrange(4))}
    return [None, True, False, r.randrange(-5, 20), r.randrange(-20, 20) / 4, r.choice(WORDS), r.choice(WORDS)][k]


def item(r):
    d = {"id": -1, "k": r.randrange(12), "s": r.choice(WORDS)}
    return {**d, **{x: value(r) for x in r.sample(["a", "b", "tags", "o"], r.randrange(5))}}


def node(r, depth=0):
    k = r.randrange(10 if depth < 3 else 7)
    f = r.choice(["k", "k", "s", "a", "b", "o.x", "id"])
    if k < 5:
        c = r.choice([FieldEquals, FieldNotEquals, FieldGreaterThan, FieldLessThan, FieldGreaterThanOrEqual,
                      FieldLessThanOrEqual])
        return c(f, r.randrange(12) if f in ("k", "id") else value(r, 2))
    if k == 5:
        return r.choice([FieldIn, FieldNotIn])(f, [value(r, 2) for _ in range(3)])
    if k == 6:
        return r.choice([FieldContains, FieldStartsWith, FieldEndsWith])("s", r.choice(WORDS))
    if k == 9:
        return NotNode(node(r, depth + 1))
    return [AndNode, OrNode][k - 7]([node(r, depth + 1) for _ in range(r.randrange(1, 4))])


def update(r):
    f = r.choice(["k", "s", "a", "b", "tags", "o.x", "new"])
    t = r.choice(list(U))
    if t in (U.append_, U.appendUnique_, U.removeValues_):
        return FieldUpdate(t, "tags", values=[value(r, 2) for _ in range(r.randrange(1, 3))])
    if t == U.remove_:
        return FieldUpdate(t, f)
    return FieldUpdate(t, f, r.randrange(-3, 4) if t == U.increment_ else value(r, 1))


def query(r):
    """クエリを1つ作る。中身がおかしくて断られるものも、断り方が同じことを確かめるために含める。"""
    c, more = r.choice("ccd"), {"must_affect_at_least_one": r.random() < 0.5}
    back = {"return_data": r.random() < 0.7}
    sort = SingleSort(r.choice(["k", "s", "a"]), r.random() < 0.5) if r.random() < 0.5 else None
    page = {"sort_obj": sort, "limit": r.choice([None, 1, 3]), "offset": r.choice([None, 0, 2])}
    make = [
        lambda: B.add(c, [item(r) for _ in range(r.randrange(1, 5))], serial_key=r.choice([None, "id"]), **more, **back),
        lambda: B.upsert(c, [item(r) for _ in range(r.randrange(1, 4))], ["k"], **more, **back),
        lambda: B.update(c, node(r), item(r), sort_obj=sort, **more, **back),
        lambda: B.update_one(c, node(r), item(r), **more, **back),
        lambda: B.patch(c, node(r), [update(r) for _ in range(r.randrange(1, 3))], **more, **back),
        lambda: B.patch_one(c, node(r), [update(r)], **more, **back),
        lambda: B.delete(c, node(r), sort_obj=sort, **more, **back),
        lambda: B.delete_one(c, node(r), **more, **back),
        lambda: B.search(c, node(r), **page),
        lambda: B.search_one(c, node(r)),
        lambda: B.get_all(c, **page),
        lambda: B.search_text(c, r.choice(WORDS[:5]) or "x", query_node=node(r) if r.random() < 0.3 else None),
        lambda: B.count(c),
        lambda: B.get_schema(r.choice([c, "*"])),
        lambda: B.aggregate(c, [Aggregation(EnumAggregateType.count_, alias="n"),
                                Aggregation(EnumAggregateType.sum_, "k", alias="sum")],
                            query_node=node(r) if r.random() < 0.5 else None,
                            group_by=[AggregateGroupKey("s")] if r.random() < 0.5 else None),
        lambda: B.mask(c, [r.choice(["s", "a"])], "***", add_missing_fields=r.random() < 0.5, **more, **back),
        lambda: B.conform_to_template(c, {"k": 0, "s": "", "a": None}, **more),
        lambda: B.rename_field(c, r.choice(["a", "b"]), r.choice(["a", "e"]), **more, **back),
        lambda: B.clear(c, reset_serial=r.random() < 0.5, **more),
        lambda: B.copy_collection(c, r.choice("cde"), **more),
        lambda: B.remove_collection(r.choice("de"), **more),
    ]
    q = r.choices(make, [6, 3, 3, 2, 4, 2, 1, 2, 5, 1, 2, 2, 1, 1, 3, 1, 0.3, 1, 0.3, 0.5, 0.5])[0]().build().to_dict()
    if r.random() < 0.05:
        q["cause"] = {}
    if r.random() < 0.03:
        q["type"] = "serch"
    return q


def spoil(r, q):
    """クエリの中の値を1つ、種類の違うものに替えるか、消す。"""
    while True:
        key = r.choice(list(q) if isinstance(q, dict) else range(len(q)))
        if q[key] and isinstance(q[key], (dict, list)) and r.random() < 0.8:
            q = q[key]
        elif isinstance(q, dict) and r.random() < 0.2:
            return q.pop(key)
        else:
            q[key] = r.choice([None, {}, [], "", 0, False, True, 5, 1.5, "x", "false", [1], ["s"], {"x": 1}, [{"x": 1}]])
            return None


def request(r):
    if r.random() < 0.1:
        return {"className": "TransactionQuery", "queries": [query(r) for _ in range(r.randrange(1, 4))]}
    return {"className": "DryRunQuery", "query": query(r)} if r.random() < 0.05 else query(r)


class Dart:
    def __init__(self, driver):
        self.p = subprocess.Popen([driver], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def __call__(self, op, **args):
        self.p.stdin.write(json.dumps({"op": op, **args}).encode() + b"\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())


def python(f):
    try:
        return {"ok": json.loads(json.dumps(f()))}
    except QueryFormatError:
        return {"error": "QueryFormatError"}
    except Exception:
        return {"error": "other"}


def same(x):
    """言語によって書き方だけが違うものをそろえる。"""
    if isinstance(x, dict):
        x = {k: same(v) for k, v in x.items()}
        if x.get("errorMessage"):
            x["errorMessage"] = x["errorMessage"].removesuffix(".")
        return x
    if isinstance(x, list):
        return [same(v) for v in x]
    if isinstance(x, str):
        for a, b in MESSAGES.items():
            x = x.replace(a, b)
    return x


def short(x):
    """表示用に、値の無い項目を省く。"""
    if isinstance(x, dict):
        return {k: short(v) for k, v in x.items() if v is not None and k != "version"}
    return [short(v) for v in x] if isinstance(x, list) else x


def main(driver, seed, seconds):
    dart, end, count, failed = Dart(driver), time.monotonic() + seconds, 0, 0
    while time.monotonic() < end:
        r = random.Random(seed)
        db, log = DeltaTraceDatabase(), []
        dart("new")
        for _ in range(60):
            q = request(r)
            if r.random() < 0.1:
                spoil(r, q)
            log.append(q)
            a, b = same(python(lambda: db.execute_query_object(json.loads(json.dumps(q))).to_dict())), same(dart("query", query=q))
            x, y = python(db.to_dict), dart("dump")
            count += 1
            failed += "error" in a or not a["ok"].get("isSuccess", True)
            if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True) or json.dumps(x) != json.dumps(y):
                print(f"seed {seed}, query {len(log)}: the results differ", *map(lambda v: json.dumps(short(v), ensure_ascii=False), log),
                      "--- python", json.dumps(a, ensure_ascii=False), "--- dart", json.dumps(b, ensure_ascii=False),
                      "--- contents " + ("are the same" if json.dumps(x) == json.dumps(y) else "differ"), sep="\n")
                return 1
        seed += 1
    print(f"{count} queries ({failed} refused in the same way), last seed {seed - 1}: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], int(sys.argv[2]), float(sys.argv[3])))
