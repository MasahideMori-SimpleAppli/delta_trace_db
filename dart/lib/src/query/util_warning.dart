import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/query/util_field.dart';
import 'package:delta_trace_db/src/query/util_name.dart';

/// (en) Finds probable mistakes in a query, such as a wrong field name.
/// A warning is a map with "code", "name", "message" and, depending on the
/// code, "where", "candidates" (similar names), "available" (names, if none
/// is similar) and "fieldTypes".
///
/// (ja) 項目名の間違いなど、クエリの間違いと思われるものを探します。
class UtilWarning {
  static const Set<EnumQueryType> _nodeTypes = {
    EnumQueryType.update,
    EnumQueryType.updateOne,
    EnumQueryType.delete,
    EnumQueryType.deleteOne,
    EnumQueryType.search,
    EnumQueryType.searchOne,
    EnumQueryType.aggregate,
    EnumQueryType.patch,
    EnumQueryType.patchOne,
    EnumQueryType.searchText,
  };
  static const Set<EnumQueryType> _createTypes = {
    EnumQueryType.add,
    EnumQueryType.addCsv,
    EnumQueryType.clearAdd,
    EnumQueryType.clearAddCsv,
    EnumQueryType.upsert,
  };
  static const Set<EnumQueryType> _readTypes = {
    EnumQueryType.search,
    EnumQueryType.searchOne,
    EnumQueryType.getAll,
    EnumQueryType.getKeys,
    EnumQueryType.getSchema,
    EnumQueryType.searchText,
  };
  static const int _maxFields = 50; // 1つのクエリで調べる名前の数の上限
  static const int _maxAvailable = 20; // 近い名前が無い場合に示す名前の数の上限

  /// (en) Returns the warnings of a permitted query.
  /// Call this before the query is executed.
  /// Field names are checked only if the user can read them.
  ///
  /// (ja) 許可されたクエリの警告を返します。クエリを実行する前に呼び出してください。
  /// 項目名は、利用者がそれを読める場合だけ調べます。
  ///
  /// * [q] : The query.
  /// * [collections] : The collections of the database.
  /// * [permissions] : The permissions of the user.
  static List<Map<String, dynamic>> check(
    Query q,
    Map<String, Collection> collections,
    Map<String, Permission>? permissions,
  ) {
    final List<Map<String, dynamic>> r = [];
    if (q.queryNode != null && !_nodeTypes.contains(q.type)) {
      r.add({
        "code": "ignoredParameter",
        "where": "queryNode",
        "name": "queryNode",
        "message":
            '"queryNode" is ignored by ${q.type.name}, so it applies to all items.',
      });
    }
    // 利用者に権限が無いコレクションの名前は、候補に出さない。
    final List<String> names = [
      for (final n in collections.keys)
        if (permissions == null || (permissions[n]?.allows.isNotEmpty ?? false))
          n,
    ];
    for (final (where, name) in _collectionNames(q)) {
      if (collections.containsKey(name)) continue;
      if (_createTypes.contains(q.type)) {
        final similar = UtilName.similar(name, names);
        if (similar.isNotEmpty) {
          r.add({
            "code": "newCollection",
            "where": where,
            "name": name,
            "candidates": similar,
            "message":
                "The collection ${UtilName.quote([name])} does not exist yet. "
                "Did you mean ${UtilName.quote(similar)}?",
          });
        }
      } else {
        r.add(_unknown("unknownCollection", "collection", where, name, names));
      }
    }
    final List<Map<String, dynamic>> items = collections[q.target]?.raw ?? [];
    final bool canRead =
        permissions == null ||
        (permissions[q.target]?.allows.any(_readTypes.contains) ?? false);
    if (items.isNotEmpty && canRead) r.addAll(_checkFields(q, items));
    return r;
  }

  /// (en) Returns the warnings of a query that is not permitted.
  /// Only the permissions of the user are used, so the result does not reveal
  /// whether the collection exists.
  ///
  /// (ja) 許可されていないクエリの警告を返します。利用者の権限だけを使うため、
  /// コレクションが存在するかどうかは結果から分かりません。
  ///
  /// * [q] : The query.
  /// * [permissions] : The permissions of the user.
  static List<Map<String, dynamic>> notPermitted(
    Query q,
    Map<String, Permission> permissions,
  ) {
    final similar = UtilName.similar(q.target, [
      for (final e in permissions.entries)
        if (e.key != q.target && e.value.allows.contains(q.type)) e.key,
    ]);
    if (similar.isEmpty) return [];
    return [
      {
        "code": "notPermitted",
        "where": "target",
        "name": q.target,
        "candidates": similar,
        "message":
            "${q.type.name} is not permitted on ${UtilName.quote([q.target])}. "
            "Did you mean ${UtilName.quote(similar)}?",
      },
    ];
  }

  /// (en) Returns the warnings of the keys that a query in JSON has
  /// but Query does not use.
  ///
  /// (ja) JSONのクエリにあり、Query が使わないキーの警告を返します。
  ///
  /// * [src] : The query in JSON.
  /// * [known] : The keys that Query uses.
  static List<Map<String, dynamic>> unknownKeys(
    Map<String, dynamic> src,
    Iterable<String> known,
  ) {
    final List<Map<String, dynamic>> r = [];
    for (final key
        in src.keys.where((k) => !known.contains(k)).take(_maxFields)) {
      final similar = UtilName.similar(key, known);
      r.add({
        "code": "unknownKey",
        "where": "Query",
        "name": key,
        "message":
            "The key ${UtilName.quote([key])} is ignored."
            "${similar.isEmpty ? "" : " Did you mean ${UtilName.quote(similar)}?"}",
        if (similar.isNotEmpty) "candidates": similar,
      });
    }
    return r;
  }

  static List<(String, String)> _collectionNames(Query q) {
    if (q.type == EnumQueryType.merge) {
      final p = q.mergeQueryParams;
      if (p == null) return [];
      return [
        ("mergeQueryParams.base", p.base),
        for (final s in p.source) ("mergeQueryParams.source", s),
        if (p.serialBase != null)
          ("mergeQueryParams.serialBase", p.serialBase!),
      ];
    }
    if (q.type == EnumQueryType.getSchema && q.target == "*") return [];
    return [
      ("target", q.target),
      for (final j in q.joins ?? <AggregateJoin>[]) ("joins", j.collection),
    ];
  }

  static Map<String, dynamic> _unknown(
    String code,
    String noun,
    String where,
    String name,
    List<String> names,
  ) {
    final Map<String, dynamic> r = {"code": code, "where": where, "name": name};
    String message = "The $noun ${UtilName.quote([name])} does not exist.";
    final similar = UtilName.similar(name, names);
    if (similar.isNotEmpty) {
      r["candidates"] = similar;
      message += " Did you mean ${UtilName.quote(similar)}?";
    } else if (names.isNotEmpty) {
      final available = names.take(_maxAvailable).toList();
      r["available"] = available;
      message +=
          " Available: ${UtilName.quote(available)}"
          "${names.length > _maxAvailable ? ", ..." : "."}";
    }
    r["message"] = message;
    return r;
  }

  static List<Map<String, dynamic>> _checkFields(
    Query q,
    List<Map<String, dynamic>> items,
  ) {
    final Set<String> aliases = {
      for (final j in q.joins ?? <AggregateJoin>[]) j.alias,
    };
    final Map<String, String> paths = {}; // 項目のパス: 使われている場所
    final List<(String, Set<String>)> types = []; // 条件の項目と、比べる値の種類
    void add(String where, Iterable<String?> names) {
      for (final n in names) {
        if (n != null && !aliases.contains(n.split(".").first)) {
          paths.putIfAbsent(n, () => where);
        }
      }
    }

    if (_nodeTypes.contains(q.type)) {
      for (final node in _leaves(q.queryNode)) {
        final (String?, Set<String>) f = _fieldAndKinds(node);
        add("queryNode", [f.$1]);
        if (f.$2.isNotEmpty && !aliases.contains(f.$1!.split(".").first)) {
          types.add((f.$1!, f.$2));
        }
      }
    }
    final sort = q.sortObj;
    if (q.type != EnumQueryType.aggregate) {
      if (sort is SingleSort) add("sortObj", [sort.field]);
      if (sort is MultiSort) {
        add("sortObj", sort.sortOrders.map((s) => s.field));
      }
    }
    if (q.type == EnumQueryType.add || q.type == EnumQueryType.addCsv) {
      add("skipDuplicateKeys", q.skipDuplicateKeys ?? []);
    }
    if (q.type == EnumQueryType.patch || q.type == EnumQueryType.patchOne) {
      add("updates", [for (final u in q.updates ?? <FieldUpdate>[]) u.field]);
    }
    if (q.type == EnumQueryType.upsert) add("matchKeys", q.matchKeys ?? []);
    if (q.type == EnumQueryType.searchText) {
      add("textFields", q.textFields ?? []);
    }
    if (q.type == EnumQueryType.mask) add("maskFields", q.maskFields ?? []);
    if (q.type == EnumQueryType.aggregate) {
      add("joins", [for (final j in q.joins ?? <AggregateJoin>[]) j.localKey]);
      add("groupBy", [
        for (final g in q.groupBy ?? <AggregateGroupKey>[]) g.field,
      ]);
      for (final a in q.aggregations ?? <Aggregation>[]) {
        add("aggregations", a.fields ?? [a.field]);
      }
    } else {
      add("resultFields", q.resultFields ?? []);
    }
    // 直下の項目の名前。"." は区切りではなく、名前の一部になる。
    List<Map<String, dynamic>> csvItems(String? csvText) {
      if (csvText == null) return const [];
      try {
        return UtilCsv.toItems(csvText);
      } on CsvFormatError {
        return const [];
      }
    }

    final Map<String, String> tops = switch (q.type) {
      EnumQueryType.update || EnumQueryType.updateOne => {
        for (final k in (q.overrideData ?? {}).keys) k: "overrideData",
      },
      EnumQueryType.add || EnumQueryType.upsert => {
        for (final item in q.addData ?? <Map<String, dynamic>>[])
          for (final k in item.keys) k: "addData",
      },
      EnumQueryType.addCsv => {
        for (final item in q.addData ?? csvItems(q.csvText))
          for (final k in item.keys) k: "csvText",
      },
      EnumQueryType.conformToTemplate => {
        for (final k in (q.template ?? {}).keys) k: "template",
      },
      EnumQueryType.renameField when q.renameBefore != null => {
        q.renameBefore!: "renameBefore",
      },
      _ => {},
    };

    // 正しい名前はたいてい最初の要素にあるため、普通はすぐに終わる。
    final leftPaths = Map.fromEntries(paths.entries.take(_maxFields));
    final leftTops = Map.fromEntries(tops.entries.take(_maxFields));
    final leftTypes = [
      for (final (f, kinds) in types.take(_maxFields)) (f, kinds, <String>[]),
    ];
    for (final item in items) {
      leftPaths.removeWhere((f, _) => UtilField.hasField(item, f));
      leftTops.removeWhere((f, _) => item.containsKey(f));
      leftTypes.removeWhere((t) {
        final kind = _kind(UtilField.getNestedFieldValue(item, t.$1));
        if (kind != null && !t.$3.contains(kind)) t.$3.add(kind);
        return t.$2.contains(kind);
      });
      if (leftPaths.isEmpty && leftTops.isEmpty && leftTypes.isEmpty) break;
    }
    final List<Map<String, dynamic>> r = [];
    if (leftPaths.isNotEmpty || leftTops.isNotEmpty) {
      final keys = UtilField.collectKeys(items);
      final topKeys = keys.where((k) => !k.contains(".")).toList();
      final Set<String> writes = {
        for (final u in q.updates ?? <FieldUpdate>[])
          if (u.type != EnumFieldUpdateType.remove_ &&
              u.type != EnumFieldUpdateType.removeValues_)
            u.field,
      };
      leftPaths.forEach((f, w) {
        if (w == "updates" &&
            writes.contains(f) &&
            UtilName.similar(f, keys).isEmpty) {
          return; // 新しい項目を足す操作
        }
        r.add(_unknown("unknownField", "field", w, f, keys));
      });
      leftTops.forEach((f, w) {
        // 新しい項目を足す操作は正しいため、書き込む項目では、似た名前がある場合だけ警告する。
        if (w == "renameBefore" || UtilName.similar(f, topKeys).isNotEmpty) {
          r.add(_unknown("unknownField", "field", w, f, topKeys));
        }
      });
    }
    for (final (f, kinds, seen) in leftTypes) {
      if (seen.isEmpty) continue;
      r.add({
        "code": "typeMismatch",
        "where": "queryNode",
        "name": f,
        "fieldTypes": seen,
        "message":
            "The values of ${UtilName.quote([f])} are ${seen.join(" or ")}, "
            "but the condition compares it with "
            "${(kinds.toList()..sort()).join(" or ")}.",
      });
    }
    return r;
  }

  static List<QueryNode> _leaves(QueryNode? node) => switch (node) {
    null => [],
    AndNode() => [for (final c in node.conditions) ..._leaves(c)],
    OrNode() => [for (final c in node.conditions) ..._leaves(c)],
    NotNode() => _leaves(node.condition),
    _ => [node],
  };

  /// (en) The field of a condition, and the kinds of the compare values.
  /// The kinds are empty if they need not be checked.
  ///
  /// (ja) 条件の項目と、比べる値の種類です。調べる必要が無い場合、種類は空です。
  static (String?, Set<String>) _fieldAndKinds(QueryNode node) {
    Set<String> kinds(EnumValueType? t, List<dynamic> values) {
      if (t != null && t != EnumValueType.auto_) return {};
      final r = values.map(_kind).toSet();
      return r.contains(null) ? {} : r.cast<String>();
    }

    return switch (node) {
      FieldEquals(:final field, :final value, :final vType) => (
        field,
        kinds(vType, [value]),
      ),
      FieldNotEquals(:final field, :final value, :final vType) => (
        field,
        kinds(vType, [value]),
      ),
      FieldGreaterThan(:final field, :final value, :final vType) => (
        field,
        kinds(vType, [value]),
      ),
      FieldLessThan(:final field, :final value, :final vType) => (
        field,
        kinds(vType, [value]),
      ),
      FieldGreaterThanOrEqual(:final field, :final value, :final vType) => (
        field,
        kinds(vType, [value]),
      ),
      FieldLessThanOrEqual(:final field, :final value, :final vType) => (
        field,
        kinds(vType, [value]),
      ),
      FieldIn(:final field, :final values) => (field, kinds(null, values)),
      FieldNotIn(:final field, :final values) => (field, kinds(null, values)),
      FieldMatchesRegex(:final field) => (field, {}),
      FieldContains(:final field) => (field, {}),
      FieldStartsWith(:final field) => (field, {}),
      FieldEndsWith(:final field) => (field, {}),
      _ => (null, {}),
    };
  }

  static String? _kind(dynamic value) => switch (value) {
    null => null,
    bool() => "bool",
    num() => "number",
    String() => "string",
    Map() => "map",
    _ => "list",
  };
}
