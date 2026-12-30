import 'dart:collection';

import 'package:collection/collection.dart';
import 'package:delta_trace_db/src/query/util_field.dart';

/// (en) This is a utility for finding duplicate items by the values of the
/// specified keys.
///
/// (ja) 指定したキーの値で、重複した要素を調べるためのユーティリティです。
class UtilDuplicate {
  static const DeepCollectionEquality _equality = DeepCollectionEquality();

  /// (en) Returns the items to add, without those that duplicate an existing
  /// item or an earlier item to add.
  /// Items are duplicates if the values of all keys are equal.
  /// An item in which a key is missing or null is never a duplicate.
  ///
  /// (ja) 追加する要素から、既存の要素、または追加する要素のうち先にあるものと
  /// 重複する要素を除いて返します。
  /// 全てのキーの値が等しい要素を重複とみなします。
  /// キーがない、または値が null の要素は、重複とはみなしません。
  ///
  /// * [addData] : The items to add.
  /// * [existing] : The items that already exist.
  /// * [keys] : The keys to compare. Nested fields can be specified with ".".
  static List<Map<String, dynamic>> skipDuplicates(
    List<Map<String, dynamic>> addData,
    List<Map<String, dynamic>> existing,
    List<String> keys,
  ) {
    final newValues = [for (final item in addData) _keyValues(item, keys)];
    // まだ存在しない値の集合。既存の要素と、先に追加した要素の値を除いていく。
    final notYet = HashSet<List<dynamic>>(
      equals: _equality.equals,
      hashCode: _equality.hash,
    )..addAll(newValues.nonNulls);
    for (final item in existing) {
      if (notYet.isEmpty) break;
      final values = _keyValues(item, keys);
      if (values != null) notYet.remove(values);
    }
    return [
      for (int i = 0; i < addData.length; i++)
        if (newValues[i] == null || notYet.remove(newValues[i])) addData[i],
    ];
  }

  /// (en) For the upsert query. For each item, returns the index of the existing
  /// item whose values of all keys are equal, and that of the first earlier item
  /// in [items] that has the same values. The second return value is an error
  /// message if they cannot be decided.
  ///
  /// (ja) upsert クエリ用です。要素ごとに、全てのキーの値が等しい既存の要素の位置と、
  /// [items] の中で先にある、同じ値を持つ最初の要素の位置を返します。
  /// 決められない場合は、2つ目の戻り値がエラーの文になります。
  ///
  /// * [items] : The items to write.
  /// * [existing] : The items that already exist.
  /// * [keys] : The keys to compare. Nested fields can be specified with ".".
  static (List<(int?, int?)>, String?) findSame(
    List<Map<String, dynamic>> items,
    List<Map<String, dynamic>> existing,
    List<String> keys,
  ) {
    final first = HashMap<List<dynamic>, int>(
      equals: _equality.equals,
      hashCode: _equality.hash,
    );
    final List<List<dynamic>> values = [];
    for (int i = 0; i < items.length; i++) {
      final v = _keyValues(items[i], keys);
      if (v == null || _hasNaN(v)) {
        return (
          [],
          "addData[$i] must have a value for all of the matchKeys "
              "(${keys.join(", ")}).",
        );
      }
      values.add(v);
      first.putIfAbsent(v, () => i);
    }
    final Map<int, int> found = {};
    for (int n = 0; n < existing.length; n++) {
      final v = _keyValues(existing[n], keys);
      final int? i = v == null ? null : first[v];
      if (i == null) continue;
      if (found.containsKey(i)) {
        return (
          [],
          "Two or more items match the matchKeys of addData[$i]. "
              "Delete the duplicates first, or use other matchKeys.",
        );
      }
      found[i] = n;
    }
    return (
      [
        for (int i = 0; i < values.length; i++)
          (
            found[first[values[i]]],
            first[values[i]] == i ? null : first[values[i]],
          ),
      ],
      null,
    );
  }

  static bool _hasNaN(dynamic value) => switch (value) {
    num() => value.isNaN,
    Map() => value.values.any(_hasNaN),
    Iterable() => value.any(_hasNaN),
    _ => false,
  };

  /// (en) Returns the values of the keys, or null if one is missing or null.
  ///
  /// (ja) キーの値を返します。ない、または null のキーがあれば null を返します。
  ///
  /// * [item] : The item to read.
  /// * [keys] : The keys to read.
  static List<dynamic>? _keyValues(
    Map<String, dynamic> item,
    List<String> keys,
  ) {
    final List<dynamic> values = [];
    for (final key in keys) {
      final dynamic value = UtilField.getNestedFieldValue(item, key);
      if (value == null) return null;
      values.add(value);
    }
    return values;
  }
}
