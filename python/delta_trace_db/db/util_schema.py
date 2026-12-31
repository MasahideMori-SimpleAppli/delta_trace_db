# coding: utf-8
from typing import Any, Dict, List, Optional

_MAX_FIELDS = 200  # IDをキーにした辞書などで、結果が大きくなりすぎないための上限
_MAX_EXAMPLES = 5
_MAX_EXAMPLE_LENGTH = 40


class _Field:
    def __init__(self) -> None:
        self.count = 0
        self.types: Dict[str, int] = {}
        self.examples: List[Any] = []
        self.seen: set = set()
        self.is_all_values = True

    def add_example(self, value: Any, type_: str) -> None:
        if value != value:
            value = "NaN"  # NaN 同士を同じ値として扱う
            type_ = "nan"
        key = (type_, value)
        if key in self.seen:
            return
        if len(self.examples) == _MAX_EXAMPLES:
            self.is_all_values = False
            return
        self.seen.add(key)
        if type_ == "nan":
            value = float("nan")
        elif type_ == "string" and len(value) > _MAX_EXAMPLE_LENGTH:
            value = value[:_MAX_EXAMPLE_LENGTH] + "…"
            self.is_all_values = False
        self.examples.append(value)


class UtilSchema:
    """
    (en) Utilities for the getSchema query, used in internal DB processing.

    (ja) DBの内部処理で利用する、getSchemaクエリ用のユーティリティです。
    """

    @staticmethod
    def collect(name: str, items: List[Dict[str, Any]], limit: Optional[int], with_examples: bool) -> Dict[str, Any]:
        """
        (en) Returns the overview of a collection: the number of items, and the name, types
        and example values of each field. Nested fields are joined with ".".
        The inside of a list is not searched, but its scalar values are used as examples.

        (ja) コレクションの概要（件数と、各項目の名前、型、値の例）を返します。
        ネストした項目は "." で連結します。リストの内側は探索しませんが、中の値は例に使います。

        Parameters
        ----------
        name: str
            The collection name.
        items: List[Dict[str, Any]]
            The items.
        limit: Optional[int]
            The maximum number of items to scan. They are taken at even intervals. None scans all.
        with_examples: bool
            If false, the example values are not included.
        """
        if limit is not None and limit < 0:
            raise ValueError("limit must be 0 or greater.")
        n = len(items)
        k = n if limit is None else min(limit, n)
        fields: Dict[str, _Field] = {}
        is_truncated = False

        def scan(map_: Dict[str, Any], prefix: str) -> None:
            nonlocal is_truncated
            for key, value in map_.items():
                path = prefix + key
                f = fields.get(path)
                if f is None:
                    if len(fields) == _MAX_FIELDS:
                        is_truncated = True
                        continue
                    f = fields[path] = _Field()
                f.count += 1
                type_ = UtilSchema.type_name(value)
                f.types[type_] = f.types.get(type_, 0) + 1
                if type_ == "map":
                    scan(value, path + ".")
                elif with_examples and (f.is_all_values or len(f.examples) < _MAX_EXAMPLES) and value is not None:
                    if type_ == "list":
                        for e in value:
                            t = UtilSchema.type_name(e)
                            if t not in ("list", "map", "null"):
                                f.add_example(e, t)
                    else:
                        f.add_example(value, type_)

        for i in range(k):
            # 周期的に並ぶ値を見落とさないように、区間の中で位置をずらす。
            scan(items[i] if k == n else items[i * n // k + i * 7919 % (n // k)], "")
        rows = []
        for path, f in fields.items():
            row: Dict[str, Any] = {"name": path, "count": f.count, "types": f.types}
            if with_examples and f.examples:
                row["examples"] = f.examples
                row["isAllValues"] = f.is_all_values and k == n
            rows.append(row)
        return {"collection": name, "length": n, "scanned": k, "fields": rows, "isFieldsTruncated": is_truncated}

    @staticmethod
    def type_name(value: Any) -> str:
        """
        (en) Returns the name of the type, the same as in the Dart version.
        (ja) 型の名前を返します。Dart版と同じです。
        """
        if value is None:
            return "null"
        if isinstance(value, bool):
            return "bool"
        if isinstance(value, int):
            return "int"
        if isinstance(value, float):
            return "float"
        if isinstance(value, str):
            return "string"
        return "map" if isinstance(value, dict) else "list"
