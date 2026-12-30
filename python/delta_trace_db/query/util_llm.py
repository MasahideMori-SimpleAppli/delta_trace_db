# coding: utf-8
import json
from typing import Any, Dict, List, Optional

from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.query.enum_query_type import EnumQueryType as T

_COMPARE = ["equals_", "notEquals_", "greaterThan_", "greaterThanOrEqual_", "lessThan_", "lessThanOrEqual_"]
_JSON_TYPES = {"int": "integer", "float": "number", "string": "string", "bool": "boolean"}


class UtilLlm:
    """
    (en) Utilities for using the database from a local LLM. They work on the result
    of a getSchema query, so they can also be used on the client side.

    (ja) ローカルLLMからデータベースを使うためのユーティリティです。
    getSchema クエリの結果から作るため、クライアント側でも使えます。
    """

    @staticmethod
    def schema_text(schema: List[Dict[str, Any]]) -> str:
        """
        (en) Returns a short text of the overview for a prompt.
        (ja) プロンプトに入れるための、短い文章の概要を返します。

        Parameters
        ----------
        schema: List[Dict[str, Any]]
            The result of a getSchema query.
        """
        lines = []
        for c in schema:
            lines.append(f'{c["collection"]} ({c["length"]} items)')
            for f in c["fields"]:
                line = f'- {f["name"]}: {"/".join(f["types"])}'
                if f.get("examples"):
                    values = ", ".join(json.dumps(UtilNonFinite.encode(e), ensure_ascii=False, separators=(",", ":"))
                                       for e in f["examples"])
                    line += f' ({"only" if f["isAllValues"] else "e.g."} {values})'
                lines.append(line)
        return "\n".join(lines)

    @staticmethod
    def query_schema(schema: List[Dict[str, Any]], types: Optional[List[T]] = None, max_limit: int = 50,
                     max_result_bytes: Optional[int] = None) -> Dict[str, Any]:
        """
        (en) Returns a JSON Schema of {"query": a query}. It allows only the existing collections
        and fields, and values of the same type as those of the field. Pass it to an LLM that can
        limit its output to a JSON Schema, or use it as the parameters of a tool.
        Then pass the "query" of the output to execute_query_object.
        To keep it small, it does not allow nested conditions, ``not_``, offset, sorting of an
        aggregate, new fields and None in an update, and conditions other than a comparison with
        None on fields with mixed types. It grows with the number of collections and fields, so
        for a large database, pass only the collections that are needed.

        (ja) {"query": クエリ} の JSON Schema を返します。存在するコレクションと項目、
        および項目と同じ型の値だけを許します。出力を JSON Schema に合わせられるLLMに渡すか、
        ツールの引数の定義として使います。出力の "query" は、execute_query_object に渡します。
        小さく保つため、入れ子の条件、``not_`` 、offset、集計結果の並べ替え、更新での新しい項目と
        None、および型が混ざる項目での None との比較以外の条件は許しません。コレクションと項目の
        数に応じて大きくなるため、大きなDBでは、必要なコレクションだけを渡してください。

        Parameters
        ----------
        schema: List[Dict[str, Any]]
            The result of a getSchema query.
        types: Optional[List[EnumQueryType]]
            The query types to allow: search, aggregate, update and delete.
            If None, search and aggregate.
        max_limit: int
            The maximum value of limit of a search.
        max_result_bytes: Optional[int]
            If set, maxResultBytes of a search and an aggregate is fixed to this value.

        Raises
        ------
        ValueError
            Throws on ValueError if a query type is not supported, or if no query can be made
            (e.g. all collections are empty).
        """
        types = [T.search, T.aggregate] if types is None else types
        branches, defs = [], {}
        for i, c in enumerate(schema):
            fields = {f["name"]: UtilLlm._json_type(f["types"]) for f in c["fields"]}
            comparisons = UtilLlm._comparisons(fields, [f["name"] for f in c["fields"] if "list" in f["types"]])
            if not fields:
                continue
            leaf, node = f"condition{i}", f"node{i}"
            defs[leaf] = {"anyOf": comparisons}
            defs[node] = {"anyOf": [{"$ref": f"#/$defs/{leaf}"}, UtilLlm._object({
                "type": {"enum": ["and_", "or_"]},
                "conditions": {"type": "array", "items": {"$ref": f"#/$defs/{leaf}"}, "minItems": 2, "maxItems": 5}})]}
            for t in types:
                if t == T.update and not UtilLlm._writable(fields):
                    continue
                branches.append(UtilLlm._query(t, c, fields, {"$ref": f"#/$defs/{node}"}, max_limit, max_result_bytes))
        if not branches:
            raise ValueError("query_schema: there are no fields that can be used.")
        return {**UtilLlm._object({"query": {"anyOf": branches}}), "$defs": defs}

    @staticmethod
    def _query(t: T, c: Dict[str, Any], fields: Dict[str, Optional[str]], node: Dict[str, Any], max_limit: int,
               max_result_bytes: Optional[int]) -> Dict[str, Any]:
        scalars = [n for n, v in fields.items() if v is not None]
        required = {"className": {"const": "Query"}, "target": {"const": c["collection"]}, "type": {"const": t.name},
                    "withWarnings": {"const": True}}
        optional: Dict[str, Any] = {}
        if max_result_bytes is not None and t in (T.search, T.aggregate):
            required["maxResultBytes"] = {"const": max_result_bytes}
        if t == T.search:
            required["queryNode"] = node
            required["limit"] = {"type": "integer", "minimum": 1, "maximum": max_limit}
            sorts = []
            # 整数と小数が混ざる項目は、auto_ では並べ替えられない。
            numbers = [n for n in scalars if fields[n] == "number"]
            for names, v_type in (([n for n in scalars if n not in numbers], {}),
                                  (numbers, {"vType": {"const": "floatStrict_"}})):
                if names:
                    sorts.append(UtilLlm._object({"className": {"const": "SingleSort"}, "field": {"enum": names},
                                                  "reversed": {"type": "boolean"}, **v_type}))
            if sorts:
                optional["sortObj"] = {"anyOf": sorts}
            optional["resultFields"] = {"type": "array", "items": {"enum": list(fields)}, "minItems": 1, "maxItems": 10}
        elif t == T.aggregate:
            numbers = [n for n, v in fields.items() if v in ("integer", "number")]
            kinds = [UtilLlm._object({"type": {"const": "count_"}})]
            if numbers:
                kinds.append(UtilLlm._object({"type": {"enum": ["sum_", "min_", "max_", "mean_"]},
                                              "field": {"enum": numbers}}))
            required["aggregations"] = {"type": "array", "items": {"anyOf": kinds}, "minItems": 1, "maxItems": 3}
            optional["queryNode"] = node
            if scalars:
                optional["groupBy"] = {"type": "array", "items": UtilLlm._object({"field": {"enum": scalars}}),
                                       "minItems": 1, "maxItems": 2}
        elif t == T.update:
            required["queryNode"] = node
            required["overrideData"] = {
                "type": "object", "minProperties": 1, "additionalProperties": False,
                "properties": {n: {"type": fields[n]} for n in UtilLlm._writable(fields)}}
        elif t == T.delete:
            required["queryNode"] = node
        else:
            raise ValueError(f"query_schema does not support {t.name}.")
        return UtilLlm._object(required, optional)

    @staticmethod
    def _comparisons(fields: Dict[str, Optional[str]], lists: List[str]) -> List[Dict[str, Any]]:
        r = []
        for json_type in ("integer", "number", "string", "boolean"):
            names = [n for n, v in fields.items() if v == json_type]
            if not names:
                continue
            value = {"type": json_type}
            operators = _COMPARE[:2] if json_type == "boolean" else _COMPARE + (
                ["contains_", "startsWith_", "endsWith_"] if json_type == "string" else [])
            r.append(UtilLlm._object({"type": {"enum": operators}, "field": {"enum": names}, "value": value}))
            if json_type != "boolean":
                r.append(UtilLlm._object({"type": {"const": "in_"}, "field": {"enum": names}, "values": {
                    "type": "array", "items": value, "minItems": 1, "maxItems": 10}}))
        if lists:
            r.append(UtilLlm._object({"type": {"const": "contains_"}, "field": {"enum": lists}, "value": {
                "type": ["string", "number", "boolean"]}}))
        # 未入力の要素を探せるように、全ての項目で null との比較を許す。
        r.append(UtilLlm._object({"type": {"enum": _COMPARE[:2]}, "field": {"enum": list(fields)},
                                  "value": {"type": "null"}}))
        return r

    @staticmethod
    def _writable(fields: Dict[str, Optional[str]]) -> List[str]:
        """update で書き込める、直下の項目。"""
        return [n for n, v in fields.items() if v is not None and "." not in n]

    @staticmethod
    def _json_type(types: Dict[str, int]) -> Optional[str]:
        """項目の型。null は無視する。リストやマップ、異なる種類が混ざる項目は None。"""
        names = {t for t in types if t != "null"}
        if names == {"int", "float"}:
            return "number"
        return _JSON_TYPES.get(next(iter(names))) if len(names) == 1 else None

    @staticmethod
    def _object(required: Dict[str, Any], optional: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return {"type": "object", "properties": {**required, **(optional or {})}, "required": list(required),
                "additionalProperties": False}
