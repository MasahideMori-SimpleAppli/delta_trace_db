import 'dart:convert';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

DeltaTraceDatabase _db(List<Map<String, dynamic>> items) {
  final db = DeltaTraceDatabase();
  db.executeQuery(
    RawQueryBuilder.add(
      target: "a",
      rawAddData: items,
      serialKey: "id",
    ).build(),
  );
  return db;
}

/// キーの順序も含めて比較するため、JSON文字列にする。
String _json(DeltaTraceDatabase db) => jsonEncode(db.collection("a").raw);

void main() {
  // address の形式が揃っていないデータ。
  List<Map<String, dynamic>> mixed() => [
    {
      "id": -1,
      "address": {"city": "x", "zip": "1"},
      "name": "n",
    },
    {
      "id": -1,
      "address": {"zip": "1"},
    },
    {"id": -1, "address": "x 1"},
    {
      "id": -1,
      "address": [1],
    },
    {"id": -1, "address": null},
    {"id": -1},
  ];

  test('copyCollection', () {
    final db = _db([
      {
        "id": -1,
        "v": {"x": 1},
      },
    ]);
    final q = RawQueryBuilder.copyCollection(target: "a", copyTo: "b").build();
    final r = db.executeQueryObject(q.toDict()) as QueryResult;
    expect([r.isSuccess, r.updateCount, r.dbLength], [true, 1, 1]);
    expect(db.collection("b").getSerialNum(), 1);
    db.collection("b").raw[0]["v"]["x"] = 2;
    expect(db.collection("a").raw[0]["v"]["x"], 1);
    // 既存の複製先、存在しない複製元、トランザクションは失敗する。
    expect(db.executeQuery(q).isSuccess, false);
    final q2 = RawQueryBuilder.copyCollection(target: "z", copyTo: "c").build();
    expect(db.executeQuery(q2).isSuccess, false);
    expect(db.findCollection("c"), null);
    final q3 = RawQueryBuilder.copyCollection(target: "a", copyTo: "c").build();
    expect(
      db.executeTransactionQuery(TransactionQuery(queries: [q3])).isSuccess,
      false,
    );
    // 複製元の読み取り権限と、複製先の copyCollection の権限が必要。
    final read = Permission([EnumQueryType.search]);
    final copy = Permission([EnumQueryType.copyCollection]);
    expect(UtilQuery.checkPermissions(q3, {"a": read}), false);
    expect(UtilQuery.checkPermissions(q3, {"a": copy, "c": copy}), false);
    expect(UtilQuery.checkPermissions(q3, {"a": read, "c": copy}), true);
    // 空のコレクションも複製できる。
    db.executeQuery(RawQueryBuilder.clear(target: "a").build());
    expect(db.executeQuery(q3).isSuccess, true);
  });

  test('mask with addMissingFields', () {
    final db = _db(mixed());
    int notified = 0;
    db.addListener("a", () => notified++);
    final q = QueryBuilder.mask(
      target: "a",
      maskFields: ["address.city", "name"],
      maskValue: "*",
    ).build();
    final r = db.executeQueryObject(q.toDict()) as QueryResult;
    expect([r.isSuccess, r.updateCount, r.result, notified], [true, 6, [], 1]);
    expect(
      _json(db),
      '[{"id":0,"address":{"zip":"1","city":"*"},"name":"*"},'
      '{"id":1,"address":{"zip":"1","city":"*"},"name":"*"},'
      '{"id":2,"address":{"city":"*"},"name":"*"},'
      '{"id":3,"address":{"city":"*"},"name":"*"},'
      '{"id":4,"address":{"city":"*"},"name":"*"},'
      '{"id":5,"address":{"city":"*"},"name":"*"}]',
    );
  });

  test('mask without addMissingFields', () {
    final db = _db(mixed());
    final r = db.executeQuery(
      RawQueryBuilder.mask(
        target: "a",
        maskFields: ["address.city"],
        maskValue: null,
        addMissingFields: false,
        returnData: true,
      ).build(),
    );
    expect([r.updateCount, r.result.length], [3, 3]);
    expect(
      _json(db),
      '[{"id":0,"address":{"city":null,"zip":"1"},"name":"n"},'
      '{"id":1,"address":{"zip":"1"}},'
      '{"id":2,"address":{"city":null}},'
      '{"id":3,"address":{"city":null}},'
      '{"id":4,"address":null},'
      '{"id":5}]',
    );
  });

  test('mask failures and nested duplicates', () {
    final db = _db(mixed());
    final before = _json(db);
    QueryResult mask(String target, List<String> fields) => db.executeQuery(
      RawQueryBuilder.mask(
        target: target,
        maskFields: fields,
        maskValue: 0,
      ).build(),
    );
    // どの要素にも存在しないフィールドがあれば、何も変更しない。
    final r = mask("a", ["name", "address.ctiy"]);
    expect(r.isSuccess, false);
    expect(r.errorMessage!.endsWith("address.ctiy"), true);
    expect(_json(db), before);
    // 存在しないコレクションは更新0件で失敗し、作成もされない。
    expect(mask("z", ["name"]).isSuccess, false);
    expect(db.findCollection("z"), null);
    // 親子の両方を指定した場合は親全体をマスクする。
    expect(mask("a", ["address.city", "address"]).isSuccess, true);
    expect(db.collection("a").raw.every((e) => e["address"] == 0), true);
  });

  test('getKeys', () {
    final db = _db([
      {"a": "1", "b": "2", "id": -1},
      {
        "a": {
          "x": {"y": 1},
        },
        "c": [
          {"z": 1},
        ],
        "id": -1,
      },
      {
        "a": {"w": 1},
        "id": -1,
      },
    ]);
    final q = RawQueryBuilder.getKeys(target: "a").build();
    final r = db.executeQueryObject(q.toDict()) as QueryResult;
    expect(r.result, [
      {
        "keys": ["a", "b", "id", "a.x", "a.x.y", "c", "a.w"],
      },
    ]);
    expect(r.hitCount, 3);
    final r2 = db.executeQuery(RawQueryBuilder.getKeys(target: "z").build());
    expect(r2.isSuccess, true);
    expect(r2.result, [
      {"keys": []},
    ]);
  });

  // 書き込むとDBを保存できなくなる深さの値では、何も変更しない。
  test('mask rejects a too deep value', () {
    dynamic nest(int n) {
      dynamic v = 1;
      for (int i = 0; i < n; i++) {
        v = <String, dynamic>{"d": v};
      }
      return v;
    }

    for (final (depth, ok) in [(97, true), (98, false)]) {
      final db = _db(mixed());
      final before = _json(db);
      final r = db.executeQuery(
        RawQueryBuilder.mask(
          target: "a",
          maskFields: ["address.city"],
          maskValue: nest(depth),
        ).build(),
      );
      db.toDict();
      expect([r.isSuccess, _json(db) == before], [ok, !ok]);
    }
  });

  // 権限がなければ拒否して何も変更せず、エラー文言にDBの値を含めない。
  test('mask and getKeys permissions', () {
    final db = _db([
      {"id": -1, "name": "SECRET"},
    ]);
    final before = _json(db);
    final mask = RawQueryBuilder.mask(
      target: "a",
      maskFields: ["name"],
      maskValue: "*",
      returnData: true,
    ).build();
    final keys = RawQueryBuilder.getKeys(target: "a").build();
    for (final q in [mask, keys]) {
      for (final perms in [
        <String, Permission>{},
        {
          "a": Permission([EnumQueryType.search, EnumQueryType.update]),
        },
        {
          "b": Permission([q.type]),
        },
      ]) {
        final r = db.executeQuery(q, collectionPermissions: perms);
        expect(
          [r.isSuccess, r.result, r.errorMessage],
          [false, [], "Operation not permitted."],
        );
      }
    }
    expect(_json(db), before);
    final typo = RawQueryBuilder.mask(
      target: "a",
      maskFields: ["name", "nmae"],
      maskValue: "*",
    ).build();
    expect(
      jsonEncode(db.executeQuery(typo).toDict()).contains("SECRET"),
      false,
    );
    for (final q in [keys, mask]) {
      final r = db.executeQuery(
        q,
        collectionPermissions: {
          "a": Permission([q.type]),
        },
      );
      expect(r.isSuccess, true);
    }
  });

  // 失敗したトランザクションでは、マスク前の値に戻る。
  test('mask in transaction', () {
    final db = _db(mixed());
    final before = _json(db);
    Query mask(String field) => RawQueryBuilder.mask(
      target: "a",
      maskFields: [field],
      maskValue: "*",
    ).build();
    final keys = RawQueryBuilder.getKeys(target: "a").build();
    final r1 = db.executeTransactionQuery(
      TransactionQuery(queries: [mask("address"), mask("nmae")]),
    );
    expect(r1.isSuccess, false);
    expect(_json(db), before);
    final r2 = db.executeTransactionQuery(
      TransactionQuery(queries: [mask("address"), keys]),
    );
    expect(r2.isSuccess, true);
    expect(r2.results[1].result, [
      {
        "keys": ["id", "name", "address"],
      },
    ]);
  });

  // 3階層のネストをマスクでき、マスク値は要素間で共有されない。
  test('mask with a deep path and an unshared value', () {
    final db = _db([
      {
        "id": -1,
        "x": {
          "y": {"z": 1, "w": 2},
        },
      },
      {
        "id": -1,
        "x": {"y": 3},
      },
      {"id": -1},
    ]);
    final q = RawQueryBuilder.mask(
      target: "a",
      maskFields: ["x.y.z"],
      maskValue: [0],
    ).build();
    expect(db.executeQuery(q).isSuccess, true);
    final raw = db.collection("a").raw;
    raw[0]["x"]["y"]["z"].add(1);
    expect(
      jsonEncode(raw.map((e) => e["x"]).toList()),
      '[{"y":{"w":2,"z":[0,1]}},{"y":{"z":[0]}},{"y":{"z":[0]}}]',
    );
    expect(q.maskValue, [0]);
  });
}
