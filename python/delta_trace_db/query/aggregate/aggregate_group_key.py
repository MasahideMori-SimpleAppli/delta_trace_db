# coding: utf-8
from typing import Any, Dict, Optional, override

from file_state_manager.cloneable_file import CloneableFile

from delta_trace_db.query.aggregate.enum_aggregate_group_unit import EnumAggregateGroupUnit
from delta_trace_db.query.query_format_error import QueryFormatError


class AggregateGroupKey(CloneableFile):
    class_name = "AggregateGroupKey"
    version = "1"

    def __init__(self, field: str, unit: Optional[EnumAggregateGroupUnit] = None,
                 utc_offset_minutes: Optional[int] = None, week_start: Optional[int] = None,
                 start_month: Optional[int] = None, alias: Optional[str] = None):
        """
        (en) A definition of a key used to group items in an aggregate query.
        Items with the same value (or the same period if ``unit`` is set) are
        aggregated together, and each group becomes one result dict that contains
        the key value under ``output_key``.

        (ja) aggregateクエリでアイテムをグループ化するキーの定義です。
        同じ値（``unit`` を指定した場合は同じ期間）のアイテムがまとめて集計され、
        各グループは、キーの値を ``output_key`` に持つ1つの結果の辞書になります。

        Parameters
        ----------
        field: str
            The field whose value is used as the key.
            Nested fields and fields of joined items can be specified with dot notation.
            Items whose value is None or missing form a group whose key is None.
            Values are compared by their JSON representation, so 1 and "1" are different keys.
        unit: Optional[EnumAggregateGroupUnit]
            If set, the value is read as an ISO 8601 date-time string
            (the same format as ``EnumValueType.datetime_``) and the key is the label of
            the period that contains it. If the value cannot be read, the query fails.
        utc_offset_minutes: Optional[int]
            Used only with ``unit``. The offset from UTC in minutes of the time zone in
            which the periods are divided (e.g. 540 for UTC+09:00). Values without a time
            zone are read as times in this time zone. Must be greater than -1440 and
            less than 1440. If None, 0 (UTC) is used.
        week_start: Optional[int]
            Used only with ``EnumAggregateGroupUnit.week``. The first day of the week as an
            ISO 8601 weekday number (1 = Monday, ..., 7 = Sunday). If None, 1 (Monday) is used.
        start_month: Optional[int]
            Used only with ``EnumAggregateGroupUnit.quarter`` and ``EnumAggregateGroupUnit.year``.
            The month in which the year starts (1-12), e.g. 4 for a fiscal year that
            starts in April. If None, 1 is used.
        alias: Optional[str]
            The key of this value in the result dict. If None, ``field`` is used.
        """
        super().__init__()
        self.field = field
        self.unit = unit
        self.utc_offset_minutes = utc_offset_minutes
        self.week_start = week_start
        self.start_month = start_month
        self.alias = alias

    @property
    def output_key(self) -> str:
        """
        (en) The key of this value in the result dict.

        (ja) 結果の辞書における、この値のキーです。
        """
        return self.alias if self.alias is not None else self.field

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "AggregateGroupKey":
        """
        (en) Restore this object from the dictionary.

        (ja) このオブジェクトを辞書から復元します。

        Parameters
        ----------
        src: Dict[str, Any]
            A dictionary made with to_dict of this class.
        """
        return cls(
            field=QueryFormatError.value(src, "field", "a string", "AggregateGroupKey", True),
            unit=QueryFormatError.parse_enum(EnumAggregateGroupUnit, src["unit"], "AggregateGroupKey.unit") if src.get("unit") is not None else None,
            utc_offset_minutes=QueryFormatError.value(src, "utcOffsetMinutes", "an integer", "AggregateGroupKey"),
            week_start=QueryFormatError.value(src, "weekStart", "an integer", "AggregateGroupKey"),
            start_month=QueryFormatError.value(src, "startMonth", "an integer", "AggregateGroupKey"),
            alias=QueryFormatError.value(src, "alias", "a string", "AggregateGroupKey"),
        )

    @override
    def to_dict(self) -> Dict[str, Any]:
        return {
            "className": self.class_name,
            "version": self.version,
            "field": self.field,
            "unit": self.unit.name if self.unit is not None else None,
            "utcOffsetMinutes": self.utc_offset_minutes,
            "weekStart": self.week_start,
            "startMonth": self.start_month,
            "alias": self.alias,
        }

    @override
    def clone(self) -> "AggregateGroupKey":
        return AggregateGroupKey.from_dict(self.to_dict())
