import 'package:collection/collection.dart';

/// (en) This is a utility for comparing values without type conversion (auto_).
/// The results are the same as in the Python version.
///
/// (ja) 型変換なし（auto_）で値を比較するためのユーティリティです。
/// 結果は Python版と同じになります。
class UtilCompare {
  static const DeepCollectionEquality _equality = DeepCollectionEquality();

  /// (en) Returns whether the values are equal.
  /// Lists and maps are compared by their contents.
  ///
  /// (ja) 値が等しいかどうかを返します。List と Map は中身で比較します。
  ///
  /// * [a] : The value to compare.
  /// * [b] : The other value to compare.
  static bool equals(dynamic a, dynamic b) =>
      a is Iterable || a is Map ? _equality.equals(a, b) : a == b;

  /// (en) Returns whether the values contain a value that is equal to
  /// the specified one.
  ///
  /// (ja) 指定した値と等しい値が含まれているかどうかを返します。
  ///
  /// * [values] : The values to search.
  /// * [value] : The value to look for.
  static bool contains(Iterable<dynamic> values, dynamic value) =>
      value is Iterable || value is Map
      ? values.any((v) => _equality.equals(v, value))
      : values.contains(value);
}
