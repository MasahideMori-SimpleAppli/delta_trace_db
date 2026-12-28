import 'dart:convert';
import 'dart:math';
import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

// speed_test.dart に無い条件やクエリの速度テスト。
// Python版（tests/test_speed_queries.py）と同じ内容。
void main() {
  test('query speed test', () {
    final int recordsCount = 100000;
    print("query speed test for $recordsCount records");

    // Runs the function, then prints the elapsed time.
    T time<T>(String label, T Function() f) {
      final Stopwatch sw = Stopwatch()..start();
      final T r = f();
      print("$label: ${sw.elapsedMilliseconds} ms");
      return r;
    }

    final List<Map<String, dynamic>> items = [
      for (int i = 0; i < recordsCount; i++)
        {
          'id': i,
          'name': 'sample$i',
          'group': i % 100,
          'score': i * 0.5,
          'customer': 'C${i % 1000}',
          'date': DateTime.utc(
            2025,
          ).add(Duration(minutes: i)).toIso8601String().substring(0, 19),
        },
    ]..shuffle(Random(0));
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(target: 'items', rawAddData: items).build(),
    );
    db.executeQuery(
      RawQueryBuilder.add(
        target: 'customers',
        rawAddData: [
          for (int i = 0; i < 1000; i++) {'id': 'C$i', 'rank': i % 5},
        ],
      ).build(),
    );
    db.executeQuery(
      RawQueryBuilder.add(
        target: 'details',
        rawAddData: [
          for (int i = 0; i < recordsCount; i++) {'itemId': i, 'memo': 'm$i'},
        ],
      ).build(),
    );

    QueryResult run(String label, RawQueryBuilder b) {
      final Query q = b.build();
      final QueryResult r = time(label, () => db.executeQuery(q));
      expect(r.isSuccess, true, reason: r.errorMessage);
      return r;
    }

    // Conditions. The results are limited to exclude the copying of items.
    for (final (label, node, hits) in <(String, QueryNode, int)>[
      ('FieldEquals', FieldEquals('group', 1), recordsCount ~/ 100),
      ('FieldContains', FieldContains('name', 'sample'), recordsCount),
      (
        'FieldMatchesRegex',
        FieldMatchesRegex('name', r'^sample[0-9]+$'),
        recordsCount,
      ),
      (
        'FieldEquals (string_)',
        FieldEquals('group', '1', vType: EnumValueType.string_),
        recordsCount ~/ 100,
      ),
      (
        'FieldGreaterThanOrEqual (floatEpsilon12_)',
        FieldGreaterThanOrEqual(
          'score',
          0,
          vType: EnumValueType.floatEpsilon12_,
        ),
        recordsCount,
      ),
      (
        'FieldGreaterThanOrEqual (datetime_)',
        FieldGreaterThanOrEqual(
          'date',
          DateTime.utc(2025),
          naiveUtcOffsetMinutes: 0,
        ),
        recordsCount,
      ),
    ]) {
      final r = run(
        'search $label',
        RawQueryBuilder.search(target: 'items', queryNode: node, limit: 1),
      );
      expect(r.hitCount, hits);
    }

    // Sorting and paging.
    final SingleSort byId = SingleSort(field: 'id');
    run(
      'getAll limit 100',
      RawQueryBuilder.getAll(target: 'items', limit: 100),
    );
    run(
      'getAll with MultiSort, limit 100',
      RawQueryBuilder.getAll(
        target: 'items',
        sortObj: MultiSort([SingleSort(field: 'group'), byId]),
        limit: 100,
      ),
    );
    final Map<String, dynamic> middle = {
      ...items.firstWhere((e) => e['id'] == recordsCount ~/ 2),
    };
    for (final (label, cursor) in [
      ('getAll with SingleSort and startAfter, limit 100', middle),
      (
        'getAll with SingleSort and startAfter (updated item), limit 100',
        {...middle, 'name': 'old'},
      ),
    ]) {
      final r = run(
        label,
        RawQueryBuilder.getAll(
          target: 'items',
          sortObj: byId,
          startAfter: cursor,
          limit: 100,
        ),
      );
      expect(r.result.first['id'], recordsCount ~/ 2 + 1);
    }

    // Queries that use several collections.
    run(
      'aggregate count_ with join, grouped by a joined field',
      RawQueryBuilder.aggregate(
        target: 'items',
        aggregations: [Aggregation(EnumAggregateType.count_)],
        joins: [
          AggregateJoin(
            collection: 'customers',
            localKey: 'customer',
            foreignKey: 'id',
            alias: 'c',
          ),
        ],
        groupBy: [AggregateGroupKey('c.rank')],
      ),
    );
    run(
      'merge',
      RawQueryBuilder.merge(
        mergeQueryParams: MergeQueryParams(
          base: 'items',
          source: ['details'],
          relationKey: 'id',
          sourceKeys: ['itemId'],
          output: 'merged',
          dslTmp: {'id': 'base.id', 'memo': '0.memo'},
        ),
      ),
    );
    expect(db.collection('merged').length, recordsCount);
    run(
      'copyCollection',
      RawQueryBuilder.copyCollection(target: 'items', copyTo: 'copied'),
    );

    // Adding.
    final rSkip = run(
      'add with skipDuplicateKeys (all duplicates)',
      RawQueryBuilder.add(
        target: 'copied',
        rawAddData: items,
        skipDuplicateKeys: ['id'],
        mustAffectAtLeastOne: false,
      ),
    );
    expect(rSkip.updateCount, 0);
    final String csv = time(
      'UtilCsv.fromItems',
      () => UtilCsv.fromItems(items),
    );
    final Query qCsv = QueryBuilder.addCsv(target: 'csv', csvText: csv).build();
    expect(time('addCsv', () => db.executeQuery(qCsv)).isSuccess, true);

    // Changing.
    run('getKeys', RawQueryBuilder.getKeys(target: 'copied'));
    run(
      'mask',
      RawQueryBuilder.mask(
        target: 'copied',
        maskFields: ['name'],
        maskValue: '***',
      ),
    );
    run(
      'renameField',
      RawQueryBuilder.renameField(
        target: 'copied',
        renameBefore: 'name',
        renameAfter: 'title',
      ),
    );
    final transaction = TransactionQuery(
      queries: [
        for (final id in [1, 2])
          RawQueryBuilder.update(
            target: 'copied',
            queryNode: FieldEquals('id', id),
            overrideData: {'title': 'new'},
          ).build(),
      ],
    );
    final rTransaction = time(
      'transaction with 2 updates',
      () => db.executeTransactionQuery(transaction),
    );
    expect(rTransaction.isSuccess, true);

    // Queries added in 0.11.0.
    run('getSchema', RawQueryBuilder.getSchema(target: 'items'));
    final rText = run(
      'searchText, limit 100',
      RawQueryBuilder.searchText(
        target: 'items',
        text: 'sample5000',
        limit: 100,
      ),
    );
    expect(rText.result.first['name'], 'sample5000');
    run(
      'getAll with resultFields and maxResultBytes',
      RawQueryBuilder.getAll(
        target: 'items',
      ).setResultFields(['id']).setMaxResultBytes(10000),
    );
    run(
      'search FieldEquals with warnings',
      RawQueryBuilder.search(
        target: 'items',
        queryNode: FieldEquals('group', 1),
        limit: 1,
      ).setWithWarnings(),
    );
    final rPatch = run(
      'patch (1% of the items)',
      RawQueryBuilder.patch(
        target: 'copied',
        queryNode: FieldEquals('group', 1),
        updates: [
          FieldUpdate(EnumFieldUpdateType.increment_, 'score', value: 1),
          FieldUpdate(EnumFieldUpdateType.append_, 'tags', values: ['new']),
        ],
      ),
    );
    expect(rPatch.updateCount, recordsCount ~/ 100);
    final rUpsert = run(
      'upsert (half of the items exist)',
      RawQueryBuilder.upsert(
        target: 'copied',
        rawAddData: [
          for (final e in items) {...e, 'id': e['id'] + recordsCount ~/ 2},
        ],
        matchKeys: ['id'],
      ),
    );
    expect(rUpsert.updateCount, recordsCount);
    expect(rUpsert.hitCount, recordsCount ~/ 2);
    final dryRun = DryRunQuery(
      RawQueryBuilder.delete(
        target: 'items',
        queryNode: FieldEquals('group', 1),
      ).build(),
    );
    final rDry = time(
      'DryRunQuery of delete (1% of the items)',
      () => db.executeQueryObject(dryRun) as DryRunResult,
    );
    expect(rDry.changes.first['deleted'], recordsCount ~/ 100);

    // Sending a query as JSON.
    final Query qAdd = RawQueryBuilder.add(
      target: 'sent',
      rawAddData: items,
    ).build();
    final String json = time(
      'add query to JSON',
      () => jsonEncode(qAdd.toDict()),
    );
    final Query restored = time(
      'add query from JSON',
      () => Query.fromDict(jsonDecode(json)),
    );
    expect(restored.addData!.length, recordsCount);
  });
}
