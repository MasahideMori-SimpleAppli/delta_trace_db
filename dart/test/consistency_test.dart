import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

DeltaTraceDatabase _db(List<dynamic> values) {
  final db = DeltaTraceDatabase();
  db.executeQuery(
    RawQueryBuilder.add(
      target: 't',
      rawAddData: [
        for (int i = 0; i < values.length; i++) {'id': i, 'a': values[i]},
      ],
    ).build(),
  );
  return db;
}

/// 条件に一致した要素の id を返す。Python版の test_consistency.py と同じ結果になる。
List<dynamic> _ids(DeltaTraceDatabase db, QueryNode node) => db
    .executeQuery(RawQueryBuilder.search(target: 't', queryNode: node).build())
    .result
    .map((e) => e['id'])
    .toList();

void main() {
  test('A failed query changes nothing', () {
    for (final values in [
      [1, 'x'],
      [1, 2.5],
    ]) {
      final db = _db(values);
      final before = db.toDict();
      int notified = 0;
      db.addListener('t', () => notified++);
      final node = FieldGreaterThanOrEqual('id', 0);
      final sort = SingleSort(field: 'a');
      for (final q in [
        RawQueryBuilder.delete(
          target: 't',
          queryNode: node,
          sortObj: sort,
          returnData: true,
        ),
        RawQueryBuilder.update(
          target: 't',
          queryNode: node,
          overrideData: {'b': 1},
          sortObj: sort,
          returnData: true,
        ),
        RawQueryBuilder.add(target: 'n', rawAddData: []),
        RawQueryBuilder.clearAdd(target: 'n', rawAddData: []),
        QueryBuilder.addCsv(target: 'n', csvText: 'a,b'),
        RawQueryBuilder.add(
          target: 'n',
          rawAddData: [
            {'a': 1},
          ],
          serialKey: 'id',
        ),
      ]) {
        expect(db.executeQuery(q.build()).isSuccess, false);
        expect(db.toDict(), before);
      }
      expect(notified, 0);
    }
  });

  test('update and delete return sorted data', () {
    final db = _db([3, 1, 2]);
    final sort = SingleSort(field: 'a');
    final node = FieldGreaterThanOrEqual('a', 2);
    final updated = db.executeQuery(
      RawQueryBuilder.update(
        target: 't',
        queryNode: node,
        overrideData: {
          'b': [0],
        },
        sortObj: sort,
        returnData: true,
      ).build(),
    );
    final expected = [
      {
        'id': 2,
        'a': 2,
        'b': [0],
      },
      {
        'id': 0,
        'a': 3,
        'b': [0],
      },
    ];
    expect(updated.result, expected);
    // 戻り値や他の要素と、中身のリストを共有しない。
    (updated.result.first['b'] as List).add(1);
    (db.collection('t').raw[0]['b'] as List).add(2);
    expect(db.collection('t').raw[2]['b'], [0]);
    db.collection('t').raw[0]['b'] = [0];
    final deleted = db.executeQuery(
      RawQueryBuilder.delete(
        target: 't',
        queryNode: node,
        sortObj: sort,
        returnData: true,
      ).build(),
    );
    expect(deleted.result, expected);
    expect(db.collection('t').raw, [
      {'id': 1, 'a': 1},
    ]);
  });

  test('deleteOne returns the item only with returnData', () {
    for (final returnData in [true, false]) {
      final r = _db([1]).executeQuery(
        RawQueryBuilder.deleteOne(
          target: 't',
          queryNode: FieldEquals('a', 1),
          returnData: returnData,
        ).build(),
      );
      expect(r.updateCount, 1);
      expect(r.result.length, returnData ? 1 : 0);
    }
  });

  test('auto_ comparisons', () {
    final db = _db([
      true,
      1,
      1.0,
      '2025-06-01',
      [1, 2],
      [true, 2],
      {
        'k': [1],
      },
      null,
      [
        [1],
      ],
    ]);
    expect(_ids(db, FieldEquals('a', true)), [0]);
    expect(_ids(db, FieldEquals('a', 1)), [1, 2]);
    expect(_ids(db, FieldEquals('a', [1, 2])), [4]);
    expect(
      _ids(
        db,
        FieldEquals('a', {
          'k': [1],
        }),
      ),
      [6],
    );
    expect(_ids(db, FieldNotEquals('a', [1, 2])), [0, 1, 2, 3, 5, 6, 7, 8]);
    expect(
      _ids(
        db,
        FieldIn('a', [
          true,
          [1, 2],
        ]),
      ),
      [0, 4],
    );
    expect(
      _ids(
        db,
        FieldNotIn('a', [
          1,
          [1, 2],
        ]),
      ),
      [0, 3, 5, 6, 7, 8],
    );
    expect(_ids(db, FieldContains('a', 1)), [4]);
    expect(_ids(db, FieldContains('a', [1])), [8]);
    expect(_ids(db, FieldGreaterThan('a', '2025-01-01')), [3]);
    expect(_ids(db, FieldLessThan('a', '2025-01-01')), []);
    expect(_ids(db, FieldGreaterThanOrEqual('a', '2025-06-01')), [3]);
    expect(_ids(db, FieldLessThanOrEqual('a', '2025-06-01')), [3]);
    expect(_ids(db, FieldGreaterThanOrEqual('a', 1)), [1, 2]);
    expect(_ids(db, FieldLessThanOrEqual('a', true)), []);
    expect(_ids(db, FieldLessThanOrEqual('a', [1, 2])), []);
  });

  test('bool and null as strings', () {
    final db = _db([true, 'True', null]);
    expect(_ids(db, FieldStartsWith('a', 't')), [0]);
    expect(_ids(db, FieldEndsWith('a', 'rue')), [0, 1]);
    expect(_ids(db, FieldMatchesRegex('a', '^true\$')), [0]);
    const v = EnumValueType.string_;
    expect(_ids(db, FieldEquals('a', 'true', vType: v)), [0]);
    expect(_ids(db, FieldEquals('a', 'null', vType: v)), [2]);
  });

  test('Sorting keeps the order of equal items', () {
    final db = _db([for (int i = 0; i < 200; i++) i % 3]);
    for (final reversed in [false, true]) {
      final r = db.executeQuery(
        RawQueryBuilder.getAll(
          target: 't',
          sortObj: SingleSort(field: 'a', reversed: reversed),
        ).build(),
      );
      expect(r.result.map((e) => e['id']), [
        for (final a in reversed ? [2, 1, 0] : [0, 1, 2])
          for (int i = a; i < 200; i += 3) i,
      ]);
    }
  });

  test('resetSerial is ignored if the query fails with 0 items', () {
    for (final must in [true, false]) {
      for (final q in [
        QueryBuilder.clear(
          target: 't',
          resetSerial: true,
          mustAffectAtLeastOne: must,
        ),
        RawQueryBuilder.clearAdd(
          target: 't',
          rawAddData: [],
          resetSerial: true,
          mustAffectAtLeastOne: must,
        ),
        QueryBuilder.clearAddCsv(
          target: 't',
          csvText: 'a,b',
          resetSerial: true,
          mustAffectAtLeastOne: must,
        ),
      ]) {
        final db = DeltaTraceDatabase();
        db.collectionFromDict('t', Collection.fromData([], 3).toDict());
        int notified = 0;
        db.addListener('t', () => notified++);
        expect(db.executeQuery(q.build()).isSuccess, !must);
        expect(db.collection('t').getSerialNum(), must ? 3 : 0);
        expect(notified, must ? 0 : 1);
      }
    }
  });
}
