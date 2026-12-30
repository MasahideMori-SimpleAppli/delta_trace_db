# coding: utf-8
from typing import Any, Dict, List

from delta_trace_db.db.util_copy import UtilCopy


class UtilMask:
    """
    (en) Utilities for the mask query, used in internal DB processing.

    (ja) DBの内部処理で利用する、maskクエリ用のユーティリティです。
    """

    @staticmethod
    def mask_items(items: List[Dict[str, Any]], fields: List[str], value: Any,
                   add_missing_fields: bool) -> List[Dict[str, Any]]:
        """
        (en) Overwrites the fields of the items in place, and returns the
        changed items as references.

        (ja) 要素のフィールドを直接上書きし、変更した要素を参照で返します。

        Parameters
        ----------
        items: List[Dict[str, Any]]
            The items to mask.
        fields: List[str]
            The fields to mask. Nested fields are separated by ".".
        value: Any
            The value written to the fields.
        add_missing_fields: bool
            If true, the fields are also added to the items that do not have them,
            and the masked fields are moved to the end of every item.

        Raises
        ------
        ValueError
            Throws before changing anything if the value is not JSON serializable or nested too deeply.
        """
        # 外側のフィールドも指定されているものは、外側のマスクに含まれるので除く。
        paths = [f.split(".") for f in dict.fromkeys(fields)
                 if not any(f.startswith(f"{other}.") for other in fields)]
        # 不正なマスク値や、書き込むとDBを保存できなくなる深さの値は、変更前に例外にする。
        # 深さは、コレクションのリストと要素の2階層も含めて数える。
        value = UtilCopy.jsonable_deep_copy(value, depth=max(map(len, paths), default=0) + 1)
        changed = []
        for item in items:
            # 全てのパスを処理する必要があるため、短絡評価はしない。
            results = [UtilMask._mask_path(item, p, value, add_missing_fields) for p in paths]
            if any(results):
                changed.append(item)
        return changed

    @staticmethod
    def _mask_path(map_: Dict[str, Any], path: List[str], value: Any, add_missing_fields: bool) -> bool:
        """
        (en) Masks one field, and returns whether it was written.

        (ja) 1つのフィールドをマスクし、書き込んだかどうかを返します。

        Parameters
        ----------
        map_: Dict[str, Any]
            The map that has the first key of the path.
        path: List[str]
            The keys to the field.
        value: Any
            The value written to the field.
        add_missing_fields: bool
            If true, the field is added even if it does not exist.
        """
        key = path[0]
        if len(path) == 1:
            if key not in map_ and not add_missing_fields:
                return False
            new_value = UtilCopy.jsonable_deep_copy(value)
        else:
            new_value = map_.get(key)
            if new_value is None and not add_missing_fields:
                return False
            if isinstance(new_value, dict):
                if not UtilMask._mask_path(new_value, path[1:], value, add_missing_fields):
                    return False
            else:
                # 辞書ではない親は隠すべき情報を含む可能性があるため、置き換える。
                new_value = {}
                UtilMask._mask_path(new_value, path[1:], value, True)
        if add_missing_fields:
            # 元々なかった要素が並び順から分からないように、必ず末尾に置く。
            map_.pop(key, None)
        map_[key] = new_value
        return True
