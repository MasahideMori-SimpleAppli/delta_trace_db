import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:file_state_manager/file_state_manager.dart';

/// (en) Executes a query without changing the database,
/// to check what it would change.
/// This is a separate class so that a server that does not support it rejects
/// the query instead of really executing it.
///
/// (ja) データベースを変えずにクエリを実行し、何が変わるかを確かめます。
/// 別のクラスにしているのは、対応していないサーバーが、本当に実行してしまわずに
/// このクエリを拒否するようにするためです。
class DryRunQuery extends CloneableFile {
  static const String className = "DryRunQuery";
  static const String version = "1";

  /// A Query or a TransactionQuery.
  CloneableFile query;
  int exampleLimit;

  /// * [query] : The Query or TransactionQuery to check.
  /// * [exampleLimit] : The maximum number of changed items to return for each
  /// collection. If 0, only the numbers are returned. maxResultBytes of the
  /// query does not limit these items, so use a small value if the items are
  /// large.
  DryRunQuery(this.query, {this.exampleLimit = 3}) {
    if (query is! Query && query is! TransactionQuery) {
      throw ArgumentError("query must be a Query or a TransactionQuery.");
    }
  }

  /// (en) Restore this object from the dictionary.
  ///
  /// (ja) このオブジェクトを辞書から復元します。
  ///
  /// * [src] : A dictionary made with toDict of this class.
  factory DryRunQuery.fromDict(Map<String, dynamic> src) {
    final dynamic q = QueryFormatError.require(src, "query", "DryRunQuery");
    if (q is! Map<String, dynamic>) {
      throw QueryFormatError(
        "DryRunQuery.query",
        null,
        [],
        "DryRunQuery.query: must be a Query or a TransactionQuery.",
      );
    }
    final dynamic limit = src["exampleLimit"];
    if (limit is! int?) {
      throw QueryFormatError(
        "DryRunQuery.exampleLimit",
        null,
        [],
        "DryRunQuery.exampleLimit: must be an integer.",
      );
    }
    return DryRunQuery(
      q["className"] == "TransactionQuery"
          ? TransactionQuery.fromDict(q)
          : Query.fromDict(q),
      exampleLimit: limit ?? 3,
    );
  }

  @override
  Map<String, dynamic> toDict() => {
    "className": className,
    "version": version,
    "query": query.toDict(),
    "exampleLimit": exampleLimit,
  };

  @override
  DryRunQuery clone() => DryRunQuery.fromDict(toDict());
}
