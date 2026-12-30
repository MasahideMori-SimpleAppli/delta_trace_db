import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

const List<Map<String, dynamic>> schema = [
  {
    "collection": "users",
    "length": 2,
    "scanned": 2,
    "isFieldsTruncated": false,
    "fields": [
      {
        "name": "age",
        "count": 2,
        "types": {"int": 1, "null": 1},
        "examples": [30],
        "isAllValues": true,
      },
      {
        "name": "tags",
        "count": 2,
        "types": {"list": 2},
        "examples": ["a"],
        "isAllValues": false,
      },
      {
        "name": "mixed",
        "count": 2,
        "types": {"int": 1, "string": 1},
        "examples": [1, "x"],
        "isAllValues": true,
      },
    ],
  },
];

void main() {
  test("schemaText", () {
    expect(
      UtilLlm.schemaText(schema),
      'users (2 items)\n- age: int/null (only 30)\n- tags: list (e.g. "a")\n'
      '- mixed: int/string (only 1, "x")',
    );
  });

  test("querySchema", () {
    final s = UtilLlm.querySchema(
      schema,
      types: [EnumQueryType.search, EnumQueryType.delete],
      maxResultBytes: 500,
    );
    final search = s["properties"]["query"]["anyOf"][0];
    expect(search["properties"]["target"], {"const": "users"});
    expect(search["properties"]["maxResultBytes"], {"const": 500});
    final List conditions = s["\$defs"]["condition0"]["anyOf"];
    // 型が混ざる項目は、null との比較（最後）にだけ使える。
    expect(
      [for (final c in conditions) c["properties"]["field"]["enum"]],
      [
        ["age"],
        ["age"],
        ["tags"],
        ["age", "tags", "mixed"],
      ],
    );
    expect(conditions[0]["properties"]["value"], {"type": "integer"});
  });

  test("querySchema of unusual collections", () {
    final db = DeltaTraceDatabase();
    void add(String target, List<Map<String, dynamic>> data) => db.executeQuery(
      RawQueryBuilder.add(target: target, rawAddData: data).build(),
    );
    add("a", [
      {"x": 2, "n": "1"},
      {"x": 1.5, "n": "2"},
    ]);
    add("b", [
      {
        "tags": ["a"],
      },
    ]);
    final r = db.executeQuery(RawQueryBuilder.getSchema().build());
    final List branches = UtilLlm.querySchema(
      r.result,
      types: [
        EnumQueryType.search,
        EnumQueryType.aggregate,
        EnumQueryType.update,
      ],
    )["properties"]["query"]["anyOf"];
    expect(branches.length, 5);
    final List sorts = branches[0]["properties"]["sortObj"]["anyOf"];
    expect(
      [for (final s in sorts) s["properties"]["field"]["enum"]],
      [
        ["n"],
        ["x"],
      ],
    );
    final sorted =
        db.executeQueryObject({
              "className": "Query",
              "type": "getAll",
              "target": "a",
              "sortObj": {
                "className": "SingleSort",
                "field": "x",
                "vType": sorts[1]["properties"]["vType"]["const"],
              },
            })
            as QueryResult;
    expect([for (final i in sorted.result) i["x"]], [1.5, 2]);
    // 選べる項目が無い部分は、書き出さない。
    expect(branches[3]["properties"].containsKey("sortObj"), false);
    expect(branches[4]["properties"].containsKey("groupBy"), false);
    expect(() => UtilLlm.querySchema([]), throwsArgumentError);
  });
}
