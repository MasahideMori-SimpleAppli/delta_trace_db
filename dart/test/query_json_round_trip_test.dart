import 'dart:convert';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

void main() {
  Map<String, dynamic> viaJson(Object src) =>
      jsonDecode(jsonEncode(src)) as Map<String, dynamic>;

  // JSON文字列を経由すると、リストの型は List<dynamic> になる。
  test('merge query restored from JSON text', () {
    final db = DeltaTraceDatabase();
    for (final (target, item) in [
      ('u', {'id': 0, 'name': 'A'}),
      ('v', {'id': 0, 'age': 5}),
    ]) {
      db.executeQuery(
        RawQueryBuilder.add(target: target, rawAddData: [item]).build(),
      );
    }
    final q = RawQueryBuilder.merge(
      mergeQueryParams: MergeQueryParams(
        base: 'u',
        source: ['v'],
        relationKey: 'id',
        sourceKeys: ['id'],
        output: 'o',
        dslTmp: {'name': 'base.name', 'age': '0.age'},
      ),
    ).build();
    expect(Query.fromDict(viaJson(q.toDict())).toDict(), q.toDict());
    final r = db.executeQueryObject(viaJson(q.toDict())) as QueryResult;
    expect(r.isSuccess, true);
    expect(db.collection('o').raw, [
      {'name': 'A', 'age': 5},
    ]);
  });

  test("an empty cause is treated as no cause", () {
    final Map<String, dynamic> src = RawQueryBuilder.getAll(
      target: "users",
    ).build().toDict();
    expect(Query.fromDict({...src, "cause": <String, dynamic>{}}).cause, null);
  });
}
