# coding: utf-8
from enum import Enum
from typing import Any, Dict, List, Optional, override

from file_state_manager.cloneable_file import CloneableFile

from delta_trace_db.db.util_copy import UtilCopy
from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.query.query_format_error import QueryFormatError
from delta_trace_db.query.util_compare import UtilCompare

_NEEDS_VALUES = ("append_", "appendUnique_", "removeValues_")


class EnumFieldUpdateType(Enum):
    """
    (en) The types of FieldUpdate.

    (ja) FieldUpdate の種類です。
    """
    set_ = "set_"  # 値を書く
    remove_ = "remove_"  # 項目を消す
    increment_ = "increment_"  # 数を足す
    append_ = "append_"  # リストの末尾に加える
    appendUnique_ = "appendUnique_"  # リストに無い値だけを加える
    removeValues_ = "removeValues_"  # リストから、等しい値を全て除く


class FieldUpdate(CloneableFile):
    """
    (en) A change of one field, used by the patch and patchOne queries.
    Other fields, and other values in the same list or map, are not touched.

    (ja) patch と patchOne のクエリで使う、1つの項目の変更です。
    他の項目や、同じリストやマップの中の他の値には触れません。
    """
    class_name = "FieldUpdate"
    version = "1"

    def __init__(self, type_: EnumFieldUpdateType, field: str, value: Any = None, values: Optional[List[Any]] = None):
        """
        Parameters
        ----------
        type_ : EnumFieldUpdateType
            ``set_``, ``remove_``, ``increment_``, ``append_``, ``appendUnique_`` or ``removeValues_``.
        field : str
            The field name. Nested fields can be specified with "." (e.g. address.city).
            Maps on the way are created if they are missing or None (``set_``, ``increment_``, ``append_``, ``appendUnique_``).
        value : Any
            For ``set_`` and ``increment_`` (a number).
        values : Optional[List[Any]]
            For ``append_``, ``appendUnique_`` and ``removeValues_``. Always a list, even for one value.

        Raises
        ------
        ValueError
            If the arguments are invalid.
        """
        super().__init__()
        name = type_.name
        if not isinstance(field, str) or not all(field.split(".")):
            raise ValueError(f"FieldUpdate({name}): field must be a field name.")
        if name in _NEEDS_VALUES:
            if not isinstance(values, list):
                raise ValueError(f'FieldUpdate({name}): "values" (a list) is required for "{field}".')
            if value is not None:
                raise ValueError(f'FieldUpdate({name}): use "values" (a list), not "value", for "{field}".')
        elif values is not None:
            raise ValueError(f'FieldUpdate({name}): use "value", not "values", for "{field}".')
        if name == "increment_" and (isinstance(value, bool) or not isinstance(value, (int, float))):
            raise ValueError(f'FieldUpdate({name}): "value" (a number) is required for "{field}".')
        self.type: EnumFieldUpdateType = type_
        self.field = field
        self.value = value
        self.values = values

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "FieldUpdate":
        type_ = QueryFormatError.parse_enum(EnumFieldUpdateType, QueryFormatError.require(src, "type", "FieldUpdate"),
                                            "FieldUpdate.type")
        where = f"FieldUpdate({type_.name})"
        field = QueryFormatError.require(src, "field", where)
        if type_ is not EnumFieldUpdateType.remove_:  # 書き忘れで None が入るのを防ぐ
            QueryFormatError.require(src, "values" if type_.name in _NEEDS_VALUES else "value", where)
        return cls(type_, field, UtilNonFinite.decode(src.get("value")), UtilNonFinite.decode(src.get("values")))

    @override
    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {"className": self.class_name, "version": self.version, "type": self.type.name,
                             "field": self.field}
        if self.type.name in _NEEDS_VALUES:
            d["values"] = UtilNonFinite.encode(self.values)
        elif self.type is not EnumFieldUpdateType.remove_:
            d["value"] = UtilNonFinite.encode(self.value)
        return d

    @override
    def clone(self) -> "FieldUpdate":
        return FieldUpdate.from_dict(self.to_dict())

    @staticmethod
    def apply(item: Dict[str, Any], updates: List["FieldUpdate"]) -> None:
        """
        (en) Changes the item with the updates, in order. If one of them cannot be applied,
        a ValueError is raised and the item can be half changed, so pass a copy.

        (ja) 要素を、順番に書き換えます。できない変更があれば ValueError になり、要素は途中まで
        変わっていることがあるので、写しを渡してください。

        Parameters
        ----------
        item: Dict[str, Any]
            The item to change.
        updates: List[FieldUpdate]
            The changes.
        """
        for u in updates:
            t = u.type.name
            path = u.field.split(".")
            # コレクションのリスト(0)と要素(1)の2階層も含めて深さを数える。
            depth = len(path) + 1
            if t not in ("remove_", "removeValues_") and depth > 100:
                raise ValueError("Exceeded max allowed nesting depth")
            d = item
            for i, k in enumerate(path[:-1]):
                v = d.get(k)
                if v is None:
                    if t in ("remove_", "removeValues_"):
                        d = None
                        break
                    v = d[k] = {}
                elif not isinstance(v, dict):
                    raise ValueError(f'{t}: "{".".join(path[:i + 1])}" is {FieldUpdate._kind(v)}, not a map.')
                d = v
            if d is None:
                continue
            k = path[-1]
            if t == "set_":
                d[k] = UtilCopy.jsonable_deep_copy(u.value, depth)
            elif t == "remove_":
                d.pop(k, None)
            elif t == "increment_":
                v = d.get(k)
                if v is None:
                    v = 0
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    raise ValueError(f'increment_: "{u.field}" is {FieldUpdate._kind(v)}, not a number.')
                v += u.value
                if isinstance(v, int) and not -(1 << 63) <= v < 1 << 63:
                    raise ValueError(f'increment_: "{u.field}" does not fit in 64 bits.')
                d[k] = v
            else:
                v = d.get(k)
                if v is None:
                    if t == "removeValues_":
                        continue
                    v = []
                if not isinstance(v, list):
                    raise ValueError(f'{t}: "{u.field}" is {FieldUpdate._kind(v)}, not a list.')
                if t == "append_":
                    v = v + UtilCopy.jsonable_deep_copy(u.values, depth)
                elif t == "appendUnique_":
                    v = list(v)
                    for x in u.values:
                        if not UtilCompare.contains(v, x):
                            v.append(UtilCopy.jsonable_deep_copy(x, depth + 1))
                else:
                    v = [x for x in v if not UtilCompare.contains(u.values, x)]
                d[k] = v

    @staticmethod
    def _kind(v: Any) -> str:
        return ("null" if v is None else "bool" if isinstance(v, bool) else
                "a number" if isinstance(v, (int, float)) else "a string" if isinstance(v, str) else
                "a list" if isinstance(v, list) else "a map")
