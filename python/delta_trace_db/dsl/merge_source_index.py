# coding: utf-8
from typing import Any, Dict, Hashable, List, Optional

from delta_trace_db.query.util_field import UtilField


class MergeSourceIndex:
    """
    (en) An index used by merge queries to find the item of a source collection
    whose key is equal to a value. The values are compared with the same rules as
    UtilCompare.equals, and the first matching item is used.

    (ja) マージクエリで、キーの値が等しいソースコレクションのアイテムを
    探すためのインデックスです。値は UtilCompare.equals と同じ規則で比較し、
    最初に一致するアイテムを使用します。
    """

    def __init__(self, items: List[Dict[str, Any]], source_key: str):
        """
        Parameters
        ----------
        items: List[Dict[str, Any]]
            The items of the source collection.
        source_key: str
            The key compared with the relation key.
        """
        self._index: Dict[Hashable, Dict[str, Any]] = {}
        for item in items:
            v = UtilField.get_nested_field_value(item, source_key)
            if v is not None:
                self._index.setdefault(self._to_key(v), item)

    def find(self, value: Any) -> Optional[Dict[str, Any]]:
        """
        (en) Returns the item whose key is equal to the value, or None if there is none.

        (ja) キーが値と等しいアイテムを返します。無い場合は None を返します。

        Parameters
        ----------
        value: Any
            The value of the relation key.
        """
        return None if value is None else self._index.get(self._to_key(value))

    @staticmethod
    def _to_key(value: Any) -> Hashable:
        """
        (en) Converts a value to a dict key that is equal only if the values are equal.

        (ja) 値が等しい場合にのみ等しくなる、辞書のキーに変換します。

        Parameters
        ----------
        value: Any
            The conversion target.
        """
        if isinstance(value, dict):
            return dict, frozenset((k, MergeSourceIndex._to_key(v)) for k, v in value.items())
        if isinstance(value, (list, tuple)):
            return type(value), tuple(MergeSourceIndex._to_key(v) for v in value)
        if value != value:
            return object()  # NaN はどの値とも等しくない。
        return isinstance(value, bool), value
