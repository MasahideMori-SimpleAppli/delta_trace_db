# coding: utf-8
import math
from typing import Any

from delta_trace_db.db.util_copy import UtilCopy

_MARKER = "$float"
_MAX_DEPTH = 100  # UtilCopy と同じ上限
_VALUES = {"NaN": math.nan, "Infinity": math.inf, "-Infinity": -math.inf}


class UtilNonFinite:
    """
    (en) Utilities for storing NaN, Infinity and -Infinity in JSON, which has
    no notation for them. They are converted to a dict such as
    ``{"$float": "NaN"}`` by to_dict and converted back to a float by from_dict.
    Note: A regular dict of the exact form ``{"$float": "NaN"}``,
    ``{"$float": "Infinity"}``, or ``{"$float": "-Infinity"}`` is reserved as
    this marker and will be decoded as a float after serialization.
    The results are identical to the Dart version.

    (ja) JSON に表記が無い NaN、Infinity、-Infinity を保存するためのユーティリティです。
    to_dict で ``{"$float": "NaN"}`` のような辞書に変換し、from_dict で小数に戻します。
    注意: ``{"$float": "NaN"}``、``{"$float": "Infinity"}``、``{"$float": "-Infinity"}``
    と完全に一致する通常の辞書はマーカーとして予約されており、シリアライズ後の復元時に
    小数として解釈されます。
    結果はDart版と同一になります。
    """

    @staticmethod
    def encode(value: Any, strict: bool = True, depth: int = 0) -> Any:
        """
        (en) Returns a copy of a value in which non-finite numbers are converted
        to dicts that can be stored in JSON.

        (ja) 有限でない小数を、JSON に保存できる辞書に変換したコピーを返します。

        Parameters
        ----------
        value : Any
            The conversion target.
        strict : bool
            If true, raises ValueError on unsupported types,
            the same as UtilCopy.jsonable_deep_copy.
            If false, values of unsupported types are returned as they are.
            Excessive nesting depth always raises ValueError.
        depth : int
            This is an internal parameter to limit recursive calls.
        """
        if isinstance(value, float) and not math.isfinite(value):
            return {_MARKER: "NaN" if math.isnan(value) else "Infinity" if value > 0 else "-Infinity"}
        if depth > _MAX_DEPTH:
            raise ValueError('Exceeded max allowed nesting depth')
        if isinstance(value, dict):
            return {k: UtilNonFinite.encode(v, strict, depth + 1) for k, v in value.items()}
        if isinstance(value, list):
            return [UtilNonFinite.encode(v, strict, depth + 1) for v in value]
        return UtilCopy.jsonable_deep_copy(value) if strict else value

    @staticmethod
    def decode(value: Any, depth: int = 0) -> Any:
        """
        (en) Returns a copy of a value in which the dicts made by encode are
        converted back to non-finite numbers.

        (ja) encode で作られた辞書を、有限でない小数に戻したコピーを返します。

        Parameters
        ----------
        value : Any
            The conversion target.
        depth : int
            This is an internal parameter to limit recursive calls.
        """
        if isinstance(value, dict):
            if len(value) == 1:
                name = value.get(_MARKER)
                if isinstance(name, str) and name in _VALUES:
                    return _VALUES[name]
            if depth > _MAX_DEPTH:
                raise ValueError('Exceeded max allowed nesting depth')
            return UtilNonFinite.decode_map(value, depth=depth)
        if depth > _MAX_DEPTH:
            raise ValueError('Exceeded max allowed nesting depth')
        if isinstance(value, list):
            return [UtilNonFinite.decode(v, depth=depth + 1) for v in value]
        return value

    @staticmethod
    def decode_map(value: Any, depth: int = 0) -> Any:
        """
        (en) Applies decode to each value of a dict that is always a dict, such
        as an item. Other values are returned as they are.

        (ja) アイテムのように必ず辞書である値について、中の各値に decode を適用します。
        辞書以外の値はそのまま返します。

        Parameters
        ----------
        value : Any
            The conversion target.
        depth : int
            This is an internal parameter to limit recursive calls.
        """
        if depth > _MAX_DEPTH:
            raise ValueError('Exceeded max allowed nesting depth')
        return {k: UtilNonFinite.decode(v, depth=depth + 1) for k, v in value.items()} if isinstance(value, dict) else value

    @staticmethod
    def decode_items(items: Any) -> Any:
        """
        (en) Applies decode_map to each item of a list.
        Other values are returned as they are.

        (ja) リストの各アイテムに decode_map を適用します。
        リスト以外の値はそのまま返します。

        Parameters
        ----------
        items : Any
            The items.
        """
        return [UtilNonFinite.decode_map(i, depth=1) for i in items] if isinstance(items, list) else items
