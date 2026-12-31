# coding: utf-8
from typing import Any, Iterable


class UtilCompare:
    """
    (en) This is a utility for comparing values without type conversion (``auto_``).
    The results are the same as in the Dart version.

    (ja) 型変換なし（``auto_``）で値を比較するためのユーティリティです。
    結果は Dart版と同じになります。
    """

    @staticmethod
    def equals(a: Any, b: Any) -> bool:
        """
        (en) Returns whether the values are equal. Lists and dicts are compared by their contents.
        Unlike ``==``, a bool is not equal to a number (True and 1 are different).

        (ja) 値が等しいかどうかを返します。list と dict は中身で比較します。
        ``==`` と異なり、bool と数値は等しくありません（True と 1 は異なる値です）。

        Parameters
        ----------
        a: Any
            The value to compare.
        b: Any
            The other value to compare.
        """
        if a != b or isinstance(a, bool) != isinstance(b, bool):
            return False
        if isinstance(a, dict):
            return all(UtilCompare.equals(v, b[k]) for k, v in a.items())
        if isinstance(a, (list, tuple)):
            return all(UtilCompare.equals(x, y) for x, y in zip(a, b))
        return True

    @staticmethod
    def contains(values: Iterable[Any], value: Any) -> bool:
        """
        (en) Returns whether the values contain a value that is equal to the specified one.

        (ja) 指定した値と等しい値が含まれているかどうかを返します。

        Parameters
        ----------
        values: Iterable[Any]
            The values to search.
        value: Any
            The value to look for.
        """
        # 繰り返し走査できるコレクションでは、高速な in だけで大半の判定が終わる。
        if isinstance(values, (list, tuple, set, frozenset)):
            if value not in values:
                return False
            return isinstance(value, str) or any(UtilCompare.equals(v, value) for v in values)
        return any(UtilCompare.equals(v, value) for v in values)

    @staticmethod
    def is_orderable(a: Any, b: Any) -> bool:
        """
        (en) Returns whether the values may be compared in magnitude.
        A bool, list or tuple is not comparable.

        (ja) 大小比較をしてよい値かどうかを返します。
        bool、list、tuple は比較できません。

        Parameters
        ----------
        a: Any
            The value to compare.
        b: Any
            The other value to compare.
        """
        return not isinstance(a, (bool, list, tuple)) and not isinstance(b, (bool, list, tuple))
