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

  /// (en) Compares strings in the order of Unicode code points.
  /// String.compareTo uses the order of UTF-16 code units, in which characters
  /// above U+FFFF, such as emoji, come before U+E000 to U+FFFF.
  ///
  /// (ja) 文字列を Unicode のコードポイント順で比較します。
  /// String.compareTo は UTF-16 の順のため、絵文字などの U+FFFF を超える文字が
  /// U+E000 から U+FFFF の文字より前になります。
  ///
  /// * [a] : The left value.
  /// * [b] : The right value.
  ///
  /// Returns a negative value if a < b, 0 if equal, a positive value if a > b.
  static int compareStrings(String a, String b) {
    final int n = a.length < b.length ? a.length : b.length;
    for (int i = 0; i < n; i++) {
      final int x = a.codeUnitAt(i);
      final int y = b.codeUnitAt(i);
      if (x == y) continue;
      // 片方だけがサロゲート（U+FFFF を超える文字の一部）なら、そちらが後。
      if (x >= 0xD800 && y >= 0xD800 && (x < 0xE000) != (y < 0xE000)) {
        return x < 0xE000 ? 1 : -1;
      }
      return x - y;
    }
    return a.length - b.length;
  }
}
