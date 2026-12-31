import 'dart:convert';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/db/util_non_finite.dart';
import 'package:delta_trace_db/src/db/util_schema.dart';
import 'package:test/test.dart';

dynamic _nest(int n) {
  dynamic v = 1;
  for (int i = 0; i < n; i++) {
    v = <String, dynamic>{"d": v};
  }
  return v;
}

void main() {
  test("aggregate with joins respects denyRegex of joined collections", () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "orders",
        rawAddData: [
          {"uid": 1},
        ],
      ).build(),
    );
    db.executeQuery(
      RawQueryBuilder.add(
        target: "users",
        rawAddData: [
          {"id": 1, "bio": "hello"},
        ],
      ).build(),
    );
    final q = RawQueryBuilder.aggregate(
      target: "orders",
      aggregations: [Aggregation(EnumAggregateType.count_)],
      joins: [
        AggregateJoin(
          collection: "users",
          localKey: "uid",
          foreignKey: "id",
          alias: "u",
        ),
      ],
      queryNode: FieldMatchesRegex("u.bio", "hel+o"),
    ).build();

    final denied = db.executeQuery(
      q,
      collectionPermissions: {
        "orders": Permission([EnumQueryType.aggregate], denyRegex: false),
        "users": Permission([EnumQueryType.search], denyRegex: true),
      },
    );
    expect(denied.isSuccess, false);
    expect(denied.errorMessage, "Operation not permitted.");

    final allowed = db.executeQuery(
      q,
      collectionPermissions: {
        "orders": Permission([EnumQueryType.aggregate], denyRegex: false),
        "users": Permission([EnumQueryType.search], denyRegex: false),
      },
    );
    expect(allowed.isSuccess, true);
    expect(allowed.result, [
      {"count_": 1},
    ]);
  });

  test(
    "recursion depth limits in QueryNode, UtilNonFinite, and UtilDslEvaluator",
    () {
      Map<String, dynamic> deepNode = {
        "type": "equals_",
        "field": "a",
        "value": 1,
      };
      for (int i = 0; i < 105; i++) {
        deepNode = {"type": "not_", "condition": deepNode};
      }
      expect(
        () => QueryNode.fromDict(deepNode),
        throwsA(isA<QueryFormatError>()),
      );

      expect(
        () => UtilNonFinite.decode(_nest(105)),
        throwsA(isA<ArgumentError>()),
      );
      expect(
        () => UtilNonFinite.encode(_nest(105), strict: false),
        throwsA(isA<ArgumentError>()),
      );

      final deepBrackets = "${"[" * 105}base.a${"]" * 105}";
      expect(
        () => UtilDslEvaluator.parse(deepBrackets, {"a": 1}, []),
        throwsA(isA<ArgumentError>()),
      );
      expect(
        () => UtilDslEvaluator.run(_nest(105), {"a": 1}, []),
        throwsA(isA<ArgumentError>()),
      );
      expect(
        () => UtilDslEvaluator.parse("popped.base[]", {"a": 1}, []),
        throwsA(isA<FormatException>()),
      );
      expect(
        () => UtilDslEvaluator.parse("popped.base[ , ]", {"a": 1}, []),
        throwsA(isA<FormatException>()),
      );
    },
  );

  test("FieldUpdate.apply enforces exact DB nesting depth limits", () {
    // set_ at top-level: _nest(98) OK, _nest(99) fails
    for (final (depth, ok) in [(98, true), (99, false)]) {
      final db = DeltaTraceDatabase();
      db.executeQuery(
        RawQueryBuilder.add(
          target: "c",
          rawAddData: [
            {"id": 1},
          ],
        ).build(),
      );
      final before = jsonEncode(db.toDict());
      final r = db.executeQuery(
        RawQueryBuilder.patch(
          target: "c",
          queryNode: FieldEquals("id", 1),
          updates: [
            FieldUpdate(EnumFieldUpdateType.set_, "x", value: _nest(depth)),
          ],
        ).build(),
      );
      expect(r.isSuccess, ok);
      if (ok) {
        expect(() => db.toDict(), returnsNormally);
      } else {
        expect(jsonEncode(db.toDict()), before);
      }
    }

    // append_ at top-level: _nest(97) OK, _nest(98) fails
    for (final (depth, ok) in [(97, true), (98, false)]) {
      final db = DeltaTraceDatabase();
      db.executeQuery(
        RawQueryBuilder.add(
          target: "c",
          rawAddData: [
            {"id": 1, "x": []},
          ],
        ).build(),
      );
      final r = db.executeQuery(
        RawQueryBuilder.patch(
          target: "c",
          queryNode: FieldEquals("id", 1),
          updates: [
            FieldUpdate(
              EnumFieldUpdateType.append_,
              "x",
              values: [_nest(depth)],
            ),
          ],
        ).build(),
      );
      expect(r.isSuccess, ok);
      expect(() => db.toDict(), returnsNormally);
    }

    // increment_ path depth: 99 segments OK, 100 segments fails
    for (final (segments, ok) in [(99, true), (100, false)]) {
      final db = DeltaTraceDatabase();
      db.executeQuery(
        RawQueryBuilder.add(
          target: "c",
          rawAddData: [
            {"id": 1},
          ],
        ).build(),
      );
      final path = List.filled(segments, "a").join(".");
      final r = db.executeQuery(
        RawQueryBuilder.patch(
          target: "c",
          queryNode: FieldEquals("id", 1),
          updates: [
            FieldUpdate(EnumFieldUpdateType.increment_, path, value: 1),
          ],
        ).build(),
      );
      expect(r.isSuccess, ok);
      expect(() => db.toDict(), returnsNormally);
    }
  });

  test("transaction failure during clone does not leave listeners stuck", () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "a",
        rawAddData: [
          {"id": 1},
        ],
      ).build(),
    );
    db.executeQuery(
      RawQueryBuilder.add(
        target: "b",
        rawAddData: [
          {"id": 1},
        ],
      ).build(),
    );
    // Deliberately inject non-JSONable value into raw collection b to force clone() failure
    db.collection("b").raw[0]["bad"] = Object();

    int notified = 0;
    db.addListener("a", () => notified++);

    final tx = db.executeTransactionQuery(
      TransactionQuery(
        queries: [
          RawQueryBuilder.add(
            target: "a",
            rawAddData: [
              {"id": 2},
            ],
          ).build(),
          RawQueryBuilder.add(
            target: "b",
            rawAddData: [
              {"id": 2},
            ],
          ).build(),
        ],
      ),
    );
    expect(tx.isSuccess, false);

    // Collection "a" must still notify listeners on subsequent writes
    db.executeQuery(
      RawQueryBuilder.add(
        target: "a",
        rawAddData: [
          {"id": 3},
        ],
      ).build(),
    );
    expect(notified, 1);
  });

  test("Query.fromDict drops unused list fields instead of lazy casting", () {
    final q = Query.fromDict({
      "className": "Query",
      "target": "users",
      "type": "search",
      "queryNode": {"type": "equals_", "field": "id", "value": 1},
      "maskFields": [123],
      "addData": [456],
      "skipDuplicateKeys": [789],
    });
    expect(q.maskFields, isNull);
    expect(q.addData, isNull);
    expect(q.skipDuplicateKeys, isNull);
    expect(() => q.toDict(), returnsNormally);
    expect(() => q.clone(), returnsNormally);
  });

  test("Collection.fromDict validates data, items, serialNum, and depth", () {
    expect(
      () => Collection.fromDict({"data": "not_a_list"}),
      throwsA(isA<FormatException>()),
    );
    expect(
      () => Collection.fromDict({
        "data": [123],
      }),
      throwsA(isA<FormatException>()),
    );
    expect(
      () => Collection.fromDict({"data": [], "serialNum": "0"}),
      throwsA(isA<FormatException>()),
    );
    expect(
      () => Collection.fromDict({
        "data": [
          {"x": _nest(100)},
        ],
      }),
      throwsA(isA<ArgumentError>()),
    );
  });

  test("UtilSchema continues collecting examples after a long string", () {
    final items = [
      {"msg": "a" * 50},
      {"msg": "short1"},
      {"msg": "short2"},
      {"msg": "short3"},
      {"msg": "short4"},
      {"msg": "short5"},
    ];
    final schema = UtilSchema.collect("c", items, null, true);
    final field = (schema["fields"] as List).single as Map<String, dynamic>;
    expect(field["examples"], [
      "${"a" * 40}…",
      "short1",
      "short2",
      "short3",
      "short4",
    ]);
    expect(field["isAllValues"], false);
  });

  test("UtilWarning detects unknown column names in addCsv", () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "c",
        rawAddData: [
          {"name": "alice"},
        ],
      ).build(),
    );
    final r = db.executeQuery(
      Query(
        target: "c",
        type: EnumQueryType.addCsv,
        csvText: "nmae\nbob\n",
        withWarnings: true,
      ),
    );
    expect(r.isSuccess, true);
    expect(r.warnings, isNotNull);
    expect(r.warnings!.single["code"], "unknownField");
    expect(r.warnings!.single["where"], "csvText");
    expect(r.warnings!.single["name"], "nmae");
  });

  test("date boundaries and map key order in aggregate join/group", () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "dates",
        rawAddData: [
          {"ts": "0000-01-15"},
          {"ts": "9999-12-31T23:00:00Z"},
          {"ts": "0001-01-01"},
        ],
      ).build(),
    );
    // Year 0000 is rejected consistently with Python
    final searchZero = db.executeQuery(
      RawQueryBuilder.search(
        target: "dates",
        queryNode: FieldEquals(
          "ts",
          "0000-01-15",
          vType: EnumValueType.datetime_,
        ),
      ).build(),
    );
    expect(searchZero.result, isEmpty);

    // 9999-12-31T23:00:00Z +09:00 overflows year 9999 -> clean aggregate error
    final overflowTz = db.executeQuery(
      RawQueryBuilder.aggregate(
        target: "dates",
        queryNode: FieldEquals("ts", "9999-12-31T23:00:00Z"),
        aggregations: [Aggregation(EnumAggregateType.count_)],
        groupBy: [
          AggregateGroupKey(
            "ts",
            unit: EnumAggregateGroupUnit.day,
            utcOffsetMinutes: 540,
          ),
        ],
      ).build(),
    );
    expect(overflowTz.isSuccess, false);
    expect(overflowTz.dbLength, 3);
    expect(overflowTz.errorMessage, contains("out of range"));

    // 0001-01-01 with weekStart=7 underflows year 1 -> clean aggregate error
    final underflowWeek = db.executeQuery(
      RawQueryBuilder.aggregate(
        target: "dates",
        queryNode: FieldEquals("ts", "0001-01-01"),
        aggregations: [Aggregation(EnumAggregateType.count_)],
        groupBy: [
          AggregateGroupKey(
            "ts",
            unit: EnumAggregateGroupUnit.week,
            weekStart: 7,
          ),
        ],
      ).build(),
    );
    expect(underflowWeek.isSuccess, false);
    expect(underflowWeek.dbLength, 3);

    // The UTC value is out of range, but the local date is not.
    for (final (ts, offset) in [
      ("0001-01-01T00:00:00+09:00", 540),
      ("9999-12-31T23:59:59-09:00", -540),
    ]) {
      final db3 = DeltaTraceDatabase();
      db3.executeQuery(
        RawQueryBuilder.add(
          target: "c",
          rawAddData: [
            {"ts": ts},
          ],
        ).build(),
      );
      final r3 = db3.executeQuery(
        RawQueryBuilder.aggregate(
          target: "c",
          aggregations: [Aggregation(EnumAggregateType.count_)],
          groupBy: [
            AggregateGroupKey(
              "ts",
              unit: EnumAggregateGroupUnit.day,
              utcOffsetMinutes: offset,
            ),
          ],
        ).build(),
      );
      expect(r3.result, [
        {"ts": ts.substring(0, 10), "count_": 1},
      ]);
    }

    // Maps with different key insertion order group and join identically
    final db2 = DeltaTraceDatabase();
    db2.executeQuery(
      RawQueryBuilder.add(
        target: "a",
        rawAddData: [
          {
            "k": {"x": 1, "y": 2},
          },
          {
            "k": {"y": 2, "x": 1},
          },
        ],
      ).build(),
    );
    db2.executeQuery(
      RawQueryBuilder.add(
        target: "b",
        rawAddData: [
          {
            "k": {"y": 2, "x": 1},
            "label": "matched",
          },
        ],
      ).build(),
    );
    final grouped = db2.executeQuery(
      RawQueryBuilder.aggregate(
        target: "a",
        joins: [
          AggregateJoin(
            collection: "b",
            localKey: "k",
            foreignKey: "k",
            alias: "j",
          ),
        ],
        groupBy: [AggregateGroupKey("k")],
        aggregations: [Aggregation(EnumAggregateType.count_)],
      ).build(),
    );
    expect(grouped.isSuccess, true);
    expect(grouped.result.length, 1);
    expect(grouped.result.single["count_"], 2);
  });

  test("negative limit fails cleanly with and without endBefore", () {
    final db = DeltaTraceDatabase();
    db.executeQuery(
      RawQueryBuilder.add(
        target: "c",
        rawAddData: [
          {"id": 1},
          {"id": 2},
        ],
      ).build(),
    );
    final r1 = db.executeQuery(
      RawQueryBuilder.getAll(target: "c", limit: -1).build(),
    );
    final r2 = db.executeQuery(
      RawQueryBuilder.getAll(
        target: "c",
        limit: -1,
        endBefore: {"id": 2},
      ).build(),
    );
    expect(r1.isSuccess, false);
    expect(r2.isSuccess, false);
  });
}
