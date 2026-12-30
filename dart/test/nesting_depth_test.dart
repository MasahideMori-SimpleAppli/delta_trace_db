import 'dart:convert';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

dynamic _nest(int n) {
  dynamic v = 1;
  for (int i = 0; i < n; i++) {
    v = <String, dynamic>{"d": v};
  }
  return v;
}

void main() {
  // 保存時の深さ上限を超える値は書き込み時に拒否し、何も変更しない。
  final Map<String, (QueryBuilder Function(int), int)> cases = {
    'update': (
      (n) => RawQueryBuilder.update(
        target: "a",
        queryNode: FieldEquals("n", 1),
        overrideData: {"x": _nest(n)},
      ),
      98,
    ),
    'updateOne': (
      (n) => RawQueryBuilder.updateOne(
        target: "a",
        queryNode: FieldEquals("n", 1),
        overrideData: {"x": _nest(n)},
      ),
      98,
    ),
    'conformToTemplate': (
      (n) => RawQueryBuilder.conformToTemplate(
        target: "a",
        template: {"x": _nest(n)},
      ),
      98,
    ),
    // 出力の x.v に値が入るため、元の値より1階層深くなる。
    'merge with serialBase': (
      (n) => RawQueryBuilder.merge(
        mergeQueryParams: MergeQueryParams(
          base: "b",
          source: [],
          relationKey: "n",
          sourceKeys: [],
          output: "o",
          dslTmp: {
            "x": {"v": "base.v"},
          },
          serialBase: "b",
        ),
      ),
      97,
    ),
  };
  cases.forEach((name, value) {
    final (build, limit) = value;
    test('too deep value is rejected before writing: $name', () {
      for (final (depth, ok) in [(limit, true), (limit + 1, false)]) {
        final db = DeltaTraceDatabase();
        db.executeQuery(
          RawQueryBuilder.add(
            target: "a",
            rawAddData: [
              {"n": 1},
            ],
          ).build(),
        );
        db.executeQuery(
          RawQueryBuilder.add(
            target: "b",
            rawAddData: [
              {"n": 1, "v": _nest(depth)},
            ],
          ).build(),
        );
        final before = jsonEncode(db.toDict());
        expect(db.executeQuery(build(depth).build()).isSuccess, ok);
        expect(jsonEncode(db.toDict()) == before, !ok);
      }
    });
  });

  test('NaN at the maximum depth can be loaded', () {
    dynamic item = double.nan;
    for (int i = 0; i < 99; i++) {
      item = <String, dynamic>{'d': item};
    }
    final db = DeltaTraceDatabase();
    final r = db.executeQuery(
      RawQueryBuilder.add(target: 'a', rawAddData: [item]).build(),
    );
    expect(r.isSuccess, true);
    final saved = jsonEncode(db.toDict());
    final loaded = DeltaTraceDatabase.fromDict(jsonDecode(saved));
    expect(jsonEncode(loaded.toDict()), saved);
  });
}
