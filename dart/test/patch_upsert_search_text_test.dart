import 'dart:convert';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

DeltaTraceDatabase _db(List<Map<String, dynamic>> items) =>
    DeltaTraceDatabase()..executeQuery(
      RawQueryBuilder.add(
        target: "c",
        rawAddData: [
          for (final i in items) {"id": -1, ...i},
        ],
        serialKey: "id",
      ).build(),
    );

List<Map<String, dynamic>>? _data(DeltaTraceDatabase db, [String name = "c"]) =>
    (db.collectionToDict(name)?["data"] as List?)?.cast<Map<String, dynamic>>();

QueryResult _run(DeltaTraceDatabase db, QueryBuilder b) =>
    db.executeQueryObject(jsonDecode(jsonEncode(b.build().toDict())))
        as QueryResult;

FieldUpdate _u(EnumFieldUpdateType t, String field, [dynamic value]) =>
    switch (t) {
      EnumFieldUpdateType.append_ ||
      EnumFieldUpdateType.appendUnique_ ||
      EnumFieldUpdateType.removeValues_ => FieldUpdate(t, field, values: value),
      _ => FieldUpdate(t, field, value: value),
    };

void main() {
  test("patch changes only what it names", () {
    final db = _db([
      {
        "o": {
          "x": 1,
          "y": {"z": 1},
        },
        "l": [1, 2, 1],
        "n": 1,
        "s": "t",
      },
      {"n": 5},
    ]);
    int called = 0;
    db.addListener("c", () => called++);
    final r = _run(
      db,
      RawQueryBuilder.patch(
        target: "c",
        queryNode: FieldEquals("id", 0),
        updates: [
          _u(EnumFieldUpdateType.set_, "o.y.z", [1]),
          _u(EnumFieldUpdateType.increment_, "n", 1.5),
          _u(EnumFieldUpdateType.append_, "l", [3, 3]),
          _u(EnumFieldUpdateType.appendUnique_, "l", [3, 4, 4, true]),
          _u(EnumFieldUpdateType.removeValues_, "l", [1]),
          _u(EnumFieldUpdateType.remove_, "s"),
          _u(EnumFieldUpdateType.append_, "new.list", ["a"]),
          _u(EnumFieldUpdateType.increment_, "new.count", 2),
        ],
        returnData: true,
      ),
    );
    expect([r.updateCount, r.hitCount, called], [1, 1, 1]);
    expect(_data(db), [
      {
        "id": 0,
        "o": {
          "x": 1,
          "y": {
            "z": [1],
          },
        },
        "l": [2, 3, 3, 4, true],
        "n": 2.5,
        "new": {
          "list": ["a"],
          "count": 2,
        },
      },
      {"id": 1, "n": 5},
    ]);
    expect(r.result, [_data(db)!.first]);
  });

  test("a patch that cannot be applied changes nothing", () {
    final db = _db([
      {"x": 1},
      {"n": 1, "l": [], "b": true},
    ]);
    final before = db.toDict();
    for (final (u, why) in [
      (
        _u(EnumFieldUpdateType.append_, "n", [1]),
        'append_: "n" is a number, not a list.',
      ),
      (
        _u(EnumFieldUpdateType.increment_, "l", 1),
        'increment_: "l" is a list, not a number.',
      ),
      (
        _u(EnumFieldUpdateType.increment_, "b", 1),
        'increment_: "b" is bool, not a number.',
      ),
      (
        _u(EnumFieldUpdateType.increment_, "n", 9223372036854775807),
        'increment_: "n" does not fit in 64 bits.',
      ),
      (
        _u(EnumFieldUpdateType.set_, "l.x", 1),
        'set_: "l" is a list, not a map.',
      ),
    ]) {
      final r = _run(
        db,
        RawQueryBuilder.patch(
          target: "c",
          queryNode: FieldGreaterThanOrEqual("id", 0),
          updates: [_u(EnumFieldUpdateType.set_, "x", 9), u],
        ),
      );
      expect([r.isSuccess, r.errorMessage], [false, why]);
      expect(db.toDict(), before);
    }
  });

  test("FieldUpdate explains a mistake", () {
    String message(Map<String, dynamic> src) {
      try {
        FieldUpdate.fromDict(src);
      } on ArgumentError catch (e) {
        return "${e.message}";
      }
      return "";
    }

    expect(
      message({"type": "append_", "field": "a", "value": 1}),
      'FieldUpdate(append_): "values" is required. Rename "value" to it.',
    );
    expect(
      message({"type": "set_", "field": "a"}),
      'FieldUpdate(set_): "value" is required.',
    );
    expect(
      message({"type": "append", "field": "a"}),
      'FieldUpdate.type: "append" cannot be used. Did you mean "append_"?',
    );
    expect(
      message({"type": "set_", "field": "a..b", "value": 1}),
      "FieldUpdate(set_): field must be a field name.",
    );
  });

  test("patch in a transaction and in a dry run", () {
    final db = _db([
      {
        "o": {"n": 1},
        "s": "x",
      },
    ]);
    Query q(String field) => RawQueryBuilder.patch(
      target: "c",
      queryNode: FieldEquals("id", 0),
      updates: [_u(EnumFieldUpdateType.increment_, field, 1)],
    ).build();
    final t = TransactionQuery(queries: [q("o.n"), q("s")]);
    expect(db.executeQueryObject(t).isSuccess, false);
    final r = db.executeQueryObject(DryRunQuery(q("o.n"))) as DryRunResult;
    expect(r.changes.first["changed"], 1);
    expect(_data(db)!.first["o"], {"n": 1});
  });

  test("upsert", () {
    final db = DeltaTraceDatabase();
    QueryResult u(
      List<Map<String, dynamic>> items, [
      List<String> keys = const ["k"],
    ]) => _run(
      db,
      RawQueryBuilder.upsert(
        target: "c",
        rawAddData: items,
        matchKeys: keys,
        serialKey: "id",
        returnData: true,
      ),
    );
    expect(
      u([
        {"id": -1, "k": null},
      ]).isSuccess,
      false,
    );
    expect(_data(db), null);
    QueryResult r = u([
      {"id": -1, "k": "a", "v": 1},
      {"id": -1, "k": "b", "v": 1},
      {"id": -1, "k": "a", "w": 2},
    ]);
    expect([r.updateCount, r.hitCount, r.dbLength], [2, 0, 2]);
    expect(_data(db), [
      {"id": 0, "k": "a", "v": 1, "w": 2},
      {"id": 1, "k": "b", "v": 1},
    ]);
    r = u([
      {"id": -1, "k": "b", "v": 5},
      {"id": -1, "k": "c", "v": null},
      {"id": -1, "k": "b", "x": 1},
    ]);
    expect([r.updateCount, r.hitCount], [2, 1]);
    expect(r.result.first, {"id": 1, "k": "b", "v": 5, "x": 1});
    final before = db.toDict();
    r = u([
      {"id": -1, "k": "z"},
      {"id": -1, "v": 1},
    ]);
    expect(
      r.errorMessage,
      "addData[1] must have a value for all of the matchKeys (k).",
    );
    expect(
      u(
        [
          {"id": -1, "k": "a"},
        ],
        ["id"],
      ).isSuccess,
      false,
    );
    expect(db.toDict(), before);
    db.executeQuery(
      RawQueryBuilder.add(
        target: "c",
        rawAddData: [
          {"k": "a"},
        ],
      ).build(),
    );
    r = u([
      {"id": -1, "k": "a"},
    ]);
    expect(r.errorMessage!.startsWith("Two or more items match"), true);
  });

  test("searchText ignores okurigana and joins synonyms", () {
    final db = _db([
      {"t": "取り消しの手順"},
      {"t": "予約の取消"},
      {"t": "打合せの記録"},
      {"t": "サーバの設定"},
      {"t": "消しゴム"},
      {"t": "無関係"},
    ]);
    QueryResult find(String text) =>
        _run(db, RawQueryBuilder.searchText(target: "c", text: text));
    List<int> ids(String text) => [
      for (final d in find(text).result) d["id"] as int,
    ];
    expect(ids("取消"), [1, 0]);
    expect(ids("取り消し").take(2).toList(), [0, 1]);
    expect(ids("打ち合わせ").first, 2);
    expect(find("サーバー").scores, [0.9]);
    expect(find("undo|取消|キャンセル").scores, [1.0, 0.9]);
  });

  test("searchText in Japanese and English", () {
    final db = _db([
      {"t": "取り消しの設計と衝突の報告"},
      {"t": "サーバーの起動が遅い"},
      {"t": "ｻｰﾊﾞｰ ＡＢＣ"},
      {"t": "Undo Conflict の扱い"},
      {
        "t": "メモ",
        "o": {
          "l": ["取消のテスト"],
        },
      },
      {"t": "さーばの", "n": 5},
      {"t": "delta_trace_db 0.10.1"},
    ]);
    List<int> ids(String text, {List<String>? fields}) => [
      for (final d in _run(
        db,
        RawQueryBuilder.searchText(target: "c", text: text, textFields: fields),
      ).result)
        d["id"] as int,
    ];
    expect(ids("取り消しの設計").take(2).toList(), [0, 4]);
    expect(ids("サーバー"), [2, 1, 5]);
    expect(ids("abc"), [2]);
    expect(ids("undo CONFLICT"), [3]);
    expect(ids("conflct"), [3]);
    expect(ids("0.10.1"), [6]);
    expect(ids("取消", fields: ["o.l"]), [4]);
    final r = _run(
      db,
      RawQueryBuilder.searchText(
        target: "c",
        text: "サーバー",
      ).setMaxResultBytes(80),
    );
    expect(
      [r.isTruncated, r.result.length, r.scores, r.nextOffset],
      [
        true,
        1,
        [1.0],
        1,
      ],
    );
  });

  // update では項目を消せないため、patch には専用の権限が必要。他の新しい種類も同じ。
  test("the new types need their own permissions", () {
    final db = _db([
      {"k": 1},
    ]);
    final node = FieldEquals("k", 1);
    final updates = [_u(EnumFieldUpdateType.set_, "v", 1)];
    for (final b in [
      RawQueryBuilder.patch(target: "c", queryNode: node, updates: updates),
      RawQueryBuilder.patchOne(target: "c", queryNode: node, updates: updates),
      RawQueryBuilder.searchText(target: "c", text: "x"),
    ]) {
      final q = b.build();
      bool ok(List<EnumQueryType> allows) => db
          .executeQuery(q, collectionPermissions: {"c": Permission(allows)})
          .isSuccess;
      expect(ok([q.type]), true);
      expect(
        ok([
          for (final t in EnumQueryType.values)
            if (t != q.type) t,
        ]),
        false,
      );
    }
    // upsert は既存データの参照を伴うため、search または searchOne の権限も必要。
    final upsertQ = RawQueryBuilder.upsert(
      target: "c",
      rawAddData: [
        {"k": 1},
      ],
      matchKeys: ["k"],
      returnData: true,
    ).build();
    bool upsertOk(List<EnumQueryType> allows) => db
        .executeQuery(upsertQ, collectionPermissions: {"c": Permission(allows)})
        .isSuccess;
    expect(upsertOk([EnumQueryType.upsert]), false);
    expect(upsertOk([EnumQueryType.search]), false);
    expect(upsertOk([EnumQueryType.upsert, EnumQueryType.search]), true);
    expect(upsertOk([EnumQueryType.upsert, EnumQueryType.searchOne]), true);
    expect(
      upsertOk([
        for (final t in EnumQueryType.values)
          if (t != EnumQueryType.upsert) t,
      ]),
      false,
    );
  });

  test("warnings of updates", () {
    final db = _db([
      {"name": "a"},
    ]);
    List names(FieldUpdate u) => [
      for (final w
          in db
                  .executeQuery(
                    RawQueryBuilder.patch(
                      target: "c",
                      queryNode: FieldEquals("name", "a"),
                      updates: [u],
                    ).setWithWarnings().build(),
                  )
                  .warnings ??
              [])
        w["name"],
    ];
    expect(names(_u(EnumFieldUpdateType.set_, "nmae", 1)), ["nmae"]);
    // 似た名前が無ければ、新しい項目とみなす。消す場合は警告する。
    expect(names(_u(EnumFieldUpdateType.remove_, "job")), ["job"]);
    expect(names(_u(EnumFieldUpdateType.set_, "job", 1)), isEmpty);
  });

  test("convertFromJson keeps the reason", () {
    for (final (src, why) in <(Map<String, dynamic>, String)>[
      (
        {
          "type": "patch",
          "updates": {"a": 1},
        },
        "Query.updates: must be a list of maps.",
      ),
      (
        {
          "type": "patch",
          "updates": [
            {"type": "append_", "field": "a", "values": "x"},
          ],
        },
        '"values" (a list) is required',
      ),
      ({"type": "getAll", "resultFields": "id"}, "must be a list of strings."),
      (
        {
          "type": "getAll",
          "resultFields": [1],
        },
        "must be a list of strings.",
      ),
      (
        {"type": "getAll", "maxResultBytes": "9"},
        "Query.maxResultBytes: must be an integer.",
      ),
      ({"type": "searchText", "text": 1}, "Query.text: must be a string."),
      ({"type": "getAll", "limit": "5"}, "Query.limit: must be an integer."),
      (
        {
          "type": "add",
          "addData": {"a": 1},
        },
        "Query.addData: must be a list of maps.",
      ),
      ({"type": "getAll", "sortObj": "a"}, "Query.sortObj: must be a map."),
      (
        {
          "type": "delete",
          "queryNode": {"type": "and_", "conditions": {}},
        },
        "QueryNode.conditions: must be a list of maps.",
      ),
      (
        {
          "type": "getAll",
          "sortObj": {"field": "a"},
        },
        "sortObj.className: must be",
      ),
    ]) {
      expect(
        () => UtilQuery.convertFromJson({
          "className": "Query",
          "target": "c",
          ...src,
        }),
        throwsA(
          isA<ArgumentError>().having((e) => "$e", "reason", contains(why)),
        ),
      );
    }
  });

  test("searchText with a long text", () {
    final db = _db([
      {"t": "漢字"},
    ]);
    QueryResult search(String text) => db.executeQuery(
      RawQueryBuilder.searchText(target: "c", text: text).build(),
    );
    // 絵文字も1文字と数える。
    for (final c in ["漢", "ー", "😀"]) {
      expect(search(c * 1000).isSuccess, true);
      final r = search(c * 1001);
      expect(r.isSuccess, false);
      expect(r.errorMessage, "text must be 1000 characters or less.");
    }
  });
}
