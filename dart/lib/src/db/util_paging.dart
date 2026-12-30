import 'package:collection/collection.dart';
import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/db/util_non_finite.dart';

/// (en) Utilities that determine the position of a page.
/// The results are the same as in the Python version.
///
/// (ja) ページの位置を決めるためのユーティリティです。
/// 結果は Python版と同じになります。
class UtilPaging {
  static const DeepCollectionEquality _equality = DeepCollectionEquality();

  /// (en) Applies offset, startAfter, and endBefore.
  /// The priority of offset, startAfter,
  /// and endBefore is "offset > startAfter > endBefore".
  /// If the item of startAfter or endBefore is not found (e.g. it was updated
  /// or deleted), the position is determined by its values of the sort fields.
  /// Returns null if there is no sortObj in that case.
  ///
  /// (ja) offset、startAfter、endBeforeを適用します。
  /// offset、startAfter、endBeforeの優先度は、offset > startAfter > endBeforeです。
  /// startAfter や endBefore のアイテムが見つからない場合（更新や削除など）は、
  /// そのアイテムのソート対象の値から位置を決めます。
  /// その場合に sortObj が無ければ null を返します。
  ///
  /// * [q] : The query.
  /// * [items] : The sorted items.
  static List<Map<String, dynamic>>? applyPosition(
    Query q,
    List<Map<String, dynamic>> items,
  ) {
    if (q.offset != null) {
      return q.offset! > 0 ? items.skip(q.offset!).toList() : items;
    }
    final Map<String, dynamic>? cursor = q.startAfter ?? q.endBefore;
    if (cursor == null || items.isEmpty) return items;
    final bool isAfter = q.startAfter != null;
    int index = _indexOf(items, cursor);
    if (index != -1) {
      if (isAfter) index++;
    } else {
      if (q.sortObj == null) return null;
      final compare = q.sortObj!.getComparator();
      index = items.indexWhere((item) {
        final int c = compare(item, cursor);
        return isAfter ? c > 0 : c >= 0;
      });
      if (index == -1) index = items.length;
    }
    return isAfter ? items.sublist(index) : items.sublist(0, index);
  }

  /// (en) Returns the index of the first item with the same contents,
  /// or -1 if there is none. NaN is treated as the same as NaN.
  ///
  /// (ja) 同じ内容を持つ最初のアイテムのインデックスを返します。
  /// 無い場合は -1 を返します。NaN 同士は同じものとして扱います。
  ///
  /// * [items] : The items to search.
  /// * [cursor] : The item to look for.
  static int _indexOf(
    List<Map<String, dynamic>> items,
    Map<String, dynamic> cursor,
  ) {
    final dynamic encoded = UtilNonFinite.encode(cursor, strict: false);
    if (_equality.equals(encoded, cursor)) {
      return items.indexWhere((item) => _equality.equals(item, cursor));
    }
    return items.indexWhere(
      (item) =>
          _equality.equals(UtilNonFinite.encode(item, strict: false), encoded),
    );
  }
}
