import 'package:delta_trace_db/delta_trace_db.dart';

/// (en) Utilities for the mask query, used in internal DB processing.
///
/// (ja) DBの内部処理で利用する、maskクエリ用のユーティリティです。
class UtilMask {
  /// (en) Overwrites the fields of the items in place, and returns the
  /// changed items as references.
  ///
  /// (ja) 要素のフィールドを直接上書きし、変更した要素を参照で返します。
  ///
  /// * [items] : The items to mask.
  /// * [fields] : The fields to mask. Nested fields are separated by ".".
  /// * [value] : The value written to the fields.
  /// * [addMissingFields] : If true, the fields are also added to the items
  /// that do not have them, and the masked fields are moved to the end of
  /// every item.
  ///
  /// Throws : ArgumentError, before changing anything, if the value is not
  /// JSON serializable or nested too deeply.
  static List<Map<String, dynamic>> maskItems(
    List<Map<String, dynamic>> items,
    List<String> fields,
    dynamic value,
    bool addMissingFields,
  ) {
    // 外側のフィールドも指定されているものは、外側のマスクに含まれるので除く。
    final List<List<String>> paths = [
      for (final f in fields.toSet())
        if (!fields.any((other) => f.startsWith("$other."))) f.split("."),
    ];
    // 不正なマスク値や、書き込むとDBを保存できなくなる深さの値は、変更前に例外にする。
    // 深さは、コレクションのリストと要素の2階層も含めて数える。
    int maxPathLength = 0;
    for (final path in paths) {
      if (path.length > maxPathLength) maxPathLength = path.length;
    }
    final dynamic checkedValue = UtilCopy.jsonableDeepCopy(
      value,
      depth: maxPathLength + 1,
    );
    final List<Map<String, dynamic>> changed = [];
    for (final item in items) {
      bool isChanged = false;
      for (final path in paths) {
        if (_maskPath(item, path, checkedValue, addMissingFields)) {
          isChanged = true;
        }
      }
      if (isChanged) changed.add(item);
    }
    return changed;
  }

  /// (en) Masks one field, and returns whether it was written.
  ///
  /// (ja) 1つのフィールドをマスクし、書き込んだかどうかを返します。
  ///
  /// * [map] : The map that has the first key of the path.
  /// * [path] : The keys to the field.
  /// * [value] : The value written to the field.
  /// * [addMissingFields] : If true, the field is added even if it does not
  /// exist.
  static bool _maskPath(
    Map<String, dynamic> map,
    List<String> path,
    dynamic value,
    bool addMissingFields,
  ) {
    final String key = path.first;
    dynamic newValue;
    if (path.length == 1) {
      if (!map.containsKey(key) && !addMissingFields) return false;
      newValue = UtilCopy.jsonableDeepCopy(value);
    } else {
      newValue = map[key];
      if (newValue == null && !addMissingFields) return false;
      final List<String> rest = path.sublist(1);
      if (newValue is Map<String, dynamic>) {
        if (!_maskPath(newValue, rest, value, addMissingFields)) return false;
      } else {
        // マップではない親は隠すべき情報を含む可能性があるため、置き換える。
        final Map<String, dynamic> replaced = {};
        _maskPath(replaced, rest, value, true);
        newValue = replaced;
      }
    }
    if (addMissingFields) {
      // 元々なかった要素が並び順から分からないように、必ず末尾に置く。
      map.remove(key);
    }
    map[key] = newValue;
    return true;
  }
}
