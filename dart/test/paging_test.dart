import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

// Python版（test_paging.py）と同じ結果になる。
void main() {
  List<dynamic>? page(
    List<Map<String, dynamic>> items, {
    AbstractSort? sort,
    Map<String, dynamic>? after,
    Map<String, dynamic>? before,
  }) {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(target: 'c', rawAddData: items).build(),
    );
    final results = [
      for (final b in [
        RawQueryBuilder.getAll(
          target: 'c',
          sortObj: sort,
          startAfter: after,
          endBefore: before,
          limit: 2,
        ),
        RawQueryBuilder.search(
          target: 'c',
          queryNode: AndNode([]),
          sortObj: sort,
          startAfter: after,
          endBefore: before,
          limit: 2,
        ),
      ])
        db.executeQuery(Query.fromDict(b.build().toDict())),
    ];
    final ids = [
      for (final r in results)
        r.isSuccess ? [for (final e in r.result) e['i']] : r.errorMessage,
    ];
    expect(ids[0], ids[1]);
    return ids[0] is List ? ids[0] as List : null;
  }

  final deleted = [
    for (final i in [0, 1, 3, 4]) {'i': i, 'v': 0},
  ];
  final updated = [
    for (int i = 0; i < 5; i++) {'i': i, 'v': i == 2 ? 9 : 0},
  ];
  const cursor = {'i': 2, 'v': 0};

  test('the position is determined by the sort fields', () {
    final asc = SingleSort(field: 'i');
    final desc = SingleSort(field: 'i', reversed: true);
    for (final items in [deleted, updated]) {
      expect(page(items, sort: asc, after: cursor), [3, 4]);
      expect(page(items, sort: asc, before: cursor), [0, 1]);
      expect(page(items, sort: desc, after: cursor), [1, 0]);
      expect(page(items, sort: desc, before: cursor), [4, 3]);
      final multi = MultiSort([SingleSort(field: 'x'), asc]);
      expect(page(items, sort: multi, after: cursor), [3, 4]);
    }
    expect(page(deleted, sort: asc, after: {'i': 9}), []);
    expect(page(deleted, sort: asc, before: {'i': 9}), [3, 4]);
  });

  test('fails without sortObj', () {
    expect(page(deleted, after: cursor), null);
    expect(page(deleted, before: cursor), null);
    expect(page([], after: cursor), []);
    expect(page(updated, after: {'i': 1, 'v': 0}), [2, 3]);
  });

  test('an item with NaN is found', () {
    final items = [
      {'i': 0, 'v': 1.5},
      {'i': 1, 'v': double.nan},
      {'i': 2, 'v': double.infinity},
    ];
    expect(page(items, after: items[1]), [2]);
    expect(page(items, before: items[1]), [0]);
    expect(page(items, before: items[2]), [0, 1]);
  });
}
