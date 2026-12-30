# coding: utf-8
from datetime import datetime
from typing import Any

from simple_portable_numeric import PortableDecimal, PortableRational

from delta_trace_db.query.nodes.enum_value_type import EnumValueType


class UtilPortableNumeric:
    """
    (en) Utilities for ``EnumValueType.decimal_`` and ``EnumValueType.rational_``.
    Only str and the simple_portable_numeric types are converted.
    Numbers such as int and float are rejected, because their exactness cannot
    be guaranteed (e.g. int is a double on the web in Dart, and the string form of
    float differs between Dart and Python).

    (ja) ``EnumValueType.decimal_`` と ``EnumValueType.rational_`` 用のユーティリティです。
    変換対象は str と simple_portable_numeric の型のみです。
    int や float などの数値型は、正確さを保証できないため変換しません
    （例：Dartの Web では int も double であり、float の文字列表現は Dart と Python で異なります）。
    """

    @staticmethod
    def convert(value: Any, v_type: EnumValueType):
        """
        (en) Converts a value to PortableDecimal or PortableRational
        according to v_type.

        (ja) v_type に従って、値を PortableDecimal または PortableRational に変換します。

        Parameters
        ----------
        value: Any
            The conversion target.
        v_type: EnumValueType
            ``EnumValueType.decimal_`` or ``EnumValueType.rational_``.

        Returns
        -------
        PortableDecimal | PortableRational
            The converted value.

        Raises
        ------
        ValueError
            If the value cannot be converted.
        """
        if v_type == EnumValueType.decimal_:
            if isinstance(value, PortableDecimal):
                return value
            if isinstance(value, str):
                return PortableDecimal.parse(value)
        elif v_type == EnumValueType.rational_:
            if isinstance(value, PortableRational):
                return value
            if isinstance(value, PortableDecimal):
                return value.to_rational()
            if isinstance(value, str):
                return PortableRational.parse(value)
        else:
            raise ValueError(f"v_type must be decimal_ or rational_, got {v_type}")
        raise ValueError(f"Cannot convert value to {v_type.name}: {value!r}")

    @staticmethod
    def compare(a: Any, b: Any, v_type: EnumValueType) -> int:
        """
        (en) Converts both values with v_type and compares them by value.

        (ja) 両方の値を v_type で変換し、値で比較します。

        Parameters
        ----------
        a: Any
            The left value.
        b: Any
            The right value.
        v_type: EnumValueType
            ``EnumValueType.decimal_`` or ``EnumValueType.rational_``.

        Returns
        -------
        int
            -1 if a < b, 0 if equal, 1 if a > b.

        Raises
        ------
        ValueError
            If either value cannot be converted.
        """
        return UtilPortableNumeric.convert(a, v_type).compare_to(UtilPortableNumeric.convert(b, v_type))

    @staticmethod
    def to_serializable(value: Any) -> Any:
        """
        (en) Returns the JSON-compatible form of a query value.
        PortableDecimal and PortableRational become their strings,
        and other values are returned as is.

        (ja) クエリの値を JSON 互換の形式で返します。
        PortableDecimal と PortableRational は文字列に変換され、
        それ以外の値はそのまま返されます。

        Parameters
        ----------
        value: Any
            The query value.
        """
        if isinstance(value, (PortableDecimal, PortableRational)):
            return value.to_string()
        return value

    @staticmethod
    def infer_v_type(value: Any, fallback: EnumValueType) -> EnumValueType:
        """
        (en) Returns the EnumValueType implied by the type of a query value,
        or fallback if the type does not imply one.

        (ja) クエリの値の型から決まる EnumValueType を返します。
        型から決まらない場合は fallback を返します。

        Parameters
        ----------
        value: Any
            The query value.
        fallback: EnumValueType
            The v_type specified by the user.
        """
        if isinstance(value, datetime):
            return EnumValueType.datetime_
        if isinstance(value, PortableDecimal):
            return EnumValueType.decimal_
        if isinstance(value, PortableRational):
            return EnumValueType.rational_
        return fallback
