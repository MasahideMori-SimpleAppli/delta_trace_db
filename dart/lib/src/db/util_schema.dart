class _Field {
  int count = 0;
  final Map<String, int> types = {};
  final List<dynamic> examples = [];
  final Set<(String, Object)> seen = {};
  bool isAllValues = true;

  void addExample(Object value, String type) {
    // NaN 同士を同じ値として扱う。
    final key = value is double && value.isNaN ? ("nan", "NaN") : (type, value);
    if (seen.contains(key)) return;
    if (examples.length == UtilSchema.maxExamples) {
      isAllValues = false;
      return;
    }
    seen.add(key);
    if (value is String && value.runes.length > UtilSchema.maxExampleLength) {
      value =
          "${String.fromCharCodes(value.runes.take(UtilSchema.maxExampleLength))}…";
      isAllValues = false;
    }
    examples.add(value);
  }
}

/// (en) Utilities for the getSchema query, used in internal DB processing.
///
/// (ja) DBの内部処理で利用する、getSchemaクエリ用のユーティリティです。
class UtilSchema {
  static const int _maxFields = 200; // IDをキーにしたMapなどで、結果が大きくなりすぎないための上限
  static const int maxExamples = 5;
  static const int maxExampleLength = 40;

  /// (en) Returns the overview of a collection: the number of items, and the
  /// name, types and example values of each field. Nested fields are joined
  /// with ".". The inside of a list is not searched, but its scalar values are
  /// used as examples.
  ///
  /// (ja) コレクションの概要（件数と、各項目の名前、型、値の例）を返します。
  /// ネストした項目は "." で連結します。リストの内側は探索しませんが、中の値は例に使います。
  ///
  /// * [name] : The collection name.
  /// * [items] : The items.
  /// * [limit] : The maximum number of items to scan. They are taken at even
  /// intervals. Null scans all.
  /// * [withExamples] : If false, the example values are not included.
  static Map<String, dynamic> collect(
    String name,
    List<Map<String, dynamic>> items,
    int? limit,
    bool withExamples,
  ) {
    if (limit != null && limit < 0) {
      throw ArgumentError("limit must be 0 or greater.");
    }
    final int n = items.length;
    final int k = limit == null || limit > n ? n : limit;
    final Map<String, _Field> fields = {};
    bool isTruncated = false;
    void scan(Map<String, dynamic> map, String prefix) {
      for (final e in map.entries) {
        final String path = "$prefix${e.key}";
        final dynamic value = e.value;
        _Field? f = fields[path];
        if (f == null) {
          if (fields.length == _maxFields) {
            isTruncated = true;
            continue;
          }
          f = fields[path] = _Field();
        }
        f.count++;
        final String type = typeName(value);
        f.types[type] = (f.types[type] ?? 0) + 1;
        if (value is Map<String, dynamic>) {
          scan(value, "$path.");
        } else if (withExamples &&
            (f.isAllValues || f.examples.length < maxExamples) &&
            value != null) {
          if (value is List) {
            for (final v in value) {
              if (v != null && v is! List && v is! Map) {
                f.addExample(v, typeName(v));
              }
            }
          } else {
            f.addExample(value, type);
          }
        }
      }
    }

    for (int i = 0; i < k; i++) {
      // 周期的に並ぶ値を見落とさないように、区間の中で位置をずらす。
      scan(items[k == n ? i : i * n ~/ k + i * 7919 % (n ~/ k)], "");
    }
    return {
      "collection": name,
      "length": n,
      "scanned": k,
      "fields": <Map<String, dynamic>>[
        for (final MapEntry(key: path, value: f) in fields.entries)
          {
            "name": path,
            "count": f.count,
            "types": f.types,
            if (f.examples.isNotEmpty) "examples": f.examples,
            if (f.examples.isNotEmpty) "isAllValues": f.isAllValues && k == n,
          },
      ],
      "isFieldsTruncated": isTruncated,
    };
  }

  /// (en) Returns the name of the type, the same as in the Python version.
  /// On the web, a double without a fractional part becomes "int".
  ///
  /// (ja) 型の名前を返します。Python版と同じです。
  /// Webでは、小数部の無い double は "int" になります。
  ///
  /// * [value] : The value.
  static String typeName(dynamic value) => switch (value) {
    null => "null",
    bool() => "bool",
    int() => "int",
    double() => "float",
    String() => "string",
    Map() => "map",
    _ => "list",
  };
}
