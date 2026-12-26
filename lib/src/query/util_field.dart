/// (en) This is a utility for field access used in internal DB processing.
///
/// (ja) DBの内部処理で利用する、フィールドアクセスに関するユーティリティです。
class UtilField {
  /// (en) Functions for accessing nested fields of a dictionary.
  /// Returns the found value, or None if it doesn't exist.
  ///
  /// (ja) 辞書の、ネストされたフィールドにアクセスするための関数です。
  /// 見つかった値、または存在しなければ null を返します。
  ///
  /// * [map] : A map to explore.
  /// * [path] : A "." separated search path, such as user.name.
  static dynamic getNestedFieldValue(Map<String, dynamic> map, String path) {
    final keys = path.split('.');
    dynamic current = map;
    for (final key in keys) {
      if (current is Map<String, dynamic> && current.containsKey(key)) {
        current = current[key];
      } else {
        return null;
      }
    }
    return current;
  }

  /// (en) Returns whether the (nested) field exists.
  /// A field whose value is null also exists.
  ///
  /// (ja) （ネストされた）フィールドが存在するかどうかを返します。
  /// 値が null のフィールドも存在するとみなします。
  ///
  /// * [map] : A map to explore.
  /// * [path] : A "." separated search path, such as user.name.
  static bool hasField(Map<String, dynamic> map, String path) {
    dynamic current = map;
    for (final key in path.split('.')) {
      if (current is! Map<String, dynamic> || !current.containsKey(key)) {
        return false;
      }
      current = current[key];
    }
    return true;
  }

  /// (en) Returns the names of all fields used in the items, without
  /// duplicates, in the order in which they first appear.
  /// Nested fields are joined with ".". The inside of a list is not searched.
  ///
  /// (ja) 要素で使われている全てのフィールドの名前を、重複なしで
  /// 最初に現れた順に返します。
  /// ネストしたフィールドは "." で連結します。リストの内側は探索しません。
  ///
  /// * [items] : The items to scan.
  static List<String> collectKeys(List<Map<String, dynamic>> items) {
    final Set<String> keys = {};
    void scan(Map<String, dynamic> map, String prefix) {
      for (final entry in map.entries) {
        final String path = "$prefix${entry.key}";
        keys.add(path);
        final dynamic value = entry.value;
        if (value is Map<String, dynamic>) {
          scan(value, "$path.");
        }
      }
    }

    for (final item in items) {
      scan(item, "");
    }
    return keys.toList();
  }
}
