# coding: utf-8
import math
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Tuple

from delta_trace_db.query.util_csv import UtilCsv

_INT_PATTERN = re.compile(r"([+-]?)(?:0[xX]([0-9a-fA-F]+)|([0-9]+))")
_FLOAT_PATTERN = re.compile(r"[+-]?(?:(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|Infinity|NaN)")
# The date and the time each use either the extended or the basic format consistently.
# Groups: 1 year, 3 month, 4 day, 5 hour, 7 minute, 8 second, 9 offset hour, 10 offset minute.
_DATETIME_PATTERN = re.compile(
    r"([0-9]{4})(-?)([0-9]{2})\2([0-9]{2})"
    r"(?:[T ]([0-9]{2})(?:(:?)([0-9]{2})(?:\6([0-9]{2})(?:[.,][0-9]+)?)?)?"
    r"(?:Z|[+-]([0-9]{2})(?::?([0-9]{2}))?)?)?")
_INT64_MIN = -(2 ** 63)
_INT64_MAX = 2 ** 63 - 1


class UtilValueParse:
    """
    (en) Conversions used by EnumValueType that give the same results as the Dart version
    (int.parse, double.parse and DateTime comparison on the Dart VM).
    Python's int() and float() accept more forms (e.g. "1_000", "inf" and non-ASCII digits),
    so they are not used directly.

    (ja) EnumValueType で使用する、Dart版（Dart VM の int.parse、double.parse、DateTime の比較）と
    同じ結果になる変換です。
    Python の int() や float() はより多くの形式（"1_000"、"inf"、ASCII以外の数字など）を受け付けるため、
    直接は使用しません。
    """

    @staticmethod
    def parse_int(text: str) -> int:
        """
        (en) Parses a string like Dart's int.parse: surrounding whitespace is ignored,
        decimal digits or a 0x hexadecimal number with an optional sign are accepted,
        and the result is a 64-bit integer (hexadecimal values wrap around).

        (ja) Dart の int.parse と同様に文字列を解析します。前後の空白は無視し、
        符号付きの10進数または 0x で始まる16進数を受け付け、結果は64ビット整数です
        （16進数は折り返します）。

        Parameters
        ----------
        text: str
            The string to parse.

        Raises
        ------
        ValueError
            If the string cannot be parsed.
        """
        m = _INT_PATTERN.fullmatch(text.strip())
        if m is None:
            raise ValueError(f"Invalid int: {text!r}")
        sign, hex_digits, dec_digits = m.groups()
        negative = sign == "-"
        if hex_digits is not None:
            v = int(hex_digits, 16)
            if negative:
                if v > 2 ** 63:
                    raise ValueError(f"Out of range: {text!r}")
                return -v
            if v >= 2 ** 64:
                raise ValueError(f"Out of range: {text!r}")
            return v - 2 ** 64 if v > _INT64_MAX else v
        v = int(dec_digits)
        v = -v if negative else v
        if v < _INT64_MIN or v > _INT64_MAX:
            raise ValueError(f"Out of range: {text!r}")
        return v

    @staticmethod
    def parse_float(text: str) -> float:
        """
        (en) Parses a string like Dart's double.parse: surrounding whitespace is ignored,
        and "Infinity" / "NaN" are accepted but "inf", "nan", "_" and non-ASCII digits are not.

        (ja) Dart の double.parse と同様に文字列を解析します。前後の空白は無視し、
        "Infinity" と "NaN" は受け付けますが、"inf"、"nan"、"_"、ASCII以外の数字は受け付けません。

        Parameters
        ----------
        text: str
            The string to parse.

        Raises
        ------
        ValueError
            If the string cannot be parsed.
        """
        t = text.strip()
        if _FLOAT_PATTERN.fullmatch(t) is None:
            raise ValueError(f"Invalid float: {text!r}")
        return float(t)

    @staticmethod
    def to_int(value: Any) -> int:
        """
        (en) Converts a value for ``int_`` comparison, the same as int.parse(value.toString())
        in the Dart version. bool and float values are not converted.

        (ja) ``int_`` の比較のために値を変換します。Dart版の int.parse(value.toString()) と同じ結果です。
        bool と float の値は変換しません。

        Raises
        ------
        ValueError
            If the value cannot be converted.
        """
        if isinstance(value, bool) or isinstance(value, float):
            raise ValueError(f"Invalid int: {value!r}")
        return UtilValueParse.parse_int(str(value))

    @staticmethod
    def to_float(value: Any) -> float:
        """
        (en) Converts a value for ``floatStrict_`` / ``floatEpsilon12_`` comparison, the same as
        double.parse(value.toString()) in the Dart version. bool values are not converted.

        (ja) ``floatStrict_`` / ``floatEpsilon12_`` の比較のために値を変換します。
        Dart版の double.parse(value.toString()) と同じ結果です。bool の値は変換しません。

        Raises
        ------
        ValueError
            If the value cannot be converted.
        """
        if isinstance(value, bool):
            raise ValueError(f"Invalid float: {value!r}")
        if isinstance(value, (int, float)):
            return float(value)
        return UtilValueParse.parse_float(str(value))

    @staticmethod
    def to_str(value: Any) -> str:
        """
        (en) Converts a value to a string, the same as value.toString() in the Dart version
        (on the Dart VM), e.g. "true", "null", "NaN", "0.00001", "[a, 1.0]" and "{a: 1}".

        (ja) 値を文字列に変換します。Dart版（Dart VM）の value.toString() と同じ表記になります。
        例："true"、"null"、"NaN"、"0.00001"、"[a, 1.0]"、"{a: 1}"。

        Parameters
        ----------
        value: Any
            The conversion target.
        """
        if isinstance(value, str):
            return value
        if value is None:
            return "null"
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, float):
            s = repr(value)
            if "e" not in s and math.isfinite(value):
                return s
            # Dart は、絶対値が 1e-6 以上 1e21 未満なら指数を使わない。
            if not math.isfinite(value) or 1e-6 <= abs(value) < 1e21:
                return UtilCsv.plain_float(value)
            return s.replace("e-0", "e-")
        if isinstance(value, (list, tuple)):
            return f"[{', '.join(UtilValueParse.to_str(v) for v in value)}]"
        if isinstance(value, dict):
            return f"{{{', '.join(f'{UtilValueParse.to_str(k)}: {UtilValueParse.to_str(v)}' for k, v in value.items())}}}"
        return str(value)

    @staticmethod
    def parse_bool(text: str) -> bool:
        """
        (en) Parses "true" or "false" (case-insensitive), the same as the Dart version.

        (ja) Dart版と同様に "true" または "false"（大文字小文字を区別しない）を解析します。

        Raises
        ------
        ValueError
            If the string is neither "true" nor "false".
        """
        lower = text.lower()
        if lower == "true":
            return True
        if lower == "false":
            return False
        raise ValueError(f"Invalid bool: {text!r}")

    @staticmethod
    def parse_iso_datetime(text: str) -> datetime:
        """
        (en) Parses an ISO 8601 string for ``datetime_``, accepting exactly the same strings
        as the Dart version. Out-of-range components (e.g. month 13, February 30, hour 24)
        and formats the Dart version does not accept (e.g. week dates) are rejected.

        (ja) ``datetime_`` 用に ISO 8601 の文字列を解析します。Dart版と全く同じ文字列を受け付けます。
        範囲外の値（13月、2月30日、24時など）や、Dart版が受け付けない形式（週番号形式など）は拒否します。

        Parameters
        ----------
        text: str
            The string to parse.

        Raises
        ------
        ValueError
            If the string cannot be parsed.
        """
        m = _DATETIME_PATTERN.fullmatch(text)
        if m is None:
            raise ValueError(f"Invalid datetime: {text!r}")
        if (m.group(5) is not None and int(m.group(5)) > 23) \
                or (m.group(9) is not None and int(m.group(9)) > 23) \
                or (m.group(10) is not None and int(m.group(10)) > 59):
            raise ValueError(f"Invalid datetime: {text!r}")
        # Other out-of-range dates and times are rejected by fromisoformat.
        # Hour 24 is checked above because Python 3.14+ accepts it as 00:00 of the next day.
        return datetime.fromisoformat(text)

    @staticmethod
    def is_aware(value: datetime) -> bool:
        """
        (en) Returns True if the datetime is timezone-aware
        (corresponds to a UTC DateTime in the Dart version).

        (ja) datetime がタイムゾーン付きの場合に True を返します
        （Dart版の UTC の DateTime に相当します）。
        """
        return value.tzinfo is not None and value.utcoffset() is not None

    @staticmethod
    def check_offset(minutes: Optional[int]) -> None:
        """
        (en) Checks a naive_utc_offset_minutes argument.

        (ja) naive_utc_offset_minutes 引数を検査します。

        Parameters
        ----------
        minutes: Optional[int]
            None, or an offset from UTC in minutes (greater than -1440 and less than 1440).

        Raises
        ------
        ValueError
            If the value is out of range or not an int.
        """
        if minutes is None:
            return
        if isinstance(minutes, bool) or not isinstance(minutes, int) or not -1440 < minutes < 1440:
            raise ValueError(f"naive_utc_offset_minutes must be an int greater than -1440 and less than 1440: {minutes!r}")

    @staticmethod
    def to_aware(value: datetime, offset_minutes: int) -> datetime:
        """
        (en) Returns the datetime as an aware datetime. A naive datetime is interpreted as
        a local time at UTC + offset_minutes.

        (ja) datetime を aware な datetime として返します。naive な datetime は
        UTC + offset_minutes の時刻として解釈されます。
        """
        if UtilValueParse.is_aware(value):
            return value
        return value.replace(tzinfo=timezone(timedelta(minutes=offset_minutes)))

    @staticmethod
    def datetimes(f_value: Any, value: Any, naive_utc_offset_minutes: Optional[int]) -> Tuple[datetime, datetime]:
        """
        (en) Returns the field value and the compare value for ``datetime_`` comparison.
        If naive_utc_offset_minutes is not None, naive values are converted with that offset.
        Otherwise, ValueError is raised if exactly one of them is timezone-aware, so that mixing
        naive and aware datetimes is treated as a conversion failure, the same as the Dart version.

        (ja) ``datetime_`` の比較のために、フィールドの値と比較値を返します。
        naive_utc_offset_minutes が None でない場合、naive な値はそのオフセットで変換されます。
        それ以外の場合、一方だけがタイムゾーン付きなら ValueError を送出し、
        Dart版と同様に naive と aware の混在を変換失敗として扱います。

        Raises
        ------
        ValueError
            If the value cannot be parsed or the timezone awareness differs.
        """
        d = UtilValueParse.parse_iso_datetime(str(f_value))
        if not isinstance(value, datetime):
            value = UtilValueParse.parse_iso_datetime(str(value))
        if naive_utc_offset_minutes is not None:
            return (UtilValueParse.to_aware(d, naive_utc_offset_minutes),
                    UtilValueParse.to_aware(value, naive_utc_offset_minutes))
        if UtilValueParse.is_aware(d) != UtilValueParse.is_aware(value):
            raise ValueError("Naive and aware datetimes cannot be compared.")
        return d, value
