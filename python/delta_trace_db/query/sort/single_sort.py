# coding: utf-8
from typing import Any, Callable, Dict, Optional, override
import math
from datetime import datetime
from simple_portable_numeric import PortableDecimal, PortableRational
from delta_trace_db.query.nodes.enum_value_type import EnumValueType
from delta_trace_db.query.query_format_error import QueryFormatError
from delta_trace_db.query.sort.abstract_sort import AbstractSort
from delta_trace_db.query.util_field import UtilField
from delta_trace_db.query.util_portable_numeric import UtilPortableNumeric
from delta_trace_db.query.util_value_parse import UtilValueParse


class SingleSort(AbstractSort):
    class_name = "SingleSort"
    version = "6"

    def __init__(self, field: str, reversed_: bool = False, v_type: EnumValueType = EnumValueType.auto_,
                 naive_utc_offset_minutes: Optional[int] = None):
        """
        (en) This class allows you to specify single-key sorting for
        the return values of a query.
        When sorting with this class, null values are moved to the back in
        ascending sorting and to the front in descending sorting.
        Also, boolean values are calculated as 1 for true and 0 for false.

        (ja) クエリの戻り値について、単一キーでのソートを指定するためのクラスです。
        このクラスのソートでは、null値は昇順ソートでは後ろに、降順ソートでは前に移動します。
        また、bool値はtrueなら1、falseなら0として計算されます。

        Parameters
        ----------
        field: str
            The name of the variable within the class to use for sorting.
        reversed_: bool
            Specifies whether to reverse the sort result.
        v_type: EnumValueType
            Specifies the comparison type during calculation.
            If you select anything other than ``auto_``,
            the value will be cast to that type before the comparison is performed.
            A value that cannot be converted is treated as None
            (e.g. a non-numeric string, or a bool, NaN or infinity with ``int_``).
            With ``datetime_``, when a timezone-aware value is compared with
            a naive value, the naive value is treated as None.
            With ``auto_``, values are compared as they are, and the query fails
            if they cannot be compared.
            The results are identical to the Dart version.
        naive_utc_offset_minutes: Optional[int]
            Used only with ``datetime_``. If specified, naive datetimes are interpreted as
            times at UTC + this many minutes (e.g. 540 for UTC+9) before sorting,
            so aware and naive values are sorted together.
            Must be greater than -1440 and less than 1440.
        """
        self.field = field
        self.reversed = reversed_
        self.v_type = v_type
        UtilValueParse.check_offset(naive_utc_offset_minutes)
        self.naive_utc_offset_minutes = naive_utc_offset_minutes

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "SingleSort":
        field = QueryFormatError.value(src, "field", "a string", "SingleSort", True)
        is_reversed = QueryFormatError.value(src, "reversed", "true or false", "SingleSort") is True
        v_type = (EnumValueType.auto_ if src.get("vType") is None
                  else QueryFormatError.parse_enum(EnumValueType, src["vType"], "vType"))
        return cls(field=field, reversed_=is_reversed, v_type=v_type,
                   naive_utc_offset_minutes=QueryFormatError.value(src, "naiveUtcOffsetMinutes", "an integer", "SingleSort"))

    @override
    def to_dict(self) -> Dict[str, Any]:
        return {
            "className": self.class_name,
            "version": self.version,
            "field": self.field,
            "reversed": self.reversed,
            "vType": self.v_type.name,
            "naiveUtcOffsetMinutes": self.naive_utc_offset_minutes,
        }

    def _convert_value(self, value: Any):
        """
        (en) A method that converts data to the specified type.
        Returns None if the value cannot be converted, the same as the Dart version.

        (ja) 指定された型にデータを変換するメソッドです。
        Dart版と同様に、変換できない場合は None を返します。

        Parameters
        ----------
        value: Any
            The conversion target.
        """
        if value is None:
            return None
        match self.v_type:
            case EnumValueType.datetime_:
                d = None
                if isinstance(value, datetime):
                    d = value
                elif isinstance(value, str):
                    try:
                        d = UtilValueParse.parse_iso_datetime(value)
                    except ValueError:
                        return None
                if d is not None and self.naive_utc_offset_minutes is not None:
                    return UtilValueParse.to_aware(d, self.naive_utc_offset_minutes)
                return d
            case EnumValueType.int_:
                if isinstance(value, bool):
                    return None
                if isinstance(value, int):
                    return value
                if isinstance(value, float):
                    return int(value) if math.isfinite(value) else None
                if isinstance(value, str):
                    try:
                        return UtilValueParse.parse_int(value)
                    except ValueError:
                        return None
                return None
            case EnumValueType.floatStrict_ | EnumValueType.floatEpsilon12_:
                if isinstance(value, bool):
                    return None
                d = None
                if isinstance(value, (int, float)):
                    d = float(value)
                elif isinstance(value, str):
                    try:
                        d = UtilValueParse.parse_float(value)
                    except ValueError:
                        return None
                return None if d is None or math.isnan(d) else d
            case EnumValueType.boolean_:
                if isinstance(value, bool):
                    return value
                if isinstance(value, int):
                    return value != 0
                if isinstance(value, str):
                    lower = value.lower()
                    if lower in ['true', '1', 'yes', 'y']:
                        return True
                    if lower in ['false', '0', 'no', 'n']:
                        return False
                return None
            case EnumValueType.string_:
                return UtilValueParse.to_str(value)
            case EnumValueType.stringIgnoreCase_:
                return UtilValueParse.to_str(value).lower()
            case EnumValueType.decimal_ | EnumValueType.rational_:
                # 変換できない値は None として扱い、末尾に並べます。
                try:
                    return UtilPortableNumeric.convert(value, self.v_type)
                except (ValueError, TypeError, ZeroDivisionError):
                    return None
            case EnumValueType.auto_:
                return value
            case _:
                raise Exception("Unknown type")

    @override
    def get_comparator(self) -> Callable[[Dict[str, Any], Dict[str, Any]], int]:
        def comparator(a: Dict[str, Any], b: Dict[str, Any]) -> int:
            # 型変換
            a_value = self._convert_value(UtilField.get_nested_field_value(a, self.field))
            b_value = self._convert_value(UtilField.get_nested_field_value(b, self.field))
            # aware と naive の datetime を比べる場合は、Dart版と同様に naive 側を None として扱います。
            if isinstance(a_value, datetime) and isinstance(b_value, datetime):
                if UtilValueParse.is_aware(a_value) and not UtilValueParse.is_aware(b_value):
                    b_value = None
                elif not UtilValueParse.is_aware(a_value) and UtilValueParse.is_aware(b_value):
                    a_value = None
            # null値対応用の処理。
            if a_value is None and b_value is None:
                return 0
            if a_value is None:
                return -1 if self.reversed else 1
            if b_value is None:
                return 1 if self.reversed else -1
            # 比較用の計算。
            result = 0
            match self.v_type:
                case EnumValueType.floatEpsilon12_:
                    diff = float(a_value) - float(b_value)
                    # Infinity 同士の差は NaN になるため、先に同じ値か調べる。
                    if a_value == b_value or abs(diff) < 1e-12:
                        result = 0
                    else:
                        result = -1 if diff < 0 else 1
                case _:
                    if isinstance(a_value, bool) and isinstance(b_value, bool):
                        a_int = 1 if a_value else 0
                        b_int = 1 if b_value else 0
                        result = (a_int > b_int) - (a_int < b_int)
                    elif isinstance(a_value, (int, float, str)) and isinstance(b_value, (int, float, str)):
                        if type(a_value) != type(b_value):
                            raise Exception(
                                'Incompatible types')
                        if a_value != a_value or b_value != b_value:
                            # Dart版と同じく、NaN は Infinity より大きい値として扱う。
                            result = (a_value != a_value) - (b_value != b_value)
                        else:
                            result = (a_value > b_value) - (a_value < b_value)
                    elif isinstance(a_value, datetime) and isinstance(b_value, datetime):
                        result = (a_value > b_value) - (a_value < b_value)
                    elif isinstance(a_value, (PortableDecimal, PortableRational)) and type(a_value) == type(b_value):
                        result = a_value.compare_to(b_value)
                    else:
                        raise Exception(
                            'Field not comparable')
            return -result if self.reversed else result

        return comparator
