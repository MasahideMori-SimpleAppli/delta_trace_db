import 'dart:convert';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

const nan = double.nan;
const inf = double.infinity;

dynamic _json(dynamic v) => jsonDecode(jsonEncode(v));

DeltaTraceDatabase _db(List<dynamic> values) {
  final db = DeltaTraceDatabase();
  db.executeQuery(
    RawQueryBuilder.add(
      target: 't',
      rawAddData: [
        for (final v in values) {'a': v},
      ],
    ).build(),
  );
  return db;
}

/// Python版の test_non_finite.py と同じ結果になる。
void main() {
  test('database round trip', () {
    final db = _db([
      nan,
      inf,
      [-inf, 1.5],
    ]);
    final encoded = [
      {
        'a': {r'$float': 'NaN'},
      },
      {
        'a': {r'$float': 'Infinity'},
      },
      {
        'a': [
          {r'$float': '-Infinity'},
          1.5,
        ],
      },
    ];
    final saved = _json(db.toDict());
    expect(saved['collections']['t']['data'], encoded);
    final restored = DeltaTraceDatabase.fromDict(saved);
    expect('${restored.collection('t').raw}', '${db.collection('t').raw}');
    expect(restored.collection('t').raw[0]['a'], isA<double>());
    // 復元したDBを変更しても、元の Map は変わらない。
    restored.executeQuery(
      RawQueryBuilder.update(
        target: 't',
        queryNode: AndNode([]),
        overrideData: {'a': 0},
      ).build(),
    );
    expect(saved['collections']['t']['data'], encoded);
  });

  test('only the exact form is converted', () {
    final values = [
      {r'$float': 'nan'},
      {r'$float': 'NaN', 'b': 1},
      {r'$float': 1},
      {
        r'$float': ['NaN'],
      },
      'NaN',
      null,
    ];
    final db = DeltaTraceDatabase.fromDict(_json(_db(values).toDict()));
    expect([for (final e in db.collection('t').raw) e['a']], values);
  });

  test('queries give the same result after JSON', () {
    final nodes = [
      FieldEquals('a', inf),
      FieldNotEquals('a', inf),
      FieldGreaterThan('a', inf),
      FieldLessThan('a', inf),
      FieldGreaterThanOrEqual('a', inf),
      FieldLessThanOrEqual('a', inf),
      FieldContains('a', inf),
      FieldNotIn('a', [inf]),
    ];
    final builders = [
      RawQueryBuilder.add(
        target: 't',
        rawAddData: [
          {'a': inf},
        ],
      ),
      RawQueryBuilder.update(
        target: 't',
        queryNode: FieldIn('a', [inf, 1]),
        overrideData: {
          'b': [nan],
        },
      ),
      RawQueryBuilder.conformToTemplate(target: 't', template: {'a': -inf}),
      RawQueryBuilder.mask(target: 't', maskFields: ['a'], maskValue: inf),
      RawQueryBuilder.getAll(target: 't', startAfter: {'a': inf}),
      RawQueryBuilder.getAll(target: 't', endBefore: {'a': inf}),
      for (final n in nodes) RawQueryBuilder.search(target: 't', queryNode: n),
    ];
    for (final b in builders) {
      final q = b.build();
      final values = [
        1.5,
        inf,
        [inf],
        -inf,
      ];
      final db1 = _db(values);
      final db2 = _db(values);
      final r1 = db1.executeQuery(q);
      final r2 = db2.executeQuery(Query.fromDict(_json(q.toDict())));
      expect(r1.isSuccess && r2.isSuccess, true);
      expect('${r2.result}', '${r1.result}');
      expect('${db2.collection('t').raw}', '${db1.collection('t').raw}');
      final restored = QueryResult.fromDict(_json(r1.toDict()));
      expect('${restored.result}', '${r1.result}');
    }
  });

  test('context', () {
    final context = {'a': inf};
    final cause = Cause(
      who: Actor(EnumActorType.human, '1', context: context),
      when: TemporalTrace(
        nodes: [
          TimestampNode(
            timestamp: DateTime.utc(2025),
            location: 'x',
            context: context,
          ),
        ],
      ),
      what: 'w',
      why: 'y',
      from: 'f',
      context: context,
    );
    final restored = Cause.fromDict(_json(cause.toDict()));
    expect(restored.context, context);
    expect(restored.who.context, context);
    expect(restored.when.nodes[0].context, context);
  });

  test('dslTmp and confidenceScore', () {
    final q = RawQueryBuilder.merge(
      mergeQueryParams: MergeQueryParams(
        base: "a",
        source: [],
        relationKey: "v",
        sourceKeys: [],
        output: "o",
        dslTmp: {
          "x": double.nan,
          "y": [double.infinity],
          "z": "base.v",
        },
      ),
      cause: Cause(
        who: Actor(EnumActorType.ai, "a"),
        when: TemporalTrace(nodes: []),
        what: "",
        why: "",
        from: "",
        confidenceScore: double.nan,
      ),
    ).build();
    final text = jsonEncode(q.toDict());
    final restored = Query.fromDict(jsonDecode(text));
    expect(jsonEncode(restored.toDict()), text);
    expect(restored.cause!.confidenceScore.isNaN, true);
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "a",
        rawAddData: [
          {"v": 1},
        ],
      ).build(),
    );
    expect(db.executeQuery(restored).isSuccess, true);
    final item = db.collection("o").raw.first;
    expect((item["x"] as double).isNaN, true);
    expect(item["y"], [double.infinity]);
    expect(item["z"], 1);
  });

  test('sort', () {
    final db = _db([nan, inf, -inf, 1.5]);
    for (final t in [EnumValueType.auto_, EnumValueType.floatStrict_]) {
      for (final reversed in [false, true]) {
        final r = db.executeQuery(
          RawQueryBuilder.getAll(
            target: 't',
            sortObj: SingleSort(field: 'a', vType: t, reversed: reversed),
          ).build(),
        );
        expect(
          '${[for (final e in r.result) e['a']]}',
          reversed
              ? '[NaN, Infinity, 1.5, -Infinity]'
              : '[-Infinity, 1.5, Infinity, NaN]',
        );
      }
    }
  });

  test('infinity is equal to itself', () {
    for (final t in [
      EnumValueType.auto_,
      EnumValueType.floatStrict_,
      EnumValueType.floatEpsilon12_,
    ]) {
      final nodes = <QueryNode>[
        FieldEquals('a', inf, vType: t),
        FieldNotEquals('a', inf, vType: t),
        FieldGreaterThan('a', inf, vType: t),
        FieldLessThan('a', inf, vType: t),
        FieldGreaterThanOrEqual('a', inf, vType: t),
        FieldLessThanOrEqual('a', inf, vType: t),
      ];
      List<bool> resultsFor(double v) => [
        for (final n in nodes) n.evaluate({'a': v}),
      ];
      expect(resultsFor(inf), [true, false, false, false, true, true]);
      expect(resultsFor(-inf), [false, true, false, true, false, true]);
      expect(resultsFor(1.5), [false, true, false, true, false, true]);
      expect(resultsFor(nan), [false, true, false, false, false, false]);
    }
  });

  test('string notation', () {
    for (final (value, text) in [
      (nan, 'NaN'),
      (inf, 'Infinity'),
      (-inf, '-Infinity'),
    ]) {
      final node = FieldEquals('a', text, vType: EnumValueType.string_);
      expect(node.evaluate({'a': value}), true);
    }
  });

  test('sort keeps the order of equal infinities', () {
    final values = [inf, 1.5, inf, -inf, inf, -inf];
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: 't',
        rawAddData: [
          for (var i = 0; i < values.length; i++) {'a': values[i], 'i': i},
        ],
      ).build(),
    );
    for (final reversed in [false, true]) {
      final r = db.executeQuery(
        RawQueryBuilder.getAll(
          target: 't',
          sortObj: SingleSort(
            field: 'a',
            vType: EnumValueType.floatEpsilon12_,
            reversed: reversed,
          ),
        ).build(),
      );
      expect([
        for (final e in r.result) e['i'],
      ], reversed ? [0, 2, 4, 1, 3, 5] : [3, 5, 1, 0, 2, 4]);
    }
  });

  test('group and join', () {
    final count = [Aggregation(EnumAggregateType.count_)];
    final r = _db([nan, 'NaN', inf, nan]).executeQuery(
      RawQueryBuilder.aggregate(
        target: 't',
        aggregations: count,
        groupBy: [AggregateGroupKey('a')],
      ).build(),
    );
    expect([for (final e in r.result) e['count_']], [2, 1, 1]);
    final db = _db([inf, 1.5]);
    db.executeQuery(
      RawQueryBuilder.add(
        target: 's',
        rawAddData: [
          {'k': inf, 'n': 'i'},
          {'k': 1.5, 'n': 'f'},
        ],
      ).build(),
    );
    final r2 = db.executeQuery(
      RawQueryBuilder.aggregate(
        target: 't',
        aggregations: count,
        joins: [
          AggregateJoin(
            collection: 's',
            localKey: 'a',
            foreignKey: 'k',
            alias: 's',
          ),
        ],
        groupBy: [AggregateGroupKey('s.n')],
      ).build(),
    );
    expect(r2.isSuccess, true);
    expect(r2.result.length, 2);
  });
}
