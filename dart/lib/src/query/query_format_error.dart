import 'package:delta_trace_db/src/query/util_name.dart';

/// (en) Thrown when a query in JSON has a wrong or missing value.
/// The message says what can be used instead,
/// so it can be returned to an AI as it is.
///
/// (ja) JSONのクエリに、間違った値や足りない値がある場合の例外です。
/// 代わりに使える値がメッセージに入るため、そのままAIに返せます。
class QueryFormatError extends ArgumentError {
  /// The place in the query (e.g. Query.type).
  final String where;

  /// The wrong value, or the name of the missing key.
  final String? wrongName;

  /// The similar names, or all names if none is similar.
  final List<String> candidates;

  /// * [where] : The place in the query (e.g. Query.type).
  /// * [wrongName] : The wrong value, or the name of the missing key.
  /// * [candidates] : The similar names, or all names if none is similar.
  /// * [message] : The message.
  QueryFormatError(this.where, this.wrongName, this.candidates, String message)
    : super(message);

  @override
  String toString() => "$message";

  /// (en) Returns the contents in the form of a failed result.
  ///
  /// (ja) 失敗の結果の形で、内容を返します。
  Map<String, dynamic> toDict() => {
    "className": "QueryFormatError",
    "isSuccess": false,
    "where": where,
    "name": wrongName,
    "candidates": candidates,
    "errorMessage": message,
  };

  /// (en) Returns the enum value of the name.
  ///
  /// (ja) 名前に対応する Enum の値を返します。
  ///
  /// * [values] : The values of the enum.
  /// * [name] : The name.
  /// * [where] : The place in the query.
  static E parseEnum<E extends Enum>(
    List<E> values,
    dynamic name,
    String where,
  ) {
    for (final E e in values) {
      if (e.name == name) return e;
    }
    final List<String> names = [for (final E e in values) e.name];
    final List<String> similar = name is String
        ? UtilName.similar(name, names)
        : [];
    final String shown = name is String ? UtilName.quote([name]) : "the value";
    final String hint = similar.isNotEmpty
        ? "Did you mean ${UtilName.quote(similar)}?"
        : "Use one of ${UtilName.quote(names)}.";
    throw QueryFormatError(
      where,
      name is String ? name : null,
      similar.isNotEmpty ? similar : names,
      "$where: $shown cannot be used. $hint",
    );
  }

  /// (en) Returns the value of a required key.
  ///
  /// (ja) 必須のキーの値を返します。
  ///
  /// * [src] : The map.
  /// * [key] : The key.
  /// * [where] : The place in the query.
  static dynamic require(Map<String, dynamic> src, String key, String where) {
    if (src.containsKey(key)) return src[key];
    final List<String> similar = UtilName.similar(key, src.keys);
    final String hint = similar.isNotEmpty
        ? " Rename ${UtilName.quote(similar.take(1))} to it."
        : "";
    throw QueryFormatError(
      where,
      key,
      similar,
      '$where: "$key" is required.$hint',
    );
  }
}
