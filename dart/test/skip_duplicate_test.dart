import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

QueryResult _add(
  DeltaTraceDatabase db,
  List<Map<String, dynamic>> data,
  List<String> keys, {
  String? serialKey,
  bool must = true,
  Map<String, Permission>? permissions,
}) {
  final q = RawQueryBuilder.add(
    target: 't',
    rawAddData: data,
    serialKey: serialKey,
    returnData: true,
    mustAffectAtLeastOne: must,
    skipDuplicateKeys: keys,
  ).build();
  // サーバーに送る場合と同じく、辞書を経由する。
  return db.executeQuery(
    Query.fromDict(q.toDict()),
    collectionPermissions: permissions,
  );
}

/// 値を1件ずつ持つ要素を追加し、追加された要素の番号を返す。
/// Python版の test_skip_duplicate.py と同じ結果になる。
List<dynamic> _added(List<dynamic> existing, List<dynamic> values) {
  final db = DeltaTraceDatabase();
  db.executeQuery(
    RawQueryBuilder.add(
      target: 't',
      rawAddData: [
        for (final v in existing) {'a': v},
      ],
      mustAffectAtLeastOne: false,
    ).build(),
  );
  final r = _add(
    db,
    [
      for (int i = 0; i < values.length; i++) {'i': i, 'a': values[i]},
    ],
    ['a'],
    must: false,
  );
  expect(r.isSuccess, true);
  expect(r.updateCount, r.result.length);
  expect(r.dbLength, existing.length + r.result.length);
  return r.result.map((e) => e['i']).toList();
}

void main() {
  test('Values are compared by the auto_ rules', () {
    expect(_added(['x'], ['x', 'y', 'y', 'X']), [1, 3]);
    expect(_added([1], [1.0, true, '1', 2, 2.0]), [1, 2, 3]);
    expect(_added([true], [true, 1, false, 0]), [1, 2, 3]);
    expect(
      _added(
        [
          [1, 2],
          {'x': 1, 'y': 2},
        ],
        [
          [1, 2],
          [2, 1],
          [true, 2],
          {'y': 2, 'x': 1},
          {'x': true, 'y': 2},
        ],
      ),
      [1, 2, 4],
    );
    expect(_added([null], [null, null, '']), [0, 1, 2]);
    final nan = double.nan;
    expect(
      _added(
        [
          nan,
          [nan],
          {'x': nan},
        ],
        [
          nan,
          nan,
          [nan],
          [nan],
          {'x': nan},
          {'x': nan},
        ],
      ),
      [0, 1, 2, 3, 4, 5],
    );
  });

  test('Multiple keys, nested keys and missing keys', () {
    final db = DeltaTraceDatabase();
    final data = [
      {
        'a': 1,
        'b': {'c': 1},
      },
      {
        'a': 1,
        'b': {'c': 2},
      },
      {
        'a': 1,
        'b': {'c': 1, 'd': 0},
      },
      {'a': 1},
      {'a': 1},
    ];
    expect(_add(db, data, ['a', 'b.c']).updateCount, 4);
    expect(_add(db, data, ['a', 'b.c']).updateCount, 2);
    expect(_add(db, data, ['a'], must: false).updateCount, 0);
  });

  test('Serial numbers and notifications', () {
    final db = DeltaTraceDatabase();
    final data = [
      {'id': -1, 'a': 'x'},
      {'id': -1, 'a': 'x'},
      {'id': -1, 'a': 'y'},
    ];
    final r = _add(db, data, ['a'], serialKey: 'id');
    expect(r.result.map((e) => e['id']), [0, 1]);
    int notified = 0;
    db.addListener('t', () => notified++);
    final before = db.toDict();
    for (final must in [true, false]) {
      final r = _add(db, data, ['a'], serialKey: 'id', must: must);
      expect(r.isSuccess, !must);
      expect(db.toDict(), before);
    }
    expect(notified, 0);
    for (final keys in [
      <String>[],
      ['id', 'a'],
    ]) {
      final r = _add(
        db,
        [
          {'id': -1, 'a': 'z'},
        ],
        keys,
        serialKey: 'id',
      );
      expect(r.isSuccess, false);
      expect(r.errorMessage, contains('skipDuplicateKeys'));
    }
    expect(db.toDict(), before);
  });

  test('addCsv', () {
    final db = DeltaTraceDatabase();
    final q = QueryBuilder.addCsv(
      target: 't',
      csvText: 'a,b\nx,1\nx,2\ny,3',
      skipDuplicateKeys: ['a'],
    ).build();
    expect(db.executeQuery(q).updateCount, 2);
    expect(db.executeQuery(q).isSuccess, false);
    expect(db.collection('t').raw, [
      {'a': 'x', 'b': '1'},
      {'a': 'y', 'b': '3'},
    ]);
  });

  test('The read permission is required', () {
    final db = DeltaTraceDatabase();
    bool isAllowed(List<EnumQueryType> allows) => _add(
      db,
      [
        {'a': 1},
      ],
      ['a'],
      must: false,
      permissions: {'t': Permission(allows)},
    ).isSuccess;
    expect(isAllowed([EnumQueryType.add]), false);
    expect(isAllowed([EnumQueryType.search]), false);
    expect(isAllowed([EnumQueryType.add, EnumQueryType.search]), true);
    expect(isAllowed([EnumQueryType.add, EnumQueryType.searchOne]), true);
  });
}
