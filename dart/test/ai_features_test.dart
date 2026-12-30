import 'dart:convert';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

DeltaTraceDatabase makeDb() {
  final db = DeltaTraceDatabase();
  db.executeQuery(
    RawQueryBuilder.add(
      target: "users",
      serialKey: "id",
      rawAddData: [
        for (int i = 0; i < 4; i++)
          {
            "id": -1,
            "name": "n$i",
            "age": 20 + i,
            "address": <String, dynamic>{"city": "Tokyo", "zip": null},
          },
      ],
    ).build(),
  );
  db.executeQuery(
    RawQueryBuilder.add(
      target: "orders",
      rawAddData: [
        {
          "price": 1.5,
          "tags": ["a", 1],
        },
      ],
    ).build(),
  );
  return db;
}

List<List<dynamic>> codes(QueryResult r) => [
  for (final w in r.warnings ?? []) [w["code"], w["name"], w["candidates"]],
];

QueryBuilder search(String field, dynamic value, [String target = "users"]) =>
    RawQueryBuilder.search(
      target: target,
      queryNode: FieldEquals(field, value),
    ).setWithWarnings();

void main() {
  test("warnings", () {
    final db = makeDb();
    List run(QueryBuilder b) => codes(db.executeQuery(b.build()));
    expect(run(search("age", 20)), isEmpty);
    expect(run(search("agee", 20)), [
      [
        "unknownField",
        "agee",
        ["age"],
      ],
    ]);
    expect(run(search("address.zip", 1)), isEmpty);
    expect(run(search("age", "20")), [
      ["typeMismatch", "age", null],
    ]);
    expect(run(search("age", 1, "usres")), [
      [
        "unknownCollection",
        "usres",
        ["users"],
      ],
    ]);
    expect(
      db
          .executeQuery(search("agee", 1).setWithWarnings(false).build())
          .warnings,
      null,
    );
    final update = RawQueryBuilder.update(
      target: "users",
      queryNode: FieldEquals("age", 20),
      overrideData: {"agee": 1},
    ).setWithWarnings();
    expect(run(update), hasLength(1));
    expect(run(update), isEmpty); // 2回目は、もう存在する
    final Map<String, dynamic> q = {
      "className": "Query",
      "target": "users",
      "type": "count",
      "withWarnings": true,
      "queryNode": FieldEquals("age", 20).toDict(),
      "sort_obj": 1,
    };
    expect(codes(db.executeQueryObject(q) as QueryResult), [
      [
        "unknownKey",
        "sort_obj",
        ["sortObj"],
      ],
      ["ignoredParameter", "queryNode", null],
    ]);
  });

  test("warnings do not throw after the change", () {
    final r =
        makeDb().executeQueryObject(<String, dynamic>{
              "className": "Query",
              "target": "new",
              "type": "add",
              "addData": [
                {"id": 1},
              ],
              "withWarnings": true,
              "maskFields": [1],
              "limt": 1,
            })
            as QueryResult;
    expect(r.isSuccess, true);
    expect(codes(r), [
      [
        "unknownKey",
        "limt",
        ["limit"],
      ],
    ]);
  });

  test("warnings do not reveal what is not permitted", () {
    final db = makeDb();
    final update = RawQueryBuilder.update(
      target: "users",
      queryNode: FieldEquals("agee", 1),
      overrideData: {"x": 1},
    ).setWithWarnings().build();
    expect(
      db
          .executeQuery(
            update,
            collectionPermissions: {
              "users": Permission([EnumQueryType.update]),
            },
          )
          .warnings,
      null,
    );
    final p = {
      "users": Permission([EnumQueryType.search]),
    };
    for (final target in ["orders", "ordars"]) {
      final r = db.executeQuery(
        search("a", 1, target).build(),
        collectionPermissions: p,
      );
      expect([r.errorMessage, r.warnings], ["Operation not permitted.", null]);
    }
  });

  test("getSchema", () {
    final db = makeDb();
    final r = db.executeQuery(
      RawQueryBuilder.getSchema(target: "orders").build(),
    );
    expect(r.result, [
      {
        "collection": "orders",
        "length": 1,
        "scanned": 1,
        "fields": [
          {
            "name": "price",
            "count": 1,
            "types": {"float": 1},
            "examples": [1.5],
            "isAllValues": true,
          },
          {
            "name": "tags",
            "count": 1,
            "types": {"list": 1},
            "examples": ["a", 1],
            "isAllValues": true,
          },
        ],
        "isFieldsTruncated": false,
      },
    ]);
    final limited = db.executeQuery(
      RawQueryBuilder.getSchema(limit: 2).build(),
      collectionPermissions: {
        "users": Permission([EnumQueryType.getSchema]),
      },
    );
    expect(limited.result.single["scanned"], 2);
    expect(
      (limited.result.single["fields"] as List).any(
        (f) => (f as Map).containsKey("examples"),
      ),
      false,
    );
  });

  test("a dry run changes nothing", () {
    final db = makeDb();
    int called = 0;
    db.addListener("users", () => called++);
    final before = jsonEncode(db.toDict());
    final node = FieldGreaterThan("age", 21);
    for (final (Query q, expected) in [
      (
        RawQueryBuilder.update(
          target: "users",
          queryNode: node,
          overrideData: {"age": 0},
        ).build(),
        [0, 2, 0],
      ),
      (
        RawQueryBuilder.delete(target: "users", queryNode: node).build(),
        [0, 0, 2],
      ),
      (
        RawQueryBuilder.add(
          target: "users",
          serialKey: "id",
          rawAddData: [
            {"id": -1},
          ],
        ).build(),
        [1, 0, 0],
      ),
      (
        RawQueryBuilder.mask(
          target: "users",
          maskFields: ["address.city"],
          maskValue: "*",
        ).build(),
        [0, 4, 0],
      ),
      (RawQueryBuilder.removeCollection(target: "users").build(), [0, 0, 4]),
    ]) {
      final r =
          db.executeQueryObject(
                jsonDecode(
                  jsonEncode(DryRunQuery(q, exampleLimit: 1).toDict()),
                ),
              )
              as DryRunResult;
      expect(r.isSuccess, true);
      final c = r.changes.single;
      expect([c["added"], c["changed"], c["deleted"]], expected);
      expect(c["examples"], hasLength(1));
      expect(
        jsonEncode(QueryExecutionResult.fromDict(r.toDict()).toDict()),
        jsonEncode(r.toDict()),
      );
    }
    expect(jsonEncode(db.toDict()), before);
    expect(called, 0);
  });

  test("resultFields and maxResultBytes", () {
    final db = makeDb();
    expect(
      db
          .executeQuery(
            RawQueryBuilder.getAll(
              target: "users",
              limit: 1,
            ).setResultFields(["address.city", "id", "none"]).build(),
          )
          .result,
      [
        {
          "id": 0,
          "address": {"city": "Tokyo"},
        },
      ],
    );
    expect(
      () => RawQueryBuilder.getAll(target: "u").setResultFields([]).build(),
      throwsArgumentError,
    );
    db.executeQuery(
      RawQueryBuilder.add(
        target: "c",
        rawAddData: [
          for (int i = 0; i < 5; i++) {"a": "あ"}, // 11 バイト
        ],
      ).build(),
    );
    QueryResult run(int max) => db.executeQuery(
      RawQueryBuilder.getAll(target: "c").setMaxResultBytes(max).build(),
    );
    final r = run(25); // [] と、11 + 1 + 11
    expect(
      [r.result.length, r.isTruncated, r.nextOffset, r.hitCount],
      [2, true, 2, 5],
    );
    expect(run(24).result, hasLength(1));
    expect(run(5).warnings!.single["code"], "resultTooLarge");
    expect(run(5).toShortDict().keys, [
      "isSuccess",
      "hitCount",
      "warnings",
      "isTruncated",
    ]);
  });

  // 周期的に並ぶ値を、一部だけを調べる場合も見つける。
  test("getSchema finds periodic values", () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "c",
        rawAddData: [
          for (int i = 0; i < 1000; i++) {"s": "ab"[i % 2]},
        ],
      ).build(),
    );
    final r = db.executeQuery(
      RawQueryBuilder.getSchema(target: "c", limit: 100).build(),
    );
    expect((r.result.single["fields"] as List).single["examples"], ["a", "b"]);
  });

  test("no warning for a new field without similar names", () {
    List run(String field) => codes(
      makeDb().executeQuery(
        RawQueryBuilder.update(
          target: "users",
          queryNode: FieldEquals("age", 20),
          overrideData: {field: 1},
        ).setWithWarnings().build(),
      ),
    );
    expect(run("job"), isEmpty);
    expect(run("agee"), [
      [
        "unknownField",
        "agee",
        ["age"],
      ],
    ]);
  });

  test("DryRunQuery from JSON", () {
    final db = makeDb();
    final q = {"className": "Query", "type": "clear", "target": "users"};
    dynamic convert(Map<String, dynamic> src) =>
        UtilQuery.convertFromJson({"className": "DryRunQuery", ...src});
    final r = db.executeQueryObject(convert({"query": q})) as DryRunResult;
    expect(r.changes.single["deleted"], 4);
    expect(db.collection("users").length, 4);
    for (final wrong in <Map<String, dynamic>>[
      {},
      {"query": "clear"},
      {"query": q, "exampleLimit": "3"},
    ]) {
      expect(() => convert(wrong), throwsA(isA<QueryFormatError>()));
    }
  });

  test("maxResultBytes limits aggregate", () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "c",
        rawAddData: [
          for (int i = 0; i < 5; i++) {"a": "あ"},
        ],
      ).build(),
    );
    QueryResult run(int maxBytes) =>
        db.executeQueryObject({
              "className": "Query",
              "type": "aggregate",
              "target": "c",
              "groupBy": [
                {"field": "a"},
              ],
              "aggregations": [
                {"type": "count_"},
              ],
              "resultFields": ["a"],
              "maxResultBytes": maxBytes,
            })
            as QueryResult;
    expect(run(25).result, [
      {"a": "あ", "count_": 5},
    ]);
    final r = run(22);
    expect((r.result.length, r.isTruncated, r.nextOffset), (0, true, null));
  });

  test("maxResultBytes counts doubles the same as the Python version", () {
    // Python版のテストと同じ値。
    const values = [
      1e16,
      1.5e20,
      1e21,
      1e-4,
      1.5e-5,
      1e-6,
      1e-7,
      1.5e-10,
      -1e16,
      0.0,
      1e300,
      1.5,
    ];
    const sizes = [19, 23, 5, 6, 8, 8, 4, 7, 20, 3, 6, 3];
    for (int i = 0; i < values.length; i++) {
      final db = DeltaTraceDatabase()
        ..executeQuery(
          RawQueryBuilder.add(
            target: "c",
            rawAddData: [
              {"v": values[i]},
            ],
          ).build(),
        );
      int n(int bytes) => db
          .executeQuery(
            RawQueryBuilder.getAll(
              target: "c",
            ).setMaxResultBytes(bytes).build(),
          )
          .result
          .length;
      // [{"v":}] は8文字
      expect(
        (n(sizes[i] + 7), n(sizes[i] + 8)),
        (0, 1),
        reason: "${values[i]}",
      );
    }
  });
}
