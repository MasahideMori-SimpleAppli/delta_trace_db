# coding: utf-8
from typing import Any, Dict, Optional

from delta_trace_db.query.cause.permission import Permission
from delta_trace_db.query.nodes.comparison_node import FieldMatchesRegex
from delta_trace_db.query.nodes.logical_node import AndNode, OrNode, NotNode
from delta_trace_db.query.nodes.query_node import QueryNode
from delta_trace_db.query.query import Query
from delta_trace_db.query.query_format_error import QueryFormatError
from delta_trace_db.query.dry_run_query import DryRunQuery
from delta_trace_db.query.transaction_query import TransactionQuery
from delta_trace_db.query.enum_query_type import EnumQueryType


class UtilQuery:
    """
    (en) Utilities for query processing.

    (ja) クエリ処理用のユーティリティです。
    """

    @staticmethod
    def convert_from_json(src: Dict[str, Any]) -> Query | TransactionQuery | DryRunQuery:
        """
        (en) Restores a Query, TransactionQuery or DryRunQuery class from a JSON dict.

        (ja) JSONのdictから、Query、TransactionQuery、またはDryRunQueryクラスを復元します。

        Parameters
        ----------
        src: Dict[str, Any]
            The dict of Query, TransactionQuery or DryRunQuery class.

        Raises
        ------
        ValueError
            Throws on ValueError if you pass an incorrect class.
        """
        try:
            if src.get("className") == "Query":
                return Query.from_dict(src)
            elif src.get("className") == "TransactionQuery":
                return TransactionQuery.from_dict(src)
            elif src.get("className") == "DryRunQuery":
                return DryRunQuery.from_dict(src)
            else:
                raise ValueError("Unsupported query class")
        except ValueError:  # QueryFormatError も含む。理由をそのまま伝える。
            raise
        except Exception:
            raise ValueError("Unsupported object")

    @staticmethod
    def missing_parameter(q: Query) -> Optional[str]:
        """
        (en) Returns a message if a parameter required by the query type is missing.
        (ja) クエリの種類に必須のパラメータが無い場合に、メッセージを返します。

        Parameters
        ----------
        q: Query
            The query.
        """
        t = EnumQueryType
        required = []
        if q.type in (t.search, t.searchOne, t.update, t.updateOne, t.delete, t.deleteOne, t.patch, t.patchOne):
            required.append(("queryNode", q.query_node))
        if q.type in (t.update, t.updateOne):
            required.append(("overrideData", q.override_data))
        if q.type in (t.add, t.clearAdd):
            required.append(("addData", q.add_data))
        if q.type in (t.addCsv, t.clearAddCsv):
            required.append(("csvText", q.csv_text))
        if q.type == t.conformToTemplate:
            required.append(("template", q.template))
        if q.type == t.renameField:
            required += [("renameBefore", q.rename_before), ("renameAfter", q.rename_after)]
        if q.type == t.mask:
            required.append(("maskFields", q.mask_fields))
        if q.type in (t.patch, t.patchOne):
            required.append(("updates", q.updates))
        if q.type == t.upsert:
            required += [("addData", q.add_data), ("matchKeys", q.match_keys)]
        if q.type == t.searchText:
            required.append(("text", q.text))
        missing = [f'"{name}"' for name, value in required if value is None]
        return f'{", ".join(missing)} is required for {q.type.name}.' if missing else None

    @staticmethod
    def wrong_kind(q: Query) -> Optional[str]:
        """
        (en) Returns a message if the kind of a parameter is wrong, such as a string in limit.
        Call this if the query failed.

        (ja) limit に文字列が入っているなど、パラメータの種類が違う場合に、メッセージを返します。
        クエリが失敗した場合に呼び出してください。

        Parameters
        ----------
        q: Query
            The query.
        """
        for key, value, kind in (("offset", q.offset, "an integer"), ("limit", q.limit, "an integer"),
                                 ("csvText", q.csv_text, "a string"), ("serialKey", q.serial_key, "a string"),
                                 ("maskFields", q.mask_fields, "a list of strings")):
            if value is not None:
                try:
                    QueryFormatError.check_kind(value, kind, f"Query.{key}")
                except QueryFormatError as e:
                    return str(e)
        return None

    @staticmethod
    def check_permissions(q: Query, collection_permissions: Optional[Dict[str, Permission]]) -> bool:
        """
        (en) Checks the collection operation permissions for the target query and
        returns true if there are no problems.
        For an aggregate query with joins, the search or searchOne permission on
        each joined collection is also required.
        A copyCollection query requires the search or searchOne permission on
        the target, and the copyCollection permission on the new collection.
        If skip_duplicate_keys is specified, or for an upsert query, the search or
        searchOne permission on the target is also required.
        If deny_regex of the target's or a joined collection's permission is True,
        a query_node that contains FieldMatchesRegex is not permitted.

        (ja) 対象クエリに関するコレクションの操作権限をチェックし、問題なければtrueを返します。
        結合を含む aggregate クエリでは、結合する各コレクションの search または
        searchOne の権限も必要です。
        copyCollection クエリでは、複製元の search または searchOne の権限と、
        複製先の copyCollection の権限が必要です。
        skip_duplicate_keys を指定した場合や upsert クエリでは、対象の search または
        searchOne の権限も必要です。
        対象または結合先の権限の deny_regex が True の場合、FieldMatchesRegex を含む
        query_node は許可されません。

        Parameters
        ----------
        q: Query
            The query you want to look up.
        collection_permissions: Optional[Dict[str, Permission]]
            The permissions of the user performing this operation.
            Use null on the frontend, if this is null then everything is allowed.
        """
        # frontend / no permission control
        if collection_permissions is None:
            return True
        # merge かどうかで分岐
        if q.type == EnumQueryType.merge:
            # merge query must always have merge_query_params (fail fast)
            mqp = q.merge_query_params
            if mqp is None:
                raise ValueError("The merge query must have MergeQueryParams.")
            # base read permission
            if not UtilQuery.can_read(mqp.base, collection_permissions):
                return False
            # source read permission
            for s in mqp.source:
                if not UtilQuery.can_read(s, collection_permissions):
                    return False
            # serial base read permission (optional)
            if mqp.serial_base is not None and not UtilQuery.can_read(mqp.serial_base, collection_permissions):
                return False
            # output merge permission
            return UtilQuery._is_allowed(mqp.output, EnumQueryType.merge, collection_permissions)
        # copyCollection は複製元の読み取り権限と、複製先の権限が必要。
        if q.type == EnumQueryType.copyCollection:
            if q.copy_to is None:
                raise ValueError("The copyCollection query must have copy_to.")
            return (UtilQuery.can_read(q.target, collection_permissions)
                    and UtilQuery._is_allowed(q.copy_to, EnumQueryType.copyCollection, collection_permissions))
        # getSchema の "*" では、権限のあるコレクションだけを返す。
        if q.type == EnumQueryType.getSchema and q.target == "*":
            return True
        # non-merge query
        if q.target not in collection_permissions:
            return False
        p: Permission = collection_permissions[q.target]
        if q.type not in p.allows:
            return False
        if p.deny_regex and UtilQuery._has_regex(q.query_node):
            return False
        # 重複の有無や既存データ返却から既存の値を推測・取得できるため、読み取り権限が必要。
        if (q.skip_duplicate_keys is not None or q.type == EnumQueryType.upsert) and not UtilQuery.can_read(
                q.target, collection_permissions):
            return False
        # aggregate の結合先は読み取り権限が必要。結合先の deny_regex も尊重する。
        has_regex = UtilQuery._has_regex(q.query_node)
        for j in q.joins or []:
            if not UtilQuery.can_read(j.collection, collection_permissions):
                return False
            if collection_permissions[j.collection].deny_regex and has_regex:
                return False
        return True

    @staticmethod
    def can_read(collection: str, perms: Dict[str, Permission]) -> bool:
        """
        (en) Returns whether the search or searchOne permission on the collection is given.
        (ja) コレクションの search または searchOne の権限があるかどうかを返します。
        """
        p = perms.get(collection)
        if p is None:
            return False
        return EnumQueryType.search in p.allows or EnumQueryType.searchOne in p.allows

    @staticmethod
    def _has_regex(node: Optional[QueryNode]) -> bool:
        if isinstance(node, (AndNode, OrNode)):
            return any(UtilQuery._has_regex(c) for c in node.conditions)
        if isinstance(node, NotNode):
            return UtilQuery._has_regex(node.condition)
        return isinstance(node, FieldMatchesRegex)

    @staticmethod
    def _is_allowed(collection: str, type_: EnumQueryType, perms: Dict[str, Permission]) -> bool:
        p = perms.get(collection)
        if p is None:
            return False
        return type_ in p.allows
