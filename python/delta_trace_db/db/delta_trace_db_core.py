# coding: utf-8
from threading import RLock
from typing import Any, Dict, List, Callable, Optional, override

from file_state_manager.cloneable_file import CloneableFile

from delta_trace_db.query.raw_query_builder import RawQueryBuilder
from delta_trace_db.db.delta_trace_db_collection import Collection
from delta_trace_db.db.util_copy import UtilCopy
from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.db.util_result import UtilResult
from delta_trace_db.db.util_schema import UtilSchema
from delta_trace_db.dsl.merge_source_index import MergeSourceIndex
from delta_trace_db.dsl.util_dsl_evaluator import UtilDslEvaluator
from delta_trace_db.query.util_compare import UtilCompare
from delta_trace_db.query.util_field import UtilField
from delta_trace_db.query.cause.permission import Permission
from delta_trace_db.query.enum_query_type import EnumQueryType
from delta_trace_db.query.dry_run_query import DryRunQuery
from delta_trace_db.query.dry_run_result import DryRunResult
from delta_trace_db.query.query import Query
from delta_trace_db.query.query_execution_result import QueryExecutionResult
from delta_trace_db.query.query_result import QueryResult
from delta_trace_db.query.transaction_query import TransactionQuery
from delta_trace_db.query.transaction_query_result import TransactionQueryResult
from delta_trace_db.query.util_query import UtilQuery
from delta_trace_db.query.util_warning import UtilWarning
from delta_trace_db.query.util_csv import CsvFormatError, UtilCsv
import logging

_logger = logging.getLogger(__name__)


class DeltaTraceDatabase(CloneableFile):
    class_name = "DeltaTraceDatabase"
    version = "16"

    def __init__(self):
        """
        (en) It is an in-memory database that takes into consideration the
        safety of various operations.
        It was created with the assumption that in addition to humans,
        AI will also be the main users.

        (ja) 様々な操作の安全性を考慮したインメモリデータベースです。
        人間以外で、AIも主な利用者であると想定して作成しています。
        """
        super().__init__()
        self._collections: Dict[str, Collection] = {}
        self._lock = RLock()  # execute_query / execute_transaction_query 共通

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "DeltaTraceDatabase":
        """
        (en) Restore this object from the dictionary.
        src is copied, so later changes to the database do not affect it.

        (ja) このオブジェクトを辞書から復元します。
        srcはコピーされるため、復元後にデータベースを変更してもsrcは変わりません。

        Parameters
        ----------
        src : Dict[str, Any]
            A dictionary made with toDict of this class.

        Raises
        ------
        ValueError
            Throws on ValueError if the src is invalid format.
        """
        instance = cls()
        instance._collections = cls._parse_collections(src)
        return instance

    @staticmethod
    def _parse_collections(src: Dict[str, Any]) -> Dict[str, Collection]:
        """
        (en) Restoring database data from JSON.

        (ja) データベースのJSONからの復元処理。

        Parameters
        ----------
        src : Dict[str, Any]
            A dictionary made with toDict of this class.

        Raises
        ------
        ValueError
            Throws on ValueError if the src is invalid format.
        """
        cols = src.get("collections")
        if not isinstance(cols, dict):
            raise ValueError("Invalid format: 'collections' should be a dict")
        result: Dict[str, Collection] = {}
        for key, value in cols.items():
            if not isinstance(value, dict):
                raise ValueError("Invalid format: target is not a dict")
            result[key] = Collection.from_dict(value)
        return result

    def collection(self, name: str) -> Collection:
        """
        (en) If the specified collection exists, it will be retrieved.
        If it does not exist, a new one will be created and retrieved.
        Normally you should not call this directly, but rather operate via queries.

        (ja) 指定のコレクションが存在すればそれを取得し、
        存在しなければ新しく作成して取得します。
        通常は直接これを呼び出さず、クエリ経由で操作してください。

        Parameters
        ----------
        name : str
            The collection name.
        """
        with self._lock:
            if name in self._collections:
                return self._collections[name]
            col = Collection()
            self._collections[name] = col
            return col

    def find_collection(self, name: str) -> Optional[Collection]:
        """
        (en) Find the specified collection.
        Returns it if it exists, otherwise returns None.

        (ja) 指定のコレクションを検索します。
        存在すれば返し、存在しなければ None を返します。

        Parameters
        ----------
        name : str
            The collection name.
        """
        with self._lock:
            return self._collections.get(name)

    def remove_collection(self, name: str) -> None:
        """
        (en) Deletes the specified collection.
        If a collection with the specified name does not exist, this does nothing.

        (ja) 指定のコレクションを削除します。
        指定の名前のコレクションが存在しなかった場合は何もしません。

        Parameters
        ----------
        name : str
            The collection name.

        Raises
        ------
        ValueError
            例外が発生する条件があれば説明。
        """
        with self._lock:
            self._collections.pop(name, None)

    def collection_to_dict(self, name: str) -> Optional[Dict[str, Any]]:
        """
        (en) Saves individual collections as dictionaries.
        For example, you can use this if you want to store a specific collection
        in an encrypted format.
        If you specify a collection that does not exist, null is returned.

        (ja) 個別のコレクションを辞書として保存します。
        特定のコレクション単位で暗号化して保存したいような場合に利用できます。
        存在しないコレクションを指定した場合はnullが返されます。

        Parameters
        ----------
        name : str
            The collection name.
        """
        with self._lock:
            collection = self._collections.get(name)
            return collection.to_dict() if collection is not None else None

    def collection_from_dict(self, name: str, src: Dict[str, Any]) -> Collection:
        """
        (en) Restores a specific collection from a dictionary, re-registers it,
        and retrieves it.
        If a collection with the same name already exists, it will be overwritten.
        This is typically used to restore data saved with collectionToDict.


        (ja) 特定のコレクションを辞書から復元して再登録し、取得します。
        既存の同名のコレクションが既にある場合は上書きされます。
        通常は、collectionToDictで保存したデータを復元する際に使用します。

        Parameters
        ----------
        name : str
            The collection name.
        src : Dict[str, Any]
            A dictionary made with collectionToDict of this class.

        Raises
        ------
        ValueError
            Throws on ValueError if the src is invalid format.
        """
        with self._lock:
            col = Collection.from_dict(src)
            self._collections[name] = col
            return col

    def collection_from_dict_keep_listener(self, name: str, src: Dict[str, Any]) -> Collection:
        """
        (en) Restores a specific collection from a dictionary, re-registers it,
        and retrieves it.
        If a collection with the same name already exists, it will be overwritten.
        This is typically used to restore data saved with collection_to_dict.
        This method preserves existing listeners when overwriting the specified
        collection.

        (ja) 特定のコレクションを辞書から復元して再登録し、取得します。
        既存の同名のコレクションが既にある場合は上書きされます。
        通常は、collection_to_dictで保存したデータを復元する際に使用します。
        このメソッドでは、指定されたコレクションの上書き時、既存のリスナが維持されます。

        Parameters
        ----------
        name : str
            The collection name.
        src : Dict[str, Any]
            A dictionary made with collectionToDict of this class.

        Raises
        ------
        ValueError
            Throws on ValueError if the src is invalid format.
        """
        with self._lock:
            col = Collection.from_dict(src)
            listeners_buf = None
            named_listeners_buf = None
            if name in self._collections:
                listeners_buf = self._collections[name].listeners
                named_listeners_buf = self._collections[name].named_listeners
            self._collections[name] = col
            if listeners_buf is not None:
                col.listeners = listeners_buf
            if named_listeners_buf is not None:
                col.named_listeners = named_listeners_buf
            return col

    @override
    def clone(self) -> "DeltaTraceDatabase":
        with self._lock:
            return DeltaTraceDatabase.from_dict(self.to_dict())

    @property
    def raw(self) -> Dict[str, Collection]:
        """
        (en) Returns the stored contents as a reference.
        Be careful as it is dangerous to edit it directly.

        (ja) 保持している内容を参照として返します。
        直接編集すると危険なため注意してください。
        """
        return self._collections

    @override
    def to_dict(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "className": self.class_name,
                "version": self.version,
                "collections": {k: v.to_dict() for k, v in self._collections.items()},
            }

    def add_listener(self, target: str, cb: Callable[[], None], name: Optional[str] = None):
        """
        (en) This is a callback setting function that can be used when linking
        the UI and DB.
        The callback set here will be called when the contents of the [target]
        collection are changed.
        In other words, if you register it, you will be able to update the screen,
        etc. when the contents of the DB change.
        Normally you would register it in initState and then use removeListener
        to remove it when disposing.
        If you use this on the server side, it may be a good idea to set up a
        function that writes the backup to storage.
        Please note that notifications will not be restored even if the DB is
        deserialized. You will need to set them every time.

        (ja) UIとDBを連携する際に利用できる、コールバックの設定関数です。
        ここで設定したコールバックは、[target]のコレクションの内容が変更されると呼び出されます。
        つまり、登録しておくとDBの内容変更時に画面更新等ができるようになります。
        通常はinitStateで登録し、dispose時にremoveListenerを使って解除してください。
        これをサーバー側で使用する場合は、バックアップをストレージに書き込む関数などを設定
        するのも良いかもしれません。
        なお、通知に関してはDBをデシリアライズしても復元されません。毎回設定する必要があります。

        Parameters
        ----------
        target : str
            The target collection name.
        cb : Callable[[], None]
            The function to execute when the DB is changed.
        name : Optional[str]
            If you set a non-null value, a listener will be registered with that name.
            Setting a name is useful if you want to be more precise about registration and release.
        """
        with self._lock:
            self.collection(target).add_listener(cb, name=name)

    def remove_listener(self, target: str, cb: Callable[[], None], name: Optional[str] = None):
        """
        (en) This function is used to cancel the set callback.
        Call it in the UI using dispose etc.

        (ja) 設定したコールバックを解除するための関数です。
        UIではdisposeなどで呼び出します。

        Parameters
        ----------
        target : str
            The target collection name.
        cb : Callable[[], None]
            The function for which you want to cancel the notification.
        name : Optional[str]
            If you registered with a name when you added Listener, you must unregister with the same name.
        """
        with self._lock:
            col = self.find_collection(target)
            if col is not None:
                col.remove_listener(cb, name=name)

    def execute_query_object(self, query: Any,
                             collection_permissions: Optional[Dict[str, Permission]] = None) -> QueryExecutionResult:
        """
        (en) Executes a query of any type.
        This function can execute a regular query, a transactional query,
        or a Dict of any of these.
        Server side, verify that the call is legitimate
        (e.g. by checking the JWT and/or the caller's user permissions)
        before making this call.

        (ja) 型を問わずにクエリを実行します。
        この関数は、通常のクエリ、トランザクションクエリ、
        またはそれらをDictにしたもののいずれでも実行できます。
        サーバーサイドでは、この呼び出しの前に正規の呼び出しであるかどうかの
        検証(JWTのチェックや呼び出し元ユーザーの権限のチェック)を行ってください。

        Parameters
        ----------
        query : Any
            Query, TransactionQuery, DryRunQuery, or Dict.
        collection_permissions: Optional[Dict[str, Permission]]
            Collection level operation permissions for the executing user. This is an optional argument for the server,
            the key is the target collection name. Use null on the frontend, if this is null then everything is allowed.

        Raises
        ------
        ValueError
            Throws on ValueError if the query is unsupported type.
        """
        with self._lock:  # 排他制御
            if isinstance(query, Query):
                return self.execute_query(query, collection_permissions=collection_permissions)
            elif isinstance(query, TransactionQuery):
                return self.execute_transaction_query(query, collection_permissions=collection_permissions)
            elif isinstance(query, DryRunQuery):
                return self.execute_dry_run(query, collection_permissions=collection_permissions)
            elif isinstance(query, dict):
                if query.get("className") == "Query":
                    q = Query.from_dict(query)
                    # DBの変更後に例外が出ないよう、警告は実行前に作る。
                    warnings = (UtilWarning.unknown_keys(query, Query(target="", type_=q.type).to_dict())
                                if q.with_warnings else [])
                    r = self.execute_query(q, collection_permissions=collection_permissions)
                    if warnings:
                        r.warnings = warnings + (r.warnings or [])
                    return r
                elif query.get("className") == "DryRunQuery":
                    return self.execute_dry_run(DryRunQuery.from_dict(query),
                                                collection_permissions=collection_permissions)
                elif query.get("className") == "TransactionQuery":
                    return self.execute_transaction_query(TransactionQuery.from_dict(query),
                                                          collection_permissions=collection_permissions)
                else:
                    raise ValueError("Unsupported query class")
            else:
                raise ValueError("Unsupported query type")

    def execute_query(self, q: Query, collection_permissions: Optional[Dict[str, Permission]] = None) -> QueryResult:
        """
        (en) Execute the query.
        Server side, verify that the call is legitimate
        (e.g. by checking the JWT and/or the caller's user permissions)
        before making this call.

        (ja) クエリを実行します。
        サーバーサイドでは、この呼び出しの前に正規の呼び出しであるかどうかの
        検証(JWTのチェックや呼び出し元ユーザーの権限のチェック)を行ってください。

        Parameters
        ----------
        q : Query
            The query.
        collection_permissions: Optional[Dict[str, Permission]]
            Collection level operation permissions for the executing user. This is an optional argument for the server,
            the key is the target collection name. Use null on the frontend, if this is null then everything is allowed.
        """
        with self._lock:
            warnings: List[Dict[str, Any]] = []
            if q.with_warnings:
                # 更新で項目が増えたり、削除で無くなったりする前に調べる。
                try:
                    if UtilQuery.check_permissions(q=q, collection_permissions=collection_permissions):
                        warnings = UtilWarning.check(q, self._collections, collection_permissions)
                    else:
                        warnings = UtilWarning.not_permitted(q, collection_permissions or {})
                except Exception:
                    _logger.error("execute_query: Checking for warnings failed", exc_info=True)
            r = self._execute_query(q, collection_permissions)
            if r.is_truncated and not r.result:
                warnings.append({"code": "resultTooLarge", "where": "maxResultBytes", "name": "maxResultBytes",
                                 "message": "Even the first item is larger than maxResultBytes. "
                                            "Select fields with resultFields, or use a larger value."})
            r.warnings = warnings or None
            return r

    def _execute_query(self, q: Query, collection_permissions: Optional[Dict[str, Permission]]) -> QueryResult:
        """
        (en) Executes the query without checking for warnings.

        (ja) 警告を調べずに、クエリを実行します。
        """
        with self._lock:  # 単体クエリもここで排他
            try:
                # パーミッションのチェック
                if not UtilQuery.check_permissions(q=q, collection_permissions=collection_permissions):
                    return QueryResult(
                        is_success=False,
                        target=q.target,
                        type_=q.type,
                        result=[],
                        db_length=-1,
                        update_count=0,
                        hit_count=0,
                        error_message="Operation not permitted."
                    )
                # CSV はコレクションの作成前に変換し、不正なら何も変更せずに失敗を返す。
                if q.type in (EnumQueryType.addCsv, EnumQueryType.clearAddCsv):
                    try:
                        items = UtilCsv.to_items(q.csv_text)
                    except CsvFormatError as e:
                        existing = self._collections.get(q.target)
                        return QueryResult(
                            is_success=False,
                            target=q.target,
                            type_=q.type,
                            result=[],
                            db_length=existing.length if existing is not None else 0,
                            update_count=0,
                            hit_count=0,
                            error_message=str(e)
                        )
                    q = q.clone()
                    q.add_data = items
                is_exist_col = q.target in self._collections
                # コレクションが存在しなければ、登録しない空のコレクションで処理する。
                # 追加系のクエリだけが、成功した場合にそれを登録する。
                can_create = q.type in (
                    EnumQueryType.add,
                    EnumQueryType.addCsv,
                    EnumQueryType.clearAdd,
                    EnumQueryType.clearAddCsv,
                    EnumQueryType.upsert,
                )
                col = self._collections.get(q.target)
                if col is None:
                    col = Collection()
                match q.type:
                    case EnumQueryType.add:
                        r = col.add_all(q)
                    case EnumQueryType.update:
                        r = col.update(q, is_single_target=False)
                    case EnumQueryType.updateOne:
                        r = col.update(q, is_single_target=True)
                    case EnumQueryType.delete:
                        r = col.delete(q)
                    case EnumQueryType.deleteOne:
                        r = col.delete_one(q)
                    case EnumQueryType.search:
                        r = col.search(q)
                    case EnumQueryType.searchOne:
                        r = col.search_one(q)
                    case EnumQueryType.getAll:
                        r = col.get_all(q)
                    case EnumQueryType.conformToTemplate:
                        r = col.conform_to_template(q)
                    case EnumQueryType.renameField:
                        r = col.rename_field(q)
                    case EnumQueryType.count:
                        r = col.count(q)
                    case EnumQueryType.clear:
                        r = col.clear(q)
                    case EnumQueryType.clearAdd:
                        r = col.clear_add(q)
                    case EnumQueryType.removeCollection:
                        if is_exist_col:
                            r = QueryResult(
                                is_success=True,
                                target=q.target,
                                type_=q.type,
                                result=[],
                                db_length=0,
                                update_count=1,
                                hit_count=0,
                                error_message=None)
                        else:
                            r = QueryResult(
                                is_success=True,
                                target=q.target,
                                type_=q.type,
                                result=[],
                                db_length=0,
                                update_count=0,
                                hit_count=0,
                                error_message=None)
                        self.remove_collection(name=q.target)
                    case EnumQueryType.merge:
                        r = self._execute_merge_query(q=q)
                    case EnumQueryType.copyCollection:
                        r = self._execute_copy_collection_query(q=q)
                    case EnumQueryType.mask:
                        r = col.mask(q)
                    case EnumQueryType.getKeys:
                        r = col.get_keys(q)
                    case EnumQueryType.getSchema:
                        r = self._execute_get_schema_query(q, collection_permissions)
                    case EnumQueryType.aggregate:
                        r = col.aggregate(q, join_sources={
                            j.collection: self._collections[j.collection].raw
                            for j in (q.joins or []) if j.collection in self._collections
                        })
                    case EnumQueryType.addCsv:
                        r = col.add_all(q)
                    case EnumQueryType.clearAddCsv:
                        r = col.clear_add(q)
                    case EnumQueryType.patch:
                        r = col.patch(q, is_single_target=False)
                    case EnumQueryType.patchOne:
                        r = col.patch(q, is_single_target=True)
                    case EnumQueryType.upsert:
                        r = col.upsert(q)
                    case EnumQueryType.searchText:
                        r = col.search_text(q)
                # must_affect_at_least_oneの判定。
                if q.type in (
                        EnumQueryType.add,
                        EnumQueryType.update,
                        EnumQueryType.updateOne,
                        EnumQueryType.delete,
                        EnumQueryType.deleteOne,
                        EnumQueryType.conformToTemplate,
                        EnumQueryType.renameField,
                        EnumQueryType.clear,
                        EnumQueryType.clearAdd,
                        EnumQueryType.removeCollection,
                        EnumQueryType.merge,
                        EnumQueryType.addCsv,
                        EnumQueryType.clearAddCsv,
                        EnumQueryType.copyCollection,
                        EnumQueryType.mask,
                        EnumQueryType.patch,
                        EnumQueryType.patchOne,
                        EnumQueryType.upsert
                ):
                    if q.must_affect_at_least_one and r.update_count == 0 and r.is_success:
                        if q.type == EnumQueryType.merge:
                            # 失敗として扱うため、作成した空の出力コレクションを残さない。
                            self.remove_collection(q.merge_query_params.output)
                        return QueryResult(
                            is_success=False,
                            target=q.target,
                            type_=q.type,
                            result=[],
                            db_length=len(col.raw),
                            update_count=0,
                            hit_count=r.hit_count,
                            error_message="No data matched the condition (mustAffectAtLeastOne=True)"
                        )
                if can_create and not is_exist_col and r.is_success:
                    self._collections[q.target] = col
                return r
            except ValueError:
                # ここでは安全なメッセージのみを外部に返す
                _logger.error("execute_query ArgumentError", exc_info=True)
                return QueryResult(
                    is_success=False,
                    target=q.target,
                    type_=q.type,
                    result=[],
                    db_length=-1,
                    update_count=0,
                    hit_count=0,
                    error_message=UtilQuery.missing_parameter(q) or UtilQuery.wrong_kind(q) or "execute_query ArgumentError"
                )
            except Exception:
                _logger.error("execute_query Unexpected Error", exc_info=True)
                return QueryResult(
                    is_success=False,
                    target=q.target,
                    type_=q.type,
                    result=[],
                    db_length=-1,
                    update_count=0,
                    hit_count=0,
                    error_message=UtilQuery.missing_parameter(q) or UtilQuery.wrong_kind(q) or "execute_query Unexpected Error",
                )

    def _execute_get_schema_query(self, q: Query,
                                  collection_permissions: Optional[Dict[str, Permission]]) -> QueryResult:
        """
        (en) Run getSchema query. The examples are included only if the user can search the collection.

        (ja) getSchemaクエリを実行します。値の例は、利用者がコレクションを検索できる場合だけ含めます。
        """
        p = collection_permissions
        if q.target != "*":
            names = [q.target] if q.target in self._collections else []
        else:
            names = [n for n in self._collections
                     if p is None or (n in p and EnumQueryType.getSchema in p[n].allows)]
        rows, is_truncated = UtilResult.to_rows(q, [
            UtilSchema.collect(n, self._collections[n].raw, q.limit, p is None or UtilQuery.can_read(n, p))
            for n in names])
        length = sum(self._collections[n].length for n in names)
        return QueryResult(True, q.target, q.type, rows, length, 0, length, is_truncated=is_truncated)

    def execute_dry_run(self, q: DryRunQuery,
                        collection_permissions: Optional[Dict[str, Permission]] = None) -> DryRunResult:
        """
        (en) Returns what the query would change, without changing the database.
        The query is executed on a copy, so the result is the same as that of the real
        execution. Listeners are not called and serial numbers are not consumed.
        The same permissions as for the real execution are required.
        The changed items are returned only if the user can search the collection.

        (ja) データベースを変えずに、クエリで何が変わるかを返します。
        写しに対して実行するため、結果は本当に実行した場合と同じです。
        リスナーは呼ばれず、連番も進みません。必要な権限は、本当に実行する場合と同じです。
        変わる要素は、利用者がコレクションを検索できる場合だけ返します。

        Parameters
        ----------
        q: DryRunQuery
            The query to check.
        collection_permissions: Optional[Dict[str, Permission]]
            The permissions of the user, the same as for execute_query.
        """
        with self._lock:
            queries = q.query.queries if isinstance(q.query, TransactionQuery) else [q.query]
            names: Dict[str, None] = {}
            is_nested = False
            for i in queries:
                names.update(dict.fromkeys([i.target] + [j.collection for j in i.joins or []]))
                if i.copy_to is not None:
                    names[i.copy_to] = None
                if i.merge_query_params is not None:
                    m = i.merge_query_params
                    names.update(dict.fromkeys([m.base, *m.source, m.output] + (
                        [m.serial_base] if m.serial_base is not None else [])))
                is_nested = is_nested or i.type in (EnumQueryType.mask, EnumQueryType.patch, EnumQueryType.patchOne)
            db = DeltaTraceDatabase()
            db._collections = dict(self._collections)  # クエリが変えないコレクションは、写さずに参照する。
            copies: Dict[str, List[Dict[str, Any]]] = {}
            for name in names:
                col = self._collections.get(name)
                if col is not None:
                    # 直下の項目だけを変える種類のクエリでは、要素の1階層だけを写せば足りる。
                    copies[name] = [UtilCopy.jsonable_deep_copy(i) if is_nested else dict(i) for i in col.raw]
                    db._collections[name] = Collection.from_data(list(copies[name]), col.get_serial_num())
            r = db.execute_query_object(q.query, collection_permissions=collection_permissions)
            changes = []
            if r.is_success:
                for name in names:
                    can_read = collection_permissions is None or UtilQuery.can_read(name, collection_permissions)
                    c = self._diff(name, self._collections.get(name), copies.get(name, []),
                                   db._collections.get(name), q.example_limit if can_read else 0)
                    if c is not None:
                        changes.append(c)
            return DryRunResult(r, changes)

    @staticmethod
    def _diff(name: str, old: Optional[Collection], copies: List[Dict[str, Any]], new: Optional[Collection],
              example_limit: int) -> Optional[Dict[str, Any]]:
        """
        (en) Returns the difference made by a dry run, or None if there is none.

        (ja) 試し実行で生じた違いを返します。違いが無ければ None を返します。
        """
        count = {"added": 0, "changed": 0, "deleted": 0}
        examples: List[Dict[str, Any]] = []

        def add(kind: str, before: Optional[Dict[str, Any]], after: Optional[Dict[str, Any]]) -> None:
            count[kind] += 1
            if len(examples) < example_limit:
                examples.append(UtilCopy.jsonable_deep_copy({"before": before, "after": after}))

        new_items = new.raw if new is not None else []
        rest = {id(i) for i in new_items}
        for before, after in zip(old.raw if old is not None else [], copies):
            if id(after) not in rest:
                add("deleted", before, None)
            elif not DeltaTraceDatabase._is_same_item(before, after):
                add("changed", before, after)
        known = {id(i) for i in copies}
        for item in new_items:
            if id(item) not in known:
                add("added", None, item)
        is_created, is_removed = old is None and new is not None, old is not None and new is None
        if not any(count.values()) and not is_created and not is_removed:
            return None
        return {"collection": name, **count, "isCreated": is_created, "isRemoved": is_removed, "examples": examples}

    @staticmethod
    def _is_same_item(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
        if len(a) != len(b):
            return False
        for k, v in a.items():
            if k not in b:
                return False
            w = b[k]
            # NaN 同士は同じ値として扱う。
            if v is not w and not UtilCompare.equals(UtilNonFinite.encode(v, strict=False),
                                                     UtilNonFinite.encode(w, strict=False)):
                return False
        return True

    def execute_transaction_query(self, q: TransactionQuery,
                                  collection_permissions: Optional[
                                      Dict[str, Permission]] = None) -> TransactionQueryResult:
        """
        (en) Execute the transaction query.
        Server side, verify that the call is legitimate
        (e.g. by checking the JWT and/or the caller's user permissions)
        before making this call.
        During a transaction, after all operations are completed successfully,
        if there is a listener callback for each collection, it will be invoked.
        If there is a failure, nothing will be done.
        removeCollection, merge and copyCollection queries cannot be executed and
        will return an error message if they are included in a transaction.

        (ja) トランザクションクエリを実行します。
        サーバーサイドでは、この呼び出しの前に正規の呼び出しであるかどうかの
        検証(JWTのチェックや呼び出し元ユーザーの権限のチェック)を行ってください。
        トランザクション時は、全ての処理が正常に完了後、各コレクションに
        リスナーのコールバックがあれば起動し、失敗の場合はなにもしません。
        removeCollection、merge、copyCollectionクエリは実行できず、
        トランザクションに含まれる場合はエラーメッセージが返されます。

        Parameters
        ----------
        q : Query
            The query.
        collection_permissions: Optional[Dict[str, Permission]]
            Collection level operation permissions for the executing user. This is an optional argument for the server,
            the key is the target collection name. Use null on the frontend, if this is null then everything is allowed.
        """
        with self._lock:  # トランザクション全体で排他
            # 許可されていないクエリが混ざっていないか調査し、混ざっていたら失敗にする。
            for i in q.queries:
                if i.type in (EnumQueryType.removeCollection, EnumQueryType.merge, EnumQueryType.copyCollection):
                    return TransactionQueryResult(is_success=False, results=[],
                                                  error_message="The query contains a type that is not permitted to be executed within a transaction.")
            # トランザクション付き処理を開始。
            results: List[QueryResult] = []
            buff: Dict[str, Collection] = {}
            non_exist_targets: set[str] = set()
            try:
                # 先に全ての clone() を完了してからトランザクションモードに切り替えることで、
                # clone() の途中で例外が起きても他コレクションがトランザクションモードのまま残らないようにする。
                for i in q.queries:
                    if i.target in buff:
                        continue
                    else:
                        t_collection = self.find_collection(i.target)
                        if t_collection is not None:
                            buff[i.target] = t_collection.clone()
                        else:
                            non_exist_targets.add(i.target)
                for key in buff.keys():
                    target_col = self.find_collection(key)
                    if target_col is not None:
                        target_col.change_transaction_mode(True)
                try:
                    for i in q.queries:
                        results.append(self.execute_query(i, collection_permissions=collection_permissions))
                except Exception:
                    _logger.error("execute_transaction_query: Transaction failed", exc_info=True)
                    return self._rollback_collections(buff=buff, non_exist_targets=non_exist_targets)

                # rollback if any query failed
                if any(not r.is_success for r in results):
                    return self._rollback_collections(buff=buff, non_exist_targets=non_exist_targets)

                # リスナーの中で別のトランザクションが実行されても通知が失われないように、
                # 先に全てのコレクションのトランザクションモードを解除する。
                need_callback_collections: List[str] = []
                for key in buff.keys():
                    col = self.collection(key)
                    if col.run_notify_listeners_in_transaction:
                        need_callback_collections.append(key)
                    col.change_transaction_mode(False)
                # commit: notify listeners
                for key in need_callback_collections:
                    # リスナーの中で削除されたコレクションは作り直さない。
                    target_col = self.find_collection(key)
                    if target_col is not None:
                        target_col.notify_listeners()
                return TransactionQueryResult(is_success=True, results=results)
            except Exception:
                for key in buff.keys():
                    target_col = self.find_collection(key)
                    if target_col is not None:
                        target_col.change_transaction_mode(False)
                _logger.error("execute_transaction_query: Transaction failed", exc_info=True)
                return TransactionQueryResult(is_success=False, results=[], error_message="Unexpected Error")

    def _rollback_collections(self,
                              buff: dict[str, Collection],
                              non_exist_targets: set[str],
                              ) -> TransactionQueryResult:
        """
        (en) Rollback db.

        (ja) DBをロールバックします。

        Parameters
        ----------
        buff: dict[str, Collection]
            The copies of the collections made before the operation.
        non_exist_targets: set[str]
            A list of collections that did not exist before the operation.
        """
        # DBの変更を元に戻す。
        # 利用者が collection() で受け取ったものが古くならないように、オブジェクトは置き換えない。
        for key, backup in buff.items():
            col = self.collection(key)
            col.restore(backup)
            # 念のため確実に false にする。
            col.change_transaction_mode(False)
        # 操作前に存在しなかったコレクションは削除する。
        for key in non_exist_targets:
            self.remove_collection(key)
        _logger.error("execute_transaction_query: Transaction failed", exc_info=True)
        return TransactionQueryResult(
            is_success=False,
            results=[],
            error_message="Transaction failed",
        )

    def _execute_copy_collection_query(self, q: Query) -> QueryResult:
        """
        (en) Run copyCollection query.

        (ja) コレクションの複製クエリを実行します。

        Parameters
        ----------
        q: Query
            The query.
        """
        source = self.find_collection(q.target)
        error_message = None
        if not isinstance(q.copy_to, str):
            error_message = "Argument error"
        elif source is None:
            error_message = "The target collection does not exist."
        elif self.find_collection(q.copy_to) is not None:
            error_message = "The copyTo collection already exists."
        else:
            self._collections[q.copy_to] = source.clone()
        return QueryResult(
            is_success=error_message is None,
            target=q.target,
            type_=q.type,
            result=[],
            db_length=source.length if source is not None else 0,
            update_count=1 if error_message is None else 0,
            hit_count=0,
            error_message=error_message,
        )

    def _execute_merge_query(self, q: Query) -> QueryResult:
        """
        (en) Run merge query.

        (ja) マージクエリを実行します。

        Parameters
        ----------
        q: Query
            The query.
        """
        mqp = q.merge_query_params
        if mqp is None:
            return QueryResult(
                is_success=False,
                target=q.target,
                type_=q.type,
                result=[],
                db_length=0,
                update_count=0,
                hit_count=0,
                error_message="Argument error",
            )
        # 捜査対象コレクションの存在チェック
        if self.find_collection(mqp.base) is None:
            return QueryResult(
                is_success=False,
                target=q.target,
                type_=q.type,
                result=[],
                db_length=0,
                update_count=0,
                hit_count=0,
                error_message="Base collection does not exist.",
            )
        if mqp.source:
            for col_name in mqp.source:
                if self.find_collection(col_name) is None:
                    return QueryResult(
                        is_success=False,
                        target=q.target,
                        type_=q.type,
                        result=[],
                        db_length=0,
                        update_count=0,
                        hit_count=0,
                        error_message="Source collection does not exist.",
                    )
        if mqp.serial_base is not None:
            if self.find_collection(mqp.serial_base) is None:
                return QueryResult(
                    is_success=False,
                    target=q.target,
                    type_=q.type,
                    result=[],
                    db_length=0,
                    update_count=0,
                    hit_count=0,
                    error_message="Serial base collection does not exist.",
                )
        # フラグの設定がおかしい場合はエラー
        if len(mqp.source) != len(mqp.source_keys):
            return QueryResult(
                is_success=False,
                target=q.target,
                type_=q.type,
                result=[],
                db_length=0,
                update_count=0,
                hit_count=0,
                error_message="The relationKey or relationKeys setting is invalid.",
            )
        # 既に出力先コレクションが存在するならエラー
        if self.find_collection(mqp.output) is not None:
            return QueryResult(
                is_success=False,
                target=q.target,
                type_=q.type,
                result=[],
                db_length=0,
                update_count=0,
                hit_count=0,
                error_message="The output collection already exists.",
            )
        try:
            # DSLを解釈しながら新しいデータを生成
            new_data = []
            # マージ元データ取得
            base_collection = self.find_collection(mqp.base).raw
            sources = [MergeSourceIndex(self.find_collection(name).raw, key)
                       for name, key in zip(mqp.source, mqp.source_keys)]
            # テンプレート構造に沿ってDSLを実行
            for base_item in base_collection:
                v = UtilField.get_nested_field_value(base_item, mqp.relation_key)
                new_row = UtilDslEvaluator.run(
                    mqp.dsl_tmp,
                    base_item,
                    [s.find(v) for s in sources],
                )
                new_data.append(new_row)
            # 新しいコレクションとして追加
            if mqp.serial_base is not None:
                # シリアルナンバーを引き継ぐ
                # コピーにより、保存できなくなる深さの値をここで例外にする。
                self._collections[mqp.output] = Collection.from_data(
                    UtilCopy.jsonable_deep_copy(new_data),
                    self.find_collection(mqp.serial_base).get_serial_num(),
                )
            else:
                # serial_key 依存でシリアル追加
                added_result = (
                    self.collection(mqp.output)
                    .add_all(
                        RawQueryBuilder.add(
                            target=mqp.output,
                            raw_add_data=new_data,
                            serial_key=mqp.serial_key,
                        ).build()
                    )
                )
                if not added_result.is_success:
                    self.remove_collection(mqp.output)
                    return QueryResult(
                        is_success=False,
                        target=q.target,
                        type_=q.type,
                        result=[],
                        db_length=0,
                        update_count=0,
                        hit_count=0,
                        error_message=added_result.error_message,
                    )
            result_col = self.find_collection(mqp.output)
            length = result_col.length if result_col is not None else 0
            return QueryResult(
                is_success=True,
                target=q.target,
                type_=q.type,
                result=[],
                db_length=length,
                update_count=length,
                hit_count=0,
            )
        except Exception:
            # 途中で失敗した場合はロールバック
            if self.find_collection(mqp.output) is not None:
                self.remove_collection(mqp.output)
            _logger.error("execute_merge_query failed", exc_info=True)
            return QueryResult(
                is_success=False,
                target=q.target,
                type_=q.type,
                result=[],
                db_length=0,
                update_count=0,
                hit_count=0,
                error_message="Merge failed",
            )
