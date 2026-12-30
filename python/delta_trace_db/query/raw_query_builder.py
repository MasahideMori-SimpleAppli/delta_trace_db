# coding: utf-8
from typing import Any, Dict, List, Optional, override

from delta_trace_db.query.enum_query_type import EnumQueryType
from delta_trace_db.query.field_update import FieldUpdate
from delta_trace_db.query.query_builder import QueryBuilder
from delta_trace_db.query.query import Query
from delta_trace_db.query.sort.abstract_sort import AbstractSort
from delta_trace_db.query.nodes.query_node import QueryNode
from delta_trace_db.query.cause.cause import Cause
from delta_trace_db.query.merge_query_params import MergeQueryParams
from delta_trace_db.query.aggregate.aggregation import Aggregation
from delta_trace_db.query.aggregate.aggregate_join import AggregateJoin
from delta_trace_db.query.aggregate.aggregate_group_key import AggregateGroupKey


class RawQueryBuilder(QueryBuilder):
    def __init__(
            self,
            target: str,
            type_: EnumQueryType,
            raw_add_data: Optional[List[Dict[str, Any]]] = None,
            override_data: Optional[Dict[str, Any]] = None,
            template: Optional[Dict[str, Any]] = None,
            query_node: Optional[QueryNode] = None,
            sort_obj: Optional[AbstractSort] = None,
            offset: Optional[int] = None,
            start_after: Optional[Dict[str, Any]] = None,
            end_before: Optional[Dict[str, Any]] = None,
            rename_before: Optional[str] = None,
            rename_after: Optional[str] = None,
            limit: Optional[int] = None,
            return_data: bool = False,
            must_affect_at_least_one: bool = True,
            serial_key: Optional[str] = None,
            reset_serial: bool = False,
            merge_query_params: Optional[MergeQueryParams] = None,
            aggregations: Optional[List[Aggregation]] = None,
            cause: Optional[Cause] = None,
            csv_text: Optional[str] = None,
            joins: Optional[List[AggregateJoin]] = None,
            group_by: Optional[List[AggregateGroupKey]] = None,
            copy_to: Optional[str] = None,
            mask_fields: Optional[List[str]] = None,
            mask_value: Any = None,
            add_missing_fields: bool = True,
            skip_duplicate_keys: Optional[List[str]] = None,
            updates: Optional[List[FieldUpdate]] = None,
            match_keys: Optional[List[str]] = None,
            text: Optional[str] = None,
            text_fields: Optional[List[str]] = None,
    ):
        super().__init__(
            target=target,
            type_=type_,
            override_data=override_data,
            query_node=query_node,
            sort_obj=sort_obj,
            offset=offset,
            start_after=start_after,
            end_before=end_before,
            rename_before=rename_before,
            rename_after=rename_after,
            limit=limit,
            return_data=return_data,
            must_affect_at_least_one=must_affect_at_least_one,
            serial_key=serial_key,
            reset_serial=reset_serial,
            merge_query_params=merge_query_params,
            aggregations=aggregations,
            cause=cause,
            csv_text=csv_text,
            joins=joins,
            group_by=group_by,
            copy_to=copy_to,
            mask_fields=mask_fields,
            mask_value=mask_value,
            add_missing_fields=add_missing_fields,
            skip_duplicate_keys=skip_duplicate_keys,
            updates=updates,
            match_keys=match_keys,
            text=text,
            text_fields=text_fields,
        )
        self.raw_add_data = raw_add_data
        self.template = template

    @classmethod
    def add(cls, target: str, raw_add_data: List[Dict[str, Any]],
            return_data: bool = False,
            must_affect_at_least_one: bool = True,
            serial_key: Optional[str] = None,
            cause: Optional[Cause] = None,
            skip_duplicate_keys: Optional[List[str]] = None) -> "RawQueryBuilder":
        """
        (en) Adds an item to the specified collection.
        If the specified collection does not already exist,
        it will be created automatically.

        (ja) 指定されたコレクションに要素を追加します。
        指定されたコレクションがまだ存在しない場合はコレクションが自動で作成されます。

        Parameters
        ----------
        target: str
            The collection name in DB.
        raw_add_data: List[Dict[str, Any]]
            Data specified when performing an add operation.
        return_data: bool
            If true, return the changed objs.
            If serialKey is set, the object will be returned with
            the serial number added.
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
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        skip_duplicate_keys: Optional[List[str]]
            If set, items whose values of all these keys are equal to those of an existing item (or of
            an earlier item to add) are not added. An item in which a key is missing or None is always
            added. Nested fields can be specified with "." (e.g. address.city). The serial key cannot
            be specified. This does not guarantee uniqueness, because other queries can still create
            duplicates. If permissions are used, the search or searchOne permission on the target is
            also required.
        """
        return cls(target=target, type_=EnumQueryType.add, raw_add_data=raw_add_data,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   serial_key=serial_key,
                   cause=cause,
                   skip_duplicate_keys=skip_duplicate_keys)

    @classmethod
    def update(
            cls,
            target: str,
            query_node: QueryNode,
            override_data: Optional[Dict[str, Any]],
            return_data: bool = False,
            sort_obj: Optional[AbstractSort] = None,
            must_affect_at_least_one: bool = True,
            cause: Optional[Cause] = None
    ) -> "RawQueryBuilder":
        return cls(
            target=target,
            type_=EnumQueryType.update,
            query_node=query_node,
            override_data=override_data,
            return_data=return_data,
            sort_obj=sort_obj,
            must_affect_at_least_one=must_affect_at_least_one,
            cause=cause
        )

    @classmethod
    def update_one(
            cls,
            target: str,
            query_node: QueryNode,
            override_data: Optional[Dict[str, Any]],
            return_data: bool = False,
            must_affect_at_least_one: bool = True,
            cause: Optional[Cause] = None
    ) -> "RawQueryBuilder":
        return cls(
            target=target,
            type_=EnumQueryType.updateOne,
            query_node=query_node,
            override_data=override_data,
            return_data=return_data,
            must_affect_at_least_one=must_affect_at_least_one,
            cause=cause
        )

    @classmethod
    def delete(
            cls,
            target: str,
            query_node: QueryNode,
            return_data: bool = False,
            sort_obj: Optional[AbstractSort] = None,
            must_affect_at_least_one: bool = True,
            cause: Optional[Cause] = None
    ) -> "RawQueryBuilder":
        return cls(
            target=target,
            type_=EnumQueryType.delete,
            query_node=query_node,
            return_data=return_data,
            sort_obj=sort_obj,
            must_affect_at_least_one=must_affect_at_least_one,
            cause=cause
        )

    @classmethod
    def delete_one(
            cls,
            target: str,
            query_node: QueryNode,
            return_data: bool = False,
            must_affect_at_least_one: bool = True,
            cause: Optional[Cause] = None
    ) -> "RawQueryBuilder":
        return cls(
            target=target,
            type_=EnumQueryType.deleteOne,
            query_node=query_node,
            return_data=return_data,
            must_affect_at_least_one=must_affect_at_least_one,
            cause=cause
        )

    @classmethod
    def search(
            cls,
            target: str,
            query_node: QueryNode,
            sort_obj: Optional[AbstractSort] = None,
            offset: Optional[int] = None,
            start_after: Optional[Dict[str, Any]] = None,
            end_before: Optional[Dict[str, Any]] = None,
            limit: Optional[int] = None,
            cause: Optional[Cause] = None
    ) -> "RawQueryBuilder":
        return cls(
            target=target,
            type_=EnumQueryType.search,
            query_node=query_node,
            sort_obj=sort_obj,
            offset=offset,
            start_after=start_after,
            end_before=end_before,
            limit=limit,
            cause=cause
        )

    @classmethod
    def search_one(
            cls,
            target: str,
            query_node: QueryNode,
            cause: Optional[Cause] = None
    ) -> "RawQueryBuilder":
        return cls(
            target=target,
            type_=EnumQueryType.searchOne,
            query_node=query_node,
            cause=cause
        )

    @classmethod
    def get_all(cls, target: str, sort_obj: Optional[AbstractSort] = None, offset: Optional[int] = None,
                start_after: Optional[Dict[str, Any]] = None,
                end_before: Optional[Dict[str, Any]] = None,
                limit: Optional[int] = None, cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.getAll, sort_obj=sort_obj, offset=offset, start_after=start_after,
                   end_before=end_before, limit=limit, cause=cause)

    @classmethod
    def conform_to_template(
            cls,
            target: str,
            template: Optional[Dict[str, Any]] = None,
            must_affect_at_least_one: bool = True,
            cause: Optional[Cause] = None
    ) -> "RawQueryBuilder":
        return cls(
            target=target,
            type_=EnumQueryType.conformToTemplate,
            template=template,
            must_affect_at_least_one=must_affect_at_least_one,
            cause=cause
        )

    @classmethod
    def rename_field(
            cls,
            target: str,
            rename_before: str,
            rename_after: str,
            return_data: bool = False,
            must_affect_at_least_one: bool = True,
            cause: Optional[Cause] = None
    ) -> "RawQueryBuilder":
        return cls(
            target=target,
            type_=EnumQueryType.renameField,
            rename_before=rename_before,
            rename_after=rename_after,
            return_data=return_data,
            must_affect_at_least_one=must_affect_at_least_one,
            cause=cause
        )

    @classmethod
    def count(cls, target: str, cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.count, cause=cause)

    @classmethod
    def aggregate(cls, target: str, aggregations: List[Aggregation],
                  query_node: Optional[QueryNode] = None,
                  cause: Optional[Cause] = None,
                  joins: Optional[List[AggregateJoin]] = None,
                  group_by: Optional[List[AggregateGroupKey]] = None,
                  sort_obj: Optional[AbstractSort] = None) -> "RawQueryBuilder":
        """
        (en) Calculates aggregations such as count, sum, min, max and mean
        for the items that match the criteria.
        Without group_by, the result is returned as a single dict in QueryResult.result,
        whose keys are the Aggregation.output_key values.
        With group_by, QueryResult.result contains one dict per group, which has the
        AggregateGroupKey.output_key values followed by the aggregation results.
        The groups are in the order in which they first appear, or sorted by sort_obj.
        QueryResult.hit_count is the number of matched items.
        If a value cannot be converted or a join fails, the query fails.
        Security: treat the aggregate permission as equivalent to read (search)
        access. Even though no items are returned, the contents can be discovered,
        e.g. by repeating ``count_`` with FieldStartsWith while extending the prefix
        one character at a time, and ``min_`` / ``max_`` and the group keys return
        field values directly. With joins, the executing user also needs the search or
        searchOne permission on each joined collection.

        (ja) 条件に一致するアイテムについて、件数・合計・最小・最大・平均などの
        集計を計算します。
        group_by がない場合、結果は QueryResult.result に1つの辞書として返され、
        そのキーは Aggregation.output_key の値です。
        group_by がある場合、QueryResult.result にはグループごとに1つの辞書が入り、
        AggregateGroupKey.output_key の値と、それに続く集計結果を持ちます。
        グループは最初に現れた順、または sort_obj で並べ替えた順になります。
        QueryResult.hit_count は条件に一致した件数です。
        値を変換できない場合や結合に失敗した場合、クエリは失敗します。
        セキュリティ：aggregate の権限は、読み取り（search）の権限と同等に扱って
        ください。アイテム自体は返されませんが、例えば FieldStartsWith の前方一致を
        1文字ずつ伸ばしながら ``count_`` を繰り返すことで内容を特定できます。
        また、``min_`` / ``max_`` とグループキーはフィールドの値をそのまま返します。
        joins を使う場合、実行するユーザーは結合する各コレクションについても
        search または searchOne の権限が必要です。

        Parameters
        ----------
        target: str
            The collection name in DB.
        aggregations: List[Aggregation]
            The aggregation definitions.
        query_node: Optional[QueryNode]
            This is the node object used for the search.
            If None, all items are targeted. With joins, it is evaluated on the
            joined items, so the fields of joined items can be specified as "alias.field".
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        joins: Optional[List[AggregateJoin]]
            The items of other collections joined to each item. See AggregateJoin.
        group_by: Optional[List[AggregateGroupKey]]
            The keys used to group the items. See AggregateGroupKey.
        sort_obj: Optional[AbstractSort]
            Used only with group_by. Sorts the result dicts.
            Specify the output keys of the group keys or aggregations as the fields.
            Output keys that contain a dot cannot be specified, so set an alias.
        """
        return cls(target=target, type_=EnumQueryType.aggregate, query_node=query_node,
                   aggregations=aggregations, cause=cause, joins=joins, group_by=group_by,
                   sort_obj=sort_obj)

    @classmethod
    def clear(cls, target: str, must_affect_at_least_one: bool = True, reset_serial: bool = False,
              cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.clear, must_affect_at_least_one=must_affect_at_least_one,
                   reset_serial=reset_serial,
                   cause=cause)

    @classmethod
    def clear_add(cls, target: str, raw_add_data: List[Dict[str, Any]],
                  return_data: bool = False,
                  must_affect_at_least_one: bool = True,
                  serial_key: Optional[str] = None,
                  reset_serial: bool = False,
                  cause: Optional[Cause] = None) -> "RawQueryBuilder":
        """
        (en) Clears the specified collection and then add data.

        (ja) 指定されたコレクションをclearした後、dataをAddします。

        Parameters
        ----------
        target: str
            The collection name in DB.
        raw_add_data: List[Dict[str, Any]]
            Data specified when performing an add operation.
        return_data: bool
            If true, return the changed objs.
            If serialKey is set, the object will be returned with
            the serial number added.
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
            a clear or clearAdd query.
            It is not reset if the query fails because 0 objects are affected
            (see must_affect_at_least_one).
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target=target, type_=EnumQueryType.clearAdd, raw_add_data=raw_add_data,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   serial_key=serial_key,
                   reset_serial=reset_serial,
                   cause=cause)

    @classmethod
    def remove_collection(cls, target: str,
                          must_affect_at_least_one: bool = True,
                          cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target, EnumQueryType.removeCollection,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def merge(cls, merge_query_params: MergeQueryParams, must_affect_at_least_one: bool = True,
              cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(
            target=merge_query_params.base,
            type_=EnumQueryType.merge,
            merge_query_params=merge_query_params,
            must_affect_at_least_one=must_affect_at_least_one,
            cause=cause,
        )

    @classmethod
    def copy_collection(cls, target: str,
                        copy_to: str,
                        must_affect_at_least_one: bool = True,
                        cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.copyCollection,
                   copy_to=copy_to,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def mask(cls, target: str,
             mask_fields: List[str],
             mask_value: Any,
             add_missing_fields: bool = True,
             return_data: bool = False,
             must_affect_at_least_one: bool = True,
             cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.mask,
                   mask_fields=mask_fields,
                   mask_value=mask_value,
                   add_missing_fields=add_missing_fields,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def get_keys(cls, target: str, cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.getKeys, cause=cause)

    @classmethod
    @override
    def get_schema(cls, target: str = "*", limit: Optional[int] = None,
                   cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.getSchema, limit=limit, cause=cause)

    @classmethod
    @override
    def patch(cls, target: str, query_node: QueryNode, updates: List[FieldUpdate],
              return_data: bool = False, must_affect_at_least_one: bool = True,
              cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.patch, query_node=query_node, updates=updates,
                   return_data=return_data, must_affect_at_least_one=must_affect_at_least_one, cause=cause)

    @classmethod
    @override
    def patch_one(cls, target: str, query_node: QueryNode, updates: List[FieldUpdate],
                  return_data: bool = False, must_affect_at_least_one: bool = True,
                  cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.patchOne, query_node=query_node, updates=updates,
                   return_data=return_data, must_affect_at_least_one=must_affect_at_least_one, cause=cause)

    @classmethod
    @override
    def upsert(cls, target: str, raw_add_data: List[Dict[str, Any]], match_keys: List[str],
               serial_key: Optional[str] = None, return_data: bool = False,
               must_affect_at_least_one: bool = True, cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.upsert, raw_add_data=raw_add_data, match_keys=match_keys,
                   serial_key=serial_key, return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one, cause=cause)

    @classmethod
    @override
    def search_text(cls, target: str, text: str, text_fields: Optional[List[str]] = None,
                    query_node: Optional[QueryNode] = None, sort_obj: Optional[AbstractSort] = None,
                    offset: Optional[int] = None, limit: Optional[int] = None,
                    cause: Optional[Cause] = None) -> "RawQueryBuilder":
        return cls(target=target, type_=EnumQueryType.searchText, text=text, text_fields=text_fields,
                   query_node=query_node, sort_obj=sort_obj, offset=offset, limit=limit, cause=cause)

    @override
    def set_offset(self, new_offset: Optional[int]) -> "RawQueryBuilder":
        self.offset = new_offset
        return self

    @override
    def set_start_after(self, new_start_after: Optional[Dict[str, Any]]) -> "RawQueryBuilder":
        self.start_after = new_start_after
        return self

    @override
    def set_end_before(self, new_end_before: Optional[Dict[str, Any]]) -> "RawQueryBuilder":
        self.end_before = new_end_before
        return self

    @override
    def set_limit(self, new_limit: Optional[int]) -> "RawQueryBuilder":
        self.limit = new_limit
        return self

    @override
    def build(self) -> Query:
        return Query(
            target=self.target,
            type_=self.type,
            add_data=self.raw_add_data,
            override_data=self.override_data,
            template=self.template,
            query_node=self.query_node,
            sort_obj=self.sort_obj,
            offset=self.offset,
            start_after=self.start_after,
            end_before=self.end_before,
            rename_before=self.rename_before,
            rename_after=self.rename_after,
            limit=self.limit,
            return_data=self.return_data,
            must_affect_at_least_one=self.must_affect_at_least_one,
            serial_key=self.serial_key,
            reset_serial=self.reset_serial,
            merge_query_params=self.merge_query_params,
            aggregations=self.aggregations,
            cause=self.cause,
            csv_text=self.csv_text,
            joins=self.joins,
            group_by=self.group_by,
            copy_to=self.copy_to,
            mask_fields=self.mask_fields,
            mask_value=self.mask_value,
            add_missing_fields=self.add_missing_fields,
            skip_duplicate_keys=self.skip_duplicate_keys,
            with_warnings=self.with_warnings,
            result_fields=self.result_fields,
            max_result_bytes=self.max_result_bytes,
            updates=self.updates,
            match_keys=self.match_keys,
            text=self.text,
            text_fields=self.text_fields,
        )
