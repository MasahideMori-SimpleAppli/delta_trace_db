import pytest

from delta_trace_db import (DeltaTraceDatabase, MergeQueryParams, QueryBuilder, RawQueryBuilder,
                            UtilDslEvaluator)


@pytest.fixture
def base():
    return {
        "a": 1,
        "b": {"c": 2, "d": 3},
    }


@pytest.fixture
def source():
    return [
        {
            "x": 10,
            "y": {"z": 20},
        },
        {
            "p": {"q": 30},
        },
    ]


class TestUtilDslEvaluatorParse:
    def test_none_null_returns_none(self, base, source):
        assert UtilDslEvaluator.parse("none", base, source) is None
        assert UtilDslEvaluator.parse("null", base, source) is None

    def test_int_literal(self, base, source):
        assert UtilDslEvaluator.parse("int(123)", base, source) == 123
        assert UtilDslEvaluator.parse("int(-5)", base, source) == -5

    def test_float_literal(self, base, source):
        assert UtilDslEvaluator.parse("float(1.5)", base, source) == 1.5
        assert UtilDslEvaluator.parse("float(-2.25)", base, source) == -2.25

    def test_bool_literal(self, base, source):
        assert UtilDslEvaluator.parse("bool(true)", base, source) is True
        assert UtilDslEvaluator.parse("bool(false)", base, source) is False

    def test_invalid_bool_literal_throws(self, base, source):
        with pytest.raises(ValueError):
            UtilDslEvaluator.parse("bool(TRUE)", base, source)

    def test_string_literal(self, base, source):
        assert UtilDslEvaluator.parse("str(hello)", base, source) == "hello"

    def test_base_reference_without_key_path(self, base, source):
        result = UtilDslEvaluator.parse("base", base, source)
        assert result == base

    def test_base_reference_with_key_path(self, base, source):
        assert UtilDslEvaluator.parse("base.a", base, source) == 1
        assert UtilDslEvaluator.parse("base.b.c", base, source) == 2

    def test_source_reference_without_key_path(self, base, source):
        result = UtilDslEvaluator.parse("0", base, source)
        assert result == source[0]

    def test_source_reference_with_key_path(self, base, source):
        assert UtilDslEvaluator.parse("0.x", base, source) == 10
        assert UtilDslEvaluator.parse("0.y.z", base, source) == 20
        assert UtilDslEvaluator.parse("1.p.q", base, source) == 30

    def test_array_wrap(self, base, source):
        assert UtilDslEvaluator.parse("[int(1)]", base, source) == [1]
        assert UtilDslEvaluator.parse("[base.a]", base, source) == [1]
        assert UtilDslEvaluator.parse("[0.y.z]", base, source) == [20]

    def test_nested_array_wrap(self, base, source):
        assert UtilDslEvaluator.parse("[[base.a]]", base, source) == [[1]]

    def test_popped_removes_specified_paths_from_base(self, base, source):
        result = UtilDslEvaluator.parse(
            "popped.base[b.c]", base, source
        )

        assert "a" in result
        assert isinstance(result["b"], dict)
        assert result["b"].get("c") is None
        assert result["b"]["d"] == 3

        # 元データは変更されていない
        assert base["b"]["c"] == 2

    def test_popped_removes_multiple_paths(self, base, source):
        result = UtilDslEvaluator.parse(
            "popped.base[b.c,b.d]", base, source
        )

        assert result["b"] == {}

    def test_popped_ignores_non_existent_paths(self, base, source):
        result = UtilDslEvaluator.parse(
            "popped.base[x.y]", base, source
        )

        # 何も変わらない
        assert result == base

    def test_invalid_dsl_throws(self, base, source):
        with pytest.raises(ValueError):
            UtilDslEvaluator.parse("", base, source)

        with pytest.raises(ValueError):
            UtilDslEvaluator.parse("base.", base, source)


def _merge(base, source, expression):
    db = DeltaTraceDatabase()
    db.execute_query(RawQueryBuilder.add(target="b", raw_add_data=[base]).build())
    db.execute_query(RawQueryBuilder.add(target="s", raw_add_data=[source]).build())
    r = db.execute_query(QueryBuilder.merge(merge_query_params=MergeQueryParams(
        base="b", source=["s"], relation_key="k", source_keys=["k"], output="o",
        dsl_tmp={"r": expression})).build())
    return db.collection("o").raw[0]["r"] if r.is_success else "failed"


@pytest.mark.parametrize("expression, expected", [
    ("[base.k, 0.v]", "failed"),
    ("base.k,0.v", "failed"),
    ("[str(a, b)]", ["a, b"]),
    ("[popped.0[k,v]]", [{}]),
    ("int(0x10)", 16),
    ("int(1_0)", "failed"),
    ("int(５)", "failed"),
    ("float(1.5)", 1.5),
    ("float(inf)", "failed"),
    ("-1.v", "failed"),
    ("1.v", "failed"),
])
def test_merge_expressions(expression, expected):
    """Dart版と同じ結果になる。"""
    assert _merge({"k": 1}, {"k": 1, "v": 2}, expression) == expected


@pytest.mark.parametrize("expression, expected", [
    ("0", None), ("0.v", None), ("popped.0[v]", None), ("[0]", [None]),
])
def test_merge_without_matching_source(expression, expected):
    assert _merge({"k": 1}, {"k": 2, "v": 2}, expression) == expected


@pytest.mark.parametrize("a, b, matched", [
    (True, 1, False), ([1], [1], True), ([1], [True], False), ({"x": 1}, {"x": 1}, True), (1, 1.0, True),
    ({"x": [1, True]}, {"x": [1.0, True]}, True), (float("nan"), float("nan"), False), ("1", 1, False),
])
def test_merge_relation_keys(a, b, matched):
    assert _merge({"k": a}, {"k": b, "v": "hit"}, "0.v") == ("hit" if matched else None)
