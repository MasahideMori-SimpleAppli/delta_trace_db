# coding: utf-8
from typing import Any, Dict, List, Optional

from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.query.query import Query
from delta_trace_db.query.util_compare import UtilCompare


class UtilPaging:
    """
    (en) Utilities that determine the position of a page.
    The results are the same as in the Dart version.

    (ja) ページの位置を決めるためのユーティリティです。
    結果は Dart版と同じになります。
    """

    @staticmethod
    def apply_position(q: Query, items: List[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
        """
        (en) Applies offset, startAfter, and endBefore.
        The priority of offset, startAfter,
        and endBefore is "offset > startAfter > endBefore".
        If the item of startAfter or endBefore is not found (e.g. it was updated
        or deleted), the position is determined by its values of the sort fields.
        Returns None if there is no sort_obj in that case.

        (ja) offset、startAfter、endBeforeを適用します。
        offset、startAfter、endBeforeの優先度は、offset > startAfter > endBeforeです。
        startAfter や endBefore のアイテムが見つからない場合（更新や削除など）は、
        そのアイテムのソート対象の値から位置を決めます。
        その場合に sort_obj が無ければ None を返します。

        Parameters
        ----------
        q: Query
            The query.
        items: List[Dict[str, Any]]
            The sorted items.
        """
        if q.offset is not None:
            return items[q.offset:] if q.offset > 0 else items
        is_after = q.start_after is not None
        cursor = q.start_after if is_after else q.end_before
        if cursor is None or not items:
            return items
        index = UtilPaging._index_of(items, cursor)
        if index is not None:
            if is_after:
                index += 1
        else:
            if q.sort_obj is None:
                return None
            compare = q.sort_obj.get_comparator()
            index = next((i for i, item in enumerate(items)
                          if compare(item, cursor) >= (1 if is_after else 0)), len(items))
        return items[index:] if is_after else items[:index]

    @staticmethod
    def _index_of(items: List[Dict[str, Any]], cursor: Dict[str, Any]) -> Optional[int]:
        """
        (en) Returns the index of the first item with the same contents,
        or None if there is none. NaN is treated as the same as NaN.

        (ja) 同じ内容を持つ最初のアイテムのインデックスを返します。
        無い場合は None を返します。NaN 同士は同じものとして扱います。

        Parameters
        ----------
        items: List[Dict[str, Any]]
            The items to search.
        cursor: Dict[str, Any]
            The item to look for.
        """
        encoded = UtilNonFinite.encode(cursor, strict=False)
        if encoded == cursor:
            return next((i for i, item in enumerate(items) if UtilCompare.equals(item, cursor)), None)
        return next((i for i, item in enumerate(items)
                     if UtilCompare.equals(UtilNonFinite.encode(item, strict=False), encoded)), None)
