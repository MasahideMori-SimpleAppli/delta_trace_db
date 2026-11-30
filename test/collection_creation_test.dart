import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

void main() {
  test('only add queries create a missing collection', () {
    final db = DeltaTraceDatabase();
    final r1 = db.executeQuery(
      RawQueryBuilder.search(
        target: "user",
        queryNode: FieldEquals("name", "a"),
      ).build(),
    );
    expect(r1.isSuccess, true);
    expect(r1.hitCount, 0);
    expect(db.findCollection("user"), null);
    db.executeQuery(
      RawQueryBuilder.add(
        target: "user",
        rawAddData: [
          {"name": "a"},
        ],
      ).build(),
    );
    expect(db.findCollection("user")?.length, 1);
  });
}
