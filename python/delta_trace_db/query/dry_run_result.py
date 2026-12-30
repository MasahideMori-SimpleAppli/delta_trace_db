# coding: utf-8
from typing import Any, Dict, List, override

from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.query.query_execution_result import QueryExecutionResult


class DryRunResult(QueryExecutionResult):
    class_name = "DryRunResult"
    version = "1"

    def __init__(self, result: QueryExecutionResult, changes: List[Dict[str, Any]]):
        """
        (en) The result of a DryRunQuery. Nothing has been changed in the database.

        (ja) DryRunQuery の結果です。データベースは何も変わっていません。

        Parameters
        ----------
        result: QueryExecutionResult
            The result that the query would return if it were really executed.
        changes: List[Dict[str, Any]]
            One dict for each collection that would change: "collection", "added", "changed",
            "deleted" (numbers of items), "isCreated", "isRemoved" and "examples", a list of
            {"before": item or None, "after": item or None}.
        """
        super().__init__(is_success=result.is_success)
        self.result = result
        self.changes = changes

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "DryRunResult":
        return cls(QueryExecutionResult.from_dict(src["result"]), UtilNonFinite.decode_items(src["changes"]))

    @override
    def to_dict(self) -> Dict[str, Any]:
        return {"className": self.class_name, "version": self.version, "isSuccess": self.is_success,
                "result": self.result.to_dict(), "changes": UtilNonFinite.encode(self.changes)}

    @override
    def clone(self) -> "DryRunResult":
        return DryRunResult.from_dict(self.to_dict())
