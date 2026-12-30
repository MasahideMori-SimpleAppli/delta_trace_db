# coding: utf-8
from typing import Any, Dict, List, Optional, override

from file_state_manager.cloneable_file import CloneableFile
from simple_portable_numeric import EnumRoundingMode

from delta_trace_db.query.aggregate.enum_aggregate_type import EnumAggregateType
from delta_trace_db.query.nodes.enum_value_type import EnumValueType
from delta_trace_db.query.query_format_error import QueryFormatError


class Aggregation(CloneableFile):
    class_name = "Aggregation"
    version = "2"

    def __init__(self, type_: EnumAggregateType, field: Optional[str] = None,
                 v_type: EnumValueType = EnumValueType.floatStrict_, alias: Optional[str] = None,
                 scale: Optional[int] = None, rounding: Optional[EnumRoundingMode] = None,
                 fields: Optional[List[str]] = None):
        """
        (en) A definition of one aggregation in an aggregate query.

        (ja) aggregateクエリにおける、1つの集計の定義です。

        Parameters
        ----------
        type_: EnumAggregateType
            The aggregation type.
        field: Optional[str]
            The target field name. Nested fields can be specified with
            dot notation. This or ``fields`` is required except for ``count_``.
            For ``count_``, if specified, only items whose field value is not None are counted.
            None and missing values are always excluded from the calculation.
            Cannot be used together with ``fields``.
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
            "{type name}{fields joined with ``*``}" for ``fields`` (e.g. "sum_quantity*price"),
            or "``count_``" for ``count_`` without a field.
        scale: Optional[int]
            Used only for ``mean_`` with ``decimal_``, and required for it.
            The number of digits after the decimal point of the result (0 to 1000).
        rounding: Optional[EnumRoundingMode]
            Used only for ``mean_`` with ``decimal_``, and required for it.
            The rounding mode of the result.
        fields: Optional[List[str]]
            Used instead of ``field`` to aggregate the product of the values of these fields
            (e.g. ["quantity", "p.price"] for sales).
            The values of each item are converted with ``v_type`` and multiplied in order.
            If any of the values is None or missing, the item is excluded.
            For ``count_``, the number of items whose values are all not None.
            Must not be empty.
        """
        super().__init__()
        self.type = type_
        self.field = field
        self.fields = fields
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
        if self.fields is not None:
            return self.type.name + "*".join(self.fields)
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
            type_=QueryFormatError.parse_enum(EnumAggregateType, QueryFormatError.require(src, "type", "Aggregation"),
                                              "Aggregation.type"),
            field=QueryFormatError.value(src, "field", "a string", "Aggregation"),
            fields=QueryFormatError.value(src, "fields", "a list of strings", "Aggregation"),
            v_type=EnumValueType.floatStrict_ if src.get("vType") is None
            else QueryFormatError.parse_enum(EnumValueType, src["vType"], "vType"),
            alias=QueryFormatError.value(src, "alias", "a string", "Aggregation"),
            scale=QueryFormatError.value(src, "scale", "an integer", "Aggregation"),
            rounding=QueryFormatError.parse_enum(EnumRoundingMode, src["rounding"], "Aggregation.rounding") if src.get("rounding") is not None else None,
        )

    @override
    def to_dict(self) -> Dict[str, Any]:
        return {
            "className": self.class_name,
            "version": self.version,
            "type": self.type.name,
            "field": self.field,
            "fields": list(self.fields) if self.fields is not None else None,
            "vType": self.v_type.name,
            "alias": self.alias,
            "scale": self.scale,
            "rounding": self.rounding.name if self.rounding is not None else None,
        }

    @override
    def clone(self) -> "Aggregation":
        return Aggregation.from_dict(self.to_dict())
