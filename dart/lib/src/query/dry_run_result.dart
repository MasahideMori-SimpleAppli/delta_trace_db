import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/db/util_non_finite.dart';

/// (en) The result of a DryRunQuery.
/// Nothing has been changed in the database.
///
/// (ja) DryRunQuery の結果です。データベースは何も変わっていません。
class DryRunResult extends QueryExecutionResult {
  static const String className = "DryRunResult";
  static const String version = "1";

  QueryExecutionResult result;
  List<Map<String, dynamic>> changes;

  /// * [result] : The result that the query would return if it were really
  /// executed.
  /// * [changes] : One map for each collection that would change:
  /// "collection", "added", "changed", "deleted" (numbers of items),
  /// "isCreated", "isRemoved" and "examples", a list of
  /// {"before": item or null, "after": item or null}.
  DryRunResult(this.result, this.changes) : super(isSuccess: result.isSuccess);

  /// (en) Restore this object from the dictionary.
  ///
  /// (ja) このオブジェクトを辞書から復元します。
  ///
  /// * [src] : A dictionary made with toDict of this class.
  factory DryRunResult.fromDict(Map<String, dynamic> src) => DryRunResult(
    QueryExecutionResult.fromDict(src["result"]),
    UtilNonFinite.decodeItems(src["changes"]),
  );

  @override
  Map<String, dynamic> toDict() => {
    "className": className,
    "version": version,
    "isSuccess": isSuccess,
    "result": result.toDict(),
    "changes": (UtilNonFinite.encode(changes) as List)
        .cast<Map<String, dynamic>>(),
  };

  @override
  DryRunResult clone() => DryRunResult.fromDict(toDict());
}
