# coding: utf-8
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from delta_trace_db.query.cause.permission import Permission
from delta_trace_db.query.enum_query_type import EnumQueryType as T
from delta_trace_db.query.nodes.comparison_node import (
    FieldEquals, FieldNotEquals, FieldGreaterThan, FieldLessThan, FieldGreaterThanOrEqual, FieldLessThanOrEqual,
    FieldIn, FieldNotIn)
from delta_trace_db.query.nodes.enum_value_type import EnumValueType
from delta_trace_db.query.nodes.logical_node import AndNode, OrNode, NotNode
from delta_trace_db.query.query import Query
from delta_trace_db.query.util_csv import CsvFormatError, UtilCsv
from delta_trace_db.query.util_field import UtilField
from delta_trace_db.query.util_name import UtilName

_NODE_TYPES = (T.update, T.updateOne, T.delete, T.deleteOne, T.search, T.searchOne, T.aggregate,
               T.patch, T.patchOne, T.searchText)
_CREATE_TYPES = (T.add, T.addCsv, T.clearAdd, T.clearAddCsv, T.upsert)
_COMPARE = (FieldEquals, FieldNotEquals, FieldGreaterThan, FieldLessThan, FieldGreaterThanOrEqual,
            FieldLessThanOrEqual)
_READ_TYPES = (T.search, T.searchOne, T.getAll, T.getKeys, T.getSchema, T.searchText)
_MAX_FIELDS = 50  # 1つのクエリで調べる名前の数の上限
_MAX_AVAILABLE = 20  # 近い名前が無い場合に示す名前の数の上限


class UtilWarning:
    """
    (en) Finds probable mistakes in a query, such as a wrong field name.
    A warning is a dict with "code", "name", "message" and, depending on the code,
    "where", "candidates" (similar names), "available" (names, if none is similar)
    and "fieldTypes".

    (ja) 項目名の間違いなど、クエリの間違いと思われるものを探します。
    """

    @staticmethod
    def check(q: Query, collections: Dict[str, Any],
              permissions: Optional[Dict[str, Permission]] = None) -> List[Dict[str, Any]]:
        """
        (en) Returns the warnings of a permitted query. Call this before the query is executed.
        Field names are checked only if the user can read them.

        (ja) 許可されたクエリの警告を返します。クエリを実行する前に呼び出してください。
        項目名は、利用者がそれを読める場合だけ調べます。

        Parameters
        ----------
        q: Query
            The query.
        collections: Dict[str, Any]
            The collections of the database.
        permissions: Optional[Dict[str, Permission]]
            The permissions of the user.
        """
        r: List[Dict[str, Any]] = []
        if q.query_node is not None and q.type not in _NODE_TYPES:
            r.append({"code": "ignoredParameter", "where": "queryNode", "name": "queryNode",
                      "message": f'"queryNode" is ignored by {q.type.name}, so it applies to all items.'})
        # 利用者に権限が無いコレクションの名前は、候補に出さない。
        names = [n for n in collections if permissions is None or (n in permissions and permissions[n].allows)]
        for where, name in UtilWarning._collection_names(q):
            if name not in collections:
                if q.type in _CREATE_TYPES:
                    similar = UtilName.similar(name, names)
                    if similar:
                        r.append({"code": "newCollection", "where": where, "name": name, "candidates": similar,
                                  "message": f"The collection {UtilName.quote([name])} does not exist yet. "
                                             f"Did you mean {UtilName.quote(similar)}?"})
                else:
                    r.append(UtilWarning._unknown("unknownCollection", "collection", where, name, names))
        col = collections.get(q.target)
        allows = None if permissions is None or q.target not in permissions else permissions[q.target].allows
        can_read = permissions is None or any(t in _READ_TYPES for t in allows or [])
        if col is None or not col.raw or not can_read:
            return r
        return r + UtilWarning._check_fields(q, col.raw)

    @staticmethod
    def not_permitted(q: Query, permissions: Dict[str, Permission]) -> List[Dict[str, Any]]:
        """
        (en) Returns the warnings of a query that is not permitted. Only the permissions of
        the user are used, so the result does not reveal whether the collection exists.

        (ja) 許可されていないクエリの警告を返します。利用者の権限だけを使うため、
        コレクションが存在するかどうかは結果から分かりません。
        """
        names = [n for n, p in permissions.items() if q.type in p.allows and n != q.target]
        similar = UtilName.similar(q.target, names)
        if not similar:
            return []
        return [{"code": "notPermitted", "where": "target", "name": q.target, "candidates": similar,
                 "message": f"{q.type.name} is not permitted on {UtilName.quote([q.target])}. "
                            f"Did you mean {UtilName.quote(similar)}?"}]

    @staticmethod
    def unknown_keys(src: Dict[str, Any], known: Iterable[str]) -> List[Dict[str, Any]]:
        """
        (en) Returns the warnings of the keys that a query in JSON has but Query does not use.
        (ja) JSONのクエリにあり、Query が使わないキーの警告を返します。
        """
        known = list(known)
        r = []
        for key in [k for k in src if k not in known][:_MAX_FIELDS]:
            similar = UtilName.similar(key, known)
            w = {"code": "unknownKey", "where": "Query", "name": key,
                 "message": f"The key {UtilName.quote([key])} is ignored."
                            + (f" Did you mean {UtilName.quote(similar)}?" if similar else "")}
            if similar:
                w["candidates"] = similar
            r.append(w)
        return r

    @staticmethod
    def _collection_names(q: Query) -> List[Tuple[str, str]]:
        if q.type == T.merge:
            p = q.merge_query_params
            if p is None:
                return []
            r = [("mergeQueryParams.base", p.base)] + [("mergeQueryParams.source", s) for s in p.source]
            return r + ([("mergeQueryParams.serialBase", p.serial_base)] if p.serial_base is not None else [])
        if q.type == T.getSchema and q.target == "*":
            return []
        return [("target", q.target)] + [("joins", j.collection) for j in q.joins or []]

    @staticmethod
    def _unknown(code: str, noun: str, where: str, name: str, names: List[str]) -> Dict[str, Any]:
        r: Dict[str, Any] = {"code": code, "where": where, "name": name}
        message = f"The {noun} {UtilName.quote([name])} does not exist."
        similar = UtilName.similar(name, names)
        if similar:
            r["candidates"] = similar
            message += f" Did you mean {UtilName.quote(similar)}?"
        elif names:
            r["available"] = names[:_MAX_AVAILABLE]
            message += f" Available: {UtilName.quote(names[:_MAX_AVAILABLE])}" + (
                ", ..." if len(names) > _MAX_AVAILABLE else ".")
        r["message"] = message
        return r

    @staticmethod
    def _check_fields(q: Query, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        aliases = {j.alias for j in q.joins or []}
        paths: Dict[str, str] = {}  # 項目のパス: 使われている場所
        types: List[Tuple[str, Set[str]]] = []  # 条件の項目と、比べる値の種類

        def add(where: str, names: Iterable[Optional[str]]) -> None:
            for n in names:
                if n is not None and n.split(".")[0] not in aliases:
                    paths.setdefault(n, where)

        if q.type in _NODE_TYPES:
            for node in UtilWarning._leaves(q.query_node):
                field = getattr(node, "field", None)
                add("queryNode", [field])
                kinds = UtilWarning._value_kinds(node)
                if kinds and field.split(".")[0] not in aliases:
                    types.append((field, kinds))
        if q.sort_obj is not None and q.type != T.aggregate:
            add("sortObj", [s.field for s in getattr(q.sort_obj, "sort_orders", [q.sort_obj])])
        if q.type in (T.add, T.addCsv):
            add("skipDuplicateKeys", q.skip_duplicate_keys or [])
        if q.type in (T.patch, T.patchOne):
            add("updates", [u.field for u in q.updates or []])
        if q.type == T.upsert:
            add("matchKeys", q.match_keys or [])
        if q.type == T.searchText:
            add("textFields", q.text_fields or [])
        if q.type == T.mask:
            add("maskFields", q.mask_fields or [])
        if q.type == T.aggregate:
            add("joins", [j.local_key for j in q.joins or []])
            add("groupBy", [g.field for g in q.group_by or []])
            for a in q.aggregations or []:
                add("aggregations", a.fields or [a.field])
        else:
            add("resultFields", q.result_fields or [])
        # 直下の項目の名前。"." は区切りではなく、名前の一部になる。
        tops: Dict[str, str] = {}
        if q.type in (T.update, T.updateOne):
            tops = {k: "overrideData" for k in q.override_data or {}}
        elif q.type in (T.add, T.upsert):
            tops = {k: "addData" for item in q.add_data or [] for k in item}
        elif q.type == T.addCsv:
            csv_items = q.add_data
            if csv_items is None and isinstance(q.csv_text, str):
                try:
                    csv_items = UtilCsv.to_items(q.csv_text)
                except CsvFormatError:
                    csv_items = []
            tops = {k: "csvText" for item in csv_items or [] for k in item}
        elif q.type == T.conformToTemplate:
            tops = {k: "template" for k in q.template or {}}
        elif q.type == T.renameField and q.rename_before is not None:
            tops = {q.rename_before: "renameBefore"}

        # 正しい名前はたいてい最初の要素にあるため、普通はすぐに終わる。
        left_paths = dict(list(paths.items())[:_MAX_FIELDS])
        left_tops = dict(list(tops.items())[:_MAX_FIELDS])
        left_types = [(f, kinds, []) for f, kinds in types[:_MAX_FIELDS]]
        for item in items:
            if left_paths:
                left_paths = {f: w for f, w in left_paths.items() if not UtilField.has_field(item, f)}
            if left_tops:
                left_tops = {f: w for f, w in left_tops.items() if f not in item}
            if left_types:
                rest = []
                for t in left_types:
                    kind = UtilWarning._kind(UtilField.get_nested_field_value(item, t[0]))
                    if kind is not None and kind not in t[2]:
                        t[2].append(kind)
                    if kind not in t[1]:
                        rest.append(t)
                left_types = rest
            if not left_paths and not left_tops and not left_types:
                break
        r = []
        if left_paths or left_tops:
            keys = UtilField.collect_keys(items)
            writes = {u.field for u in q.updates or [] if u.type.name not in ("remove_", "removeValues_")}
            for f, w in left_paths.items():
                if w == "updates" and f in writes and not UtilName.similar(f, keys):
                    continue  # 新しい項目を足す操作
                r.append(UtilWarning._unknown("unknownField", "field", w, f, keys))
            top_keys = [k for k in keys if "." not in k]
            for f, w in left_tops.items():
                # 新しい項目を足す操作は正しいため、書き込む項目では、似た名前がある場合だけ警告する。
                if w == "renameBefore" or UtilName.similar(f, top_keys):
                    r.append(UtilWarning._unknown("unknownField", "field", w, f, top_keys))
        for f, kinds, seen in left_types:
            if seen:
                r.append({"code": "typeMismatch", "where": "queryNode", "name": f, "fieldTypes": seen,
                          "message": f"The values of {UtilName.quote([f])} are {' or '.join(seen)}, "
                                     f"but the condition compares it with {' or '.join(sorted(kinds))}."})
        return r

    @staticmethod
    def _leaves(node: Any) -> List[Any]:
        if node is None:
            return []
        if isinstance(node, (AndNode, OrNode)):
            return [leaf for c in node.conditions for leaf in UtilWarning._leaves(c)]
        if isinstance(node, NotNode):
            return UtilWarning._leaves(node.condition)
        return [node]

    @staticmethod
    def _value_kinds(node: Any) -> Set[str]:
        """
        (en) The kinds of the compare values, or an empty set if they need not be checked.
        (ja) 比べる値の種類です。調べる必要が無い場合は空です。
        """
        if type(node) in _COMPARE and node.v_type == EnumValueType.auto_:
            values = [node.value]
        elif type(node) in (FieldIn, FieldNotIn):
            values = node.values
        else:
            return set()
        kinds = {UtilWarning._kind(v) for v in values}
        return set() if None in kinds else kinds

    @staticmethod
    def _kind(value: Any) -> Optional[str]:
        if value is None:
            return None
        if isinstance(value, bool):
            return "bool"
        if isinstance(value, (int, float)):
            return "number"
        if isinstance(value, str):
            return "string"
        return "map" if isinstance(value, dict) else "list"
