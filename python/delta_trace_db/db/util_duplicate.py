# coding: utf-8
from typing import Any, Dict, List, Optional, Tuple

from delta_trace_db.query.util_field import UtilField


class UtilDuplicate:
    """
    (en) This is a utility for finding duplicate items by the values of the specified keys.

    (ja) 指定したキーの値で、重複した要素を調べるためのユーティリティです。
    """

    @staticmethod
    def skip_duplicates(add_data: List[Dict[str, Any]], existing: List[Dict[str, Any]],
                        keys: List[str]) -> List[Dict[str, Any]]:
        """
        (en) Returns the items to add, without those that duplicate an existing
        item or an earlier item to add.
        Items are duplicates if the values of all keys are equal.
        An item in which a key is missing or None is never a duplicate.

        (ja) 追加する要素から、既存の要素、または追加する要素のうち先にあるものと
        重複する要素を除いて返します。
        全てのキーの値が等しい要素を重複とみなします。
        キーがない、または値が None の要素は、重複とはみなしません。

        Parameters
        ----------
        add_data: List[Dict[str, Any]]
            The items to add.
        existing: List[Dict[str, Any]]
            The items that already exist.
        keys: List[str]
            The keys to compare. Nested fields can be specified with ".".
        """
        new_values = [UtilDuplicate._key_values(item, keys) for item in add_data]
        # まだ存在しない値の集合。既存の要素と、先に追加した要素の値を除いていく。
        not_yet = {v for v in new_values if v is not None}
        for item in existing:
            if not not_yet:
                break
            not_yet.discard(UtilDuplicate._key_values(item, keys))
        result = []
        for item, values in zip(add_data, new_values):
            if values is None:
                result.append(item)
            elif values in not_yet:
                not_yet.remove(values)
                result.append(item)
        return result

    @staticmethod
    def find_same(items: List[Dict[str, Any]], existing: List[Dict[str, Any]],
                  keys: List[str]) -> Tuple[List[Tuple[Optional[int], Optional[int]]], Optional[str]]:
        """
        (en) For the upsert query. For each item, returns the index of the existing item whose values of
        all keys are equal, and that of the first earlier item in items that has the same values.
        The second return value is an error message if they cannot be decided.

        (ja) upsert クエリ用です。要素ごとに、全てのキーの値が等しい既存の要素の位置と、
        items の中で先にある、同じ値を持つ最初の要素の位置を返します。
        決められない場合は、2つ目の戻り値がエラーの文になります。

        Parameters
        ----------
        items: List[Dict[str, Any]]
            The items to write.
        existing: List[Dict[str, Any]]
            The items that already exist.
        keys: List[str]
            The keys to compare. Nested fields can be specified with ".".
        """
        first: Dict[Any, int] = {}
        values = []
        for i, item in enumerate(items):
            v = UtilDuplicate._key_values(item, keys)
            if v is None or any(UtilDuplicate._has_nan(UtilField.get_nested_field_value(item, k)) for k in keys):
                return [], f"addData[{i}] must have a value for all of the matchKeys ({', '.join(keys)})."
            values.append(v)
            first.setdefault(v, i)
        found: Dict[int, int] = {}
        for n, item in enumerate(existing):
            i = first.get(UtilDuplicate._key_values(item, keys))
            if i is not None:
                if i in found:
                    return [], (f"Two or more items match the matchKeys of addData[{i}]. "
                                "Delete the duplicates first, or use other matchKeys.")
                found[i] = n
        return [(found.get(first[v]), first[v] if first[v] != i else None) for i, v in enumerate(values)], None

    @staticmethod
    def _has_nan(value: Any) -> bool:
        if isinstance(value, dict):
            return any(UtilDuplicate._has_nan(v) for v in value.values())
        if isinstance(value, list):
            return any(UtilDuplicate._has_nan(v) for v in value)
        return value != value

    @staticmethod
    def _key_values(item: Dict[str, Any], keys: List[str]) -> Optional[Tuple[Any, ...]]:
        """
        (en) Returns the values of the keys, or None if one is missing or None.

        (ja) キーの値を返します。ない、または None のキーがあれば None を返します。

        Parameters
        ----------
        item: Dict[str, Any]
            The item to read.
        keys: List[str]
            The keys to read.
        """
        values = []
        for key in keys:
            value = UtilField.get_nested_field_value(item, key)
            if value is None:
                return None
            values.append(UtilDuplicate._to_hashable(value))
        return tuple(values)

    @staticmethod
    def _to_hashable(value: Any) -> Any:
        """
        (en) Converts the value so that it can be put in a set.
        The converted values are equal under the same rules as UtilCompare.equals.

        (ja) set に入れられる値に変換します。
        変換後の値は、UtilCompare.equals と同じ規則で等しくなります。

        Parameters
        ----------
        value: Any
            The value to convert.
        """
        if isinstance(value, bool):
            return bool, value
        if isinstance(value, dict):
            return dict, frozenset((k, UtilDuplicate._to_hashable(v)) for k, v in value.items())
        if isinstance(value, (list, tuple)):
            return list, tuple(UtilDuplicate._to_hashable(v) for v in value)
        if value != value:
            return object()  # NaN はどの値とも等しくない。
        return value
