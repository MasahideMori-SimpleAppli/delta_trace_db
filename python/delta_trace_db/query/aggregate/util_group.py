# coding: utf-8
from datetime import date, timedelta, timezone
from typing import Any, Dict, List

from delta_trace_db.db.util_copy import UtilCopy
from delta_trace_db.query.aggregate.aggregate_group_key import AggregateGroupKey
from delta_trace_db.query.aggregate.aggregation import Aggregation
from delta_trace_db.query.aggregate.enum_aggregate_group_unit import EnumAggregateGroupUnit
from delta_trace_db.query.aggregate.util_aggregate import UtilAggregate
from delta_trace_db.query.aggregate.util_join import _json_key
from delta_trace_db.query.util_field import UtilField
from delta_trace_db.query.util_value_parse import UtilValueParse


class UtilGroup:
    """
    (en) Utilities for grouping the items of aggregate queries.
    The results are identical to the Dart version.

    (ja) aggregateクエリのアイテムのグループ化用ユーティリティです。
    結果はDart版と同一になります。
    """

    @staticmethod
    def calculate(items: List[Dict[str, Any]], group_by: List[AggregateGroupKey],
                  aggregations: List[Aggregation]) -> List[Dict[str, Any]]:
        """
        (en) Groups the items and calculates the aggregations for each group.
        If group_by is empty, all items form one group, and the result is a list that
        contains the result of UtilAggregate.calculate only.
        Otherwise, the groups are in the order in which they first appear in items,
        and each result dict contains the group key values followed by the aggregation results.

        (ja) アイテムをグループ化し、グループごとに集計を計算します。
        group_by が空の場合は全アイテムが1つのグループになり、結果は
        UtilAggregate.calculate の結果だけを含むリストです。
        それ以外の場合、グループは items に最初に現れた順で並び、
        各結果の辞書はグループキーの値と、それに続く集計結果を含みます。

        Parameters
        ----------
        items: List[Dict[str, Any]]
            The target items.
        group_by: List[AggregateGroupKey]
            The group key definitions.
        aggregations: List[Aggregation]
            The aggregation definitions.

        Raises
        ------
        ValueError
            If a definition is invalid or a value cannot be converted.
        """
        output_keys = {a.output_key for a in aggregations}
        for g in group_by:
            UtilGroup._check(g)
            if g.output_key in output_keys:
                raise ValueError(f"Duplicate output key: {g.output_key}")
            output_keys.add(g.output_key)
        if not group_by:
            return [UtilAggregate.calculate(items, aggregations)]
        tzs = [timezone(timedelta(minutes=g.utc_offset_minutes if g.utc_offset_minutes is not None else 0))
               for g in group_by]
        keys: Dict[str, List[Any]] = {}
        groups: Dict[str, List[Dict[str, Any]]] = {}
        for item in items:
            values = [UtilGroup._key_value(item, g, tz) for g, tz in zip(group_by, tzs)]
            k = _json_key(values)
            keys.setdefault(k, values)
            groups.setdefault(k, []).append(item)
        r: List[Dict[str, Any]] = []
        for k, group_items in groups.items():
            m: Dict[str, Any] = {g.output_key: UtilCopy.jsonable_deep_copy(keys[k][i])
                                 for i, g in enumerate(group_by)}
            m.update(UtilAggregate.calculate(group_items, aggregations))
            r.append(m)
        return r

    @staticmethod
    def _check(g: AggregateGroupKey) -> None:
        """
        (en) Checks the parameters of a group key.

        (ja) グループキーのパラメータを検査します。

        Parameters
        ----------
        g: AggregateGroupKey
            The group key.

        Raises
        ------
        ValueError
            If a parameter is invalid.
        """
        offset = g.utc_offset_minutes
        if g.unit is None and offset is not None:
            raise ValueError(f"utcOffsetMinutes requires unit ({g.field}).")
        if offset is not None and not -1440 < offset < 1440:
            raise ValueError("utcOffsetMinutes must be greater than -1440 and less than 1440.")
        if g.week_start is not None:
            if g.unit != EnumAggregateGroupUnit.week:
                raise ValueError("weekStart can be used only with week.")
            if not 1 <= g.week_start <= 7:
                raise ValueError("weekStart must be 1-7.")
        if g.start_month is not None:
            if g.unit not in (EnumAggregateGroupUnit.quarter, EnumAggregateGroupUnit.year):
                raise ValueError("startMonth can be used only with quarter or year.")
            if not 1 <= g.start_month <= 12:
                raise ValueError("startMonth must be 1-12.")

    @staticmethod
    def _key_value(item: Dict[str, Any], g: AggregateGroupKey, tz: timezone) -> Any:
        """
        (en) Returns the key value of an item for a group key.

        (ja) グループキーに対するアイテムのキーの値を返します。

        Parameters
        ----------
        item: Dict[str, Any]
            The item.
        g: AggregateGroupKey
            The group key.
        tz: timezone
            The time zone in which the periods are divided (UTC + utc_offset_minutes of g).

        Raises
        ------
        ValueError
            If the value cannot be read as a date-time.
        """
        v = UtilField.get_nested_field_value(item, g.field)
        if g.unit is None or v is None:
            return v
        try:
            d = UtilValueParse.parse_iso_datetime(v) if isinstance(v, str) else None
        except ValueError:
            d = None
        if d is None:
            raise ValueError(f"Cannot read the value of field '{g.field}' as a date-time.")
        # 区切りに使うタイムゾーンでの日時にする。naive な値は、そのタイムゾーンでの日時そのもの。
        try:
            # astimezone は途中で UTC に直すため、結果が範囲内でも失敗することがある。差だけを足す。
            t = d.replace(tzinfo=None) + (tz.utcoffset(None) - d.utcoffset()) if UtilValueParse.is_aware(d) else d
            start_month = g.start_month if g.start_month is not None else 1
            i = (t.month - start_month + 12) % 12
            if g.unit == EnumAggregateGroupUnit.day:
                return UtilGroup._date(t.date())
            if g.unit == EnumAggregateGroupUnit.week:
                diff = (t.isoweekday() - (g.week_start if g.week_start is not None else 1) + 7) % 7
                return UtilGroup._date(t.date() - timedelta(days=diff))
            if g.unit == EnumAggregateGroupUnit.month:
                return UtilGroup._month(t.year, t.month)
            if g.unit == EnumAggregateGroupUnit.quarter:
                start = t.month - i % 3
                return f"{UtilGroup._month(t.year, start)}/{UtilGroup._month(t.year, start + 2)}"
            start = t.month - i
            return f"{UtilGroup._month(t.year, start)}/{UtilGroup._month(t.year, start + 11)}"
        except OverflowError:
            raise ValueError(f"Date-time out of range for field '{g.field}'.") from None

    @staticmethod
    def _date(d: date) -> str:
        """
        (en) Returns the date as "YYYY-MM-DD".

        (ja) 日付を "YYYY-MM-DD" の形式で返します。
        """
        return f"{UtilGroup._month(d.year, d.month)}-{d.day:02d}"

    @staticmethod
    def _month(year: int, month: int) -> str:
        """
        (en) Returns the month as "YYYY-MM". month may be out of 1-12, in which case
        the year is carried over (e.g. year 2026, month 13 is "2027-01").

        (ja) 月を "YYYY-MM" の形式で返します。month は1-12の範囲外でもよく、
        その場合は年に繰り上げ・繰り下げします（例：2026年13月は "2027-01"）。
        """
        y, m = divmod(year * 12 + month - 1, 12)
        return f"{y:04d}-{m + 1:02d}"
