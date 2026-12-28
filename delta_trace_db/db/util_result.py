# coding: utf-8
import json
from typing import Any, Dict, List, Optional, Tuple

from delta_trace_db.db.util_copy import UtilCopy
from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.query.enum_query_type import EnumQueryType
from delta_trace_db.query.query import Query


class UtilResult:
    """
    (en) Utilities that make the items returned by a query (resultFields and maxResultBytes).

    (ja) クエリで返す要素を作るユーティリティです（resultFields と maxResultBytes）。
    """

    @staticmethod
    def to_rows(q: Query, items: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], bool]:
        """
        (en) Returns copies of the items, and whether some were left out because of maxResultBytes.

        (ja) 要素の写しと、maxResultBytes のために省いたものがあるかどうかを返します。

        Parameters
        ----------
        q: Query
            The query.
        items: List[Dict[str, Any]]
            The items to return.
        """
        is_aggregate = q.type == EnumQueryType.aggregate
        fields = None if is_aggregate or q.type == EnumQueryType.getSchema else q.result_fields
        tree = None if fields is None else UtilResult._to_tree(fields)
        if q.max_result_bytes is None:
            return (UtilCopy.jsonable_deep_copy(items) if tree is None
                    else [UtilResult._pick(i, tree) for i in items]), False
        # endBefore では、指定した位置に近い末尾の方を残す。
        is_backward = (not is_aggregate and q.end_before is not None and q.offset is None
                       and q.start_after is None)
        rows: List[Dict[str, Any]] = []
        size = 2  # []
        for item in reversed(items) if is_backward else items:
            row = UtilCopy.jsonable_deep_copy(item) if tree is None else UtilResult._pick(item, tree)
            size += UtilResult.json_bytes(row) + (1 if rows else 0)
            if size > q.max_result_bytes:
                return rows[::-1] if is_backward else rows, True
            rows.append(row)
        return rows[::-1] if is_backward else rows, False

    @staticmethod
    def json_bytes(value: Any) -> int:
        """
        (en) The size of the value as JSON without spaces, in UTF-8.
        (ja) 空白の無いJSONにしたときの、UTF-8での大きさです。
        """
        return len(json.dumps(UtilNonFinite.encode(value, strict=False), ensure_ascii=False,
                              separators=(",", ":")).encode("utf-8", "surrogatepass"))

    @staticmethod
    def next_offset(q: Query, returned: int, hit_count: int) -> Optional[int]:
        """
        (en) Returns the offset of the next page, or None if there is none or it cannot be
        expressed with an offset. Only set if maxResultBytes is specified.

        (ja) 次のページの offset を返します。続きが無い場合と、offset で表せない場合は None です。
        maxResultBytes を指定した場合だけ設定します。
        """
        if q.max_result_bytes is None or returned == 0:
            return None
        if q.offset is None and (q.start_after is not None or q.end_before is not None):
            return None
        offset = max(q.offset or 0, 0) + returned
        return offset if offset < hit_count else None

    @staticmethod
    def _to_tree(fields: List[str]) -> Dict[str, Any]:
        """["a.b", "c"] を {"a": {"b": None}, "c": None} にする。None はその項目の全体を表す。"""
        tree: Dict[str, Any] = {}
        for field in fields:
            keys = field.split(".")
            current = tree
            for key in keys[:-1]:
                if key in current and current[key] is None:
                    break  # 外側の項目の全体が、既に指定されている
                current = current.setdefault(key, {})
            else:
                current[keys[-1]] = None
        return tree

    @staticmethod
    def _pick(item: Dict[str, Any], tree: Dict[str, Any]) -> Dict[str, Any]:
        r = {}
        for key, value in item.items():
            if key not in tree:
                continue
            sub = tree[key]
            if sub is None:
                r[key] = UtilCopy.jsonable_deep_copy(value)
            elif isinstance(value, dict):
                picked = UtilResult._pick(value, sub)
                if picked:
                    r[key] = picked
        return r
