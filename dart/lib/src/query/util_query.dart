import 'package:delta_trace_db/delta_trace_db.dart';

/// (en) Utilities for query processing.
///
/// (ja) クエリ処理用のユーティリティです。
class UtilQuery {
  /// (en) Restores a Query, TransactionQuery or DryRunQuery class from a JSON
  /// Map.
  ///
  /// (ja) JSONのMapから、Query、TransactionQuery、またはDryRunQueryクラスを復元します。
  ///
  /// * [src] : The map of Query, TransactionQuery or DryRunQuery class.
  ///
  /// Throws : ArgumentError. If you pass an incorrect class.
  static dynamic convertFromJson(Map<String, dynamic> src) {
    try {
      if (src["className"] == "Query") {
        return Query.fromDict(src);
      } else if (src["className"] == "TransactionQuery") {
        return TransactionQuery.fromDict(src);
      } else if (src["className"] == "DryRunQuery") {
        return DryRunQuery.fromDict(src);
      } else {
        throw ArgumentError("Unsupported query class");
      }
    } on ArgumentError {
      rethrow; // QueryFormatError も含む。理由をそのまま伝える。
    } on Exception catch (e) {
      throw ArgumentError("$e".replaceFirst(RegExp("^Exception: "), ""));
    } catch (e) {
      throw ArgumentError("Unsupported object");
    }
  }

  /// (en) Returns a message if a parameter required by the query type
  /// is missing.
  ///
  /// (ja) クエリの種類に必須のパラメータが無い場合に、メッセージを返します。
  ///
  /// * [q] : The query.
  static String? missingParameter(Query q) {
    final Map<String, dynamic> required = switch (q.type) {
      EnumQueryType.search ||
      EnumQueryType.searchOne ||
      EnumQueryType.delete ||
      EnumQueryType.deleteOne => {"queryNode": q.queryNode},
      EnumQueryType.update || EnumQueryType.updateOne => {
        "queryNode": q.queryNode,
        "overrideData": q.overrideData,
      },
      EnumQueryType.add || EnumQueryType.clearAdd => {"addData": q.addData},
      EnumQueryType.addCsv ||
      EnumQueryType.clearAddCsv => {"csvText": q.csvText},
      EnumQueryType.conformToTemplate => {"template": q.template},
      EnumQueryType.renameField => {
        "renameBefore": q.renameBefore,
        "renameAfter": q.renameAfter,
      },
      EnumQueryType.mask => {"maskFields": q.maskFields},
      EnumQueryType.patch || EnumQueryType.patchOne => {
        "queryNode": q.queryNode,
        "updates": q.updates,
      },
      EnumQueryType.upsert => {"addData": q.addData, "matchKeys": q.matchKeys},
      EnumQueryType.searchText => {"text": q.text},
      _ => {},
    };
    final missing = [
      for (final e in required.entries)
        if (e.value == null) '"${e.key}"',
    ];
    return missing.isEmpty
        ? null
        : '${missing.join(", ")} is required for ${q.type.name}.';
  }

  /// (en) Checks the collection operation permissions for the target query and
  /// returns true if there are no problems.
  /// For an aggregate query with joins, the search or searchOne permission on
  /// each joined collection is also required.
  /// A copyCollection query requires the search or searchOne permission on
  /// the target, and the copyCollection permission on the new collection.
  /// If skipDuplicateKeys is specified, or for an upsert query, the search or
  /// searchOne permission on the target is also required.
  /// If denyRegex of the target's or a joined collection's permission is true,
  /// a queryNode that contains FieldMatchesRegex is not permitted.
  ///
  /// (ja) 対象クエリに関するコレクションの操作権限をチェックし、問題なければtrueを返します。
  /// 結合を含む aggregate クエリでは、結合する各コレクションの search または
  /// searchOne の権限も必要です。
  /// copyCollection クエリでは、複製元の search または searchOne の権限と、
  /// 複製先の copyCollection の権限が必要です。
  /// skipDuplicateKeys を指定した場合や upsert クエリでは、対象の search または
  /// searchOne の権限も必要です。
  /// 対象または結合先の権限の denyRegex が true の場合、FieldMatchesRegex を含む
  /// queryNode は許可されません。
  ///
  /// * [q] : The query you want to look up.
  /// * [collectionPermissions] : The permissions of the user performing
  /// this operation.
  /// Use null on the frontend, if this is null then everything is allowed.
  ///
  /// Throws : ArgumentError. If the merge query does not have MergeQueryParams,
  /// or the copyCollection query does not have copyTo.
  static bool checkPermissions(
    Query q,
    Map<String, Permission>? collectionPermissions,
  ) {
    if (collectionPermissions == null) {
      return true;
    } else {
      // mergeかどうかで分岐
      if (q.type == EnumQueryType.merge) {
        // merge query must always have mergeQueryParams (fail fast)
        final mqp = q.mergeQueryParams;
        if (mqp == null) {
          throw ArgumentError("The merge query must have MergeQueryParams.");
        }
        if (!canRead(mqp.base, collectionPermissions)) return false;
        for (final s in mqp.source) {
          if (!canRead(s, collectionPermissions)) return false;
        }
        if (mqp.serialBase != null &&
            !canRead(mqp.serialBase!, collectionPermissions)) {
          return false;
        }
        return _isAllowed(
          mqp.output,
          EnumQueryType.merge,
          collectionPermissions,
        );
      } else if (q.type == EnumQueryType.copyCollection) {
        // 複製元の読み取り権限と、複製先の権限が必要。
        final String? copyTo = q.copyTo;
        if (copyTo == null) {
          throw ArgumentError("The copyCollection query must have copyTo.");
        }
        return canRead(q.target, collectionPermissions) &&
            _isAllowed(
              copyTo,
              EnumQueryType.copyCollection,
              collectionPermissions,
            );
      } else if (q.type == EnumQueryType.getSchema && q.target == "*") {
        // 権限のあるコレクションだけを返す。
        return true;
      } else {
        if (!collectionPermissions.containsKey(q.target)) {
          return false;
        } else {
          // allowsのチェック。
          final Permission p = collectionPermissions[q.target]!;
          if (!p.allows.contains(q.type)) {
            return false;
          }
          if (p.denyRegex && _hasRegex(q.queryNode)) return false;
          // 重複の有無や既存データ返却から既存の値を推測・取得できるため、読み取り権限が必要。
          if ((q.skipDuplicateKeys != null || q.type == EnumQueryType.upsert) &&
              !canRead(q.target, collectionPermissions)) {
            return false;
          }
          // aggregate の結合先は読み取り権限が必要。結合先の denyRegex も尊重する。
          final bool hasRegex = _hasRegex(q.queryNode);
          for (final AggregateJoin j in q.joins ?? []) {
            if (!canRead(j.collection, collectionPermissions)) return false;
            if ((collectionPermissions[j.collection]?.denyRegex ?? false) &&
                hasRegex) {
              return false;
            }
          }
          return true;
        }
      }
    }
  }

  /// (en) Returns whether the search or searchOne permission on the collection
  /// is given.
  ///
  /// (ja) コレクションの search または searchOne の権限があるかどうかを返します。
  ///
  /// * [collection] : The collection name.
  /// * [perms] : The permissions.
  static bool canRead(String collection, Map<String, Permission> perms) {
    final Permission? p = perms[collection];
    if (p == null) return false;
    return p.allows.contains(EnumQueryType.search) ||
        p.allows.contains(EnumQueryType.searchOne);
  }

  static bool _hasRegex(QueryNode? node) => switch (node) {
    AndNode() => node.conditions.any(_hasRegex),
    OrNode() => node.conditions.any(_hasRegex),
    NotNode() => _hasRegex(node.condition),
    _ => node is FieldMatchesRegex,
  };

  static bool _isAllowed(
    String collection,
    EnumQueryType type,
    Map<String, Permission> perms,
  ) {
    final Permission? p = perms[collection];
    if (p == null) return false;
    return p.allows.contains(type);
  }
}
