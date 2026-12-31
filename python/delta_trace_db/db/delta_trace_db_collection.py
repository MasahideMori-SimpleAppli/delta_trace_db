# coding: utf-8
import functools
from typing import Any, Callable, Dict, List, Set, Optional, override
from file_state_manager.cloneable_file import CloneableFile
from delta_trace_db.db.util_copy import UtilCopy
from delta_trace_db.db.util_duplicate import UtilDuplicate
from delta_trace_db.db.util_mask import UtilMask
from delta_trace_db.db.util_non_finite import UtilNonFinite
from delta_trace_db.db.util_paging import UtilPaging
from delta_trace_db.db.util_result import UtilResult
from delta_trace_db.db.util_text import MAX_TEXT_LENGTH, TextSearch, collect_text
from delta_trace_db.query.field_update import FieldUpdate
from delta_trace_db.query.nodes.query_node import QueryNode
from delta_trace_db.query.query import Query
from delta_trace_db.query.query_result import QueryResult
from delta_trace_db.query.util_field import UtilField
from delta_trace_db.query.aggregate.util_group import UtilGroup
from delta_trace_db.query.aggregate.util_join import UtilJoin
import logging

_logger = logging.getLogger(__name__)


class Collection(CloneableFile):
    class_name = "Collection"
    version = "17"

    def __init__(self):
        """
        (en) This class relates to the contents of each class in the DB.
        It implements operations on the DB.

        (ja) DB内のクラス単位の内容に関するクラスです。
        DBに対する操作などが実装されています。
        """
        super().__init__()
        self._data: List[Dict[str, Any]] = []
        self._serial_num: int = 0
        self.listeners: Set[Callable[[], None]] = set()
        self.named_listeners: Dict[str, Callable[[], None]] = {}
        self._is_transaction_mode: bool = False
        self.run_notify_listeners_in_transaction: bool = False

    @classmethod
    def from_data(cls, data: List[Dict[str, Any]], serial_num: int):
        """
        (en) Constructor for creating an object by adding data directly.

        (ja) 直接データを追加してオブジェクトを生成するためのクラスメソッド。

        Parameters
        ----------
        data: List[Dict[str, Any]]
            The Collection items.
        serial_num: int
            The serial number to be managed, starting with 0.
        """
        obj = cls()
        obj._data = data
        obj._serial_num = serial_num
        return obj

    def get_serial_num(self) -> int:
        """
        (en) Gets the value of the currently managed serial number.

        (ja) 現在管理中のシリアルナンバーの値を取得します。
        """
        return self._serial_num

    def change_transaction_mode(self, is_transaction_mode: bool):
        """
        (en) Called when switching to or from transaction mode.
        This is intended to be called only from DeltaTraceDB.
        Do not normally use this.

        (ja) トランザクションモードへの変更時、及び解除時に呼び出します。
        これはDeltaTraceDBからのみ呼び出されることを想定しています。
        通常は使用しないでください。

        Parameters
        ----------
        is_transaction_mode : bool
            If true, change to transaction mode.
        """
        self._is_transaction_mode = is_transaction_mode
        self.run_notify_listeners_in_transaction = False

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "Collection":
        """
        (en) Restore this object from the dictionary.
        src is copied, so later changes to this object do not affect it.

        (ja) このオブジェクトを辞書から復元します。
        srcはコピーされるため、復元後にこのオブジェクトを変更してもsrcは変わりません。

        Parameters
        ----------
        src : Dict[str, Any]
            A dictionary made with toDict of this class.
        """
        raw_data = src.get("data", [])
        if not isinstance(raw_data, list) or not all(isinstance(i, dict) for i in raw_data):
            raise ValueError("Invalid format: 'data' should be a list of dicts")
        serial_num = src.get("serialNum", 0)
        if isinstance(serial_num, bool) or not isinstance(serial_num, int):
            raise ValueError("Invalid format: 'serialNum' should be an int")
        instance = cls()
        # NaN などを表す辞書の1段を深さに数えないように、数値に戻してから調べる。
        try:
            instance._data = UtilCopy.jsonable_deep_copy(UtilNonFinite.decode_items(raw_data))
        except RecursionError:
            raise ValueError('Exceeded max allowed nesting depth') from None
        instance._serial_num = serial_num
        return instance

    @override
    def to_dict(self) -> Dict[str, Any]:
        return {
            "className": self.class_name,
            "version": self.version,
            "data": UtilNonFinite.encode(self._data),
            "serialNum": self._serial_num
        }

    @override
    def clone(self) -> "Collection":
        return Collection.from_data(UtilCopy.jsonable_deep_copy(self._data), self._serial_num)

    def restore(self, backup: "Collection") -> None:
        """
        (en) Restores the contents to those of a copy made with clone. The listeners are kept.
        This is intended to be called only from DeltaTraceDB, to roll back a transaction.
        Do not normally use this.

        (ja) cloneで作った写しの内容に戻します。リスナーは維持されます。
        これはトランザクションの巻き戻しのために、DeltaTraceDBからのみ呼び出されることを想定しています。
        通常は使用しないでください。

        Parameters
        ----------
        backup : Collection
            The copy. Its contents are moved to this object, so do not use it after this call.
        """
        self._data = backup._data
        self._serial_num = backup._serial_num

    @property
    def raw(self) -> List[Dict[str, Any]]:
        """
        (en) Returns the stored contents as a reference list.
        Be careful as it is dangerous to edit it directly.

        (ja) 保持している内容をリストの参照として返します。
        直接編集すると危険なため注意してください。
        """
        return self._data

    @property
    def length(self) -> int:
        """
        (en) Returns the number of data in the collection.

        (ja) コレクションのデータ数を返します。
        """
        return len(self._data)

    def add_listener(self, cb: Callable[[], None], name: Optional[str] = None):
        """
        (en) This is a callback setting function that can be used when linking
        the UI and DB.
        The callback set here will be called when the contents of this collection
        are changed.
        In other words, if you register it, you will be able to update the screen,
        etc. when the contents of the DB change.
        Normally you would register it in initState and then use removeListener
        to remove it when disposing.
        If you use this on the server side, it may be a good idea to set up a
        function that writes the backup to storage.
        Please note that notifications will not be restored even if the DB is
        deserialized. You will need to set them every time.

        Note: Listeners are not serialized. You must re-register them　each time after deserialization.

        (ja) UIとDBを連携する際に利用できる、コールバックの設定関数です。
        ここで設定したコールバックは、このコレクションの内容が変更されると呼び出されます。
        つまり、登録しておくとDBの内容変更時に画面更新等ができるようになります。
        通常はinitStateで登録し、dispose時にremoveListenerを使って解除してください。
        これをサーバー側で使用する場合は、バックアップをストレージに書き込む関数などを設定
        するのも良いかもしれません。
        なお、通知に関してはDBをデシリアライズしても復元されません。毎回設定する必要があります。

        注: リスナーはシリアライズされません。デシリアライズ後は毎回再登録する必要があります。

        Parameters
        ----------
        cb : Callable[[], None]
            The function to execute when the DB is changed.
        name : Optional[str]
            If you set a non-null value, a listener will be registered with that name.
            Setting a name is useful if you want to be more precise about registration and release.
        """
        if name is None:
            self.listeners.add(cb)
        else:
            self.named_listeners[name] = cb

    def remove_listener(self, cb: Callable[[], None], name: Optional[str] = None):
        """
        (en) This function is used to cancel the set callback.
        Call it in the UI using dispose etc.

        (ja) 設定したコールバックを解除するための関数です。
        UIではdisposeなどで呼び出します。

        Parameters
        ----------
        cb : Callable[[], None]
            The function for which you want to cancel the notification.
        name : Optional[str]
            If you registered with a name when you added Listener, you must unregister with the same name.
        """
        if name is None:
            self.listeners.discard(cb)
        else:
            self.named_listeners.pop(name, None)

    def notify_listeners(self):
        """
        (en) Executes a registered callback.

        (ja) 登録済みのコールバックを実行します。
        """
        if not self._is_transaction_mode:
            # リスナーの中で登録や解除ができるように、写しを処理する。
            # 途中で解除されたものは呼ばず、途中で登録されたものは次の通知から呼ぶ。
            listeners = list(self.listeners)
            named_listeners = list(self.named_listeners.items())
            for cb in listeners:
                if cb not in self.listeners:
                    continue
                try:
                    cb()
                except Exception:
                    _logger.error("Callback in listeners failed", exc_info=True)

            for name, named_cb in named_listeners:
                if self.named_listeners.get(name) != named_cb:
                    continue
                try:
                    named_cb()
                except Exception:
                    _logger.error("Callback in namedListeners failed", exc_info=True)
        else:
            self.run_notify_listeners_in_transaction = True

    def _evaluate(self, item: Dict[str, Any], node: QueryNode) -> bool:
        """
        (en) The evaluation function for the query.

        (ja) クエリの評価関数。

        Parameters
        ----------
        item : Dict[str, Any]
            Items (objects) to compare.
        node : QueryNode
            The node of the query to use for the comparison.

        Returns
        -------
        result : bool
            If true, the query matches the item.
        """
        return node.evaluate(item)

    def add_all(self, q: Query) -> QueryResult:
        """
        (en) Adds the data specified by the query.
        If the key specified by serialKey does not exist in the object being added, the operation will fail.
        If skipDuplicateKeys is specified, duplicate items are not added.

        (ja) クエリで指定されたデータを追加します。
        serialKeyで指定したキーが追加するオブジェクトに存在しない場合、操作は失敗します。
        skipDuplicateKeysを指定した場合、重複した要素は追加されません。

        Parameters
        ----------
        q: Query
            The query.
        """
        add_data = UtilCopy.jsonable_deep_copy(q.add_data)
        added_items = []
        skip_keys = q.skip_duplicate_keys
        if skip_keys is not None and (not skip_keys or q.serial_key in skip_keys):
            return QueryResult(False, q.target, q.type, [], len(self._data), 0, 0,
                               'skipDuplicateKeys must not be empty or contain the serialKey.')
        if q.serial_key is not None:
            # 対象キーの存在チェック
            for item in add_data:
                if q.serial_key not in item:
                    return QueryResult(
                        is_success=False,
                        target=q.target,
                        type_=q.type,
                        result=[],
                        db_length=len(self._data),
                        update_count=0,
                        hit_count=0,
                        error_message='The target serialKey does not exist',
                    )
        if skip_keys is not None:
            add_data = UtilDuplicate.skip_duplicates(add_data, self._data, skip_keys)
        if q.serial_key is not None:
            for item in add_data:
                serial_num = self._serial_num
                item[q.serial_key] = serial_num
                self._serial_num += 1
                self._data.append(item)
                if q.return_data:
                    added_items.append(item)
        else:
            self._data.extend(add_data)
            if q.return_data:
                added_items.extend(add_data)
        rows, is_truncated = UtilResult.to_rows(q, added_items)
        if add_data:
            self.notify_listeners()
        return QueryResult(True, q.target, q.type, rows, len(self._data), len(add_data), 0, is_truncated=is_truncated)

    def update(self, q: Query, is_single_target: bool) -> QueryResult:
        """
        (en) Updates the contents of all objects that match the query.
        Only provided parameters will be overwritten;
        unprovided parameters will remain unchanged.
        The parameters directly below will be updated.
        For example, if the original data is {"a": 0, "b": {"c": 1}},
        and you update it by data of {"b": {"d": 2}},
        the result will be {"a": 0, "b": {"d": 2}}.

        (ja) クエリーにマッチする全てのオブジェクトの内容を更新します。
        与えたパラメータのみが上書き対象になり、与えなかったパラメータは変化しません。
        直下のパラメータが更新対象になるため、
        例えば元のデータが {"a" : 0 , "b" : {"c" : 1} }の場合に、
        {"b" : {"d" : 2} }で更新すると、
        結果は {"a" : 0, "b" : {"d" : 2} } になります。

        Parameters
        ----------
        q: Query
            The query.
        is_single_target: bool
            If true, the target is single object.
        """
        targets = []
        for item in self._data:
            if self._evaluate(item, q.query_node):
                targets.append(item)
                if is_single_target:
                    break
        # 途中で失敗しても DB が変わらないように、変更の前に値と戻り値を用意する。
        overrides = [UtilCopy.jsonable_deep_copy(q.override_data, depth=1) for _ in targets]
        result, is_truncated = [], False
        if q.return_data:
            updated = [{**item, **override} for item, override in zip(targets, overrides)]
            result, is_truncated = UtilResult.to_rows(q, self._apply_sort(q=q, pre_r=updated))
        for item, override in zip(targets, overrides):
            item.update(override)
        if targets:
            # 要素が空ではないなら通知を発行。
            self.notify_listeners()
        return QueryResult(True, q.target, q.type, result, len(self._data), len(targets), len(targets),
                           is_truncated=is_truncated)

    def patch(self, q: Query, is_single_target: bool) -> QueryResult:
        """
        (en) Changes parts of the objects that match the query, by FieldUpdate.
        If one of the updates cannot be applied, the operation fails and nothing is changed.

        (ja) クエリーにマッチするオブジェクトの一部を、FieldUpdate で変更します。
        変更できないものがあれば失敗し、何も変わりません。

        Parameters
        ----------
        q: Query
            The query.
        is_single_target: bool
            If true, the target is single object.
        """
        if q.updates is None:
            raise ValueError("updates is required.")
        targets = []
        for item in self._data:
            if self._evaluate(item, q.query_node):
                targets.append(item)
                if is_single_target:
                    break
        # 途中で失敗しても DB が変わらないように、変更の前に写しと戻り値を用意する。
        patched = [UtilCopy.jsonable_deep_copy(item) for item in targets]
        try:
            for item in patched:
                FieldUpdate.apply(item, q.updates)
        except ValueError as e:
            return QueryResult(False, q.target, q.type, [], len(self._data), 0, 0, str(e))
        result, is_truncated = UtilResult.to_rows(q, patched) if q.return_data else ([], False)
        for item, new_item in zip(targets, patched):
            item.clear()
            item.update(new_item)
        if targets:
            self.notify_listeners()
        return QueryResult(True, q.target, q.type, result, len(self._data), len(targets), len(targets),
                           is_truncated=is_truncated)

    def upsert(self, q: Query) -> QueryResult:
        """
        (en) Overwrites the objects whose values of the matchKeys are equal, and adds the others.

        (ja) matchKeys の値が等しいオブジェクトを上書きし、無いものは追加します。

        Parameters
        ----------
        q: Query
            The query.
        """
        def fail(message: str) -> QueryResult:
            return QueryResult(False, q.target, q.type, [], len(self._data), 0, 0, message)

        if q.add_data is None or q.match_keys is None:
            raise ValueError("addData and matchKeys are required.")
        if q.serial_key in q.match_keys:
            return fail("matchKeys must not contain the serialKey.")
        items = UtilCopy.jsonable_deep_copy(q.add_data)
        if q.serial_key is not None and any(q.serial_key not in i for i in items):
            return fail("The target serialKey does not exist")
        index, bad = UtilDuplicate.find_same(items, self._data, q.match_keys)
        if bad is not None:
            return fail(bad)
        # 途中で失敗しても DB が変わらないように、変更の前に写しと戻り値を用意する。
        old: Dict[int, Dict[str, Any]] = {}
        added: List[Dict[str, Any]] = []
        rows: List[Dict[str, Any]] = []
        serial_num = self._serial_num
        for item, (existing, first) in zip(items, index):
            if existing is None and first is None:
                if q.serial_key is not None:
                    item[q.serial_key] = serial_num
                    serial_num += 1
                added.append(item)
                rows.append(item)
                continue
            if first is not None:
                row = items[first] if index[first][0] is None else old[index[first][0]]
            else:
                row = old[existing] = dict(self._data[existing])
                rows.append(row)
            row.update({k: v for k, v in item.items() if k != q.serial_key})
        result, is_truncated = UtilResult.to_rows(q, rows) if q.return_data else ([], False)
        for i, row in old.items():
            self._data[i].update(row)
        self._data.extend(added)
        self._serial_num = serial_num
        if rows:
            self.notify_listeners()
        return QueryResult(True, q.target, q.type, result, len(self._data), len(rows), len(old),
                           is_truncated=is_truncated)

    def search_text(self, q: Query) -> QueryResult:
        """
        (en) Finds objects by words, and returns the closest ones first.

        (ja) 言葉でオブジェクトを探し、近い順に返します。

        Parameters
        ----------
        q: Query
            The query.
        """
        if q.text is None:
            raise ValueError("text is required.")
        for name, value in (("offset", q.offset), ("limit", q.limit)):
            if value is not None and value < 0:
                raise ValueError(f"{name} must be 0 or greater.")
        if len(q.text) > MAX_TEXT_LENGTH:
            return QueryResult(False, q.target, q.type, [], len(self._data), 0, 0,
                               f"text must be {MAX_TEXT_LENGTH} characters or less.")
        search = TextSearch(q.text)
        if not search.words:
            return QueryResult(False, q.target, q.type, [], len(self._data), 0, 0, "text has no words to look for.")
        items = self._data if q.query_node is None else [i for i in self._data if self._evaluate(i, q.query_node)]
        found = []
        for start in range(0, len(items), 1000):
            part = items[start:start + 1000]
            texts = []
            for item in part:
                out: List[str] = []
                for v in item.values() if q.text_fields is None else [
                        UtilField.get_nested_field_value(item, f) for f in q.text_fields]:
                    collect_text(v, out)
                texts.append("\n".join(out))
            found += [part[i] for i in search.add(texts)]
        ranked = [(found[i], score) for i, score in search.ranked()]
        if q.sort_obj is not None:  # 点が同じものだけを並べ替える
            compare = q.sort_obj.get_comparator()
            ranked.sort(key=functools.cmp_to_key(lambda a, b: compare(a[0], b[0])))
            ranked.sort(key=lambda r: -r[1])
        page = ranked[q.offset or 0:]
        if q.limit is not None:
            page = page[:q.limit]
        rows, is_truncated = UtilResult.to_rows(q, [i for i, _ in page])
        return QueryResult(True, q.target, q.type, rows, len(self._data), 0, len(ranked), is_truncated=is_truncated,
                           next_offset=UtilResult.next_offset(q, len(rows), len(ranked)),
                           scores=[score for _, score in page[:len(rows)]])

    def delete(self, q: Query) -> QueryResult:
        """
        (en) Deletes all objects that match a query.

        (ja) クエリーにマッチするオブジェクトを全て削除します。

        Parameters
        ----------
        q: Query
            The query.
        """
        deleted_items = []
        rest = []
        for item in self._data:
            (deleted_items if self._evaluate(item, q.query_node) else rest).append(item)
        # 途中で失敗しても DB が変わらないように、変更の前に戻り値を用意する。
        result, is_truncated = (UtilResult.to_rows(q, self._apply_sort(q=q, pre_r=deleted_items))
                                if q.return_data else ([], False))
        self._data = rest
        if deleted_items:
            self.notify_listeners()
        return QueryResult(True, q.target, q.type, result, len(self._data), len(deleted_items), len(deleted_items),
                           is_truncated=is_truncated)

    def delete_one(self, q: Query) -> QueryResult:
        """
        (en) Removes only the first object that matches the query.

        (ja) クエリーにマッチするオブジェクトのうち、最初の１つだけを削除します。

        Parameters
        ----------
        q: Query
            The query.
        """
        deleted_items = []
        for i, item in enumerate(self._data):
            if self._evaluate(item, q.query_node):
                deleted_items.append(item)
                del self._data[i]
                break
        rows, is_truncated = UtilResult.to_rows(q, deleted_items if q.return_data else [])
        if deleted_items:
            self.notify_listeners()
        return QueryResult(True, q.target, q.type, rows, len(self._data), len(deleted_items), len(deleted_items),
                           is_truncated=is_truncated)

    def search(self, q: Query) -> QueryResult:
        """
        (en) Finds and returns objects that match a query.

        (ja) クエリーにマッチするオブジェクトを検索し、返します。

        Parameters
        ----------
        q: Query
            The query.
        """
        r: List[Dict[str, Any]] = []
        # 検索
        for item in self._data:
            if self._evaluate(item, q.query_node):
                r.append(item)
        hit_count = len(r)
        # ソートやページングのオプション
        r = self._sort_paging_limit(q=q, pre_r=r)
        if r is None:
            return self._position_not_found(q)
        rows, is_truncated = UtilResult.to_rows(q, r)
        return QueryResult(
            is_success=True,
            target=q.target,
            type_=q.type,
            result=rows,
            db_length=len(self._data),
            update_count=0,
            hit_count=hit_count,
            is_truncated=is_truncated,
            next_offset=UtilResult.next_offset(q, len(rows), hit_count),
        )

    def _sort_paging_limit(self, q: Query, pre_r: List[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
        """
        (en) Sorting, paging, and limits are applied before returning the result.
        Returns None if the position of the page cannot be determined.

        (ja) ソートとページング、リミットをそれぞれ適用して返します。
        ページの位置を決められない場合は None を返します。

        Parameters
        ----------
        q: Query
            The query.
        pre_r : List[Dict[str, Any]]
            Pre result.
        """
        r = UtilPaging.apply_position(q, self._apply_sort(q, pre_r))
        return None if r is None else self._apply_limit(q, r)

    def _apply_sort(self, q: Query, pre_r: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        (en) Apply sort.

        (ja) ソートを適用します。

        Parameters
        ----------
        q: Query
            The query.
        pre_r : List[Dict[str, Any]]
            Pre result.
        """
        r = pre_r
        if q.sort_obj is not None:
            sorted_list = list(r)
            sorted_list.sort(key=functools.cmp_to_key(q.sort_obj.get_comparator()))
            return sorted_list
        return r

    def _position_not_found(self, q: Query) -> QueryResult:
        """
        (en) Returns the result used when the position of the page cannot be determined.

        (ja) ページの位置を決められない場合の結果を返します。

        Parameters
        ----------
        q: Query
            The query.
        """
        name = "startAfter" if q.start_after is not None else "endBefore"
        return QueryResult(False, q.target, q.type, [], len(self._data), 0, 0, f"The item of {name} was not found")

    def _apply_limit(self, q: Query, pre_r: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        (en)Applies a limit. Behavior is as follows:

        - Normal: Return limit items from the beginning.

        - If endBefore is enabled: Return limit items from the end of the range.

        (ja) リミットを適用します。動作は以下の通りです。

        - 通常: 先頭から limit 件を返す。

        - endBefore が有効な場合: 対象範囲の末尾から limit 件を返す。

        Parameters
        ----------
        q: Query
            The query.
        pre_r : List[Dict[str, Any]]
            Pre result.
        """
        r = pre_r
        if q.limit is None:
            return r
        if q.limit < 0:
            raise ValueError("limit must be 0 or greater.")
        if q.offset is None and q.start_after is None and q.end_before is not None:
            return r[max(len(r) - q.limit, 0):]
        return r[:q.limit]

    def search_one(self, q: Query) -> QueryResult:
        """
        (en) Finds and returns objects that match a query.
        It is faster than a "search query" when searching for a single item
        because the search stops once a hit is found.

        (ja) クエリーにマッチするオブジェクトを検索し、返します。
        1件のヒットがあった時点で探索を打ち切るため、
        単一のアイテムを検索する場合はsearchよりも高速に動作します。

        Parameters
        ----------
        q: Query
            The query.
        """
        r: List[Dict[str, Any]] = []
        # 検索
        for item in self._data:
            if self._evaluate(item, q.query_node):
                r.append(item)
                break
        rows, is_truncated = UtilResult.to_rows(q, r)
        return QueryResult(
            is_success=True,
            target=q.target,
            type_=q.type,
            result=rows,
            db_length=len(self._data),
            update_count=0,
            hit_count=len(r),
            is_truncated=is_truncated,
        )

    def get_all(self, q: Query) -> QueryResult:
        """
        (en) Gets all the contents of the collection.
        This is useful if you just want to sort the contents.
        By specifying paging-related parameters,
        you can easily create paging through all items.

        (ja) コレクションの内容を全件取得します。
        内容をソートだけしたいような場合に便利です。
        ページング関係のパラメータを指定することで、
        全アイテムからのページングを簡単に作ることもできます。

        Parameters
        ----------
        q: Query
            The query.
        """
        # ソートやページングのオプション
        r = self._sort_paging_limit(q=q, pre_r=self._data)
        if r is None:
            return self._position_not_found(q)
        rows, is_truncated = UtilResult.to_rows(q, r)
        return QueryResult(True, q.target, q.type, rows, len(self._data), 0, len(self._data),
                           is_truncated=is_truncated,
                           next_offset=UtilResult.next_offset(q, len(rows), len(self._data)))

    def conform_to_template(self, q: Query) -> QueryResult:
        """
        (en) Changes the structure of the database according to
        the specified template.
        Keys and values that are not in the specified template are deleted.
        Keys that exist only in the specified template are added and
        initialized with the values from the template.

        (ja) データベースの構造を、指定のテンプレートに沿って変更します。
        指定したテンプレートに無いキーと値は削除されます。
        指定したテンプレートにのみ存在するキーは追加され、テンプレートの値で初期化されます。

        Parameters
        ----------
        q: Query
            The query.
        """
        if q.template is None:
            raise ValueError("template is required.")
        # 不正な値や、書き込むとDBを保存できなくなる深さの値は、変更前に例外にする。
        template = UtilCopy.jsonable_deep_copy(q.template, depth=1)
        for item in self._data:
            keys_to_remove = [k for k in item.keys() if k not in template]
            for k in keys_to_remove:
                item.pop(k)
            for k, v in template.items():
                if k not in item:
                    item[k] = UtilCopy.jsonable_deep_copy(v)
        if self._data:
            self.notify_listeners()
        return QueryResult(True, q.target, q.type, [], len(self._data), len(self._data), len(self._data))

    def rename_field(self, q: Query) -> QueryResult:
        """
        (en) Renames the specified key in the database.
        The operation will fail if the target key does not exist or if you try to change it to an existing key.

        (ja) データベースの、指定したキーの名前を変更します。
        対象のキーが存在しなかったり、既に存在するキーに変更しようとすると操作は失敗します。

        Parameters
        ----------
        q: Query
            The query.
        """
        if q.rename_before is None or q.rename_after is None:
            raise ValueError("rename_before and rename_after are required.")
        r = []
        for item in self._data:
            if q.rename_before not in item:
                return QueryResult(False, q.target, q.type, [], len(self._data), 0, 0,
                                   'The renameBefore key does not exist')
            if q.rename_after in item:
                return QueryResult(False, q.target, q.type, [], len(self._data), 0, 0,
                                   'An existing key was specified as the new key')
        update_count = 0
        for item in self._data:
            item[q.rename_after] = item[q.rename_before]
            del item[q.rename_before]
            update_count += 1
            if q.return_data:
                r.append(item)
        if self._data:
            self.notify_listeners()
        rows, is_truncated = UtilResult.to_rows(q, r)
        return QueryResult(True, q.target, q.type, rows, len(self._data), update_count, update_count,
                           is_truncated=is_truncated)

    def mask(self, q: Query) -> QueryResult:
        """
        (en) Overwrites the specified fields of all items with the mask value.
        The operation will fail without changing anything if a specified field
        does not exist in any item.

        (ja) 全ての要素の指定フィールドを、マスク値で上書きします。
        どの要素にも存在しないフィールドが指定された場合は、何も変更せずに失敗します。

        Parameters
        ----------
        q: Query
            The query.
        """
        if not isinstance(q.mask_fields, list):
            raise ValueError("maskFields must be a list")
        if self._data:
            for field in q.mask_fields:
                if not any(UtilField.has_field(item, field) for item in self._data):
                    return QueryResult(False, q.target, q.type, [], len(self._data), 0, 0,
                                       f'The field specified in maskFields does not exist in any item: {field}')
        r = UtilMask.mask_items(self._data, q.mask_fields, q.mask_value, q.add_missing_fields)
        if r:
            self.notify_listeners()
        rows, is_truncated = UtilResult.to_rows(q, r if q.return_data else [])
        return QueryResult(True, q.target, q.type, rows, len(self._data), len(r), len(r), is_truncated=is_truncated)

    def get_keys(self, q: Query) -> QueryResult:
        """
        (en) Gets the names of all fields used in the items, including nested fields.

        (ja) 要素で使われている全てのフィールドの名前を、ネストしたものも含めて取得します。

        Parameters
        ----------
        q: Query
            The query.
        """
        return QueryResult(True, q.target, q.type, [{"keys": UtilField.collect_keys(self._data)}],
                           len(self._data), 0, len(self._data))

    def aggregate(self, q: Query, join_sources: Optional[Dict[str, List[Dict[str, Any]]]] = None) -> QueryResult:
        """
        (en) Calculates the aggregations of the query for the matched items.
        The joins of the query are applied before the query node is evaluated,
        and the items are grouped by the group keys of the query.
        If the definitions are invalid, a join fails or a value cannot be converted,
        a failed result with the reason in error_message is returned.

        (ja) 条件に一致したアイテムについて、クエリの集計を計算します。
        クエリの結合は検索ノードの評価の前に適用され、
        アイテムはクエリのグループキーでグループ化されます。
        定義が不正な場合、結合に失敗した場合、値を変換できない場合は、
        error_message に理由を入れた失敗の結果を返します。

        Parameters
        ----------
        q: Query
            The query.
        join_sources: Optional[Dict[str, List[Dict[str, Any]]]]
            The items of each joined collection, keyed by the collection name.
            A collection that does not exist must not be included.
        """
        items: List[Dict[str, Any]] = []
        try:
            rows = self._data if q.joins is None else UtilJoin.join(self._data, q.joins, join_sources or {})
            items = [row for row in rows if q.query_node is None or self._evaluate(row, q.query_node)]
            r = UtilGroup.calculate(items, q.group_by or [], q.aggregations or [])
            # Python の sort は安定ソートなので、Dart版と同じ順になる。
            if q.group_by is not None and q.sort_obj is not None:
                r.sort(key=functools.cmp_to_key(q.sort_obj.get_comparator()))
            r, is_truncated = UtilResult.to_rows(q, r)
        except ValueError as e:
            return QueryResult(is_success=False, target=q.target, type_=q.type, result=[],
                               db_length=len(self._data), update_count=0, hit_count=len(items),
                               error_message=str(e))
        return QueryResult(is_success=True, target=q.target, type_=q.type, result=r,
                           db_length=len(self._data), update_count=0, hit_count=len(items),
                           is_truncated=is_truncated)

    def count(self, q: Query) -> QueryResult:
        """
        (en) Returns the total number of items stored in the collection.

        (ja) コレクションに保存されているデータの総数を返します。

        Parameters
        ----------
        q: Query
            The query.
        """
        return QueryResult(True, q.target, q.type, [], len(self._data), 0, len(self._data))

    def clear(self, q: Query) -> QueryResult:
        """
        (en) Clear the contents of the collection.

        (ja) コレクションの内容を破棄します。

        Parameters
        ----------
        q: Query
            The query.
        """
        pre_len = len(self._data)
        if q.must_affect_at_least_one and pre_len == 0:
            # 0件なら、連番も戻さず何も変更しない（呼び出し元で失敗として扱われる）。
            return QueryResult(True, q.target, q.type, [], 0, 0, 0)
        self._data.clear()
        if q.reset_serial:
            self._serial_num = 0
        self.notify_listeners()
        return QueryResult(True, q.target, q.type, [], 0, pre_len, pre_len)

    def clear_add(self, q: Query) -> QueryResult:
        """
        (en) Clear the contents stored in the collection and then adds data.
        This can be used, for example, to update a front-end database with
        search results from a back-end.
        If the key specified by serialKey does not exist
        in the object being added, the operation will fail.

        (ja) コレクションの内容を破棄してからデータを追加します。
        これは例えば、バックエンドからの検索内容でフロントエンドのDBを更新したい場合などに
        使用できます。
        serialKeyで指定したキーが追加するオブジェクトに存在しない場合、操作は失敗します。

        Parameters
        ----------
        q: Query
            The query.
        """
        if q.add_data is None:
            raise ValueError("add_data is required.")
        add_data = UtilCopy.jsonable_deep_copy(q.add_data)
        if q.serial_key is not None:
            # 対象キーの存在チェック
            for item in add_data:
                if q.serial_key not in item:
                    return QueryResult(
                        is_success=False,
                        target=q.target,
                        type_=q.type,
                        result=[],
                        db_length=len(self._data),
                        update_count=0,
                        hit_count=0,
                        error_message='The target serialKey does not exist',
                    )
        pre_len = len(self._data)
        if q.must_affect_at_least_one and pre_len + len(add_data) == 0:
            # 0件なら、連番も戻さず何も変更しない（呼び出し元で失敗として扱われる）。
            return QueryResult(True, q.target, q.type, [], 0, 0, 0)
        self._data.clear()
        if q.reset_serial:
            self._serial_num = 0
        added_items = []
        if q.serial_key is not None:
            for item in add_data:
                serial_num = self._serial_num
                item[q.serial_key] = serial_num
                self._serial_num += 1
                self._data.append(item)
                if q.return_data:
                    added_items.append(item)
        else:
            self._data.extend(add_data)
            if q.return_data:
                added_items.extend(add_data)
        rows, is_truncated = UtilResult.to_rows(q, added_items)
        self.notify_listeners()
        return QueryResult(True, q.target, q.type, rows, len(self._data), pre_len + len(add_data), pre_len,
                           is_truncated=is_truncated)
