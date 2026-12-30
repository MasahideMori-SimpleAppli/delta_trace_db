# coding: utf-8
from enum import Enum


class EnumAggregateType(Enum):
    """
    (en) The type of aggregation used in an aggregate query.

    (ja) aggregateクエリで使用する集計の種類です。
    """
    count_ = "count_"  # Number of items, or of non-null field values if a field is specified.
    sum_ = "sum_"  # Sum of the field values.
    min_ = "min_"  # Minimum of the field values.
    max_ = "max_"  # Maximum of the field values.
    mean_ = "mean_"  # Arithmetic mean of the field values.
