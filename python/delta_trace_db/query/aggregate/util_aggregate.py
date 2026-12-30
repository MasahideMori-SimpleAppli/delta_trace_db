# coding: utf-8
import math
import re
from typing import Any, Callable, Dict, List, Optional

from simple_portable_numeric import PortableDecimal, PortableRational

from delta_trace_db.query.aggregate.aggregation import Aggregation
from delta_trace_db.query.aggregate.enum_aggregate_type import EnumAggregateType
from delta_trace_db.query.nodes.enum_value_type import EnumValueType
from delta_trace_db.query.util_field import UtilField
from delta_trace_db.query.util_portable_numeric import UtilPortableNumeric

# Plain number strings accepted by floatStrict_ aggregation.
# The same pattern is used in the Dart version so that both accept exactly the same strings.
_FLOAT_PATTERN = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")


class UtilAggregate:
    """
    (en) Utilities for calculating aggregate queries.
    The results are identical to the Dart version.

    (ja) aggregateクエリの計算用ユーティリティです。
    計算結果はDart版と同一になります。
    """

    @staticmethod
    def calculate(items: List[Dict[str, Any]], aggregations: List[Aggregation]) -> Dict[str, Any]:
        """
        (en) Calculates all aggregations for the items.

        (ja) 対象のアイテムについて、すべての集計を計算します。

        Parameters
        ----------
        items: List[Dict[str, Any]]
            The target items.
        aggregations: List[Aggregation]
            The aggregation definitions.

        Returns
        -------
        Dict[str, Any]
            A dict whose keys are Aggregation.output_key.

        Raises
        ------
        ValueError
            If a definition is invalid or a value cannot be converted.
        """
        r: Dict[str, Any] = {}
        for a in aggregations:
            key = a.output_key
            if key in r:
                raise ValueError(f"Duplicate aggregation key: {key}")
            r[key] = UtilAggregate._calculate_one(items, a)
        return r

    @staticmethod
    def _calculate_one(items: List[Dict[str, Any]], a: Aggregation) -> Any:
        if a.field is not None and a.fields is not None:
            raise ValueError("Specify either field or fields, not both.")
        if a.fields is not None and len(a.fields) == 0:
            raise ValueError("fields must not be empty.")
        paths = a.fields if a.fields is not None else ([a.field] if a.field is not None else None)
        if a.type == EnumAggregateType.count_:
            if paths is None:
                return len(items)
            return sum(1 for e in items
                       if all(UtilField.get_nested_field_value(e, p) is not None for p in paths))
        if paths is None:
            raise ValueError(f"{a.type.name} requires a field.")
        if a.v_type == EnumValueType.floatStrict_:
            return UtilAggregate._calculate_float(
                UtilAggregate._values(items, a, paths, UtilAggregate._to_float), a.type)
        if a.v_type in (EnumValueType.decimal_, EnumValueType.rational_):
            return UtilAggregate._calculate_exact(
                UtilAggregate._values(items, a, paths, lambda v: UtilPortableNumeric.convert(v, a.v_type)), a)
        raise ValueError(f"{a.type.name} does not support vType {a.v_type.name}.")

    @staticmethod
    def _values(items: List[Dict[str, Any]], a: Aggregation, paths: List[str],
                convert: Callable[[Any], Any]) -> List[Any]:
        """
        (en) Converts the values of paths of each item and returns their products.
        Items with a None value in any of paths are skipped.

        (ja) 各アイテムの paths の値を変換し、その積を返します。
        paths のいずれかの値が None のアイテムは除外します。

        Parameters
        ----------
        items: List[Dict[str, Any]]
            The target items.
        a: Aggregation
            The aggregation.
        paths: List[str]
            The field paths. One path for field.
        convert: Callable[[Any], Any]
            Converts a value.

        Raises
        ------
        ValueError
            If a value cannot be converted.
        """
        def convert_one(path: str, value: Any) -> Any:
            try:
                return convert(value)
            except (ValueError, TypeError, ZeroDivisionError, OverflowError):
                raise ValueError(f"Cannot convert the value of field '{path}' to {a.v_type.name}.")

        r = []
        # field の場合は、要素ごとにリストを作らずに処理する。
        if len(paths) == 1:
            p = paths[0]
            for item in items:
                v = UtilField.get_nested_field_value(item, p)
                if v is not None:
                    r.append(convert_one(p, v))
            return r
        for item in items:
            raw = [UtilField.get_nested_field_value(item, p) for p in paths]
            if any(v is None for v in raw):
                continue
            product = None
            for p, v in zip(paths, raw):
                c = convert_one(p, v)
                product = c if product is None else product * c
            r.append(product)
        return r

    @staticmethod
    def _to_float(v: Any) -> float:
        if isinstance(v, bool):
            raise ValueError()
        if isinstance(v, (int, float)):
            d = float(v)
        elif isinstance(v, str) and _FLOAT_PATTERN.fullmatch(v) is not None:
            d = float(v)
        else:
            raise ValueError()
        if not math.isfinite(d):
            raise ValueError()
        return d

    @staticmethod
    def _calculate_float(values: List[float], t: EnumAggregateType) -> Optional[float]:
        if t in (EnumAggregateType.sum_, EnumAggregateType.mean_):
            # Simple left-to-right addition, the same as the Dart version.
            # The built-in sum() is not used because it uses compensated summation (Python 3.12+).
            total = 0.0
            for v in values:
                total += v
            if t == EnumAggregateType.sum_:
                return total
            return None if len(values) == 0 else total / len(values)
        if len(values) == 0:
            return None
        r = values[0]
        for v in values:
            if (v < r) if t == EnumAggregateType.min_ else (v > r):
                r = v
        return r

    @staticmethod
    def _calculate_exact(values: List[Any], a: Aggregation) -> Optional[str]:
        is_decimal = a.v_type == EnumValueType.decimal_
        if a.type in (EnumAggregateType.sum_, EnumAggregateType.mean_):
            if a.type == EnumAggregateType.mean_ and is_decimal:
                if a.scale is None or a.rounding is None:
                    raise ValueError("mean_ with decimal_ requires scale and rounding.")
                if not 0 <= a.scale <= 1000:
                    raise ValueError("scale must be from 0 to 1000.")
            total = PortableDecimal(0) if is_decimal else PortableRational(0)
            for v in values:
                total = total + v
            if a.type == EnumAggregateType.sum_:
                return total.to_string()
            if len(values) == 0:
                return None
            if is_decimal:
                return total.divide(PortableDecimal(len(values)), a.scale, a.rounding).to_string()
            return (total / PortableRational(len(values))).to_string()
        if len(values) == 0:
            return None
        r = values[0]
        for v in values:
            c = v.compare_to(r)
            if (c < 0) if a.type == EnumAggregateType.min_ else (c > 0):
                r = v
        return r.to_string()
