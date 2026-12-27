import 'dart:collection';

import 'package:collection/collection.dart';
import 'package:delta_trace_db/src/query/util_compare.dart';
import 'package:delta_trace_db/src/query/util_field.dart';

/// (en) An index used by merge queries to find the item of a source collection
/// whose key is equal to a value. The values are compared with
/// UtilCompare.equals, and the first matching item is used.
///
/// (ja) マージクエリで、キーの値が等しいソースコレクションのアイテムを
/// 探すためのインデックスです。値は UtilCompare.equals で比較し、
/// 最初に一致するアイテムを使用します。
class MergeSourceIndex {
  final Map<dynamic, Map<String, dynamic>> _index = HashMap(
    equals: UtilCompare.equals,
    hashCode: const DeepCollectionEquality().hash,
  );

  /// * [items] : The items of the source collection.
  /// * [sourceKey] : The key compared with the relation key.
  MergeSourceIndex(List<Map<String, dynamic>> items, String sourceKey) {
    for (final item in items) {
      final dynamic v = UtilField.getNestedFieldValue(item, sourceKey);
      if (v != null) _index.putIfAbsent(v, () => item);
    }
  }

  /// (en) Returns the item whose key is equal to the value,
  /// or null if there is none.
  ///
  /// (ja) キーが値と等しいアイテムを返します。無い場合は null を返します。
  ///
  /// * [value] : The value of the relation key.
  Map<String, dynamic>? find(dynamic value) =>
      value == null ? null : _index[value];
}
