# coding: utf-8
from typing import List, Dict, Any, Callable, Optional, override

from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.query.enum_query_type import EnumQueryType
from delta_trace_db.query.query_execution_result import QueryExecutionResult

class QueryResult(QueryExecutionResult):
    class_name: str = "QueryResult"
    version: str = "7"

    def __init__(
        self,
        is_success: bool,
        target: str,
        type_: EnumQueryType,
        result: List[Dict[str, Any]],
        db_length: int,
        update_count: int,
        hit_count: int,
        error_message: Optional[str] = None,
        warnings: Optional[List[Dict[str, Any]]] = None,
        is_truncated: bool = False,
        next_offset: Optional[int] = None,
        scores: Optional[List[float]] = None,
    ):
        """
        (en) This class stores the query results and additional information from
        the database.

        (ja) DBへのクエリ結果や付加情報を格納したクラスです。

        Parameters
        ----------
        is_success: bool
            A flag indicating whether the operation was successful.
            This also changes depending on the value of the optional argument
            mustAffectAtLeastOne when creating a query.
            When mustAffectAtLeastOne is true,
            if the number of operation targets is 0,
            it will be treated as an error and the value will be false.
            When false, the value will be true even if the number of updates is 0.
            In other cases, if an exception occurs internally,
            it will be treated as an error.
        target: str
            The query target collection name in DB.
            This was introduced in version 5 of this class.
            If the server is running an earlier version,
            an empty string is substituted.
        type_: EnumQueryType
            The query type for this result.
            The query type at the time of submission is entered as is.
        result: List[Dict[str, Any]]
            The operation result data.
            Always a list of serialized Dict objects (JSON).
            Its meaning depends on [type]:

            - For "search": The list contains matched objects.

            - For "add": The list contains the added objects with serial keys.

            - For "update": The list contains updated objects.

            - For "delete": The list contains deleted objects.

            - For "mask": The list contains masked objects.

            - For "getKeys": The list contains one dict, {"keys": [field names]}.

            - For "getSchema": The list contains one dict for each collection.
              See QueryBuilder.get_schema.

            - For "patch" and "patchOne": The list contains updated objects.

            - For "upsert": The list contains overwritten and added objects.

            - For "searchText": The list contains matched objects, the closest one first.

            Note: For add/update/delete/mask/patch/upsert, the list is only populated if the
            query option [return_data] is set to true.

        db_length: int
            DB side item length.
            This is The total number of items in the collection.
        update_count: int
            The total number of items add, updated or deleted.
            For clearAdd and clearAddCsv, this is the number of cleared items
            plus the number of added items.
            When issuing a removeCollection query,
            if the target collection already exists, the result will be 1.
            if a non-existent collection is specified the result will be 0.
            When issuing a copyCollection query, the result will be 1 if copied.
            For upsert, this is the number of overwritten and added items.
        hit_count: int
            The total number of items searched.
            For upsert, this is the number of overwritten items.
        error_message: Optional[str]
            A message that is added only if an error occurs.
        warnings: Optional[List[Dict[str, Any]]]
            The probable mistakes in the query, or None if there is none.
            Only added if with_warnings of the query is true, except for "resultTooLarge".
        is_truncated: bool
            If true, some items were left out because of max_result_bytes of the query.
        next_offset: Optional[int]
            The offset to get the items that follow, or None if there is none.
            Only added if max_result_bytes of a search, getAll or searchText query is set.
        scores: Optional[List[float]]
            How close each item of result is, only for searchText. 1.0 if everything was found.
        """
        super().__init__(is_success=is_success)
        self.target: str = target
        self.type: EnumQueryType = type_
        self.result: List[Dict[str, Any]] = result
        self.db_length: int = db_length
        self.update_count: int = update_count
        self.hit_count: int = hit_count
        self.error_message: Optional[str] = error_message
        self.warnings: Optional[List[Dict[str, Any]]] = warnings
        self.is_truncated: bool = is_truncated
        self.next_offset: Optional[int] = next_offset
        self.scores: Optional[List[float]] = scores

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "QueryResult":
        return cls(
            is_success=src["isSuccess"],
            target=src.get("target", ""),
            type_=EnumQueryType[src["type"]],
            result=UtilNonFinite.decode_items(list(src["result"])),
            db_length=src["dbLength"],
            update_count=src["updateCount"],
            hit_count=src["hitCount"],
            error_message=src.get("errorMessage"),
            warnings=src.get("warnings"),
            is_truncated=src.get("isTruncated") is True,
            next_offset=src.get("nextOffset"),
            scores=[float(i) for i in src["scores"]] if src.get("scores") is not None else None,
        )

    def convert(self, from_dict: Callable) -> List:
        """
        (en) The search results will be retrieved as an array of
        the specified class.

        (ja) 検索結果を指定クラスの配列で取得します。

        Parameters
        ----------
        from_dict: Callable
            Passes a function to restore an object from a dictionary.
            If the target is a CloneableFile, this is equivalent to the from_dict method.
        """
        return [from_dict(i) for i in self.result]

    @override
    def clone(self) -> "QueryResult":
        return self.from_dict(self.to_dict())

    @override
    def to_dict(self) -> Dict[str, Any]:
        return {
            "className": self.class_name,
            "version": self.version,
            "isSuccess": self.is_success,
            "target": self.target,
            "type": self.type.name,
            "result": UtilNonFinite.encode(self.result),
            "dbLength": self.db_length,
            "updateCount": self.update_count,
            "hitCount": self.hit_count,
            "errorMessage": self.error_message,
            "warnings": UtilNonFinite.encode(self.warnings),
            "isTruncated": self.is_truncated,
            "nextOffset": self.next_offset,
            "scores": list(self.scores) if self.scores is not None else None,
        }

    def to_short_dict(self) -> Dict[str, Any]:
        """
        (en) Returns only the parts that have a meaning, e.g. to show the result to an AI
        whose context is small. It cannot be restored with from_dict.

        (ja) 意味のある部分だけを返します。読める量が少ないAIに結果を渡す場合などに使えます。
        from_dict では復元できません。
        """
        d: Dict[str, Any] = {"isSuccess": self.is_success, "hitCount": self.hit_count}
        if self.update_count:
            d["updateCount"] = self.update_count
        if self.result:
            d["result"] = UtilNonFinite.encode(self.result)
        if self.scores:
            d["scores"] = list(self.scores)
        if self.error_message is not None:
            d["errorMessage"] = self.error_message
        if self.warnings:
            d["warnings"] = [w["message"] for w in self.warnings]
        if self.is_truncated:
            d["isTruncated"] = True
        if self.next_offset is not None:
            d["nextOffset"] = self.next_offset
        return d
