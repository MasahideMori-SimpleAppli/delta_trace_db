# coding: utf-8
from typing import List, Dict, Optional, Any

from delta_trace_db.query.cause.cause import Cause
from delta_trace_db.query.enum_query_type import EnumQueryType
from delta_trace_db.query.field_update import FieldUpdate
from delta_trace_db.query.query import Query
from file_state_manager.cloneable_file import CloneableFile
from delta_trace_db.query.nodes.query_node import QueryNode
from delta_trace_db.query.sort.abstract_sort import AbstractSort
from delta_trace_db.query.merge_query_params import MergeQueryParams
from delta_trace_db.query.aggregate.aggregation import Aggregation
from delta_trace_db.query.aggregate.aggregate_join import AggregateJoin
from delta_trace_db.query.aggregate.aggregate_group_key import AggregateGroupKey


class QueryBuilder:
    def __init__(self,
                 target: str,
                 type_: EnumQueryType,
                 add_data: Optional[List[CloneableFile]] = None,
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
                 text_fields: Optional[List[str]] = None):
        """
        (en) A builder class for easily constructing queries.
        In addition to constructors for creating each query,
        there are methods for dynamically changing the paging parameters.
        For information about the parameters of this class, see the individual class methods.

        (ja) クエリを簡単に組み立てるためのビルダークラスです。
        各クエリを作成するためのコンストラクタの他に、
        ページング用のパラメータを動的に変更するためのメソッドがあります。
        本クラスのパラメータについては、個別のクラスメソッドを参照してください。
        """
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
        self.updates = updates
        self.match_keys = match_keys
        self.text = text
        self.text_fields = text_fields
        self.with_warnings: bool = False
        self.result_fields: Optional[List[str]] = None
        self.max_result_bytes: Optional[int] = None

    @classmethod
    def add(cls, target: str,
            add_data: List[CloneableFile],
            return_data: bool = False,
            must_affect_at_least_one: bool = True,
            serial_key: Optional[str] = None,
            cause: Optional[Cause] = None,
            skip_duplicate_keys: Optional[List[str]] = None) -> "QueryBuilder":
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
        add_data: List[CloneableFile]
            Data specified when performing an add operation.
            Typically, this is assigned the list that results from calling toDict on
            a subclass of ClonableFile.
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
        return cls(target, EnumQueryType.add,
                   add_data=add_data,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   serial_key=serial_key,
                   cause=cause,
                   skip_duplicate_keys=skip_duplicate_keys)

    @classmethod
    def update(cls, target: str,
               query_node: QueryNode,
               override_data: Dict[str, Any],
               return_data: bool = False,
               sort_obj: Optional[AbstractSort] = None,
               must_affect_at_least_one: bool = True,
               cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Overwrites the parameters of all objects in the specified collection
        that match the conditions.
        Parameters not specified for overwriting remain unchanged.

        (ja) 指定されたコレクションのうち、条件にマッチする全てのオブジェクトのパラメータを
        上書きします。上書き対象に指定していないパラメータは変化しません。

        Parameters
        ----------
        target: str
            The collection name in DB.
        query_node: QueryNode
            This is the node object used for the search.
            You can build queries by combining the various nodes defined in
            comparison_node.dart.
        override_data: Dict[str, Any]
            This is not a serialized version of the full class,
            but a dictionary containing only the parameters you want to update.
            The parameters directly below will be updated.
            For example, if the original data is {"a": 0, "b": {"c": 1}},
            and you update it by data of {"b": {"d": 2}},
            the result will be {"a": 0, "b": {"d": 2}}.
        return_data: bool
            If true, return the changed objs.
            If serialKey is set, the object will be returned with
            the serial number added.
        sort_obj: Optional[AbstractSort]
            An object for sorting the return values.

            - SingleSort or MultiSort can be used.

            - Optional. If omitted, results will be returned in the order they were added to the database.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.update,
                   query_node=query_node,
                   override_data=override_data,
                   return_data=return_data,
                   sort_obj=sort_obj,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def update_one(cls, target: str,
                   query_node: QueryNode,
                   override_data: Dict[str, Any],
                   return_data: bool = False,
                   must_affect_at_least_one: bool = True,
                   cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Overwrites the parameters of one object in the specified collection
        that matches the conditions. Parameters not specified for overwriting
        remain unchanged.

        (ja) 指定されたコレクションのうち、条件にマッチする１つのオブジェクトのパラメータを
        上書きします。上書き対象に指定していないパラメータは変化しません。

        Parameters
        ----------
        target: str
            The collection name in DB.
        query_node: QueryNode
            This is the node object used for the search.
            You can build queries by combining the various nodes defined in
            comparison_node.dart.
        override_data: Dict[str, Any]
            This is not a serialized version of the full class,
            but a dictionary containing only the parameters you want to update.
            The parameters directly below will be updated.
            For example, if the original data is {"a": 0, "b": {"c": 1}},
            and you update it by data of {"b": {"d": 2}},
            the result will be {"a": 0, "b": {"d": 2}}.
        return_data: bool
            If true, return the changed objs.
            If serialKey is set, the object will be returned with
            the serial number added.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.updateOne,
                   query_node=query_node,
                   override_data=override_data,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def delete(cls, target: str,
               query_node: QueryNode,
               return_data: bool = False,
               sort_obj: Optional[AbstractSort] = None,
               must_affect_at_least_one: bool = True,
               cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Deletes all objects in the specified collection that match
        the specified criteria.

        (ja) 指定されたコレクションのうち、条件にマッチするオブジェクトを全て削除します。

        Parameters
        ----------
        target: str
            The collection name in DB.
        query_node: QueryNode
            This is the node object used for the search.
            You can build queries by combining the various nodes defined in
            comparison_node.dart.
        return_data: bool
            If true, return the changed objs.
            If serialKey is set, the object will be returned with
            the serial number added.
        sort_obj: Optional[AbstractSort]
            An object for sorting the return values.

            - SingleSort or MultiSort can be used.

            - Optional. If omitted, results will be returned in the order they were added to the database.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.delete,
                   query_node=query_node,
                   return_data=return_data,
                   sort_obj=sort_obj,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def delete_one(cls, target: str,
                   query_node: QueryNode,
                   return_data: bool = False,
                   must_affect_at_least_one: bool = True,
                   cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Deletes only one object that matches the specified criteria from
        the specified collection.

        (ja) 指定されたコレクションのうち、条件にマッチするオブジェクトを１件だけ削除します。

        Parameters
        ----------
        target: str
            The collection name in DB.
        query_node: QueryNode
            This is the node object used for the search.
            You can build queries by combining the various nodes defined in
            comparison_node.dart.
        return_data: bool
            If true, return the changed objs.
            If serialKey is set, the object will be returned with
            the serial number added.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.deleteOne,
                   query_node=query_node,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def search(cls, target: str,
               query_node: QueryNode,
               sort_obj: Optional[AbstractSort] = None,
               offset: Optional[int] = None,
               start_after: Optional[Dict[str, Any]] = None,
               end_before: Optional[Dict[str, Any]] = None,
               limit: Optional[int] = None,
               cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Gets objects from the specified collection that match
        the specified criteria.

        (ja) 指定されたコレクションから、条件にマッチするオブジェクトを取得します。

        Parameters
        ----------
        target: str
            The collection name in DB.
        query_node: QueryNode
            This is the node object used for the search.
            You can build queries by combining the various nodes defined in
            comparison_node.dart.
        sort_obj: Optional[AbstractSort]
            An object for sorting the return values.

            - SingleSort or MultiSort can be used.

            - Optional. If omitted, results will be returned in the order they were added to the database.
        offset: Optional[int]
            Offset for front-end paging support.
            If specified, data from the specified offset onwards will be retrieved.
        start_after: Optional[Dict[str, Any]]
            If you pass in a serialized version of a search result
            object, the search will return results from objects after that object,
            and if an offset is specified, it will be ignored.
            This does not work if there are multiple identical objects because it
            compares the object values, and is slightly slower than specifying an
            offset, but it works fine even if new objects are added during the search.
        end_before: Optional[Dict[str, Any]]
            If you pass in a serialized version of a search result
            object, the search will return results from the object before that one,
            but it is ignored if offset or startAfter is specified.
            This does not work if there are multiple identical objects because it
            compares the object values, and is slightly slower than specifying an
            offset, but it works fine even if new objects are added during the search.
        limit: Optional[int]
            The maximum number of search results.

            - With offset/startAfter: returns up to [limit] items after the specified position.

            - With endBefore: returns up to [limit] items before the specified position.

            - If no offset/startAfter/endBefore is specified, the first [limit] items in addition order are returned.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.search,
                   query_node=query_node,
                   sort_obj=sort_obj,
                   offset=offset,
                   start_after=start_after,
                   end_before=end_before,
                   limit=limit,
                   cause=cause)

    @classmethod
    def search_one(cls, target: str,
                   query_node: QueryNode,
                   cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Gets objects from the specified collection that match
        the specified criteria.
        It is faster than a "search query" when searching for a single item
        because the search stops once a hit is found.

        (ja) 指定されたコレクションから、条件にマッチするオブジェクトを取得します。
        1件のヒットがあった時点で探索を打ち切るため、
        単一のアイテムを検索する場合はsearchよりも高速に動作します。

        Parameters
        ----------
        target: str
            The collection name in DB.
        query_node: QueryNode
            This is the node object used for the search.
            You can build queries by combining the various nodes defined in
            comparison_node.dart.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.searchOne,
                   query_node=query_node,
                   cause=cause)

    @classmethod
    def get_all(cls, target: str,
                sort_obj: Optional[AbstractSort] = None,
                offset: Optional[int] = None,
                start_after: Optional[Dict[str, Any]] = None,
                end_before: Optional[Dict[str, Any]] = None,
                limit: Optional[int] = None,
                cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Gets all items in the specified collection.
        If a limit(limit, offset, startAfter, endBefore, limit) is set,
        items from the specified location and quantity will be retrieved from
        all items.

        (ja) 指定されたコレクションの全てのアイテムを取得します。
        制限(limit, offset, startAfter, endBefore, limit)をかけた場合は、
        全てのアイテムから指定の位置と量のアイテムを取得します。

        Parameters
        ----------
        target: str
            The collection name in DB.
        sort_obj: Optional[AbstractSort]
            An object for sorting the return values.

            - SingleSort or MultiSort can be used.

            - Optional. If omitted, results will be returned in the order they were added to the database.
        offset: Optional[int]
            Offset for front-end paging support.
            If specified, data from the specified offset onwards will be retrieved.
        start_after: Optional[Dict[str, Any]]
            If you pass in a serialized version of a search result
            object, the search will return results from objects after that object,
            and if an offset is specified, it will be ignored.
            This does not work if there are multiple identical objects because it
            compares the object values, and is slightly slower than specifying an
            offset, but it works fine even if new objects are added during the search.
        end_before: Optional[Dict[str, Any]]
            If you pass in a serialized version of a search result
            object, the search will return results from the object before that one,
            but it is ignored if offset or startAfter is specified.
            This does not work if there are multiple identical objects because it
            compares the object values, and is slightly slower than specifying an
            offset, but it works fine even if new objects are added during the search.
        limit: Optional[int]
            The maximum number of search results.

            - With offset/startAfter: returns up to [limit] items after the specified position.

            - With endBefore: returns up to [limit] items before the specified position.

            - If no offset/startAfter/endBefore is specified, the first [limit] items in addition order are returned.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.getAll,
                   sort_obj=sort_obj,
                   offset=offset,
                   start_after=start_after,
                   end_before=end_before,
                   limit=limit,
                   cause=cause)

    @classmethod
    def conform_to_template(cls, target: str,
                            template: Dict[str, Any],
                            must_affect_at_least_one: bool = True,
                            cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Formats the contents of the specified collection to match the
        specified template.
        Fields not present in the template will be removed,
        and fields that are only present in the template will be added
        with the template's value as their initial value.

        (ja) 指定されたコレクションの内容を、指定したテンプレートに一致するように整形します。
        テンプレートに存在しないフィールドは削除され、テンプレートにのみ存在するフィールドは、
        テンプレートの値を初期値として追加されます。

        Parameters
        ----------
        target: str
            The collection name in DB.
        template: Dict[str, Any]
            Specify this when changing the structure of the DB class.
            Fields that do not exist in the existing structure but exist in the
            template will be added with the template value as the initial value.
            Fields that do not exist in the template will be deleted.
            Usually, you pass a dictionary created by converting CloneableFile to
            Dict (call toDict).
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.conformToTemplate,
                   template=template,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def rename_field(cls, target: str,
                     rename_before: str,
                     rename_after: str,
                     return_data: bool = False,
                     must_affect_at_least_one: bool = True,
                     cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Renames a specific field in the specified collection.

        (ja) 指定されたコレクションの特定のフィールドの名前を変更します。

        Parameters
        ----------
        target: str
            The collection name in DB.
        rename_before: str
            The old variable name when querying for a rename.
        rename_after: str
            The new name of the variable when querying for a rename.
        return_data: bool
            If true, return the changed objs.
            If serialKey is set, the object will be returned with
            the serial number added.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.renameField,
                   rename_before=rename_before,
                   rename_after=rename_after,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def count(cls, target: str,
              cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Gets the number of elements in the specified collection.

        (ja) 指定されたコレクションの要素数を取得します。

        Parameters
        ----------
        target: str
            The collection name in DB.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.count,
                   cause=cause)

    @classmethod
    def aggregate(cls, target: str, aggregations: List[Aggregation],
                  query_node: Optional[QueryNode] = None,
                  cause: Optional[Cause] = None,
                  joins: Optional[List[AggregateJoin]] = None,
                  group_by: Optional[List[AggregateGroupKey]] = None,
                  sort_obj: Optional[AbstractSort] = None) -> "QueryBuilder":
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
        return cls(target, EnumQueryType.aggregate, query_node=query_node, aggregations=aggregations,
                   cause=cause, joins=joins, group_by=group_by, sort_obj=sort_obj)

    @classmethod
    def clear(cls, target: str,
              must_affect_at_least_one: bool = True,
              reset_serial: bool = False,
              cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) This query empties the contents of the specified collection.

        (ja) このクエリは指定したコレクションの内容を空にします。

        Parameters
        ----------
        target: str
            The collection name in DB.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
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
        return cls(target, EnumQueryType.clear,
                   must_affect_at_least_one=must_affect_at_least_one,
                   reset_serial=reset_serial,
                   cause=cause)

    @classmethod
    def clear_add(cls, target: str,
                  add_data: List[CloneableFile],
                  return_data: bool = False,
                  must_affect_at_least_one: bool = True,
                  serial_key: Optional[str] = None,
                  reset_serial: bool = False,
                  cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Clears the specified collection and then add data.

        (ja) 指定されたコレクションをclearした後、dataをAddします。

        Parameters
        ----------
        target: str
            The collection name in DB.
        add_data: List[CloneableFile]
            Data specified when performing an add operation.
            Typically, this is assigned the list that results from calling toDict on
            a subclass of ClonableFile.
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
        return cls(target, EnumQueryType.clearAdd,
                   add_data=add_data,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   serial_key=serial_key,
                   reset_serial=reset_serial,
                   cause=cause)

    @classmethod
    def add_csv(cls, target: str,
                csv_text: str,
                return_data: bool = False,
                must_affect_at_least_one: bool = True,
                serial_key: Optional[str] = None,
                cause: Optional[Cause] = None,
                skip_duplicate_keys: Optional[List[str]] = None) -> "QueryBuilder":
        """
        (en) Adds the items converted from CSV text to the specified collection.
        The first record is the header, and each following record becomes
        an item of {column name: cell text}. All values are added as strings.
        See UtilCsv for the CSV format.
        If the specified collection does not already exist,
        it will be created automatically.
        If the CSV is invalid, the query fails and nothing is changed.

        (ja) CSV のテキストから変換した要素を指定されたコレクションに追加します。
        最初のレコードをヘッダーとし、以降の各レコードを {列名: セルの文字列} の
        要素として追加します。値は全て文字列のままです。
        CSV の形式は UtilCsv を参照してください。
        指定されたコレクションがまだ存在しない場合はコレクションが自動で作成されます。
        CSV が不正な場合はクエリが失敗し、何も変更されません。

        Parameters
        ----------
        target: str
            The collection name in DB.
        csv_text: str
            The CSV text to add.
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
            The key must be one of the CSV column names.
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
            An empty cell is an empty string, not None, so empty cells are equal to each other.
            All values are strings, so they are never equal to existing numbers.
        """
        return cls(target, EnumQueryType.addCsv,
                   csv_text=csv_text,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   serial_key=serial_key,
                   cause=cause,
                   skip_duplicate_keys=skip_duplicate_keys)

    @classmethod
    def clear_add_csv(cls, target: str,
                      csv_text: str,
                      return_data: bool = False,
                      must_affect_at_least_one: bool = True,
                      serial_key: Optional[str] = None,
                      reset_serial: bool = False,
                      cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Clears the specified collection and then adds the items converted
        from CSV text.
        The first record is the header, and each following record becomes
        an item of {column name: cell text}. All values are added as strings.
        See UtilCsv for the CSV format.
        If the CSV is invalid, the query fails and nothing is changed.

        (ja) 指定されたコレクションを clear した後、CSV のテキストから変換した要素を
        追加します。
        最初のレコードをヘッダーとし、以降の各レコードを {列名: セルの文字列} の
        要素として追加します。値は全て文字列のままです。
        CSV の形式は UtilCsv を参照してください。
        CSV が不正な場合はクエリが失敗し、何も変更されません。

        Parameters
        ----------
        target: str
            The collection name in DB.
        csv_text: str
            The CSV text to add.
        return_data: bool
            If true, return the changed objs.
            If serialKey is set, the object will be returned with
            the serial number added.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            As with clearAdd, the number of affected objects is the number of
            cleared objects plus the number of added objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        serial_key: Optional[str]
            If not null, the add query will assign a unique serial
            number (integer value) to the specified key.
            This value is unique per collection.
            The key must be one of the CSV column names.
        reset_serial: bool
            If true, resets the managed serial number to 0.
            It is not reset if the query fails because 0 objects are affected
            (see must_affect_at_least_one).
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.clearAddCsv,
                   csv_text=csv_text,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   serial_key=serial_key,
                   reset_serial=reset_serial,
                   cause=cause)

    @classmethod
    def remove_collection(cls, target: str,
                          must_affect_at_least_one: bool = True,
                          cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Deletes the specified collection.
        This query is special because it deletes the collection itself.
        Therefore, it cannot be included as part of a transaction query.
        Additionally, any callbacks associated with the target collection will
        not be called when executed.
        This is a maintenance function for administrators who need to change
        the database structure.
        Typically, the database should be designed so that it never needs to be
        called.

        (ja) 指定されたコレクションを削除します。
        このクエリは特殊で、コレクションそのものが削除されるため
        トランザクションクエリの一部として含めることはできません。
        また、実行時には対象のコレクションに紐付いたコールバックも呼ばれません。
        これはDBの構造変更が必要な管理者のためのメンテナンス機能であり、
        通常はこれを呼び出さないでも問題ない設計にしてください。

        Parameters
        ----------
        target: str
            The collection name in DB.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target, EnumQueryType.removeCollection,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def merge(cls, merge_query_params: MergeQueryParams, must_affect_at_least_one: bool = True,
              cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en)
        Merges collections according to the specified template and creates
        a new collection.

        This query is special and cannot be included as part of a transaction
        query. Also, any callbacks associated with the target collection will
        not be called when it is executed.

        This is a maintenance function for administrators who need to change
        the database structure. Normally, you should design your database so
        that it does not need to be called.

        (ja)
        指定されたテンプレートに沿ってコレクションをマージし、
        新しいコレクションを作成します。

        このクエリは特殊で、トランザクションクエリの一部として
        含めることはできません。
        また、実行時には対象のコレクションに紐付いたコールバックも
        呼ばれません。

        これは DB の構造変更が必要な管理者のための
        メンテナンス機能であり、通常はこれを呼び出さないでも
        問題ない設計にしてください。

        Parameters
        ----------
        merge_query_params: MergeQueryParams
            Parameter object specifically for merge queries.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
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
                        cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Copies the specified collection under a new name.
        All items are deep copied and the current serial number is inherited.
        Listeners are not copied.
        The query fails if the target does not exist or if a collection named
        copy_to already exists.
        This query cannot be included as part of a transaction query.
        The executing user needs the search or searchOne permission on the
        target, and the copyCollection permission on copy_to.

        (ja) 指定されたコレクションを別名で複製します。
        全ての要素がディープコピーされ、現在のシリアルナンバーも引き継がれます。
        リスナーは複製されません。
        複製元が存在しない場合や、copy_to のコレクションが既に存在する場合は失敗します。
        このクエリはトランザクションクエリの一部として含めることはできません。
        実行には、target の search または searchOne の権限と、
        copy_to の copyCollection の権限が必要です。

        Parameters
        ----------
        target: str
            The name of the collection to copy.
        copy_to: str
            The name of the new collection.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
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
             cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Overwrites the specified fields of all items with a single value,
        e.g. to hide personal information.
        The original values cannot be restored,
        so copy the collection first if they are still needed.
        The query fails without changing anything if a specified field does not
        exist in any item. If both a field and its nested field are specified,
        the whole field is masked.
        If the parent of a nested field is not a dict (e.g. address is a string
        for address.city), the parent is replaced with a dict that contains only
        the masked field, because it may contain the information to hide.
        The inside of a list is not searched; specify the list itself.

        (ja) 全ての要素の指定フィールドを、1つの値で上書きします。
        個人情報を隠す場合などに使用します。
        元の値は復元できないため、必要な場合は先にコレクションを複製してください。
        どの要素にも存在しないフィールドが指定された場合は、何も変更せずに失敗します。
        フィールドとその内側のフィールドが両方指定された場合は、外側の全体をマスクします。
        ネストしたフィールドの親が辞書ではない場合（address.city に対して address が
        文字列の場合など）は、隠すべき情報が含まれている可能性があるため、
        親をマスク済みのフィールドのみを持つ辞書に置き換えます。
        リストの内側は探索されないため、リスト自体を指定してください。

        Parameters
        ----------
        target: str
            The collection name in DB.
        mask_fields: List[str]
            The fields to mask.
            Nested fields can be specified with "." (e.g. address.city).
        mask_value: Any
            The value written to the fields. Any JSON serializable value.
        add_missing_fields: bool
            If true, the fields are also added to the items that do not have them,
            and the masked fields are moved to the end of every item,
            so that neither the keys nor their order reveal which items had a value.
            If false, items without the field are left unchanged.
            A nested field whose parent is None is treated as missing.
        return_data: bool
            If true, return the changed objs.
        must_affect_at_least_one: bool
            If true, the operation will be marked as
            failed if it affects 0 objects.
            If the operation is treated as a failure, the isSuccess flag of the
            returned QueryResult will be set to false.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target=target, type_=EnumQueryType.mask,
                   mask_fields=mask_fields,
                   mask_value=mask_value,
                   add_missing_fields=add_missing_fields,
                   return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one,
                   cause=cause)

    @classmethod
    def get_keys(cls, target: str, cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Gets the names of all fields used in the specified collection.
        All items are scanned, so fields that only some items have are included.
        QueryResult.result contains one dict, {"keys": [...]}, whose list is in
        the order in which the fields first appear.
        Nested fields are also included, joined with "." (e.g. address, address.city).
        The inside of a list is not searched.

        (ja) 指定されたコレクションで使われている全てのフィールドの名前を取得します。
        全ての要素を走査するため、一部の要素だけが持つフィールドも含まれます。
        QueryResult.result には {"keys": [...]} という1つの辞書が入り、
        リストはフィールドが最初に現れた順になります。
        ネストしたフィールドも "." で連結して含まれます（例: address, address.city）。
        リストの内側は探索されません。

        Parameters
        ----------
        target: str
            The collection name in DB.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
            Useful in high-security environments or for autonomous AI programs
            to record the reason or initiator of a query.
        """
        return cls(target=target, type_=EnumQueryType.getKeys, cause=cause)

    @classmethod
    def get_schema(cls, target: str = "*", limit: Optional[int] = None,
                   cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Gets the overview of a collection, or of all collections.
        QueryResult.result contains one dict for each collection:
        {"collection", "length" (number of items), "scanned" (number of scanned items),
        "fields": [{"name", "count" (items that have the field), "types": {type name: number},
        "examples": [up to 5 different values], "isAllValues" (true if there are no other values)}],
        "isFieldsTruncated" (true if there are more than 200 fields)}.
        If permissions are used, "*" returns only the collections with the getSchema permission,
        and the examples are returned only with the search or searchOne permission.
        The examples can contain personal information. To leave them out, e.g. before sending
        the result to an external AI service, execute the query with only the getSchema permission.
        For a list, only the values directly in it that are not a dict or list are used for
        "examples" and "isAllValues".

        (ja) コレクションの概要、または全てのコレクションの概要を取得します。
        QueryResult.result には、コレクションごとに1つの辞書が入ります。
        権限を使う場合、"*" は getSchema の権限があるコレクションだけを返し、
        値の例は search または searchOne の権限がある場合だけ返します。
        値の例には、個人情報が含まれることがあります。外部のAIサービスに渡す場合など、例を
        含めたくないときは、getSchema の権限だけでクエリを実行してください。
        リストでは、直下にある、辞書とリスト以外の値だけを "examples" と "isAllValues" の対象にします。

        Parameters
        ----------
        target: str
            The collection name in DB, or "*" for all collections.
        limit: Optional[int]
            The maximum number of items to scan in each collection, not of items to return.
            They are taken from the whole collection. If None, all items are scanned.
            To see the first items themselves, use limit of getAll.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
        """
        return cls(target=target, type_=EnumQueryType.getSchema, limit=limit, cause=cause)

    @classmethod
    def patch(cls, target: str, query_node: QueryNode, updates: List[FieldUpdate],
              return_data: bool = False, must_affect_at_least_one: bool = True,
              cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Changes parts of all items that match the condition, such as adding to a number or a list,
        or writing one nested field. Everything else in the items stays as it is.
        If a change cannot be applied to one of the items (e.g. ``append_`` to a number),
        the query fails and nothing is changed.
        Unlike update, it can also remove fields (``remove_``), so it needs the patch permission.

        (ja) 条件に合う全ての要素の、一部だけを変更します。数への加算、リストへの追加、ネストした項目
        1つの書き換えなどができ、他の部分は変わりません。1件でも変更できないものがあれば
        （数値への ``append_`` など）、クエリは失敗し、何も変わりません。
        update と違って項目を消すこともできるため（ ``remove_`` ）、patch の権限が必要です。

        Parameters
        ----------
        target: str
            The collection name in DB.
        query_node: QueryNode
            The condition of the items to change.
        updates: List[FieldUpdate]
            The changes, applied in order.
        return_data: bool
            If true, return the changed objs.
        must_affect_at_least_one: bool
            If true, the operation will be marked as failed if it affects 0 objects.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
        """
        return cls(target=target, type_=EnumQueryType.patch, query_node=query_node, updates=updates,
                   return_data=return_data, must_affect_at_least_one=must_affect_at_least_one, cause=cause)

    @classmethod
    def patch_one(cls, target: str, query_node: QueryNode, updates: List[FieldUpdate],
                  return_data: bool = False, must_affect_at_least_one: bool = True,
                  cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) The same as patch, but only the first item that matches is changed.

        (ja) patch と同じですが、条件に合う最初の1件だけを変更します。

        Parameters
        ----------
        target: str
            The collection name in DB.
        query_node: QueryNode
            The condition of the item to change.
        updates: List[FieldUpdate]
            The changes, applied in order.
        return_data: bool
            If true, return the changed objs.
        must_affect_at_least_one: bool
            If true, the operation will be marked as failed if it affects 0 objects.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
        """
        return cls(target=target, type_=EnumQueryType.patchOne, query_node=query_node, updates=updates,
                   return_data=return_data, must_affect_at_least_one=must_affect_at_least_one, cause=cause)

    @classmethod
    def upsert(cls, target: str, add_data: List[CloneableFile], match_keys: List[str],
               serial_key: Optional[str] = None, return_data: bool = False,
               must_affect_at_least_one: bool = True, cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) For each item, if there is an item whose values of all match_keys are equal, its fields are
        overwritten with those of the given item (the serial_key is kept). Otherwise, the item is added.
        In the result, hit_count is the number of the existing items that match the match_keys (all of them
        are overwritten), and update_count is that of the written items, so update_count - hit_count is that
        of the added items. A dict in a field is replaced as a whole. To change only a part of it, use patch.
        The query fails and changes nothing if a match key is missing,
        None or NaN, or if two or more items already have the same keys.

        (ja) 要素ごとに、match_keys の値が全て等しい要素があれば、渡した項目で上書きします（serial_key は
        変えません）。無ければ追加します。結果の hit_count は match_keys が一致した既存の要素の数（全て
        上書きされます）、update_count は書き込んだ数で、update_count - hit_count が追加した数です。
        項目の値が辞書の場合は、丸ごと置き換わります。一部だけを変えるには、patch を使ってください。
        match_keys の項目が無いか、None か NaN の場合と、合う要素が既に2件以上ある場合は
        失敗し、何も変わりません。

        Parameters
        ----------
        target: str
            The collection name in DB.
        add_data: List[CloneableFile]
            The items to write.
        match_keys: List[str]
            The keys that identify an item. Nested fields can be specified with ".".
        serial_key: Optional[str]
            If not null, a unique serial number is assigned to this key of the added items.
        return_data: bool
            If true, return the changed objs.
        must_affect_at_least_one: bool
            If true, the operation will be marked as failed if it affects 0 objects.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
        """
        return cls(target=target, type_=EnumQueryType.upsert, add_data=add_data, match_keys=match_keys,
                   serial_key=serial_key, return_data=return_data,
                   must_affect_at_least_one=must_affect_at_least_one, cause=cause)

    @classmethod
    def search_text(cls, target: str, text: str, text_fields: Optional[List[str]] = None,
                    query_node: Optional[QueryNode] = None, sort_obj: Optional[AbstractSort] = None,
                    offset: Optional[int] = None, limit: Optional[int] = None,
                    cause: Optional[Cause] = None) -> "QueryBuilder":
        """
        (en) Searches by words, and returns the closest items first. Upper and lower case, full and
        half width, and hiragana and katakana are not distinguished. Not all of the words have to be
        found, and rare words count more. QueryResult.scores has a value of up to 1.0 for each item.
        All items are scanned. It compares characters, not meanings, so "京都" also finds "東京都".

        (ja) 言葉で探し、近い順に返します。大文字と小文字、全角と半角、ひらがなとカタカナは区別しません。
        全ての言葉が無くても見つかり、珍しい言葉ほど重く数えます。QueryResult.scores に、要素ごとの点
        （最大 1.0）が入ります。全ての要素を走査します。意味ではなく文字を比べるため、「京都」で
        「東京都」も見つかります。

        Parameters
        ----------
        target: str
            The collection name in DB.
        text: str
            The words to look for, up to 1000 characters. A sentence can also be used.
            Words with the same meaning can be joined with "|", such as "undo|cancel".
        text_fields: Optional[List[str]]
            The fields to look in. If None, all strings in the items are used, including nested ones.
        query_node: Optional[QueryNode]
            Only the items that match this condition are searched.
        sort_obj: Optional[AbstractSort]
            The order of the items with the same score. If None, items with shorter texts come first.
        offset: Optional[int]
            The number of items to skip.
        limit: Optional[int]
            The maximum number of items to return. hit_count is the number without this limit.
        cause: Optional[Cause]
            Optional metadata for auditing or logging.
        """
        return cls(target=target, type_=EnumQueryType.searchText, text=text, text_fields=text_fields,
                   query_node=query_node, sort_obj=sort_obj, offset=offset, limit=limit, cause=cause)

    def set_with_warnings(self, new_with_warnings: bool = True) -> "QueryBuilder":
        """
        (en) If true, probable mistakes in the query are returned in QueryResult.warnings.
        The query is executed even if there are warnings.
        (ja) True にすると、クエリの間違いと思われるものを QueryResult.warnings で返します。
        警告がある場合も、クエリは実行されます。
        """
        self.with_warnings = new_with_warnings
        return self

    def set_result_fields(self, new_result_fields: Optional[List[str]]) -> "QueryBuilder":
        """
        (en) Sets the fields of the items to return. None returns all fields.
        (ja) 返す要素の項目を指定します。None なら全ての項目を返します。
        """
        self.result_fields = new_result_fields
        return self

    def set_max_result_bytes(self, new_max_result_bytes: Optional[int]) -> "QueryBuilder":
        """
        (en) Sets the maximum size of QueryResult.result (JSON without spaces, in UTF-8).
        (ja) QueryResult.result の大きさ（空白の無いJSONの、UTF-8でのバイト数）の上限を指定します。
        """
        self.max_result_bytes = new_max_result_bytes
        return self

    def set_offset(self, new_offset: Optional[int]) -> "QueryBuilder":
        """
        (en) This method can be used if you want to change only the search position.

        (ja) 検索位置だけを変更したい場合に利用できるメソッドです。

        Parameters
        ----------
        new_offset: Optional[int]
            Offset for front-end paging support.
            If specified, data from the specified offset onwards will be retrieved.
        """
        self.offset = new_offset
        return self

    def set_start_after(self, new_start_after: Optional[Dict[str, Any]]) -> "QueryBuilder":
        """
        (en) This method can be used if you want to change only the search position.

        (ja) 検索位置だけを変更したい場合に利用できるメソッドです。

        Parameters
        ----------
        new_start_after: Optional[Dict[str, Any]]
            If you pass in a serialized version of a search result
            object, the search will return results from objects after that object,
            and if an offset is specified, it will be ignored.
            This does not work if there are multiple identical objects because it
            compares the object values, and is slightly slower than specifying an
            offset, but it works fine even if new objects are added during the search.
        """
        self.start_after = new_start_after
        return self

    def set_end_before(self, new_end_before: Optional[Dict[str, Any]]) -> "QueryBuilder":
        """
        (en) This method can be used if you want to change only the search position.

        (ja) 検索位置だけを変更したい場合に利用できるメソッドです。

        Parameters
        ----------
        new_end_before: Optional[Dict[str, Any]]
            If you pass in a serialized version of a search result
            object, the search will return results from the object before that one,
            but it is ignored if offset or startAfter is specified.
            This does not work if there are multiple identical objects because it
            compares the object values, and is slightly slower than specifying an
            offset, but it works fine even if new objects are added during the search.
        """
        self.end_before = new_end_before
        return self

    def set_limit(self, new_limit: Optional[int]) -> "QueryBuilder":
        """
        (en) This method can be used if you want to change only the limit.

        (ja) limitだけを変更したい場合に利用できるメソッドです。

        Parameters
        ----------
        new_limit: Optional[int]
            The maximum number of search results.

            - With offset/startAfter: returns up to [limit] items after the specified position.

            - With endBefore: returns up to [limit] items before the specified position.

            - If no offset/startAfter/endBefore is specified, the first [limit] items in addition order are returned.
        """
        self.limit = new_limit
        return self

    def build(self) -> Query:
        """
        (en) Commit the content and convert it into a query object.

        (ja) 内容を確定してクエリーオブジェクトに変換します。
        """
        m_data: Optional[List[Dict[str, Any]]] = None
        if self.add_data is not None:
            m_data = [i.to_dict() for i in self.add_data]

        return Query(
            target=self.target,
            type_=self.type,
            add_data=m_data,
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
