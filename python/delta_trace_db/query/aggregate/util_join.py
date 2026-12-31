# coding: utf-8
import json
from typing import Any, Dict, List, Set

from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.query.aggregate.aggregate_join import AggregateJoin
from delta_trace_db.query.util_field import UtilField


def _json_key(v: Any) -> str:
    """
    (en) Returns the JSON representation of a value, the same as jsonEncode of the Dart version.

    (ja) 値の JSON での表現を、Dart版の jsonEncode と同じ形式で返します。
    """
    return json.dumps(UtilNonFinite.encode(v, strict=False), ensure_ascii=False, separators=(",", ":"), sort_keys=True)


class UtilJoin:
    """
    (en) Utilities for the joins of aggregate queries.
    The results are identical to the Dart version.

    (ja) aggregateクエリの結合用ユーティリティです。
    結果はDart版と同一になります。
    """

    @staticmethod
    def join(items: List[Dict[str, Any]], joins: List[AggregateJoin],
             sources: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """
        (en) Returns new dicts in which the joined items are attached to each item
        under their aliases. The joins are applied in order, so a later join can use
        the fields of an earlier join as its local_key. The items themselves are not changed.

        (ja) 各アイテムに、結合したアイテムをエイリアスの名前で付けた新しい辞書を返します。
        結合は順番に適用されるため、後の結合の local_key には前の結合のフィールドを使えます。
        元のアイテムは変更しません。

        Parameters
        ----------
        items: List[Dict[str, Any]]
            The items of the target collection.
        joins: List[AggregateJoin]
            The join definitions.
        sources: Dict[str, List[Dict[str, Any]]]
            The items of each joined collection, keyed by the collection name.
            A collection that does not exist must not be included.

        Raises
        ------
        ValueError
            If a definition is invalid, a joined collection does not exist,
            or an item does not match exactly one joined item.
        """
        aliases: Set[str] = set()
        for j in joins:
            if j.alias == "" or "." in j.alias:
                raise ValueError(f"Invalid join alias: '{j.alias}'")
            if j.alias in aliases:
                raise ValueError(f"Duplicate join alias: '{j.alias}'")
            aliases.add(j.alias)
        rows = items
        for j in joins:
            source = sources.get(j.collection)
            if source is None:
                raise ValueError(f"The joined collection does not exist: '{j.collection}'")
            index: Dict[str, Dict[str, Any]] = {}
            duplicates: Set[str] = set()
            for s in source:
                v = UtilField.get_nested_field_value(s, j.foreign_key)
                if v is None:
                    continue
                k = _json_key(v)
                if k in index:
                    duplicates.add(k)
                else:
                    index[k] = s
            next_rows: List[Dict[str, Any]] = []
            for r in rows:
                if j.alias in r:
                    raise ValueError(f"The join alias '{j.alias}' is the same as a field of the item.")
                v = UtilField.get_nested_field_value(r, j.local_key)
                if v is None:
                    raise ValueError(f"The value of '{j.local_key}' is null (join alias: '{j.alias}').")
                k = _json_key(v)
                if k in duplicates:
                    raise ValueError(f"More than one item in '{j.collection}' has the same {j.foreign_key} "
                                     f"as '{j.local_key}' (join alias: '{j.alias}').")
                matched = index.get(k)
                if matched is None:
                    raise ValueError(f"No item in '{j.collection}' has the same {j.foreign_key} "
                                     f"as '{j.local_key}' (join alias: '{j.alias}').")
                next_rows.append({**r, j.alias: matched})
            rows = next_rows
        return rows
