import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

// 仕様として確定した動作のテスト。
// 「Python版とは異なる」とあるもの以外は、test_specification.py と同じ結果になる。

DeltaTraceDatabase _db(List<Map<String, dynamic>> items) {
  final db = DeltaTraceDatabase();
  db.executeQuery(RawQueryBuilder.add(target: 'c', rawAddData: items).build());
  return db;
}

List<dynamic> _values(QueryResult r, String key) => [
  for (final e in r.result) e[key],
];

void main() {
  test('string_ uses the same notation in both languages', () {
    for (final (value, text) in [
      (1.5, '1.5'),
      (-0.0, '-0.0'),
      (1e16, '10000000000000000.0'),
      (123456789012345680.0, '123456789012345680.0'),
      (1e21, '1e+21'),
      (1.5e300, '1.5e+300'),
      (0.0001, '0.0001'),
      (0.00001, '0.00001'),
      (0.000001, '0.000001'),
      (1e-7, '1e-7'),
      (-1.5e-10, '-1.5e-10'),
      (['x', 1.0, null, true, double.nan], '[x, 1.0, null, true, NaN]'),
      (
        {
          'a': [1],
          'b': <String, dynamic>{},
        },
        '{a: [1], b: {}}',
      ),
    ]) {
      final node = FieldEquals('a', text, vType: EnumValueType.string_);
      expect(node.evaluate({'a': value}), true, reason: text);
    }
  });

  test('regular expressions', () {
    bool matches(String pattern, String value) =>
        FieldMatchesRegex('a', pattern).evaluate({'a': value});
    // ドキュメントで勧めている、両言語で同じ結果になる書き方。
    expect(matches(r'^[0-9]+$', '12'), true);
    expect(matches(r'^[0-9]+$', '１２'), false);
    expect(matches(r'^[A-Za-z0-9_]+$', '東京'), false);
    expect(matches(r'^[^,]+$', '東京'), true);
    // Python版とは異なる。
    expect(matches(r'^\w+$', '東京'), false);
    expect(matches(r'^\d+$', '１２'), false);
    expect(matches(r'a$', 'a\n'), false);
    expect(matches(r'^.$', '😀'), false);
    expect(matches(r'\Aab', 'ab'), false);
    expect(() => matches(r'(?P<n>a)', 'a'), throwsFormatException);
  });

  test('order of strings and large numbers', () {
    // Python版とは異なる。
    expect(FieldGreaterThan('a', 'Ａ').evaluate({'a': '😀'}), false);
    expect(
      FieldEquals('a', 9007199254740992.0).evaluate({'a': 9007199254740993}),
      true,
    );
  });

  test('update and delete permissions also allow reading', () {
    final all = AndNode([]);
    for (final q in [
      RawQueryBuilder.update(
        target: 'c',
        queryNode: all,
        overrideData: {},
        returnData: true,
      ),
      RawQueryBuilder.updateOne(
        target: 'c',
        queryNode: all,
        overrideData: {},
        returnData: true,
      ),
      RawQueryBuilder.delete(target: 'c', queryNode: all, returnData: true),
      RawQueryBuilder.deleteOne(target: 'c', queryNode: all, returnData: true),
      RawQueryBuilder.renameField(
        target: 'c',
        renameBefore: 'a',
        renameAfter: 'b',
        returnData: true,
      ),
      RawQueryBuilder.mask(
        target: 'c',
        maskFields: ['a'],
        maskValue: 0,
        returnData: true,
      ),
    ].map((e) => e.build())) {
      final r =
          _db([
            {'a': 1, 'v': 'x'},
          ]).executeQuery(
            q,
            collectionPermissions: {
              'c': Permission([q.type]),
            },
          );
      expect(_values(r, 'v'), ['x'], reason: q.type.name);
    }
    // add は、追加したアイテムだけを返す。
    final r =
        _db([
          {'a': 1, 'v': 'x'},
        ]).executeQuery(
          RawQueryBuilder.add(
            target: 'c',
            rawAddData: [
              {'a': 2, 'v': 'y'},
            ],
            returnData: true,
          ).build(),
          collectionPermissions: {
            'c': Permission([EnumQueryType.add]),
          },
        );
    expect(_values(r, 'v'), ['y']);
  });

  test('a field name containing a dot must be renamed', () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      QueryBuilder.addCsv(target: 'c', csvText: 'No.,v\n1,x\n').build(),
    );
    int count(String field) => db
        .executeQuery(
          RawQueryBuilder.search(
            target: 'c',
            queryNode: FieldEquals(field, '1'),
          ).build(),
        )
        .hitCount;
    expect(count('No.'), 0);
    final r = db.executeQuery(
      RawQueryBuilder.renameField(
        target: 'c',
        renameBefore: 'No.',
        renameAfter: 'no',
      ).build(),
    );
    expect(r.isSuccess, true);
    expect(count('no'), 1);
  });

  test('fromDict copies the passed map', () {
    final src = _db([
      {
        'a': [1],
      },
    ]).toDict();
    final db = DeltaTraceDatabase.fromDict(src);
    (db.collection('c').raw[0]['a'] as List).add(2);
    expect(DeltaTraceDatabase.fromDict(src).collection('c').raw[0]['a'], [1]);
  });

  test('renameField fails if any item cannot be renamed', () {
    for (final items in [
      [
        {'a': 1},
        {'x': 1},
      ],
      [
        {'a': 1},
        {'a': 2, 'b': 3},
      ],
    ]) {
      final db = _db(items);
      final r = db.executeQuery(
        RawQueryBuilder.renameField(
          target: 'c',
          renameBefore: 'a',
          renameAfter: 'b',
        ).build(),
      );
      expect(r.isSuccess, false);
      expect(db.collection('c').raw, items);
    }
  });

  test('conformToTemplate counts all items', () {
    final r =
        _db([
          {'a': 1},
          {'a': 2},
        ]).executeQuery(
          RawQueryBuilder.conformToTemplate(
            target: 'c',
            template: {'a': 0},
            mustAffectAtLeastOne: true,
          ).build(),
        );
    expect(r.isSuccess, true);
    expect(r.updateCount, 2);
  });

  test('priority of offset, startAfter and endBefore', () {
    final db = _db([
      for (int i = 0; i < 5; i++) {'i': i},
    ]);
    List<dynamic> page({int? offset, Map<String, dynamic>? startAfter}) =>
        _values(
          db.executeQuery(
            RawQueryBuilder.getAll(
              target: 'c',
              offset: offset,
              startAfter: startAfter,
              endBefore: {'i': 1},
            ).build(),
          ),
          'i',
        );
    expect(page(offset: 3, startAfter: {'i': 0}), [3, 4]);
    expect(page(startAfter: {'i': 2}), [3, 4]);
    expect(page(), [0]);
  });

  test('sorting with int_ and boolean_ converts more than conditions', () {
    List<dynamic> sorted(List<dynamic> values, EnumValueType t) => _values(
      _db([
        for (final v in values) {'v': v},
      ]).executeQuery(
        RawQueryBuilder.getAll(
          target: 'c',
          sortObj: SingleSort(field: 'v', vType: t),
        ).build(),
      ),
      'v',
    );
    expect(sorted([2, 1.9, 1, '3'], EnumValueType.int_), [1.9, 1, 2, '3']);
    expect(sorted(['yes', false, 1, 0, 'x', 'no'], EnumValueType.boolean_), [
      false,
      0,
      'no',
      'yes',
      1,
      'x',
    ]);
    bool eq(dynamic v, dynamic value, EnumValueType t) =>
        FieldEquals('v', value, vType: t).evaluate({'v': v});
    expect(eq(1.9, 1, EnumValueType.int_), false);
    expect(eq('yes', true, EnumValueType.boolean_), false);
  });
}
