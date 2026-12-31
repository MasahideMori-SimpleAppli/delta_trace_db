# coding: utf-8
from typing import Any, Dict, Union, override

from file_state_manager.cloneable_file import CloneableFile

from delta_trace_db.query.query import Query
from delta_trace_db.query.query_format_error import QueryFormatError
from delta_trace_db.query.transaction_query import TransactionQuery


class DryRunQuery(CloneableFile):
    class_name = "DryRunQuery"
    version = "1"

    def __init__(self, query: Union[Query, TransactionQuery], example_limit: int = 3):
        """
        (en) Executes a query without changing the database, to check what it would change.
        This is a separate class so that a server that does not support it rejects the
        query instead of really executing it.

        (ja) データベースを変えずにクエリを実行し、何が変わるかを確かめます。
        別のクラスにしているのは、対応していないサーバーが、本当に実行してしまわずに
        このクエリを拒否するようにするためです。

        Parameters
        ----------
        query: Union[Query, TransactionQuery]
            The query to check.
        example_limit: int
            The maximum number of changed items to return for each collection. If 0, only the
            numbers are returned. max_result_bytes of the query does not limit these items,
            so use a small value if the items are large.
        """
        super().__init__()
        if not isinstance(query, (Query, TransactionQuery)):
            raise ValueError("query must be a Query or a TransactionQuery.")
        self.query = query
        self.example_limit = example_limit

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "DryRunQuery":
        q = QueryFormatError.require(src, "query", "DryRunQuery")
        if not isinstance(q, dict):
            raise QueryFormatError("DryRunQuery.query", None, [],
                                   "DryRunQuery.query: must be a Query or a TransactionQuery.")
        limit = src.get("exampleLimit")
        if limit is not None and type(limit) is not int:
            raise QueryFormatError("DryRunQuery.exampleLimit", None, [],
                                   "DryRunQuery.exampleLimit: must be an integer.")
        c = TransactionQuery if q.get("className") == "TransactionQuery" else Query
        return cls(c.from_dict(q), example_limit=3 if limit is None else limit)

    @override
    def to_dict(self) -> Dict[str, Any]:
        return {"className": self.class_name, "version": self.version, "query": self.query.to_dict(),
                "exampleLimit": self.example_limit}

    @override
    def clone(self) -> "DryRunQuery":
        return DryRunQuery.from_dict(self.to_dict())
