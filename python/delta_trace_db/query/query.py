# coding: utf-8
from typing import Any, Dict, List, Optional, override
from file_state_manager.cloneable_file import CloneableFile
from delta_trace_db.query.enum_query_type import EnumQueryType
from delta_trace_db.query.field_update import FieldUpdate
from delta_trace_db.query.nodes.query_node import QueryNode
from delta_trace_db.query.sort.abstract_sort import AbstractSort
from delta_trace_db.query.cause.cause import Cause
from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.query.query_format_error import QueryFormatError
from delta_trace_db.query.merge_query_params import MergeQueryParams
from delta_trace_db.query.aggregate.aggregation import Aggregation
from delta_trace_db.query.aggregate.aggregate_join import AggregateJoin
from delta_trace_db.query.aggregate.aggregate_group_key import AggregateGroupKey

# JSONのクエリの、項目の種類。None は省略と同じ。
_KINDS = {
    "target": "a string", "mergeQueryParams": "a map", "queryNode": "a map", "sortObj": "a map", "cause": "a map",
    "addData": "a list of maps", "csvText": "a string", "overrideData": "a map", "template": "a map",
    "offset": "an integer", "startAfter": "a map", "endBefore": "a map", "renameBefore": "a string",
    "renameAfter": "a string", "limit": "an integer", "returnData": "true or false",
    "mustAffectAtLeastOne": "true or false", "serialKey": "a string", "resetSerial": "true or false",
    "aggregations": "a list of maps", "joins": "a list of maps", "groupBy": "a list of maps", "copyTo": "a string",
    "maskFields": "a list of strings", "addMissingFields": "true or false", "skipDuplicateKeys": "a list of strings",
    "resultFields": "a list of strings", "maxResultBytes": "an integer", "updates": "a list of maps",
    "matchKeys": "a list of strings", "text": "a string", "textFields": "a list of strings",
}
# 要素の種類は、その項目を使うクエリでだけ調べる。他のクエリでは無視される。
_ITEM_CHECKS = {
    "addData": (EnumQueryType.add, EnumQueryType.clearAdd, EnumQueryType.upsert),
    "maskFields": (EnumQueryType.mask,),
    "skipDuplicateKeys": (EnumQueryType.add, EnumQueryType.addCsv),
}


class Query(CloneableFile):
    className: str = "Query"
    version: str = "12"

    def __init__(self, target: str, type_: EnumQueryType, add_data: Optional[List[Dict[str, Any]]] = None,
                 override_data: Optional[Dict[str, Any]] = None, template: Optional[Dict[str, Any]] = None,
                 query_node: Optional[QueryNode] = None, sort_obj: Optional[AbstractSort] = None,
                 offset: Optional[int] = None, start_after: Optional[Dict[str, Any]] = None,
                 end_before: Optional[Dict[str, Any]] = None, rename_before: Optional[str] = None,
                 rename_after: Optional[str] = None, limit: Optional[int] = None, return_data: bool = False,
                 must_affect_at_least_one: bool = True, serial_key: Optional[str] = None, reset_serial: bool = False,
                 merge_query_params: Optional[MergeQueryParams] = None,
                 aggregations: Optional[List[Aggregation]] = None, cause: Optional[Cause] = None,
                 csv_text: Optional[str] = None, joins: Optional[List[AggregateJoin]] = None,
                 group_by: Optional[List[AggregateGroupKey]] = None, copy_to: Optional[str] = None,
                 mask_fields: Optional[List[str]] = None, mask_value: Any = None,
                 add_missing_fields: bool = True, skip_duplicate_keys: Optional[List[str]] = None,
                 with_warnings: bool = False, result_fields: Optional[List[str]] = None,
                 max_result_bytes: Optional[int] = None, updates: Optional[List[FieldUpdate]] = None,
                 match_keys: Optional[List[str]] = None, text: Optional[str] = None,
                 text_fields: Optional[List[str]] = None):
        """
        (en) This is a query class for DB operations. It is usually built using
        QueryBuilder or RawQueryBuilder.
        This class allows you to set the operation target and operation type,
        as well as specify paging and
        Track operations by Cause. If you output this class directly to a log on
        the server side, the log will be a complete history of DB operations.

        (ja) DB操作用のクエリクラスです。通常はQueryBuilderまたはRawQueryBuilderを使用して構築されます。
        このクラスは、操作対象の設定、操作の種類の設定の他、ページングの指定や
        Causeによる操作追跡機能を持っています。このクラスをサーバー側でそのままログに出力すると、
        そのログは完全なDB操作の履歴になります。

        Parameters
        ----------
        target: str
            The collection name in DB.
        type_: EnumQueryType
            The query type.
        add_data: Optional[List[Dict[str, Any]]]
            Use add type only.
            Data specified when performing an add operation.
            Typically, this is assigned the list that results from calling toDict on
            a subclass of ClonableFile.
        override_data: Optional[Dict[str, Any]]
            Use update or updateOne type only.
            This is not a serialized version of the full class,
            but a dictionary containing only the parameters you want to update.
        template: Optional[Dict[str, Any]]
            Use conformToTemplate type only.
            Specify this when changing the structure of the DB class.
            Fields that do not exist in the existing structure but exist in the
            template will be added with the template value as the initial value.
            Fields that do not exist in the template will be deleted.
        query_node: Optional[QueryNode]
            This is the node object used for the search.
            You can build queries by combining the various nodes.
        sort_obj: Optional[AbstractSort]
            An object for sorting the return values.
            SingleSort or MultiSort can be used.
            If you set returnData to true, the return values of an update or delete
            query will be sorted by this object.
        offset: Optional[int]
            Used only with search or getAll types.
            An offset for paging support in the front end.
            This is only valid when sorting is specified, and allows you to specify
            that the results returned will be from a specific index after sorting.
        start_after: Optional[Dict[str, Any]]
            Used only with search or getAll types.
            If you pass in a serialized version of a search result
            object, the search will return results from objects after that object,
            and if an offset is specified, it will be ignored.
            This does not work if there are multiple identical objects because it
            compares the object values, and is slightly slower than specifying an
            offset, but it works fine even if new objects are added during the search.
            If that object was updated or deleted, the position is determined by its
            values of the sort fields, and other objects with the same values can be
            skipped. To avoid this, add a field without duplicates, such as an ID, to
            the end of sort_obj.
        end_before: Optional[Dict[str, Any]]
            Used only with search or getAll types.
            If you pass in a serialized version of a search result
            object, the search will return results from the object before that one,
            but it is ignored if offset or startAfter is specified.
            This does not work if there are multiple identical objects because it
            compares the object values, and is slightly slower than specifying an
            offset, but it works fine even if new objects are added during the search.
            If that object was updated or deleted, the same applies as for start_after.
        rename_before: Optional[str]
            Use rename type only.
            The old variable name when querying for a rename.
        rename_after: Optional[str]
            Use rename type only.
            The new name of the variable when querying for a rename.
        limit: Optional[int]
            Used only with search or getAll types.
            The maximum number of search results will be limited to this value.
            If specified together with offset or startAfter,
            limit number of objects after the specified object will be returned.
            If specified together with endBefore,
            limit number of objects before the specified object will be returned.
        return_data: bool
            If true, return the changed objs.
            Not valid for clear, clearAdd, conformToTemplate and merge.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        serial_key: Optional[str]
            If not null, the add query will assign a unique serial
            number (integer value) to the specified key.
            This value is unique per collection.
            Note that only variables directly under the class can be specified as
            keys, not nested fields.
        reset_serial: bool
            If true, resets the managed serial number to 0 on
            a clear, clearAdd or clearAddCsv query.
            It is not reset if the query fails because 0 objects are affected
            (see must_affect_at_least_one).
        merge_query_params: Optional[MergeQueryParams]
            Dedicated parameters when issuing a merge query.
        aggregations: Optional[List[Aggregation]]
            Use aggregate type only. The aggregation definitions.
        cause: Optional[Cause]
            You can add further parameters such as why this query was
            made and who made it.
            This is useful if you have high security requirements or want to run the
            program autonomously using artificial intelligence.
            By saving the entire query including this as a log,
            the DB history is recorded.
        csv_text: Optional[str]
            Use addCsv or clearAddCsv type only.
            The CSV text to add. The first record is the header, and each following
            record becomes an item of {column name: cell text}.
            All values are added as strings. See UtilCsv for the format.
        joins: Optional[List[AggregateJoin]]
            Use aggregate type only. The items of other collections
            joined to each item before the query node is evaluated.
        group_by: Optional[List[AggregateGroupKey]]
            Use aggregate type only. The keys used to group the items.
            If set, the result contains one dict per group, which can be sorted with sort_obj.
        copy_to: Optional[str]
            Use copyCollection type only.
            The name of the new collection. It must not exist yet.
        mask_fields: Optional[List[str]]
            Use mask type only. The fields to mask.
            Nested fields can be specified with "." (e.g. address.city).
        mask_value: Any
            Use mask type only. The value written to the masked fields.
        add_missing_fields: bool
            Use mask type only. If true, the masked fields are also added to the
            items that do not have them, so that their absence is hidden.
        skip_duplicate_keys: Optional[List[str]]
            Use add and addCsv types only. If set, items whose values of all these keys are equal to
            those of an existing item (or of an earlier item to add) are not added. An item in which a
            key is missing or None is always added. Nested fields can be specified with "." (e.g.
            address.city). The serial key cannot be specified. This does not guarantee uniqueness,
            because other queries can still create duplicates. If permissions are used, the search or
            searchOne permission on the target is also required.
        with_warnings: bool
            If true, probable mistakes in the query, such as a field name that no item has,
            are returned in QueryResult.warnings. Field names are checked only if the
            user has a permission to read them.
            The query is executed even if there are warnings. Use DryRunQuery to check it first.
            Unknown keys are reported only for a single query passed to execute_query_object as a
            dict, and only for the keys directly in the query.
        result_fields: Optional[List[str]]
            If set, only these fields of the items are returned. Nested fields can be specified
            with "." (e.g. address.city). A field that an item does not have is left out.
            Not valid for aggregate, getKeys and getSchema.
            This does not replace permissions, because the sender of the query chooses the fields.
            Include the fields of sort_obj if you use a returned item as start_after or end_before.
        max_result_bytes: Optional[int]
            If set, QueryResult.result ends before the item with which it would exceed this size
            (as JSON without spaces, in UTF-8), and QueryResult.is_truncated becomes true.
            Floats are counted as the Dart version writes them (e.g. 1e-7, not 1e-07).
            The other parts of QueryResult are not counted. Not valid for getKeys.
            Items left out of the result of a delete query cannot be obtained later.
        updates: Optional[List[FieldUpdate]]
            Use patch and patchOne types only. The changes of the fields, applied in order.
        match_keys: Optional[List[str]]
            Use upsert type only. An existing item whose values of all these keys are equal to those of
            an item in add_data is overwritten. Nested fields can be specified with ".".
        text: Optional[str]
            Use searchText type only. The words to look for.
            Words with the same meaning can be joined with "|", such as "undo|cancel".
        text_fields: Optional[List[str]]
            Use searchText type only. The fields to look in. If None, all fields are used.
            Nested fields can be specified with ".".

        Raises
        ------
        ValueError
            Throws on ValueError if add_data is not a list of dicts, override_data or template is not a dict,
            target, rename_before or rename_after is not a string,
            skip_duplicate_keys or result_fields is not a list of strings, result_fields is empty,
            max_result_bytes is not an int or is negative, updates is not a list of FieldUpdates,
            match_keys or text_fields is not a list of strings or is empty, or text is not a string.
        """
        super().__init__()
        # 型の違う値がDBに書き込まれないよう、ここで例外にする。
        if not isinstance(target, str):
            raise ValueError("target must be a str.")
        if add_data is not None and not (isinstance(add_data, list) and all(isinstance(i, dict) for i in add_data)):
            raise ValueError("add_data must be a list of dicts.")
        for name, value, type_class in (("override_data", override_data, dict), ("template", template, dict),
                                        ("rename_before", rename_before, str), ("rename_after", rename_after, str)):
            if value is not None and not isinstance(value, type_class):
                raise ValueError(f"{name} must be a {type_class.__name__}.")
        if skip_duplicate_keys is not None and not (
                isinstance(skip_duplicate_keys, list) and all(isinstance(i, str) for i in skip_duplicate_keys)):
            raise ValueError("skip_duplicate_keys must be a list of strs.")
        if result_fields is not None and not (
                isinstance(result_fields, list) and result_fields and all(isinstance(i, str) for i in result_fields)):
            raise ValueError("result_fields must be a list of strs that is not empty.")
        if max_result_bytes is not None and (type(max_result_bytes) is not int or max_result_bytes < 0):
            raise ValueError("max_result_bytes must be an int of 0 or greater.")
        if updates is not None and not (
                isinstance(updates, list) and updates and all(isinstance(i, FieldUpdate) for i in updates)):
            raise ValueError("updates must be a list of FieldUpdates that is not empty.")
        for name, value in (("match_keys", match_keys), ("text_fields", text_fields)):
            if value is not None and not (
                    isinstance(value, list) and value and all(isinstance(i, str) for i in value)):
                raise ValueError(f"{name} must be a list of strs that is not empty.")
        if text is not None and not isinstance(text, str):
            raise ValueError("text must be a str.")
        self.target = target
        self.type = type_
        self.add_data = add_data
        self.override_data = override_data
        self.template = template
        self.query_node = query_node
        self.sort_obj = sort_obj
        self.offset = offset
        self.start_after = start_after
        self.end_before = end_before
        self.rename_before = rename_before
        self.rename_after = rename_after
        self.limit = limit
        self.return_data = return_data
        self.must_affect_at_least_one = must_affect_at_least_one
        self.serial_key = serial_key
        self.reset_serial = reset_serial
        self.merge_query_params = merge_query_params
        self.aggregations = aggregations
        self.cause = cause
        self.csv_text = csv_text
        self.joins = joins
        self.group_by = group_by
        self.copy_to = copy_to
        self.mask_fields = mask_fields
        self.mask_value = mask_value
        self.add_missing_fields = add_missing_fields
        self.skip_duplicate_keys = skip_duplicate_keys
        self.with_warnings = with_warnings
        self.result_fields = result_fields
        self.max_result_bytes = max_result_bytes
        self.updates = updates
        self.match_keys = match_keys
        self.text = text
        self.text_fields = text_fields

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "Query":
        type_ = QueryFormatError.parse_enum(EnumQueryType, QueryFormatError.require(src, "type", "Query"), "Query.type")
        target = QueryFormatError.require(src, "target", "Query")
        for key, kind in _KINDS.items():
            value = src.get(key)
            if value is not None or key == "target":
                if isinstance(value, list) and type_ not in _ITEM_CHECKS.get(key, (type_,)):
                    src = {**src, key: None}
                else:
                    QueryFormatError.check_kind(value, kind, f"Query.{key}")
        mqp = None
        if "mergeQueryParams" in src and src["mergeQueryParams"] is not None:
            mqp = MergeQueryParams.from_dict(src["mergeQueryParams"])
        return cls(
            target=target,
            type_=type_,
            add_data=UtilNonFinite.decode_items(src.get("addData")),
            override_data=UtilNonFinite.decode_map(src.get("overrideData")),
            template=UtilNonFinite.decode_map(src.get("template")),
            query_node=QueryNode.from_dict(src["queryNode"])
            if src.get("queryNode") is not None
            else None,
            sort_obj=AbstractSort.from_dict(src["sortObj"])
            if src.get("sortObj") is not None
            else None,
            offset=src.get("offset"),
            start_after=UtilNonFinite.decode_map(src.get("startAfter")),
            end_before=UtilNonFinite.decode_map(src.get("endBefore")),
            rename_before=src.get("renameBefore"),
            rename_after=src.get("renameAfter"),
            limit=src.get("limit"),
            return_data=src.get("returnData") is True,
            must_affect_at_least_one=src.get("mustAffectAtLeastOne") is not False,
            serial_key=src.get("serialKey", None),
            reset_serial=src.get("resetSerial") is True,
            merge_query_params=mqp,
            aggregations=[Aggregation.from_dict(e) for e in src["aggregations"]]
            if src.get("aggregations") is not None
            else None,
            cause=Cause.from_dict(src["cause"]) if src.get("cause") else None,
            csv_text=src.get("csvText"),
            joins=[AggregateJoin.from_dict(e) for e in src["joins"]]
            if src.get("joins") is not None
            else None,
            group_by=[AggregateGroupKey.from_dict(e) for e in src["groupBy"]]
            if src.get("groupBy") is not None
            else None,
            copy_to=src.get("copyTo"),
            mask_fields=src.get("maskFields"),
            mask_value=UtilNonFinite.decode(src.get("maskValue")),
            add_missing_fields=src.get("addMissingFields") is not False,
            skip_duplicate_keys=src.get("skipDuplicateKeys"),
            with_warnings=src.get("withWarnings") is True,
            result_fields=src.get("resultFields"),
            max_result_bytes=src.get("maxResultBytes"),
            updates=[FieldUpdate.from_dict(e) for e in src["updates"]]
            if src.get("updates") is not None
            else None,
            match_keys=src.get("matchKeys"),
            text=src.get("text"),
            text_fields=src.get("textFields"),
        )

    @override
    def to_dict(self) -> Dict[str, Any]:
        return {
            "className": self.className,
            "version": self.version,
            "target": self.target,
            "type": self.type.name,
            "addData": (
                [dict(UtilNonFinite.encode(d)) for d in self.add_data]
                if self.add_data is not None
                else None
            ),
            "csvText": self.csv_text,
            "overrideData": UtilNonFinite.encode(self.override_data),
            "template": UtilNonFinite.encode(self.template),
            "queryNode": self.query_node.to_dict() if self.query_node else None,
            "sortObj": self.sort_obj.to_dict() if self.sort_obj else None,
            "offset": self.offset,
            "startAfter": UtilNonFinite.encode(self.start_after),
            "endBefore": UtilNonFinite.encode(self.end_before),
            "renameBefore": self.rename_before,
            "renameAfter": self.rename_after,
            "limit": self.limit,
            "returnData": self.return_data,
            "mustAffectAtLeastOne": self.must_affect_at_least_one,
            "serialKey": self.serial_key,
            "resetSerial": self.reset_serial,
            "mergeQueryParams": (
                self.merge_query_params.to_dict()
                if self.merge_query_params is not None
                else None
            ),
            "aggregations": (
                [e.to_dict() for e in self.aggregations]
                if self.aggregations is not None
                else None
            ),
            "joins": [e.to_dict() for e in self.joins] if self.joins is not None else None,
            "groupBy": [e.to_dict() for e in self.group_by] if self.group_by is not None else None,
            "copyTo": self.copy_to,
            "maskFields": list(self.mask_fields) if self.mask_fields is not None else None,
            "maskValue": UtilNonFinite.encode(self.mask_value),
            "addMissingFields": self.add_missing_fields,
            "skipDuplicateKeys": list(self.skip_duplicate_keys) if self.skip_duplicate_keys is not None else None,
            "withWarnings": self.with_warnings,
            "resultFields": list(self.result_fields) if self.result_fields is not None else None,
            "maxResultBytes": self.max_result_bytes,
            "updates": [e.to_dict() for e in self.updates] if self.updates is not None else None,
            "matchKeys": list(self.match_keys) if self.match_keys is not None else None,
            "text": self.text,
            "textFields": list(self.text_fields) if self.text_fields is not None else None,
            "cause": self.cause.to_dict() if self.cause else None,
        }

    @override
    def clone(self) -> "Query":
        return Query.from_dict(self.to_dict())
