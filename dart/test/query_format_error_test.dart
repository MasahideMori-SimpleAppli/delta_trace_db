import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

const Map<String, dynamic> node = {
  "type": "equals_",
  "field": "name",
  "value": "Taro",
};

Map<String, dynamic> make([Map<String, dynamic> changes = const {}]) => {
  "className": "Query",
  "type": "search",
  "target": "users",
  "queryNode": node,
  ...changes,
};

QueryFormatError error(void Function() f) {
  try {
    f();
  } on QueryFormatError catch (e) {
    return e;
  }
  throw TestFailure("QueryFormatError was not thrown");
}

void main() {
  test("wrong values", () {
    for (final (query, where, name, first) in [
      (make({"type": "serch"}), "Query.type", "serch", "search"),
      (make({"type": "find"}), "Query.type", "find", "add"),
      (make({"type": null}), "Query.type", null, "add"),
      (
        make({
          "queryNode": {...node, "type": "equal"},
        }),
        "QueryNode.type",
        "equal",
        "equals_",
      ),
      (
        make({
          "queryNode": {...node, "vType": "strng_"},
        }),
        "vType",
        "strng_",
        "string_",
      ),
      (
        make({
          "queryNode": {"type": "equals_", "filed": "name", "value": 1},
        }),
        "QueryNode(equals_)",
        "field",
        "filed",
      ),
      (
        make({
          "type": "aggregate",
          "aggregations": [
            {"type": "sum", "field": "age"},
          ],
        }),
        "Aggregation.type",
        "sum",
        "sum_",
      ),
      (
        make({
          "sortObj": {
            "className": "SingleSort",
            "field": "age",
            "vType": "integer",
          },
        }),
        "vType",
        "integer",
        "int_",
      ),
      (
        make({
          "sortObj": {"className": "SingleSort", "filed": "age"},
        }),
        "SingleSort",
        "field",
        "filed",
      ),
    ]) {
      for (final f in [
        DeltaTraceDatabase().executeQueryObject,
        UtilQuery.convertFromJson,
      ]) {
        final d = error(() => f(query)).toDict();
        expect(
          [d["where"], d["name"], d["candidates"][0], d["isSuccess"]],
          [where, name, first, false],
        );
      }
    }
  });

  test("missing value and long name", () {
    final e = error(
      () => Query.fromDict(
        make({
          "queryNode": {"type": "equals_", "field": "name"},
        }),
      ),
    );
    expect(e.message, contains('"value" is required'));
    expect(
      error(() => Query.fromDict(make({"type": "x" * 1000000}))).toString(),
      hasLength(lessThan(1000)),
    );
  });

  // 以前の版は null と比べていたため、項目が無い要素まで削除された。
  test("delete without a value deletes nothing", () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "users",
        rawAddData: [
          {"id": 1},
          {"id": 2, "name": null},
        ],
      ).build(),
    );
    error(
      () => db.executeQueryObject(
        make({
          "type": "delete",
          "queryNode": {"type": "equals_", "field": "name"},
        }),
      ),
    );
    expect(db.collection("users").length, 2);
  });

  test("missing parameter and short query", () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "users",
        rawAddData: [
          {"name": "Taro", "age": 3},
        ],
      ).build(),
    );
    QueryResult run(Map<String, dynamic> q) =>
        db.executeQueryObject(q) as QueryResult;
    expect(
      run({
        "className": "Query",
        "type": "delete",
        "target": "users",
      }).errorMessage,
      '"queryNode" is required for delete.',
    );
    expect(run(make()).hitCount, 1);
    // null は、省略した場合と同じ。
    expect(
      run(
        make({
          "queryNode": {...node, "vType": null},
          "sortObj": {"className": "SingleSort", "field": "age", "vType": null},
        }),
      ).hitCount,
      1,
    );
    expect(
      run({
        "className": "Query",
        "type": "aggregate",
        "target": "users",
        "aggregations": [
          {"type": "sum_", "field": "age"},
        ],
      }).result,
      [
        {"sum_age": 3.0},
      ],
    );
    expect(Query.fromDict(make()).mustAffectAtLeastOne, true);
    expect(Query.fromDict(make()).returnData, false);
  });
}
