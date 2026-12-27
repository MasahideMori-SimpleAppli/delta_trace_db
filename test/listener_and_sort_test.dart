import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

DeltaTraceDatabase _db(List<String> targets) {
  final db = DeltaTraceDatabase();
  for (final t in targets) {
    db.executeQuery(_add(t));
  }
  return db;
}

Query _add(String target) => RawQueryBuilder.add(
  target: target,
  rawAddData: [
    {'a': 1},
  ],
).build();

/// Python版の test_listener_and_limit.py と同じ結果になる。
void main() {
  for (final name in [null, 'n']) {
    test('listeners can be changed in a listener (name: $name)', () {
      final db = _db(['x', 'y']);
      final calls = <String>[];
      void added() => calls.add('added');
      void once() {
        calls.add('once');
        db.removeListener('x', once, name: name);
        db.addListener('x', added, name: 'added');
      }

      db.addListener('x', once, name: name);
      db.addListener('y', () => calls.add('y'));
      final r = db.executeTransactionQuery(
        TransactionQuery(queries: [_add('x'), _add('y')]),
      );
      expect(r.isSuccess, true);
      expect(calls, ['once', 'y']);
      expect(db.executeQuery(_add('x')).isSuccess, true);
      expect(calls, ['once', 'y', 'added']);
    });
  }

  test('a listener removed during notification is not called', () {
    final db = _db(['x']);
    final calls = <String>[];
    void second() => calls.add('second');
    for (final name in [null, 'second']) {
      calls.clear();
      db.collection('x').listeners.clear();
      db.collection('x').namedListeners.clear();
      db.addListener('x', () {
        calls.add('first');
        db.removeListener('x', second, name: name);
      }, name: name == null ? null : 'first');
      db.addListener('x', second, name: name);
      db.executeQuery(_add('x'));
      expect(calls, ['first']);
    }
  });

  test('listeners do not recreate a removed collection', () {
    final db = _db(['x', 'y']);
    db.removeListener('none', () {});
    expect(db.findCollection('none'), isNull);
    db.addListener('x', () => db.removeCollection('y'));
    final r = db.executeTransactionQuery(
      TransactionQuery(queries: [_add('x'), _add('y')]),
    );
    expect(r.isSuccess, true);
    expect(db.findCollection('y'), isNull);
  });

  test('no notification if the collection is empty', () {
    final db = DeltaTraceDatabase();
    var calls = 0;
    db.addListener('x', () => calls++);
    db.executeQuery(
      RawQueryBuilder.renameField(
        target: 'x',
        renameBefore: 'a',
        renameAfter: 'b',
      ).build(),
    );
    db.executeQuery(
      RawQueryBuilder.conformToTemplate(
        target: 'x',
        template: {'a': 1},
      ).build(),
    );
    expect(calls, 0);
  });

  // Web でだけ失敗していたため、dart test -p node でも実行する。
  test('sort doubles with and without a fractional part', () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: 'x',
        rawAddData: [
          {'a': 1.5},
          {'a': 2.0},
          {'a': 0.5},
        ],
      ).build(),
    );
    for (final t in [EnumValueType.auto_, EnumValueType.floatStrict_]) {
      final r = db.executeQuery(
        RawQueryBuilder.getAll(
          target: 'x',
          sortObj: SingleSort(field: 'a', vType: t),
        ).build(),
      );
      expect(r.isSuccess, true);
      expect([for (final e in r.result) e['a']], [0.5, 1.5, 2.0]);
    }
  });
}
