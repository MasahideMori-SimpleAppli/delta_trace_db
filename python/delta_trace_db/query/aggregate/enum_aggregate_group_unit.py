# coding: utf-8
from enum import Enum


class EnumAggregateGroupUnit(Enum):
    """
    (en) The period used to group date-time values in an aggregate query.
    The label of each group is a string that sorts in time order.

    (ja) aggregateクエリで日時の値をグループ化する期間です。
    各グループのラベルは、時系列順に並ぶ文字列です。
    """
    day = "day"  # One day. The label is the date (e.g. "2026-10-05").
    week = "week"  # One week. The label is the first day of the week (e.g. "2026-10-05").
    month = "month"  # One month. The label is the month (e.g. "2026-10").
    quarter = "quarter"  # Three months. The label is the first and last months (e.g. "2026-04/2026-06").
    year = "year"  # One year. The label is the first and last months (e.g. "2026-04/2027-03").
