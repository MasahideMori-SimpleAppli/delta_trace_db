/// compare.py から Dart 版を動かすためのもの。1行の JSON を受け取り、1行の JSON を返す。
library;

import 'dart:convert';
import 'dart:io';

import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:logging/logging.dart';

void main() {
  Logger.root.level = Level.OFF;
  DeltaTraceDatabase db = DeltaTraceDatabase();
  while (true) {
    final String? line = stdin.readLineSync(encoding: utf8);
    if (line == null) break;
    final a = jsonDecode(line) as Map<String, dynamic>;
    dynamic out;
    try {
      switch (a["op"]) {
        case "new":
          db = DeltaTraceDatabase();
        case "query":
          out = db.executeQueryObject(a["query"]).toDict();
        case "dump":
          out = db.toDict();
      }
      out = {"ok": out};
    } catch (e) {
      out = {"error": e is QueryFormatError ? "QueryFormatError" : "other"};
    }
    stdout.add(utf8.encode("${jsonEncode(out)}\n"));
  }
}
