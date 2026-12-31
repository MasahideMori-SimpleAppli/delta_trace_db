# coding: utf-8
from datetime import datetime
from typing import Any, Optional, override
import re
from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.query.nodes.enum_node_type import EnumNodeType
from delta_trace_db.query.nodes.enum_value_type import EnumValueType
from delta_trace_db.query.nodes.query_node import QueryNode
from delta_trace_db.query.query_format_error import QueryFormatError
from delta_trace_db.query.util_compare import UtilCompare
from delta_trace_db.query.util_field import UtilField
from delta_trace_db.query.util_portable_numeric import UtilPortableNumeric
from delta_trace_db.query.util_value_parse import UtilValueParse


def _to_serializable(value: Any) -> Any:
    """
    (en) Converts a compare value to a value that can be stored in JSON.

    (ja) 比較値を、JSON に保存できる値に変換します。

    Parameters
    ----------
    value: Any
        The compare value.
    """
    if isinstance(value, datetime):
        return value.isoformat()
    return UtilNonFinite.encode(UtilPortableNumeric.to_serializable(value), strict=False)


def _from_serializable(value: Any, v_type: EnumValueType) -> Any:
    """
    (en) Restores a compare value from a value stored in JSON.
    With ``datetime_``, a value that is not a valid date-time string is returned as it is.

    (ja) JSON に保存された値から比較値を復元します。
    ``datetime_`` の場合、日時として正しくない値はそのまま返します。

    Parameters
    ----------
    value: Any
        The stored value.
    v_type: EnumValueType
        The comparison type.
    """
    if v_type == EnumValueType.datetime_ and isinstance(value, str):
        try:
            return UtilValueParse.parse_iso_datetime(value)
        except ValueError:
            return value
    return UtilNonFinite.decode(value)


def _require(src: dict, key: str) -> Any:
    return QueryFormatError.require(src, key, f"QueryNode({src.get('type')})")


def _value(src: dict, key: str, kind: str = "a string", required: bool = True) -> Any:
    """種類が違う場合は例外になる。"""
    return QueryFormatError.value(src, key, kind, f"QueryNode({src.get('type')})", required)


def _offset(src: dict) -> Optional[int]:
    return _value(src, 'naiveUtcOffsetMinutes', "an integer", False)


def _v_type(src: dict) -> EnumValueType:
    """vType は省略できる（auto_ になる）。"""
    name = src.get("vType")
    return EnumValueType.auto_ if name is None else QueryFormatError.parse_enum(EnumValueType, name, "vType")


class FieldEquals(QueryNode):
    def __init__(self, field: str, value: Any, v_type: EnumValueType = EnumValueType.auto_,
                 naive_utc_offset_minutes: Optional[int] = None):
        """
        (en) Query node for Equals (filed == value) operation.

        (ja) Equals (filed == value) 判定のためのクエリノード。

        Parameters
        ----------
        field: str,
            The target variable name.
        value: Any
            The compare value.
            If DateTime is specified, it will be automatically converted to
            Iso8601String and vType will be set to ``EnumValueType.datetime_``.
            If PortableDecimal or PortableRational is specified, it will be saved as
            a str and vType will be set to ``EnumValueType.decimal_`` or
            ``EnumValueType.rational_``. With these types, only str, PortableDecimal
            and PortableRational values are converted; numbers such as int and float
            are treated as conversion failures.
        v_type: EnumValueType
            Specifies the comparison type during calculation.
            If you select anything other than ``auto_``,
            the value will be cast to that type before the comparison is performed.
            When an exception occurs, such as a conversion failure,
            the result is always False.
            With ``datetime_``, mixing a timezone-aware value and a naive value is
            treated as a conversion failure.
        naive_utc_offset_minutes: Optional[int]
            Used only with ``datetime_``. If specified, naive datetimes are interpreted as
            times at UTC + this many minutes (e.g. 540 for UTC+9) before comparison,
            so aware and naive values can be compared.
            Must be greater than -1440 and less than 1440.
        """
        self.field = field
        self.value = value
        self.v_type = UtilPortableNumeric.infer_v_type(value, v_type)
        UtilValueParse.check_offset(naive_utc_offset_minutes)
        self.naive_utc_offset_minutes = naive_utc_offset_minutes

    @classmethod
    def from_dict(cls, src: dict):
        t = _v_type(src)
        field = _value(src, 'field')
        val = _from_serializable(_require(src, 'value'), t)
        return cls(field, val, v_type=t, naive_utc_offset_minutes=_offset(src))

    @override
    def evaluate(self, data: dict) -> bool:
        f_value = UtilField.get_nested_field_value(data, self.field)
        try:
            match self.v_type:
                case EnumValueType.auto_:
                    return UtilCompare.equals(f_value, self.value)
                case EnumValueType.datetime_:
                    d, v = UtilValueParse.datetimes(f_value, self.value, self.naive_utc_offset_minutes)
                    return d == v
                case EnumValueType.int_:
                    return UtilValueParse.to_int(f_value) == UtilValueParse.to_int(self.value)
                case EnumValueType.floatStrict_:
                    return UtilValueParse.to_float(f_value) == UtilValueParse.to_float(self.value)
                case EnumValueType.floatEpsilon12_:
                    a, b = UtilValueParse.to_float(f_value), UtilValueParse.to_float(self.value)
                    # Infinity 同士の差は NaN になるため、先に同じ値か調べる。
                    return a == b or abs(a - b) < 1e-12
                case EnumValueType.boolean_:
                    return UtilValueParse.parse_bool(str(f_value)) == UtilValueParse.parse_bool(str(self.value))
                case EnumValueType.decimal_ | EnumValueType.rational_:
                    return UtilPortableNumeric.compare(f_value, self.value, self.v_type) == 0
                case EnumValueType.string_:
                    return UtilValueParse.to_str(f_value) == UtilValueParse.to_str(self.value)
                case EnumValueType.stringIgnoreCase_:
                    return UtilValueParse.to_str(f_value).lower() == UtilValueParse.to_str(self.value).lower()
        except Exception:
            return False

    @override
    def to_dict(self) -> dict:
        val = _to_serializable(self.value)
        return {
            'type': EnumNodeType.equals_.name,
            'field': self.field,
            'value': val,
            'vType': self.v_type.name,
            'naiveUtcOffsetMinutes': self.naive_utc_offset_minutes,
            'version': '3',
        }


class FieldNotEquals(QueryNode):
    def __init__(self, field: str, value, v_type: EnumValueType = EnumValueType.auto_,
                 naive_utc_offset_minutes: Optional[int] = None):
        """
        (en) Query node for NotEquals (filed != value) operation.

        (ja) NotEquals (filed != value) 判定のためのクエリノード。

        Parameters
        ----------
        field: str,
            The target variable name.
        value: Any
            The compare value.
            If DateTime is specified, it will be automatically converted to
            Iso8601String and vType will be set to ``EnumValueType.datetime_``.
            If PortableDecimal or PortableRational is specified, it will be saved as
            a str and vType will be set to ``EnumValueType.decimal_`` or
            ``EnumValueType.rational_``. With these types, only str, PortableDecimal
            and PortableRational values are converted; numbers such as int and float
            are treated as conversion failures.
        v_type: EnumValueType
            Specifies the comparison type during calculation.
            If you select anything other than ``auto_``,
            the value will be cast to that type before the comparison is performed.
            When an exception occurs, such as a conversion failure,
            the result is always False.
            With ``datetime_``, mixing a timezone-aware value and a naive value is
            treated as a conversion failure.
        naive_utc_offset_minutes: Optional[int]
            Used only with ``datetime_``. If specified, naive datetimes are interpreted as
            times at UTC + this many minutes (e.g. 540 for UTC+9) before comparison,
            so aware and naive values can be compared.
            Must be greater than -1440 and less than 1440.
        """
        self.field = field
        self.value = value
        self.v_type = UtilPortableNumeric.infer_v_type(value, v_type)
        UtilValueParse.check_offset(naive_utc_offset_minutes)
        self.naive_utc_offset_minutes = naive_utc_offset_minutes

    @classmethod
    def from_dict(cls, src: dict):
        t = _v_type(src)
        field = _value(src, 'field')
        val = _from_serializable(_require(src, 'value'), t)
        return cls(field, val, v_type=t, naive_utc_offset_minutes=_offset(src))

    @override
    def evaluate(self, data: dict) -> bool:
        f_value = UtilField.get_nested_field_value(data, self.field)
        try:
            match self.v_type:
                case EnumValueType.auto_:
                    return not UtilCompare.equals(f_value, self.value)
                case EnumValueType.datetime_:
                    d, v = UtilValueParse.datetimes(f_value, self.value, self.naive_utc_offset_minutes)
                    return d != v
                case EnumValueType.int_:
                    return UtilValueParse.to_int(f_value) != UtilValueParse.to_int(self.value)
                case EnumValueType.floatStrict_:
                    return UtilValueParse.to_float(f_value) != UtilValueParse.to_float(self.value)
                case EnumValueType.floatEpsilon12_:
                    a, b = UtilValueParse.to_float(f_value), UtilValueParse.to_float(self.value)
                    return a != b and not abs(a - b) < 1e-12
                case EnumValueType.boolean_:
                    return UtilValueParse.parse_bool(str(f_value)) != UtilValueParse.parse_bool(str(self.value))
                case EnumValueType.decimal_ | EnumValueType.rational_:
                    return UtilPortableNumeric.compare(f_value, self.value, self.v_type) != 0
                case EnumValueType.string_:
                    return UtilValueParse.to_str(f_value) != UtilValueParse.to_str(self.value)
                case EnumValueType.stringIgnoreCase_:
                    return UtilValueParse.to_str(f_value).lower() != UtilValueParse.to_str(self.value).lower()
        except Exception:
            return False

    @override
    def to_dict(self) -> dict:
        val = _to_serializable(self.value)
        return {
            'type': EnumNodeType.notEquals_.name,
            'field': self.field,
            'value': val,
            'vType': self.v_type.name,
            'naiveUtcOffsetMinutes': self.naive_utc_offset_minutes,
            'version': '3',
        }


class FieldGreaterThan(QueryNode):
    def __init__(self, field: str, value, v_type: EnumValueType = EnumValueType.auto_,
                 naive_utc_offset_minutes: Optional[int] = None):
        """
        (en) Query node for "field > value" operation.
        If you try to compare objects that cannot be compared in magnitude,
        such as null or bool, the result will always be False.

        (ja) "field > value" 判定のためのクエリノード。
        null や bool など、大小比較できないオブジェクトを比較しようとすると、
        結果は常に False になります。

        Parameters
        ----------
        field: str,
            The target variable name.
        value: Any
            The compare value.
            If DateTime is specified, it will be automatically converted to
            Iso8601String and vType will be set to ``EnumValueType.datetime_``.
            If PortableDecimal or PortableRational is specified, it will be saved as
            a str and vType will be set to ``EnumValueType.decimal_`` or
            ``EnumValueType.rational_``. With these types, only str, PortableDecimal
            and PortableRational values are converted; numbers such as int and float
            are treated as conversion failures.
        v_type: EnumValueType
            Specifies the comparison type during calculation.
            If you select anything other than ``auto_``,
            the value will be cast to that type before the comparison is performed.
            When an exception occurs, such as a conversion failure,
            the result is always False.
            With ``datetime_``, mixing a timezone-aware value and a naive value is
            treated as a conversion failure.
        naive_utc_offset_minutes: Optional[int]
            Used only with ``datetime_``. If specified, naive datetimes are interpreted as
            times at UTC + this many minutes (e.g. 540 for UTC+9) before comparison,
            so aware and naive values can be compared.
            Must be greater than -1440 and less than 1440.
        """
        self.field = field
        self.value = value
        self.v_type = UtilPortableNumeric.infer_v_type(value, v_type)
        UtilValueParse.check_offset(naive_utc_offset_minutes)
        self.naive_utc_offset_minutes = naive_utc_offset_minutes

    @classmethod
    def from_dict(cls, src: dict):
        t = _v_type(src)
        field = _value(src, 'field')
        val = _from_serializable(_require(src, 'value'), t)
        return cls(field, val, v_type=t, naive_utc_offset_minutes=_offset(src))

    @override
    def evaluate(self, data: dict) -> bool:
        f_value = UtilField.get_nested_field_value(data, self.field)
        if f_value is None or self.value is None:
            return False
        try:
            match self.v_type:
                case EnumValueType.datetime_:
                    d, v = UtilValueParse.datetimes(f_value, self.value, self.naive_utc_offset_minutes)
                    return d > v
                case EnumValueType.int_:
                    return UtilValueParse.to_int(f_value) > UtilValueParse.to_int(self.value)
                case EnumValueType.floatStrict_:
                    return UtilValueParse.to_float(f_value) > UtilValueParse.to_float(self.value)
                case EnumValueType.floatEpsilon12_:
                    return UtilValueParse.to_float(f_value) - UtilValueParse.to_float(self.value) > 1e-12
                case EnumValueType.decimal_ | EnumValueType.rational_:
                    return UtilPortableNumeric.compare(f_value, self.value, self.v_type) > 0
                case EnumValueType.string_:
                    return UtilValueParse.to_str(f_value) > UtilValueParse.to_str(self.value)
                case EnumValueType.stringIgnoreCase_:
                    return UtilValueParse.to_str(f_value).lower() > UtilValueParse.to_str(self.value).lower()
                case EnumValueType.auto_:
                    return UtilCompare.is_orderable(f_value, self.value) and f_value > self.value
                case EnumValueType.boolean_:
                    return False
        except Exception:
            return False

    @override
    def to_dict(self) -> dict:
        val = _to_serializable(self.value)
        return {
            'type': EnumNodeType.greaterThan_.name,
            'field': self.field,
            'value': val,
            'vType': self.v_type.name,
            'naiveUtcOffsetMinutes': self.naive_utc_offset_minutes,
            'version': '3',
        }


class FieldLessThan(QueryNode):
    def __init__(self, field: str, value, v_type: EnumValueType = EnumValueType.auto_,
                 naive_utc_offset_minutes: Optional[int] = None):
        """
        (en) Query node for "field < value" operation.
        If you try to compare objects that cannot be compared in magnitude,
        such as null or bool, the result will always be False.

        (ja) "field < value" 判定のためのクエリノード。
        null や bool など、大小比較できないオブジェクトを比較しようとすると、
        結果は常に False になります。

        Parameters
        ----------
        field: str,
            The target variable name.
        value: Any
            The compare value.
            If DateTime is specified, it will be automatically converted to
            Iso8601String and vType will be set to ``EnumValueType.datetime_``.
            If PortableDecimal or PortableRational is specified, it will be saved as
            a str and vType will be set to ``EnumValueType.decimal_`` or
            ``EnumValueType.rational_``. With these types, only str, PortableDecimal
            and PortableRational values are converted; numbers such as int and float
            are treated as conversion failures.
        v_type: EnumValueType
            Specifies the comparison type during calculation.
            If you select anything other than ``auto_``,
            the value will be cast to that type before the comparison is performed.
            When an exception occurs, such as a conversion failure,
            the result is always False.
            With ``datetime_``, mixing a timezone-aware value and a naive value is
            treated as a conversion failure.
        naive_utc_offset_minutes: Optional[int]
            Used only with ``datetime_``. If specified, naive datetimes are interpreted as
            times at UTC + this many minutes (e.g. 540 for UTC+9) before comparison,
            so aware and naive values can be compared.
            Must be greater than -1440 and less than 1440.
        """
        self.field = field
        self.value = value
        self.v_type = UtilPortableNumeric.infer_v_type(value, v_type)
        UtilValueParse.check_offset(naive_utc_offset_minutes)
        self.naive_utc_offset_minutes = naive_utc_offset_minutes

    @classmethod
    def from_dict(cls, src: dict):
        t = _v_type(src)
        field = _value(src, 'field')
        val = _from_serializable(_require(src, 'value'), t)
        return cls(field, val, v_type=t, naive_utc_offset_minutes=_offset(src))

    @override
    def evaluate(self, data: dict) -> bool:
        f_value = UtilField.get_nested_field_value(data, self.field)
        if f_value is None or self.value is None:
            return False
        try:
            match self.v_type:
                case EnumValueType.datetime_:
                    d, v = UtilValueParse.datetimes(f_value, self.value, self.naive_utc_offset_minutes)
                    return d < v
                case EnumValueType.int_:
                    return UtilValueParse.to_int(f_value) < UtilValueParse.to_int(self.value)
                case EnumValueType.floatStrict_:
                    return UtilValueParse.to_float(f_value) < UtilValueParse.to_float(self.value)
                case EnumValueType.floatEpsilon12_:
                    return UtilValueParse.to_float(self.value) - UtilValueParse.to_float(f_value) > 1e-12
                case EnumValueType.decimal_ | EnumValueType.rational_:
                    return UtilPortableNumeric.compare(f_value, self.value, self.v_type) < 0
                case EnumValueType.string_:
                    return UtilValueParse.to_str(f_value) < UtilValueParse.to_str(self.value)
                case EnumValueType.stringIgnoreCase_:
                    return UtilValueParse.to_str(f_value).lower() < UtilValueParse.to_str(self.value).lower()
                case EnumValueType.auto_:
                    return UtilCompare.is_orderable(f_value, self.value) and f_value < self.value
                case EnumValueType.boolean_:
                    return False
        except Exception:
            return False

    @override
    def to_dict(self) -> dict:
        val = _to_serializable(self.value)
        return {
            'type': EnumNodeType.lessThan_.name,
            'field': self.field,
            'value': val,
            'vType': self.v_type.name,
            'naiveUtcOffsetMinutes': self.naive_utc_offset_minutes,
            'version': '3',
        }


class FieldGreaterThanOrEqual(QueryNode):
    def __init__(self, field: str, value, v_type: EnumValueType = EnumValueType.auto_,
                 naive_utc_offset_minutes: Optional[int] = None):
        """
        (en) Query node for "field >= value" operation.
        If you try to compare objects that cannot be compared in magnitude,
        such as null or bool, the result will always be False.

        (ja) "field >= value" 判定のためのクエリノード。
        null や bool など、大小比較できないオブジェクトを比較しようとすると、
        結果は常に False になります。

        Parameters
        ----------
        field: str,
            The target variable name.
        value: Any
            The compare value.
            If DateTime is specified, it will be automatically converted to
            Iso8601String and vType will be set to ``EnumValueType.datetime_``.
            If PortableDecimal or PortableRational is specified, it will be saved as
            a str and vType will be set to ``EnumValueType.decimal_`` or
            ``EnumValueType.rational_``. With these types, only str, PortableDecimal
            and PortableRational values are converted; numbers such as int and float
            are treated as conversion failures.
        v_type: EnumValueType
            Specifies the comparison type during calculation.
            If you select anything other than ``auto_``,
            the value will be cast to that type before the comparison is performed.
            When an exception occurs, such as a conversion failure,
            the result is always False.
            With ``datetime_``, mixing a timezone-aware value and a naive value is
            treated as a conversion failure.
        naive_utc_offset_minutes: Optional[int]
            Used only with ``datetime_``. If specified, naive datetimes are interpreted as
            times at UTC + this many minutes (e.g. 540 for UTC+9) before comparison,
            so aware and naive values can be compared.
            Must be greater than -1440 and less than 1440.
        """
        self.field = field
        self.value = value
        self.v_type = UtilPortableNumeric.infer_v_type(value, v_type)
        UtilValueParse.check_offset(naive_utc_offset_minutes)
        self.naive_utc_offset_minutes = naive_utc_offset_minutes

    @classmethod
    def from_dict(cls, src: dict):
        t = _v_type(src)
        field = _value(src, 'field')
        val = _from_serializable(_require(src, 'value'), t)
        return cls(field, val, v_type=t, naive_utc_offset_minutes=_offset(src))

    @override
    def evaluate(self, data: dict) -> bool:
        f_value = UtilField.get_nested_field_value(data, self.field)
        if f_value is None or self.value is None:
            return False
        try:
            match self.v_type:
                case EnumValueType.datetime_:
                    d, v = UtilValueParse.datetimes(f_value, self.value, self.naive_utc_offset_minutes)
                    return not d < v
                case EnumValueType.int_:
                    return UtilValueParse.to_int(f_value) >= UtilValueParse.to_int(self.value)
                case EnumValueType.floatStrict_:
                    return UtilValueParse.to_float(f_value) >= UtilValueParse.to_float(self.value)
                case EnumValueType.floatEpsilon12_:
                    a, b = UtilValueParse.to_float(f_value), UtilValueParse.to_float(self.value)
                    return a == b or a - b >= -1e-12
                case EnumValueType.decimal_ | EnumValueType.rational_:
                    return UtilPortableNumeric.compare(f_value, self.value, self.v_type) >= 0
                case EnumValueType.string_:
                    return UtilValueParse.to_str(f_value) >= UtilValueParse.to_str(self.value)
                case EnumValueType.stringIgnoreCase_:
                    return UtilValueParse.to_str(f_value).lower() >= UtilValueParse.to_str(self.value).lower()
                case EnumValueType.auto_:
                    return UtilCompare.is_orderable(f_value, self.value) and f_value >= self.value
                case EnumValueType.boolean_:
                    return False
        except Exception:
            return False

    @override
    def to_dict(self) -> dict:
        val = _to_serializable(self.value)
        return {
            'type': EnumNodeType.greaterThanOrEqual_.name,
            'field': self.field,
            'value': val,
            'vType': self.v_type.name,
            'naiveUtcOffsetMinutes': self.naive_utc_offset_minutes,
            'version': '3',
        }


class FieldLessThanOrEqual(QueryNode):
    def __init__(self, field: str, value, v_type: EnumValueType = EnumValueType.auto_,
                 naive_utc_offset_minutes: Optional[int] = None):
        """
        (en) Query node for "field <= value" operation.
        If you try to compare objects that cannot be compared in magnitude,
        such as null or bool, the result will always be False.

        (ja) "field <= value" 判定のためのクエリノード。
        null や bool など、大小比較できないオブジェクトを比較しようとすると、
        結果は常に False になります。

        Parameters
        ----------
        field: str,
            The target variable name.
        value: Any
            The compare value.
            If DateTime is specified, it will be automatically converted to
            Iso8601String and vType will be set to ``EnumValueType.datetime_``.
            If PortableDecimal or PortableRational is specified, it will be saved as
            a str and vType will be set to ``EnumValueType.decimal_`` or
            ``EnumValueType.rational_``. With these types, only str, PortableDecimal
            and PortableRational values are converted; numbers such as int and float
            are treated as conversion failures.
        v_type: EnumValueType
            Specifies the comparison type during calculation.
            If you select anything other than ``auto_``,
            the value will be cast to that type before the comparison is performed.
            When an exception occurs, such as a conversion failure,
            the result is always False.
            With ``datetime_``, mixing a timezone-aware value and a naive value is
            treated as a conversion failure.
        naive_utc_offset_minutes: Optional[int]
            Used only with ``datetime_``. If specified, naive datetimes are interpreted as
            times at UTC + this many minutes (e.g. 540 for UTC+9) before comparison,
            so aware and naive values can be compared.
            Must be greater than -1440 and less than 1440.
        """
        self.field = field
        self.value = value
        self.v_type = UtilPortableNumeric.infer_v_type(value, v_type)
        UtilValueParse.check_offset(naive_utc_offset_minutes)
        self.naive_utc_offset_minutes = naive_utc_offset_minutes

    @classmethod
    def from_dict(cls, src: dict):
        t = _v_type(src)
        field = _value(src, 'field')
        val = _from_serializable(_require(src, 'value'), t)
        return cls(field, val, v_type=t, naive_utc_offset_minutes=_offset(src))

    @override
    def evaluate(self, data: dict) -> bool:
        f_value = UtilField.get_nested_field_value(data, self.field)
        if f_value is None or self.value is None:
            return False
        try:
            match self.v_type:
                case EnumValueType.datetime_:
                    d, v = UtilValueParse.datetimes(f_value, self.value, self.naive_utc_offset_minutes)
                    return not d > v
                case EnumValueType.int_:
                    return UtilValueParse.to_int(f_value) <= UtilValueParse.to_int(self.value)
                case EnumValueType.floatStrict_:
                    return UtilValueParse.to_float(f_value) <= UtilValueParse.to_float(self.value)
                case EnumValueType.floatEpsilon12_:
                    a, b = UtilValueParse.to_float(f_value), UtilValueParse.to_float(self.value)
                    return a == b or b - a >= -1e-12
                case EnumValueType.decimal_ | EnumValueType.rational_:
                    return UtilPortableNumeric.compare(f_value, self.value, self.v_type) <= 0
                case EnumValueType.string_:
                    return UtilValueParse.to_str(f_value) <= UtilValueParse.to_str(self.value)
                case EnumValueType.stringIgnoreCase_:
                    return UtilValueParse.to_str(f_value).lower() <= UtilValueParse.to_str(self.value).lower()
                case EnumValueType.auto_:
                    return UtilCompare.is_orderable(f_value, self.value) and f_value <= self.value
                case EnumValueType.boolean_:
                    return False
        except Exception:
            return False

    @override
    def to_dict(self) -> dict:
        val = _to_serializable(self.value)
        return {
            'type': EnumNodeType.lessThanOrEqual_.name,
            'field': self.field,
            'value': val,
            'vType': self.v_type.name,
            'naiveUtcOffsetMinutes': self.naive_utc_offset_minutes,
            'version': '3',
        }


class FieldMatchesRegex(QueryNode):
    def __init__(self, field: str, pattern: str):
        """
        (en) Query node for "RegExp(pattern).hasMatch(field)" operation.
        A pattern such as "(a+)+$" can block the process for a long time.
        Do not use patterns from untrusted users.

        (ja) "RegExp(pattern).hasMatch(field)" 演算のためのクエリノード。
        "(a+)+$" のようなパターンは、処理を長時間止めることがあります。
        信頼できない利用者からのパターンは使わないでください。

        Parameters
        ----------
        field: str,
            The target variable name.
        pattern: str
            The compare pattern of regex.
        """
        self.field = field
        self.pattern = pattern

    @classmethod
    def from_dict(cls, src: dict):
        return cls(_value(src, 'field'), _value(src, 'pattern'))

    @override
    def evaluate(self, data: dict) -> bool:
        value = UtilField.get_nested_field_value(data, self.field)
        if value is None:
            return False
        return re.search(self.pattern, UtilValueParse.to_str(value)) is not None

    @override
    def to_dict(self) -> dict:
        return {
            'type': EnumNodeType.regex_.name,
            'field': self.field,
            'pattern': self.pattern,
            'version': '1',
        }


class FieldContains(QueryNode):
    def __init__(self, field: str, value):
        """
        (en) Query node for "field.contains(value)" operation.

        (ja) "field.contains(value)" 演算のためのクエリノード。

        Parameters
        ----------
        field: str,
            The target variable name.
        value: Any
            The compare value.
        """
        self.field = field
        self.value = value

    @classmethod
    def from_dict(cls, src: dict):
        return cls(_value(src, 'field'), UtilNonFinite.decode(_require(src, 'value')))

    @override
    def evaluate(self, data: dict) -> bool:
        v = UtilField.get_nested_field_value(data, self.field)
        if isinstance(v, (list, tuple, set)):
            return UtilCompare.contains(v, self.value)
        if isinstance(v, str) and isinstance(self.value, str):
            return self.value in v
        return False

    @override
    def to_dict(self) -> dict:
        return {
            'type': EnumNodeType.contains_.name,
            'field': self.field,
            'value': UtilNonFinite.encode(self.value, strict=False),
            'version': '1',
        }


class FieldIn(QueryNode):
    def __init__(self, field: str, values: list):
        """
        (en) Query node for "values.contains(field)" operation.

        (ja) "values.contains(field)" 演算のためのクエリノード。

        Parameters
        ----------
        field: str,
            The target variable name.
        values: list
            The compare value.
        """
        self.field = field
        # 一度しか読めないイテレータは、アイテムごとに調べられるようにリストにする。
        self.values = values if isinstance(values, (list, tuple, set, frozenset)) else list(values)

    @classmethod
    def from_dict(cls, src: dict):
        return cls(_value(src, 'field'), list(UtilNonFinite.decode(_value(src, 'values', "a list"))))

    @override
    def evaluate(self, data: dict) -> bool:
        return UtilCompare.contains(self.values, UtilField.get_nested_field_value(data, self.field))

    @override
    def to_dict(self) -> dict:
        return {
            'type': EnumNodeType.in_.name,
            'field': self.field,
            'values': UtilNonFinite.encode(self.values, strict=False),
            'version': '1',
        }


class FieldNotIn(QueryNode):
    def __init__(self, field: str, values: list):
        """
        (en) Query node for "Not values.contains(field)" operation.

        (ja) "Not values.contains(field)" 演算のためのクエリノード。

        Parameters
        ----------
        field: str,
            The target variable name.
        values: list
            The compare value.
        """
        self.field = field
        # 一度しか読めないイテレータは、アイテムごとに調べられるようにリストにする。
        self.values = values if isinstance(values, (list, tuple, set, frozenset)) else list(values)

    @classmethod
    def from_dict(cls, src: dict):
        return cls(_value(src, 'field'), list(UtilNonFinite.decode(_value(src, 'values', "a list"))))

    @override
    def evaluate(self, data: dict) -> bool:
        return not UtilCompare.contains(self.values, UtilField.get_nested_field_value(data, self.field))

    @override
    def to_dict(self) -> dict:
        return {
            'type': EnumNodeType.notIn_.name,
            'field': self.field,
            'values': UtilNonFinite.encode(self.values, strict=False),
            'version': '2',
        }


class FieldStartsWith(QueryNode):
    def __init__(self, field: str, value: str):
        """
        (en) Query node for "field.toString().startsWidth(value)" operation.

        (ja) "field.toString().startsWidth(value)" 演算のためのクエリノード。

        Parameters
        ----------
        field: str,
            The target variable name.
        value: list
            The compare value.
        """
        self.field = field
        self.value = value

    @classmethod
    def from_dict(cls, src: dict):
        return cls(_value(src, 'field'), _value(src, 'value'))

    @override
    def evaluate(self, data: dict) -> bool:
        f_value = UtilField.get_nested_field_value(data, self.field)
        return UtilValueParse.to_str(f_value).startswith(self.value) if f_value is not None else False

    @override
    def to_dict(self) -> dict:
        return {
            'type': EnumNodeType.startsWith_.name,
            'field': self.field,
            'value': self.value,
            'version': '1',
        }


class FieldEndsWith(QueryNode):
    def __init__(self, field: str, value: str):
        """
        (en) Query node for "field.toString().endsWidth(value)" operation.

        (ja) "field.toString().endsWidth(value)" 演算のためのクエリノード。

        Parameters
        ----------
        field: str,
            The target variable name.
        value: list
            The compare value.
        """
        self.field = field
        self.value = value

    @classmethod
    def from_dict(cls, src: dict):
        return cls(_value(src, 'field'), _value(src, 'value'))

    @override
    def evaluate(self, data: dict) -> bool:
        f_value = UtilField.get_nested_field_value(data, self.field)
        return UtilValueParse.to_str(f_value).endswith(self.value) if f_value is not None else False

    @override
    def to_dict(self) -> dict:
        return {
            'type': EnumNodeType.endsWith_.name,
            'field': self.field,
            'value': self.value,
            'version': '1',
        }


__all__ = [
    "FieldEquals",
    "FieldNotEquals",
    "FieldGreaterThan",
    "FieldLessThan",
    "FieldGreaterThanOrEqual",
    "FieldLessThanOrEqual",
    "FieldMatchesRegex",
    "FieldContains",
    "FieldIn",
    "FieldNotIn",
    "FieldStartsWith",
    "FieldEndsWith",
]
