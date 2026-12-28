import 'dart:convert';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/db/util_non_finite.dart';

/// (en) Utilities for using the database from a local LLM. They work on the
/// result of a getSchema query, so they can also be used on the client side.
///
/// (ja) ローカルLLMからデータベースを使うためのユーティリティです。
/// getSchema クエリの結果から作るため、クライアント側でも使えます。
class UtilLlm {
  static const List<String> _compare = [
    "equals_",
    "notEquals_",
    "greaterThan_",
    "greaterThanOrEqual_",
    "lessThan_",
    "lessThanOrEqual_",
  ];
  static const Map<String, String> _jsonTypes = {
    "int": "integer",
    "float": "number",
    "string": "string",
    "bool": "boolean",
  };

  /// (en) Returns a short text of the overview for a prompt.
  ///
  /// (ja) プロンプトに入れるための、短い文章の概要を返します。
  ///
  /// * [schema] : The result of a getSchema query.
  static String schemaText(List<Map<String, dynamic>> schema) {
    final List<String> lines = [];
    for (final c in schema) {
      lines.add('${c["collection"]} (${c["length"]} items)');
      for (final f in c["fields"] as List) {
        String line = '- ${f["name"]}: ${(f["types"] as Map).keys.join("/")}';
        final List? examples = f["examples"];
        if (examples != null && examples.isNotEmpty) {
          final values = examples
              .map((e) => jsonEncode(UtilNonFinite.encode(e)))
              .join(", ");
          line += ' (${f["isAllValues"] ? "only" : "e.g."} $values)';
        }
        lines.add(line);
      }
    }
    return lines.join("\n");
  }

  /// (en) Returns a JSON Schema of {"query": a query}. It allows only the
  /// existing collections and fields, and values of the same type as those of
  /// the field. Pass it to an LLM that can limit its output to a JSON Schema,
  /// or use it as the parameters of a tool. Then pass the "query" of the output
  /// to executeQueryObject.
  /// To keep it small, it does not allow nested conditions, not_, offset,
  /// sorting of an aggregate, new fields and null in an update, and conditions
  /// other than a comparison with null on fields with mixed types. It grows with
  /// the number of collections and fields, so for a large database, pass only
  /// the collections that are needed.
  ///
  /// (ja) {"query": クエリ} の JSON Schema を返します。存在するコレクションと項目、
  /// および項目と同じ型の値だけを許します。出力を JSON Schema に合わせられるLLMに
  /// 渡すか、ツールの引数の定義として使います。出力の "query" は、executeQueryObject に
  /// 渡します。
  /// 小さく保つため、入れ子の条件、not_、offset、集計結果の並べ替え、更新での新しい項目と
  /// null、および型が混ざる項目での null との比較以外の条件は許しません。コレクションと項目の
  /// 数に応じて大きくなるため、大きなDBでは、必要なコレクションだけを渡してください。
  ///
  /// * [schema] : The result of a getSchema query.
  /// * [types] : The query types to allow: search, aggregate, update and delete.
  /// * [maxLimit] : The maximum value of limit of a search.
  /// * [maxResultBytes] : If set, maxResultBytes of a search and an aggregate is
  /// fixed to this value.
  ///
  /// Throws : ArgumentError. If a query type is not supported, or if no query
  /// can be made (e.g. all collections are empty).
  static Map<String, dynamic> querySchema(
    List<Map<String, dynamic>> schema, {
    List<EnumQueryType> types = const [
      EnumQueryType.search,
      EnumQueryType.aggregate,
    ],
    int maxLimit = 50,
    int? maxResultBytes,
  }) {
    final List<Map<String, dynamic>> branches = [];
    final Map<String, dynamic> defs = {};
    for (int i = 0; i < schema.length; i++) {
      final Map<String, dynamic> c = schema[i];
      final List<Map> rows = (c["fields"] as List).cast<Map>();
      final Map<String, String?> fields = {
        for (final f in rows) f["name"]: _jsonType(f["types"]),
      };
      final comparisons = _comparisons(fields, [
        for (final f in rows)
          if ((f["types"] as Map).containsKey("list")) f["name"],
      ]);
      if (fields.isEmpty) continue;
      final Map<String, dynamic> leaf = {"\$ref": "#/\$defs/condition$i"};
      defs["condition$i"] = {"anyOf": comparisons};
      defs["node$i"] = {
        "anyOf": [
          leaf,
          _object({
            "type": {
              "enum": ["and_", "or_"],
            },
            "conditions": _array(leaf, 2, 5),
          }),
        ],
      };
      for (final t in types) {
        if (t == EnumQueryType.update && _writable(fields).isEmpty) continue;
        branches.add(
          _query(
            t,
            c["collection"],
            fields,
            {"\$ref": "#/\$defs/node$i"},
            maxLimit,
            maxResultBytes,
          ),
        );
      }
    }
    if (branches.isEmpty) {
      throw ArgumentError("querySchema: there are no fields that can be used.");
    }
    return {
      ..._object({
        "query": {"anyOf": branches},
      }),
      "\$defs": defs,
    };
  }

  static Map<String, dynamic> _query(
    EnumQueryType t,
    String collection,
    Map<String, String?> fields,
    Map<String, dynamic> node,
    int maxLimit,
    int? maxResultBytes,
  ) {
    final List<String> scalars = [
      for (final e in fields.entries)
        if (e.value != null) e.key,
    ];
    final Map<String, dynamic> required = {
      "className": {"const": "Query"},
      "target": {"const": collection},
      "type": {"const": t.name},
      "withWarnings": {"const": true},
    };
    final Map<String, dynamic> optional = {};
    if (maxResultBytes != null &&
        (t == EnumQueryType.search || t == EnumQueryType.aggregate)) {
      required["maxResultBytes"] = {"const": maxResultBytes};
    }
    switch (t) {
      case EnumQueryType.search:
        required["queryNode"] = node;
        required["limit"] = {
          "type": "integer",
          "minimum": 1,
          "maximum": maxLimit,
        };
        // 整数と小数が混ざる項目は、auto_ では並べ替えられない。
        final numbers = scalars.where((n) => fields[n] == "number").toList();
        final others = scalars.where((n) => fields[n] != "number").toList();
        final List<Map<String, dynamic>> sorts = [
          for (final names in [others, numbers])
            if (names.isNotEmpty)
              _object({
                "className": {"const": "SingleSort"},
                "field": {"enum": names},
                "reversed": {"type": "boolean"},
                if (names == numbers) "vType": {"const": "floatStrict_"},
              }),
        ];
        if (sorts.isNotEmpty) optional["sortObj"] = {"anyOf": sorts};
        optional["resultFields"] = _array(
          {"enum": fields.keys.toList()},
          1,
          10,
        );
      case EnumQueryType.aggregate:
        final List<String> numbers = [
          for (final e in fields.entries)
            if (e.value == "integer" || e.value == "number") e.key,
        ];
        required["aggregations"] = _array(
          {
            "anyOf": [
              _object({
                "type": {"const": "count_"},
              }),
              if (numbers.isNotEmpty)
                _object({
                  "type": {
                    "enum": ["sum_", "min_", "max_", "mean_"],
                  },
                  "field": {"enum": numbers},
                }),
            ],
          },
          1,
          3,
        );
        optional["queryNode"] = node;
        if (scalars.isNotEmpty) {
          optional["groupBy"] = _array(
            _object({
              "field": {"enum": scalars},
            }),
            1,
            2,
          );
        }
      case EnumQueryType.update:
        required["queryNode"] = node;
        required["overrideData"] = {
          "type": "object",
          "minProperties": 1,
          "additionalProperties": false,
          "properties": {
            for (final n in _writable(fields)) n: {"type": fields[n]},
          },
        };
      case EnumQueryType.delete:
        required["queryNode"] = node;
      default:
        throw ArgumentError("querySchema does not support ${t.name}.");
    }
    return _object(required, optional);
  }

  static List<Map<String, dynamic>> _comparisons(
    Map<String, String?> fields,
    List<dynamic> lists,
  ) {
    final List<Map<String, dynamic>> r = [];
    for (final jsonType in ["integer", "number", "string", "boolean"]) {
      final names = [
        for (final e in fields.entries)
          if (e.value == jsonType) e.key,
      ];
      if (names.isEmpty) continue;
      final value = {"type": jsonType};
      r.add(
        _object({
          "type": {
            "enum": jsonType == "boolean"
                ? _compare.sublist(0, 2)
                : [
                    ..._compare,
                    if (jsonType == "string") ...[
                      "contains_",
                      "startsWith_",
                      "endsWith_",
                    ],
                  ],
          },
          "field": {"enum": names},
          "value": value,
        }),
      );
      if (jsonType != "boolean") {
        r.add(
          _object({
            "type": {"const": "in_"},
            "field": {"enum": names},
            "values": _array(value, 1, 10),
          }),
        );
      }
    }
    if (lists.isNotEmpty) {
      r.add(
        _object({
          "type": {"const": "contains_"},
          "field": {"enum": lists},
          "value": {
            "type": ["string", "number", "boolean"],
          },
        }),
      );
    }
    // 未入力の要素を探せるように、全ての項目で null との比較を許す。
    r.add(
      _object({
        "type": {"enum": _compare.sublist(0, 2)},
        "field": {"enum": fields.keys.toList()},
        "value": {"type": "null"},
      }),
    );
    return r;
  }

  /// update で書き込める、直下の項目。
  static List<String> _writable(Map<String, String?> fields) => [
    for (final e in fields.entries)
      if (e.value != null && !e.key.contains(".")) e.key,
  ];

  /// 項目の型。null は無視する。リストやマップ、異なる種類が混ざる項目は null。
  static String? _jsonType(Map types) {
    final names = types.keys.where((t) => t != "null").toSet();
    if (names.length == 2 && names.containsAll(["int", "float"])) {
      return "number";
    }
    return names.length == 1 ? _jsonTypes[names.first] : null;
  }

  static Map<String, dynamic> _array(dynamic items, int min, int max) => {
    "type": "array",
    "items": items,
    "minItems": min,
    "maxItems": max,
  };

  static Map<String, dynamic> _object(
    Map<String, dynamic> required, [
    Map<String, dynamic> optional = const {},
  ]) => {
    "type": "object",
    "properties": {...required, ...optional},
    "required": required.keys.toList(),
    "additionalProperties": false,
  };
}
