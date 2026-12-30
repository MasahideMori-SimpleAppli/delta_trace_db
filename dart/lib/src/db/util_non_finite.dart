import 'package:delta_trace_db/src/db/util_copy.dart';

/// (en) Utilities for storing NaN, Infinity and -Infinity in JSON, which has
/// no notation for them. They are converted to a map such as
/// `{"$float": "NaN"}` by toDict and converted back to a double by fromDict.
/// The results are identical to the Python version.
///
/// (ja) JSON に表記が無い NaN、Infinity、-Infinity を保存するためのユーティリティです。
/// toDict で `{"$float": "NaN"}` のような Map に変換し、fromDict で小数に戻します。
/// 結果はPython版と同一になります。
class UtilNonFinite {
  static const String _marker = r'$float';
  static const int _maxDepth = 100; // UtilCopy と同じ上限
  static const Map<String, double> _values = {
    'NaN': double.nan,
    'Infinity': double.infinity,
    '-Infinity': double.negativeInfinity,
  };

  /// (en) Returns a copy of a value in which non-finite numbers are converted
  /// to maps that can be stored in JSON.
  ///
  /// (ja) 有限でない小数を、JSON に保存できる Map に変換したコピーを返します。
  ///
  /// * [value] : The conversion target.
  /// * [strict] : If true, throws [ArgumentError] on unsupported types and
  /// excessive depth, the same as UtilCopy.jsonableDeepCopy.
  /// If false, values of unsupported types are returned as they are.
  /// * [depth] : This is an internal parameter to limit recursive calls.
  static dynamic encode(dynamic value, {bool strict = true, int depth = 0}) {
    if (value is num && !value.isFinite) {
      return <String, dynamic>{_marker: value.toString()};
    }
    if (strict && depth > _maxDepth) {
      throw ArgumentError('Exceeded max allowed nesting depth');
    }
    if (value is Map<String, dynamic>) {
      return value.map<String, dynamic>(
        (k, v) => MapEntry(k, encode(v, strict: strict, depth: depth + 1)),
      );
    }
    if (value is List) {
      return <dynamic>[
        for (final v in value) encode(v, strict: strict, depth: depth + 1),
      ];
    }
    return strict ? UtilCopy.jsonableDeepCopy(value) : value;
  }

  /// (en) Returns a copy of a value in which the maps made by [encode] are
  /// converted back to non-finite numbers.
  ///
  /// (ja) [encode] で作られた Map を、有限でない小数に戻したコピーを返します。
  ///
  /// * [value] : The conversion target.
  static dynamic decode(dynamic value) {
    if (value is Map<String, dynamic>) {
      if (value.length == 1) {
        final double? d = _values[value[_marker]];
        if (d != null) return d;
      }
      return decodeMap(value);
    }
    if (value is List) return <dynamic>[for (final v in value) decode(v)];
    return value;
  }

  /// (en) Applies [decode] to each value of a map that is always a map, such
  /// as an item. Other values are returned as they are.
  ///
  /// (ja) アイテムのように必ず Map である値について、中の各値に [decode] を適用します。
  /// Map 以外の値はそのまま返します。
  ///
  /// * [value] : The conversion target.
  static dynamic decodeMap(dynamic value) => value is Map<String, dynamic>
      ? value.map<String, dynamic>((k, v) => MapEntry(k, decode(v)))
      : value;

  /// (en) Applies [decodeMap] to each item of a list.
  ///
  /// (ja) リストの各アイテムに [decodeMap] を適用します。
  ///
  /// * [items] : The items.
  static List<Map<String, dynamic>> decodeItems(dynamic items) => <dynamic>[
    for (final item in items as List) decodeMap(item),
  ].cast<Map<String, dynamic>>();
}
