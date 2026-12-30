# delta_trace_db

## 概要

**DeltaTraceDB は、クラス構造をそのまま保存・検索できる軽量・高速のインメモリ NoSQL データベースです。**  
NoSQLですが、ネストされた子クラスの値についても全文検索が行えます。

さらに、DeltaTraceDB のクエリはクラスであり、  
クエリ自体をシリアライズして保存することで任意の時点のDBを復元できる他、  
**who / when / what / why / from** 等の操作情報を保持可能です。  
これにより、セキュリティ監査や利用状況分析に利用できる「リッチな操作ログ」を作ることができます。

## 特徴
- **クラスをそのまま保存・検索**（モデルクラス＝DB構造）
- Dart / Flutter で動作する軽量インメモリ DB
- 約 10 万件レベルでも高速な検索性能
- クエリ自体がクラスなので操作ログとして保存可能
- DartとPythonで同一結果になる、10進数・有理数の正確な比較とソート  
  （`EnumValueType.decimal_` / `rational_`。[simple_portable_numeric](https://pub.dev/packages/simple_portable_numeric) を使用）。  
  値は数値ではなく文字列（例：`"10.50"`）で保存してください。
- Python版もあります。  
  → https://pypi.org/project/delta-trace-db/
- 全ての変更を保存し、履歴も残すディスク保存版もあります（デスクトップアプリとコマンドラインツール用）。  
  → https://pub.dev/packages/delta_trace_db_disk
- DB の内容を編集できる GUI ツールもあります。  
  → https://github.com/MasahideMori-SimpleAppli/delta_trace_studio

## 基本操作

詳細な使用方法やクエリの記述などは、オンラインドキュメントをご覧ください。

📘 [オンラインドキュメント](https://masahidemori-simpleappli.github.io/delta_trace_db_docs/)

🤖 [AI コーディングアシスタント向けの Agent Skills](https://masahidemori-simpleappli.github.io/delta_trace_db_docs/ai_prompt.html)  
Dart 用のスキル（[skills/delta-trace-db-dart](https://github.com/MasahideMori-SimpleAppli/delta_trace_db/tree/main/dart/skills/delta-trace-db-dart)）はこのパッケージに同梱されています。プロジェクトで次のコマンドを実行すると導入できます。

```bash
dart run skills@ get
```

API を毎回説明しなくても、AI コーディングアシスタントが DeltaTraceDB のコードを正しく書けるようになります。

## AIからの使いやすさ

DeltaTraceDB は、AIエージェントやローカルLLMが、専用のコードを介さずに直接使えるデータベースを目指しています。  
クエリはただの JSON なので、AIが書いたクエリを `executeQueryObject` でそのまま実行できます。

- **直せるエラー**: JSON のクエリに間違いや不足があると、`QueryFormatError` が、その場所と代わりに使える値を示します。  
  例: `Query.type: "serch" cannot be used. Did you mean "search"?`  
  このメッセージをAIに返せば、AIが自分でクエリを直せます。
- **短いクエリ**: `vType` など、既定値と同じ項目は省略できます。
- **データの下調べ**: `getSchema` のクエリで、項目の名前、型、値の例を調べられます。  
  値の例には個人情報が含まれることがあります。`getSchema` の権限だけを渡せば、例は返りません。
- **間違いの警告**: `"withWarnings": true` を付けると、間違いと思われる所を知らせます。  
  例: `The field "nmae" does not exist. Did you mean "name"?`
- **小さい結果**: `resultFields` で必要な項目だけを返し、`maxResultBytes` で結果の大きさに上限を付けられます。  
  `QueryResult.toShortDict` は、意味のある部分だけを返します。
- **変更前の確認**: `DryRunQuery` を使うと、データベースを変えずに、クエリで何が変わるかを確かめられます。
- **小さな変更**: `patch` は、ネストした項目、数の加算、リストへの追加など、要素の一部だけを変更します。  
  `upsert` は、同じキーの要素があれば上書きし、なければ追加します。
- **言葉での検索**: `searchText` は、「取り消し」と「取消」のように書き方が少し違っていても、近い順に見つけます。  
  `undo|キャンセル` のように、同じ意味の言葉を `|` でまとめて探せます。
- **ローカルLLM向け**: `getSchema` の結果から、`UtilLlm.querySchema` でクエリの JSON Schema を作れます。  
  LLMの出力をこのスキーマの形に制限すれば、存在しない項目名がクエリに使われるのを防げます。`UtilLlm.schemaText` は、プロンプト用の短い文章を作ります。

```json
{"className": "Query", "type": "search", "target": "users",
 "queryNode": {"type": "equals_", "field": "name", "value": "Taro"}}
```

サーバーで使う場合は、必ず `collectionPermissions` を指定して、AIができる操作を制限してください。

## クイックスタート

```dart
import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:file_state_manager/file_state_manager.dart';

class User extends CloneableFile {
  final int id;
  final String name;
  final int age;
  final DateTime createdAt;
  final DateTime updatedAt;
  final Map<String, dynamic> nestedObj;

  User({
    required this.id,
    required this.name,
    required this.age,
    required this.createdAt,
    required this.updatedAt,
    required this.nestedObj,
  });

  static User fromDict(Map<String, dynamic> src) => User(
    id: src['id'],
    name: src['name'],
    age: src['age'],
    createdAt: DateTime.parse(src['createdAt']),
    updatedAt: DateTime.parse(src['updatedAt']),
    nestedObj: src['nestedObj'],
  );

  @override
  Map<String, dynamic> toDict() => {
    'id': id,
    'name': name,
    'age': age,
    'createdAt': createdAt.toUtc().toIso8601String(),
    'updatedAt': updatedAt.toUtc().toIso8601String(),
    'nestedObj': {...nestedObj},
  };

  @override
  User clone() {
    return User.fromDict(toDict());
  }
}

void main() {
  final db = DeltaTraceDatabase();
  final now = DateTime.now();
  List<User> users = [
    User(
      id: -1,
      name: 'Taro',
      age: 30,
      createdAt: now,
      updatedAt: now,
      nestedObj: {"a": "a"},
    ),
    User(
      id: -1,
      name: 'Jiro',
      age: 25,
      createdAt: now,
      updatedAt: now,
      nestedObj: {"a": "b"},
    ),
  ];
  // If you want the return value to be reflected immediately on the front end,
  // set returnData = true to get data that properly reflects the serial key.
  final query = QueryBuilder.add(
    target: 'users',
    addData: users,
    serialKey: "id",
    returnData: true,
  ).build();
  // Specifying the "User class" is only necessary if you want to easily revert to the original class.
  final r = db.executeQuery<User>(query);
  // If you want to check the return value, you can easily do so by using toDict, which serializes it.
  print(r.toDict());
  // You can easily convert from the Result object back to the original class.
  // The value of r.result is deserialized using the function specified by convert.
  List<User> results = r.convert(User.fromDict);
}
```

## DB の構造

DeltaTraceDB では、各コレクションが「クラスのリスト」に相当します。  
クラス設計そのままでデータが扱えるため、フロントエンド・バックエンド間の整合性がとりやすく、  
「必要なクラスオブジェクトを取得する」という自然な操作に集中できます。

```
📦 Database (DeltaTraceDB)
├── 🗂️ CollectionA (key: "collection_a")
│   ├── 📄 Item (ClassA)
│   │   ├── id: int
│   │   ├── name: String
│   │   └── timestamp: String
│   └── ...
├── 🗂️ CollectionB (key: "collection_b")
│   ├── 📄 Item (ClassB)
│   │   ├── uid: String
│   │   └── data: Map<String, dynamic>
└── ...
```

## パフォーマンス

本パッケージはインメモリ DB のため基本的に高速です。  
プログラムの for ループに近い性能で動作するため、10 万件規模では実用上ほぼ問題ありません。  

テストコードは以下にあります。
```
test/speed_test.dart
test/speed_queries_test.dart
```

また、以下は Ryzen 5 3500 の PC（Dart SDK 3.14.0）で実施した実際の結果です。
```text
speed test for 100000 records
start add
end add: 191 ms
start getAll (with object convert)
end getAll: 1213 ms
returnsLength:100000
start save (with json string convert)
end save: 347 ms
start load (with json string convert)
end load: 372 ms
start search (with object convert)
end search: 1329 ms
returnsLength:100000
start search paging, half limit pre search (with object convert)
end search paging: 786 ms
returnsLength:50000
start search paging by obj (with object convert)
end search paging by obj: 806 ms
returnsLength:50000
start search paging by offset (with object convert)
end search paging by offset: 750 ms
returnsLength:50000
start searchOne, the last index object search (with object convert)
end searchOne: 11 ms
returnsLength:1
start update at half index and last index object
end update: 30 ms
start updateOne of half index object
end updateOne: 6 ms
start conformToTemplate
end conformToTemplate: 68 ms
start delete half object (with object convert)
end delete: 677 ms
returnsLength:50000
start deleteOne for last object (with object convert)
end deleteOne: 6 ms
returnsLength:1
start add with serialKey
end add with serialKey: 70 ms
addedCount:100000
aggregate speed test for 100000 records
start aggregate count_ with condition
end aggregate count_ with condition: 22 ms
result:{count_: 50000}
start aggregate sum_, min_, max_, mean_ (floatStrict_, number values)
end aggregate sum_, min_, max_, mean_ (floatStrict_, number values): 100 ms
result:{sum_score: 2499975000.0, min_score: 0.0, max_score: 49999.5, mean_score: 24999.75}
start aggregate sum_, min_, max_, mean_ (decimal_, string values)
end aggregate sum_, min_, max_, mean_ (decimal_, string values): 602 ms
result:{sum_price: 49999500.00, min_price: 0.00, max_price: 999.99, mean_price: 500.00}
start aggregate sum_, min_, max_, mean_ (rational_, string values)
end aggregate sum_, min_, max_, mean_ (rational_, string values): 1659 ms
result:{sum_price: 49999500, min_price: 0, max_price: 99999/100, mean_price: 99999/200}
start getAll with SingleSort (decimal_, reversed)
end getAll with SingleSort (decimal_, reversed): 3746 ms
result:{status: cancel, price: 999.99, score: 49999.5, customer: C199, date: 2026-11-26T10:30:00}
start aggregate count_, sum_ grouped by customer
end aggregate count_, sum_ grouped by customer: 128 ms
result:{customer: C013, count_: 500, sum_score: 12478250.0}
start aggregate count_, sum_ grouped by month of date-time strings
end aggregate count_, sum_ grouped by month of date-time strings: 405 ms
result:{date: 2026-10, count_: 4464, sum_score: 210039012.0}
start getAll with SingleSort (datetime_)
end getAll with SingleSort (datetime_): 8143 ms
result:{status: paid, price: 0.00, score: 0.0, customer: C000, date: 2025-01-01T00:00:00}
query speed test for 100000 records
search FieldEquals: 19 ms
search FieldContains: 23 ms
search FieldMatchesRegex: 56 ms
search FieldEquals (string_): 9 ms
search FieldGreaterThanOrEqual (floatEpsilon12_): 51 ms
search FieldGreaterThanOrEqual (datetime_): 284 ms
getAll limit 100: 2 ms
getAll with MultiSort, limit 100: 446 ms
getAll with SingleSort and startAfter, limit 100: 324 ms
getAll with SingleSort and startAfter (updated item), limit 100: 371 ms
aggregate count_ with join, grouped by a joined field: 255 ms
merge: 307 ms
copyCollection: 115 ms
add with skipDuplicateKeys (all duplicates): 292 ms
UtilCsv.fromItems: 744 ms
addCsv: 497 ms
getKeys: 69 ms
mask: 19 ms
renameField: 23 ms
transaction with 2 updates: 158 ms
getSchema: 136 ms
searchText, limit 100: 390 ms
getAll with resultFields and maxResultBytes: 16 ms
search FieldEquals with warnings: 13 ms
patch (1% of the items): 18 ms
upsert (half of the items exist): 494 ms
DryRunQuery of delete (1% of the items): 207 ms
add query to JSON: 286 ms
add query from JSON: 331 ms
```

`decimal_`、`rational_`、`datetime_` では比較のたびに値を変換するため、これらの型でのソートは数値のソートよりかなり遅くなります。

## 今後の予定について

今後は、アプリからの利用に加えて、AIエージェントやローカルLLMなど、AIからの利用を強化していく予定です。  
使い勝手の向上や周辺ツールの開発も続けます。高速化は可能ですが、優先度は低めです。

## 注意事項

本パッケージは **シングルスレッド前提** で設計されています。  
メモリを共有しない並列処理では、メッセージパッシングなどの追加処理が必要なことに注意してください。

### 値の変換（vType）について

`vType` を指定した場合、値はDart版とPython版で同じ規則で変換されるため、同じクエリは両方で同じ結果になります。

- 数値の文字列は、Dartの `int.parse` / `double.parse` と同じ規則で変換されます。前後の空白は無視され、
  `int_` では `0x` で始まる16進数を受け付けます（`"0x10"` は16）。`"1_000"`、`"inf"`、ASCII以外の数字
  （全角数字など）は変換されません。
- `datetime_` は、正しいISO 8601の日時のみを受け付けます。13月や24時のような値は変換されません。
- 変換できない値は、比較では偽になり、ソートではnullとして扱われます（昇順では末尾）。
- タイムゾーン付きの日時とタイムゾーン無しの日時は、互いに比較されません（変換失敗として扱われます）。
  日時はUTCで保存するか、`naiveUtcOffsetMinutes`（例：UTC+9なら540）でタイムゾーン無しの値の解釈を指定してください。
- `MultiSort` では、`vType` と `naiveUtcOffsetMinutes` は各 `SingleSort` に指定し、上記の規則はそれぞれの `SingleSort` に適用されます。

## サポート

このパッケージは、オープンソースプロジェクトとして私が個人的に開発・保守しています。
バグ報告や機能リクエストについては、GitHub Issues をご利用ください。

**有料サポート、コンサルティング、カスタム開発**
（例：優先サポート、設計アドバイス、実装支援）が必要な場合は、
下記までご連絡ください。

**合同会社シンプルアプリ**  
https://simpleappli.com/index.html

## バージョン管理について

それぞれ、Cの部分が変更されます。  
ただし、バージョン1.0.0未満は以下のルールに関係無くファイル構造が変化する場合があります。

- 変数の追加など、以前のファイルの読み込み時に問題が起こったり、ファイルの構造が変わるような変更
    - C.X.X
- メソッドの追加など
    - X.C.X
- 軽微な変更やバグ修正
    - X.X.C

## ライセンス

このソフトウェアはApache-2.0ライセンスの元配布されます。LICENSEファイルの内容をご覧ください。

Copyright 2025-2026 Masahide Mori

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

## Trademarks

- “Dart” and “Flutter” are trademarks of Google LLC.  
  *This package is not developed or endorsed by Google LLC.*

- “Python” is a trademark of the Python Software Foundation.  
  *This package is not affiliated with the Python Software Foundation.*

- GitHub and the GitHub logo are trademarks of GitHub, Inc.  
  *This package is not affiliated with GitHub, Inc.*