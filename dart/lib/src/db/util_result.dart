import 'dart:convert';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/db/util_non_finite.dart';

/// (en) Utilities that make the items returned by a query
/// (resultFields and maxResultBytes).
///
/// (ja) クエリで返す要素を作るユーティリティです（resultFields と maxResultBytes）。
class UtilResult {
  /// (en) Returns copies of the items, and whether some were left out because
  /// of maxResultBytes.
  ///
  /// (ja) 要素の写しと、maxResultBytes のために省いたものがあるかどうかを返します。
  ///
  /// * [q] : The query.
  /// * [items] : The items to return.
  static (List<Map<String, dynamic>>, bool) toRows(
    Query q,
    List<Map<String, dynamic>> items,
  ) {
    final bool isAggregate = q.type == EnumQueryType.aggregate;
    final tree =
        q.resultFields == null ||
            isAggregate ||
            q.type == EnumQueryType.getSchema
        ? null
        : _toTree(q.resultFields!);
    final int? maxBytes = q.maxResultBytes;
    if (maxBytes == null) {
      if (tree != null) return ([for (final i in items) _pick(i, tree)], false);
      return (
        (UtilCopy.jsonableDeepCopy(items) as List).cast<Map<String, dynamic>>(),
        false,
      );
    }
    // endBefore では、指定した位置に近い末尾の方を残す。
    final bool isBackward =
        !isAggregate &&
        q.endBefore != null &&
        q.offset == null &&
        q.startAfter == null;
    final List<Map<String, dynamic>> rows = [];
    bool isTruncated = false;
    int size = 2; // []
    for (final item in isBackward ? items.reversed : items) {
      final Map<String, dynamic> row = tree == null
          ? UtilCopy.jsonableDeepCopy(item)
          : _pick(item, tree);
      size += jsonBytes(row) + (rows.isEmpty ? 0 : 1);
      if (size > maxBytes) {
        isTruncated = true;
        break;
      }
      rows.add(row);
    }
    return (isBackward ? rows.reversed.toList() : rows, isTruncated);
  }

  /// (en) The size of the value as JSON without spaces, in UTF-8.
  ///
  /// (ja) 空白の無いJSONにしたときの、UTF-8での大きさです。
  ///
  /// * [value] : The value.
  static int jsonBytes(dynamic value) => utf8
      .encode(jsonEncode(UtilNonFinite.encode(value, strict: false)))
      .length;

  /// (en) Returns the offset of the next page, or null if there is none or it
  /// cannot be expressed with an offset. Only set if maxResultBytes is
  /// specified.
  ///
  /// (ja) 次のページの offset を返します。続きが無い場合と、offset で表せない場合は
  /// null です。maxResultBytes を指定した場合だけ設定します。
  ///
  /// * [q] : The query.
  /// * [returned] : The number of returned items.
  /// * [hitCount] : The number of all items.
  static int? nextOffset(Query q, int returned, int hitCount) {
    if (q.maxResultBytes == null || returned == 0) return null;
    if (q.offset == null && (q.startAfter != null || q.endBefore != null)) {
      return null;
    }
    final int offset = (q.offset ?? 0) > 0 ? q.offset! : 0;
    return offset + returned < hitCount ? offset + returned : null;
  }

  /// ["a.b", "c"] を {"a": {"b": null}, "c": null} にする。null はその項目の全体を表す。
  static Map<String, dynamic> _toTree(List<String> fields) {
    final Map<String, dynamic> tree = {};
    outer:
    for (final field in fields) {
      final keys = field.split(".");
      Map<String, dynamic> current = tree;
      for (final key in keys.take(keys.length - 1)) {
        // 外側の項目の全体が、既に指定されている。
        if (current.containsKey(key) && current[key] == null) continue outer;
        current = current.putIfAbsent(key, () => <String, dynamic>{});
      }
      current[keys.last] = null;
    }
    return tree;
  }

  static Map<String, dynamic> _pick(
    Map<String, dynamic> item,
    Map<String, dynamic> tree,
  ) {
    final Map<String, dynamic> r = {};
    for (final e in item.entries) {
      if (!tree.containsKey(e.key)) continue;
      final dynamic sub = tree[e.key];
      final dynamic value = e.value;
      if (sub == null) {
        r[e.key] = UtilCopy.jsonableDeepCopy(value);
      } else if (value is Map<String, dynamic>) {
        final picked = _pick(value, sub);
        if (picked.isNotEmpty) r[e.key] = picked;
      }
    }
    return r;
  }
}
