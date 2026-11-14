# coding: utf-8
from typing import Any, Dict, Optional, override

from file_state_manager.cloneable_file import CloneableFile
from simple_portable_numeric import EnumRoundingMode

from delta_trace_db.query.aggregate.enum_aggregate_type import EnumAggregateType
from delta_trace_db.query.nodes.enum_value_type import EnumValueType


class Aggregation(CloneableFile):
    class_name = "Aggregation"
    version = "1"

    def __init__(self, type_: EnumAggregateType, field: Optional[str] = None,
                 v_type: EnumValueType = EnumValueType.floatStrict_, alias: Optional[str] = None,
                 scale: Optional[int] = None, rounding: Optional[EnumRoundingMode] = None):
        """
        (en) A definition of one aggregation in an aggregate query.

        (ja) aggregateクエリにおける、1つの集計の定義です。

        Parameters
        ----------
        type_: EnumAggregateType
            The aggregation type.
        field: Optional[str]
            The target field name. Nested fields can be specified with
            dot notation. Required except for ``count_``. For ``count_``, if specified,
            only items whose field value is not None are counted.
            None and missing values are always excluded from the calculation.
        v_type: EnumValueType
            The calculation type for ``sum_``, ``min_``, ``max_`` and ``mean_``.
            Only ``EnumValueType.floatStrict_``, ``EnumValueType.decimal_`` and
            ``EnumValueType.rational_`` are supported. Ignored by ``count_``.

            - ``floatStrict_``: Calculated with float. Numbers and plain number
              strings are converted. The result is a float.
            - ``decimal_``: Calculated exactly. Only str and PortableDecimal are
              converted. The result is a str.
            - ``rational_``: Calculated exactly. Only str, PortableDecimal and
              PortableRational are converted. The result is a str.

            If a value cannot be converted, the query fails.
        alias: Optional[str]
            The key of this result in the result dict.
            If None, "{type name}{field}" is used (e.g. "sum_price"),
            or "``count_``" for ``count_`` without a field.
        scale: Optional[int]
            Used only for ``mean_`` with ``decimal_``, and required for it.
            The number of digits after the decimal point of the result.
        rounding: Optional[EnumRoundingMode]
            Used only for ``mean_`` with ``decimal_``, and required for it.
            The rounding mode of the result.
        """
        super().__init__()
        self.type = type_
        self.field = field
        self.v_type = v_type
        self.alias = alias
        self.scale = scale
        self.rounding = rounding

    @property
    def output_key(self) -> str:
        """
        (en) The key of this result in the result dict.

        (ja) 結果の辞書における、この集計結果のキーです。
        """
        if self.alias is not None:
            return self.alias
        return self.type.name + (self.field if self.field is not None else "")

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "Aggregation":
        """
        (en) Restore this object from the dictionary.

        (ja) このオブジェクトを辞書から復元します。

        Parameters
        ----------
        src: Dict[str, Any]
            A dictionary made with to_dict of this class.
        """
        return cls(
            type_=EnumAggregateType[src["type"]],
            field=src.get("field"),
            v_type=EnumValueType[src["vType"]],
            alias=src.get("alias"),
            scale=src.get("scale"),
            rounding=EnumRoundingMode[src["rounding"]] if src.get("rounding") is not None else None,
        )

    @override
    def to_dict(self) -> Dict[str, Any]:
        return {
            "className": self.class_name,
            "version": self.version,
            "type": self.type.name,
            "field": self.field,
            "vType": self.v_type.name,
            "alias": self.alias,
            "scale": self.scale,
            "rounding": self.rounding.name if self.rounding is not None else None,
        }

    @override
    def clone(self) -> "Aggregation":
        return Aggregation.from_dict(self.to_dict())
