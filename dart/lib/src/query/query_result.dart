import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/db/util_non_finite.dart';

/// (en) This class stores the query results and additional information from
/// the database.
///
/// (ja) DBへのクエリ結果や付加情報を格納したクラスです。
class QueryResult<T> extends QueryExecutionResult {
  static const String className = "QueryResult";
  static const String version = "7";
  String target;
  EnumQueryType type;
  List<Map<String, dynamic>> result;
  int dbLength;
  int updateCount;
  int hitCount;
  String? errorMessage;
  List<Map<String, dynamic>>? warnings;
  bool isTruncated;
  int? nextOffset;
  List<double>? scores;

  /// * [isSuccess] : A flag indicating whether the operation was successful.
  /// This also changes depending on the value of the optional argument
  /// mustAffectAtLeastOne when creating a query.
  /// When mustAffectAtLeastOne is true,
  /// if the number of operation targets is 0,
  /// it will be treated as an error and the value will be false.
  /// When false, the value will be true even if the number of updates is 0.
  /// In other cases, if an exception occurs internally,
  /// it will be treated as an error.
  /// * [target] : The query target collection name in DB.
  /// This was introduced in version 5 of this class.
  /// If the server is running an earlier version,
  /// an empty string is substituted.
  /// * [type] : The query type for this result.
  /// The query type at the time of submission is entered as is.
  /// * [result] : The operation result data.
  ///   Always a list of serialized map objects (JSON).
  ///   Its meaning depends on [type]:
  ///   - For "search": The list contains matched objects.
  ///   - For "add": The list contains the added objects with serial keys.
  ///   - For "update": The list contains updated objects.
  ///   - For "delete": The list contains deleted objects.
  ///   - For "mask": The list contains masked objects.
  ///   - For "getKeys": The list contains one map, {"keys": [field names]}.
  ///   - For "getSchema": The list contains one map for each collection.
  ///   See QueryBuilder.getSchema.
  ///   - For "patch" and "patchOne": The list contains updated objects.
  ///   - For "upsert": The list contains overwritten and added objects.
  ///   - For "searchText": The list contains matched objects,
  ///   the closest one first.
  ///   Note: For add/update/delete/mask/patch/upsert, the list is only populated if the
  ///   query option [returnData] is set to true.
  /// * [dbLength] : DB side item length.
  /// This is The total number of items in the collection.
  /// * [updateCount] : The total number of items add, updated or deleted.
  /// For clearAdd and clearAddCsv, this is the number of cleared items
  /// plus the number of added items.
  /// When issuing a removeCollection query,
  /// if the target collection already exists, the result will be 1.
  /// if a non-existent collection is specified the result will be 0.
  /// When issuing a copyCollection query, the result will be 1 if copied.
  /// For upsert, this is the number of overwritten and added items.
  /// * [hitCount] : The total number of items searched.
  /// For upsert, this is the number of overwritten items.
  /// * [errorMessage] : A message that is added only if an error occurs.
  /// * [warnings] : The probable mistakes in the query, or null if there is
  /// none. Only added if withWarnings of the query is true, except for
  /// "resultTooLarge".
  /// * [isTruncated] : If true, some items were left out because of
  /// maxResultBytes of the query.
  /// * [nextOffset] : The offset to get the items that follow, or null if there
  /// is none. Only added if maxResultBytes of a search, getAll or searchText
  /// query is set.
  /// * [scores] : How close each item of [result] is, only for searchText.
  /// 1.0 if everything was found.
  QueryResult({
    required super.isSuccess,
    required this.target,
    required this.type,
    required this.result,
    required this.dbLength,
    required this.updateCount,
    required this.hitCount,
    this.errorMessage,
    this.warnings,
    this.isTruncated = false,
    this.nextOffset,
    this.scores,
  });

  /// (en) Restore this object from the dictionary.
  ///
  /// (ja) このオブジェクトを辞書から復元します。
  ///
  /// * [src] : A dictionary made with toDict of this class.
  factory QueryResult.fromDict(Map<String, dynamic> src) {
    return QueryResult<T>(
      isSuccess: src["isSuccess"],
      target: src.containsKey("target") ? src["target"] : "",
      type: EnumQueryType.values.byName(src["type"]),
      result: UtilNonFinite.decodeItems(src["result"]),
      dbLength: src["dbLength"],
      updateCount: src["updateCount"],
      hitCount: src["hitCount"],
      errorMessage: src["errorMessage"],
      warnings: (src["warnings"] as List?)?.cast<Map<String, dynamic>>(),
      isTruncated: src["isTruncated"] == true,
      nextOffset: src["nextOffset"],
      scores: (src["scores"] as List?)
          ?.map((e) => (e as num).toDouble())
          .toList(),
    );
  }

  /// (en) The search results will be retrieved as an array of
  /// the specified class.
  ///
  /// (ja) 検索結果を指定クラスの配列で取得します。
  ///
  /// * [fromDict] : Passes a function to restore an object from a dictionary.
  /// If the target is a CloneableFile,
  /// this is equivalent to the fromDict method.
  List<T> convert(T Function(Map<String, dynamic>) fromDict) {
    List<T> r = [];
    for (Map<String, dynamic> i in result) {
      r.add(fromDict(i));
    }
    return r;
  }

  @override
  QueryResult<T> clone() {
    return QueryResult<T>.fromDict(toDict());
  }

  @override
  Map<String, dynamic> toDict() {
    return {
      "className": className,
      "version": version,
      "isSuccess": isSuccess,
      "target": target,
      "type": type.name,
      "result": (UtilNonFinite.encode(result) as List)
          .cast<Map<String, dynamic>>(),
      "dbLength": dbLength,
      "updateCount": updateCount,
      "hitCount": hitCount,
      "errorMessage": errorMessage,
      "warnings": UtilNonFinite.encode(warnings),
      "isTruncated": isTruncated,
      "nextOffset": nextOffset,
      "scores": scores == null ? null : [...scores!],
    };
  }

  /// (en) Returns only the parts that have a meaning, e.g. to show the result
  /// to an AI whose context is small. It cannot be restored with fromDict.
  ///
  /// (ja) 意味のある部分だけを返します。読める量が少ないAIに結果を渡す場合などに使えます。
  /// fromDict では復元できません。
  Map<String, dynamic> toShortDict() => {
    "isSuccess": isSuccess,
    "hitCount": hitCount,
    if (updateCount != 0) "updateCount": updateCount,
    if (result.isNotEmpty) "result": UtilNonFinite.encode(result),
    if (scores?.isNotEmpty ?? false) "scores": [...scores!],
    "errorMessage": ?errorMessage,
    if (warnings?.isNotEmpty ?? false)
      "warnings": [for (final w in warnings!) w["message"]],
    if (isTruncated) "isTruncated": true,
    "nextOffset": ?nextOffset,
  };
}
