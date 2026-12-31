# delta-trace-db

日本語版の解説です。

## 概要

**DeltaTraceDB は、クラス構造をそのまま保存・検索できる軽量・高速のインメモリ NoSQL データベースです。**  
NoSQLですが、ネストされた子クラスの値についても全文検索が行えます。

さらに、DeltaTraceDB のクエリはクラスであり、  
クエリ自体をシリアライズして保存することで任意の時点のDBを復元できる他、  
**who / when / what / why / from** 等の操作情報を保持可能です。  
これにより、セキュリティ監査や利用状況分析に利用できる「リッチな操作ログ」を作ることができます。

## 特徴
- **クラスをそのまま保存・検索**（モデルクラス＝DB構造）
- 約 10 万件レベルでも高速な検索性能
- クエリ自体がクラスなので操作ログとして保存可能
- DartとPythonで同一結果になる、10進数・有理数の正確な比較とソート  
  （`EnumValueType.decimal_` / `rational_`。[simple_portable_numeric](https://pub.dev/packages/simple_portable_numeric) を使用）。  
  値は数値ではなく文字列（例：`"10.50"`）で保存してください。
- フロントエンド用にはDart 版があります。  
  → https://pub.dev/packages/delta_trace_db
- 全ての変更を保存し、履歴も残すディスク保存版もあります。  
  → https://pypi.org/project/delta-trace-db-disk/
- DB の内容を編集できる GUI ツールもあります。  
  → https://github.com/MasahideMori-SimpleAppli/delta_trace_studio

## 基本操作

詳細な使用方法やクエリの記述などは、オンラインドキュメントをご覧ください。

📘 [オンラインドキュメント](https://masahidemori-simpleappli.github.io/delta_trace_db_docs/)

🤖 [AI コーディングアシスタント向けの Agent Skills](https://masahidemori-simpleappli.github.io/delta_trace_db_docs/ai_prompt.html)  
Python 用のスキル（[skills/delta-trace-db-python](https://github.com/MasahideMori-SimpleAppli/delta_trace_db/tree/main/python/delta_trace_db/.agents/skills/delta-trace-db-python)）はこのパッケージに同梱されています。プロジェクトで次のコマンドを実行すると導入できます。

```bash
uvx library-skills --claude --skill delta-trace-db-python
```

`--claude` は Claude Code 用です。ほかのアシスタントでは外せます。  
API を毎回説明しなくても、AI コーディングアシスタントが DeltaTraceDB のコードを正しく書けるようになります。

## AIからの使いやすさ

DeltaTraceDB は、AIエージェントやローカルLLMが、専用のコードを介さずに直接使えるデータベースを目指しています。  
クエリはただの JSON なので、AIが書いたクエリを `execute_query_object` でそのまま実行できます。

- **直せるエラー**: JSON のクエリに間違いや不足があると、`QueryFormatError` が、その場所と代わりに使える値を示します。  
  例: `Query.type: "serch" cannot be used. Did you mean "search"?`  
  このメッセージをAIに返せば、AIが自分でクエリを直せます。
- **短いクエリ**: `vType` など、既定値と同じ項目は省略できます。
- **データの下調べ**: `getSchema` のクエリで、項目の名前、型、値の例を調べられます。  
  値の例には個人情報が含まれることがあります。`getSchema` の権限だけを渡せば、例は返りません。
- **間違いの警告**: `"withWarnings": true` を付けると、間違いと思われる所を知らせます。  
  例: `The field "nmae" does not exist. Did you mean "name"?`
- **小さい結果**: `resultFields` で必要な項目だけを返し、`maxResultBytes` で結果の大きさに上限を付けられます。  
  `QueryResult.to_short_dict` は、意味のある部分だけを返します。
- **変更前の確認**: `DryRunQuery` を使うと、データベースを変えずに、クエリで何が変わるかを確かめられます。
- **小さな変更**: `patch` は、ネストした項目、数の加算、リストへの追加など、要素の一部だけを変更します。  
  `upsert` は、同じキーの要素があれば上書きし、なければ追加します。
- **言葉での検索**: `searchText` は、「取り消し」と「取消」のように書き方が少し違っていても、近い順に見つけます。  
  `undo|キャンセル` のように、同じ意味の言葉を `|` でまとめて探せます。
- **ローカルLLM向け**: `getSchema` の結果から、`UtilLlm.query_schema` でクエリの JSON Schema を作れます。  
  LLMの出力をこのスキーマの形に制限すれば、存在しない項目名がクエリに使われるのを防げます。`UtilLlm.schema_text` は、プロンプト用の短い文章を作ります。

```json
{"className": "Query", "type": "search", "target": "users",
 "queryNode": {"type": "equals_", "field": "name", "value": "Taro"}}
```

サーバーで使う場合は、必ず `collection_permissions` を指定して、AIができる操作を制限してください。

## クイックスタート

サーバーサイドコードの簡単な例を以下に示します。  
[サーバーサイドの例](https://github.com/MasahideMori-SimpleAppli/delta_trace_db_py_server_example)

また、簡単なサンプルは次の通りです。

```python
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Any
from file_state_manager import CloneableFile
from delta_trace_db import DeltaTraceDatabase, QueryBuilder


@dataclass
class User(CloneableFile):
    id: int
    name: str
    age: int
    created_at: datetime
    updated_at: datetime
    nested_obj: dict

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "User":
        return User(
            id=src["id"],
            name=src["name"],
            age=src["age"],
            created_at=datetime.fromisoformat(src["createdAt"]).astimezone(timezone.utc),
            updated_at=datetime.fromisoformat(src["updatedAt"]).astimezone(timezone.utc),
            nested_obj=dict(src["nestedObj"]),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "createdAt": self.created_at.astimezone(timezone.utc).isoformat(),
            "updatedAt": self.updated_at.astimezone(timezone.utc).isoformat(),
            "nestedObj": dict(self.nested_obj),
        }

    def clone(self) -> "User":
        return User.from_dict(self.to_dict())


def main():
    db = DeltaTraceDatabase()
    now = datetime.now(timezone.utc)

    users = [
        User(
            id=-1,
            name="Taro",
            age=30,
            created_at=now,
            updated_at=now,
            nested_obj={"a": "a"},
        ),
        User(
            id=-1,
            name="Jiro",
            age=25,
            created_at=now,
            updated_at=now,
            nested_obj={"a": "b"},
        ),
    ]

    # If you want the return value to be reflected immediately on the front end,
    # set return_data = True to get data that properly reflects the serial key.
    query = (
        QueryBuilder.add(
            target="users",
            add_data=users,
            serial_key="id",
            return_data=True,
        )
        .build()
    )

    # In the Python version, no type specification is required (duck typing)
    r = db.execute_query(query)

    # If you want to check the return value, you can easily do so by using toDict, which serializes it.
    print(r.to_dict())

    # You can easily convert from the Result object back to the original class.
    # The value of r.result is deserialized using the function specified by convert.
    results = r.convert(User.from_dict)


if __name__ == "__main__":
    main()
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
tests/test_speed.py
tests/test_speed_queries.py
```

また、以下は Ryzen 5 3500 の PC（Python 3.14.4）で実施した実際の結果です。
```text
speed test for 100000 records
start add
end add: 245 ms
start getAll (with object convert)
end getAll: 437 ms
returnsLength: 100000
start save (with json string convert)
end save: 440 ms
start load (with json string convert)
end load: 623 ms
start search (with object convert)
end search: 606 ms
returnsLength: 100000
start search paging, half limit pre search (with object convert)
end search paging: 444 ms
returnsLength: 50000
start search paging by obj (with object convert)
end search paging by obj: 534 ms
returnsLength: 50000
start search paging by offset (with object convert)
end search paging by offset: 398 ms
returnsLength: 50000
start searchOne, the last index object search (with object convert)
end searchOne: 43 ms
returnsLength: 1
start update at half index and last index object
end update: 95 ms
start updateOne of half index object
end updateOne: 19 ms
start conformToTemplate
end conformToTemplate: 72 ms
start delete half object (with object convert)
end delete: 368 ms
returnsLength: 50000
start deleteOne for last object (with object convert)
end deleteOne: 25 ms
returnsLength: 1
start add with serialKey
end add with serialKey: 87 ms
addedCount:100000
aggregate speed test for 100000 records
start aggregate count_ with condition
end aggregate count_ with condition: 45 ms
result:{'count_': 50000}
start aggregate sum_, min_, max_, mean_ (floatStrict_, number values)
end aggregate sum_, min_, max_, mean_ (floatStrict_, number values): 180 ms
result:{'sum_score': 2499975000.0, 'min_score': 0.0, 'max_score': 49999.5, 'mean_score': 24999.75}
start aggregate sum_, min_, max_, mean_ (decimal_, string values)
end aggregate sum_, min_, max_, mean_ (decimal_, string values): 923 ms
result:{'sum_price': '49999500.00', 'min_price': '0.00', 'max_price': '999.99', 'mean_price': '500.00'}
start aggregate sum_, min_, max_, mean_ (rational_, string values)
end aggregate sum_, min_, max_, mean_ (rational_, string values): 1370 ms
result:{'sum_price': '49999500', 'min_price': '0', 'max_price': '99999/100', 'mean_price': '99999/200'}
start getAll with SingleSort (decimal_, reversed)
end getAll with SingleSort (decimal_, reversed): 7143 ms
result:{'status': 'cancel', 'price': '999.99', 'score': 49999.5, 'customer': 'C199', 'date': '2026-11-26T10:30:00'}
start aggregate count_, sum_ grouped by customer
end aggregate count_, sum_ grouped by customer: 318 ms
result:{'customer': 'C121', 'count_': 500, 'sum_score': 12505250.0}
start aggregate count_, sum_ grouped by month of date-time strings
end aggregate count_, sum_ grouped by month of date-time strings: 569 ms
result:{'date': '2026-06', 'count_': 4320, 'sum_score': 165161160.0}
start getAll with SingleSort (datetime_)
end getAll with SingleSort (datetime_): 5782 ms
result:{'status': 'paid', 'price': '0.00', 'score': 0.0, 'customer': 'C000', 'date': '2025-01-01T00:00:00'}
query speed test for 100000 records
search FieldEquals: 39 ms
search FieldContains: 51 ms
search FieldMatchesRegex: 91 ms
search FieldEquals (string_): 92 ms
search FieldGreaterThanOrEqual (floatEpsilon12_): 81 ms
search FieldGreaterThanOrEqual (datetime_): 307 ms
getAll limit 100: 0 ms
getAll with MultiSort, limit 100: 4223 ms
getAll with SingleSort and startAfter, limit 100: 2381 ms
getAll with SingleSort and startAfter (updated item), limit 100: 2557 ms
aggregate count_ with join, grouped by a joined field: 530 ms
merge: 646 ms
copyCollection: 220 ms
add with skipDuplicateKeys (all duplicates): 462 ms
UtilCsv.from_items: 542 ms
addCsv: 822 ms
getKeys: 120 ms
mask: 54 ms
renameField: 14 ms
transaction with 2 updates: 377 ms
getSchema: 220 ms
searchText, limit 100: 267 ms
getAll with resultFields and maxResultBytes: 3 ms
search FieldEquals with warnings: 36 ms
patch (1% of the items): 40 ms
upsert (half of the items exist): 708 ms
DryRunQuery of delete (1% of the items): 210 ms
add query to JSON: 445 ms
add query from JSON: 221 ms
```

`decimal_`、`rational_`、`datetime_` では比較のたびに値を変換するため、これらの型でのソートは数値のソートよりかなり遅くなります。

## 今後の予定について

今後は、アプリからの利用に加えて、AIエージェントやローカルLLMなど、AIからの利用を強化していく予定です。  
使い勝手の向上や周辺ツールの開発も続けます。高速化は可能ですが、優先度は低めです。

## 注意事項

1 つのデータベースを複数のスレッドで共有できます。クエリとトランザクションはロックで保護され、1 つずつ順番に実行されます。
そのため、スレッドを増やしても速くはなりません。  
他のスレッドがデータベースを使っている間は、`db.collection("users").raw` などで中身を直接操作しないでください。  
プロセス間ではメモリが共有されないため、プロセスごとに別々のデータベースになります。
プロセス間でデータを共有するには、メッセージパッシングなどの追加処理が必要です。

### 値の変換（vType）について

`vType` を指定した場合、値はDart版とPython版で同じ規則で変換されるため、同じクエリは両方で同じ結果になります。

- 数値の文字列は、Dartの `int.parse` / `double.parse` と同じ規則で変換されます。前後の空白は無視され、
  `int_` では `0x` で始まる16進数を受け付けます（`"0x10"` は16）。`"1_000"`、`"inf"`、ASCII以外の数字
  （全角数字など）は変換されません。
- `datetime_` は、正しいISO 8601の日時のみを受け付けます。13月や24時のような値は変換されません。
- 変換できない値は、比較では偽になり、ソートではnullとして扱われます（昇順では末尾）。
- タイムゾーン付きの日時とタイムゾーン無しの日時は、互いに比較されません（変換失敗として扱われます）。
  日時はUTCで保存するか、`naive_utc_offset_minutes`（例：UTC+9なら540）でタイムゾーン無しの値の解釈を指定してください。
- `MultiSort` では、`v_type` と `naive_utc_offset_minutes` は各 `SingleSort` に指定し、上記の規則はそれぞれの `SingleSort` に適用されます。

## サポート

このパッケージは、オープンソースプロジェクトとして私が個人的に開発・保守しています。
バグ報告や機能リクエストについては、GitHub Issues をご利用ください。

**有料サポート、コンサルティング、カスタム開発**
（例：優先サポート、設計アドバイス、実装支援）が必要な場合は、
下記までご連絡ください。

**合同会社シンプルアプリ**  
https://simpleappli.com/index.html

## バージョン管理について

The C part will be changed at the time of version upgrade.  
However, versions less than 1.0.0 may change the file structure regardless of the following rules.

- Changes such as adding variables, structure change that cause problems when reading previous
  files.
    - C.X.X
- Adding methods, etc.
    - X.C.X
- Minor changes and bug fixes.
    - X.X.C

## ライセンス

This software is released under the Apache-2.0 License, see LICENSE file.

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

## 商標など

- “Dart” and “Flutter” are trademarks of Google LLC.  
  *This package is not developed or endorsed by Google LLC.*

- “Python” is a trademark of the Python Software Foundation.  
  *This package is not affiliated with the Python Software Foundation.*

- GitHub and the GitHub logo are trademarks of GitHub, Inc.  
  *This package is not affiliated with GitHub, Inc.*
