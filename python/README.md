# delta-trace-db

(en)Japanese ver
is [here](https://github.com/MasahideMori-SimpleAppli/delta_trace_db/blob/main/python/README_JA.md).  
(ja)
この解説の日本語版は[ここ](https://github.com/MasahideMori-SimpleAppli/delta_trace_db/blob/main/python/README_JA.md)
にあります。

## Overview

**DeltaTraceDB is a lightweight and high-performance in-memory NoSQL database 
that stores and searches class structures as-is.**  
Although it is NoSQL, it also supports full-text search across nested child objects.

Queries in DeltaTraceDB are also represented as classes.  
By serializing and storing these query objects, you can not only restore the database to any past state,  
but also keep operation metadata such as **who / when / what / why / from**.  
This allows you to build rich and highly detailed operation logs suitable for security audits and usage analysis.

## Features

- **Store and search classes directly** (your model classes define the DB structure)
- High-speed search performance even with ~100,000 records
- Queries are classes, making it easy to preserve operation logs
- Exact decimal / rational comparison and sorting with identical results in Dart and Python  
  (`EnumValueType.decimal_` / `rational_`, using [simple_portable_numeric](https://pub.dev/packages/simple_portable_numeric)).  
  Store such values as strings (e.g. `"10.50"`), not as numbers.
- There is a Dart version for the front end.  
  → https://pub.dev/packages/delta_trace_db
- A disk-based version, which saves every change and keeps the history, is also available.  
  → https://pypi.org/project/delta-trace-db-disk/
- GUI editor for DB content is under available.   
  → https://github.com/MasahideMori-SimpleAppli/delta_trace_studio

## Basic Operations

For detailed usage, including how to write queries, see the documentation:

📘 [Online Documentation](https://masahidemori-simpleappli.github.io/delta_trace_db_docs/)

🤖 [Agent Skills for AI coding assistants](https://masahidemori-simpleappli.github.io/delta_trace_db_docs/ai_prompt.html)  
The skill for Python ([skills/delta-trace-db-python](https://github.com/MasahideMori-SimpleAppli/delta_trace_db/tree/main/python/delta_trace_db/.agents/skills/delta-trace-db-python)) is included in this package. Run this in your project to install it:

```bash
uvx library-skills --claude --skill delta-trace-db-python
```

`--claude` is for Claude Code. You can omit it for other assistants.  
With it, AI coding assistants can write DeltaTraceDB code correctly without you explaining the API each time.

## Designed for use by AI

DeltaTraceDB aims to be a database that AI agents and local LLMs can use directly, not only through code written for them.
Queries are plain JSON, so an AI can write a query, and `execute_query_object` executes it as it is.

- **Errors that can be fixed**: if a query in JSON has a wrong or missing value, `QueryFormatError` says where it is and
  what can be used instead, e.g. `Query.type: "serch" cannot be used. Did you mean "search"?`.
  Return the message to the AI, and it can correct the query by itself.
- **Short queries**: values that are the same as the defaults, such as `vType`, can be omitted.
- **Looking at the data first**: a `getSchema` query returns the names, types and example values of the fields. The examples
  can contain personal information; they are left out if only the `getSchema` permission is given.
- **Warnings**: with `"withWarnings": true`, probable mistakes are returned, e.g.
  `The field "nmae" does not exist. Did you mean "name"?`.
- **Small results**: `resultFields` returns only the fields you need, and `maxResultBytes` limits the size of the result.
  `QueryResult.to_short_dict` leaves out the parts that have no meaning.
- **Checking before the change**: `DryRunQuery` returns what a query would change, without changing the database.
- **Small changes**: `patch` changes only parts of the items, such as a nested field, a number or the end of a list, and
  `upsert` overwrites the items that have the same keys and adds the others.
- **Search by words**: `searchText` returns the closest items first, even if the way of writing is a little different
  (e.g. 取り消し and 取消). Words with the same meaning can be joined with `|`, such as `undo|cancel`.
- **For local LLMs**: from the result of `getSchema`, `UtilLlm.query_schema` makes a JSON Schema of the queries. An LLM that can
  limit its output to it cannot write field names that do not exist. `UtilLlm.schema_text` makes a short text for a prompt.

```json
{"className": "Query", "type": "search", "target": "users",
 "queryNode": {"type": "equals_", "field": "name", "value": "Taro"}}
```

On a server, always specify `collection_permissions` to limit what the AI can do.

## Quickstart

Here's a simple example of server-side code:  
[ServerSide Example](https://github.com/MasahideMori-SimpleAppli/delta_trace_db_py_server_example)  

And here's a simple example:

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

## DB structure

In DeltaTraceDB, each collection corresponds to a **list of class instances**.  
Since the data structure directly mirrors your class definitions,  
it becomes easy to keep consistency between the frontend and backend while  
focusing solely on retrieving the class objects you need.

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

## Performance

DeltaTraceDB is fast due to its in-memory design.
Although it has no dedicated optimization mechanisms at the moment,
its performance is roughly equivalent to a simple for loop over the data.
Around 100,000 records can typically be handled without issues.

You can run performance tests using:
```text
tests/test_speed.py
tests/test_speed_queries.py
```

Below is an example result from a Ryzen 5 3500 machine (Python 3.14.4):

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

With `decimal_`, `rational_` and `datetime_`, values are converted at each comparison, so sorting by these types is much slower than sorting numbers.

## Future plans

DeltaTraceDB will continue to be improved for use from apps, and support for use by AI, such as AI agents and local LLMs,
will be strengthened.  
Usability and surrounding tools will also be improved. Although further optimization is possible, it has lower priority.

## Notes

One database can be shared by multiple threads. Queries and transactions are protected by a lock and run one at a time,
so using more threads does not make them faster.  
Do not access the contents directly (e.g. `db.collection("users").raw`) while other threads use the database.  
Processes do not share memory, so each process has its own database. To share data between processes,
additional mechanisms such as message passing are required.

### Value conversion (vType)

When `vType` is specified, values are converted with the same rules in the Dart and Python versions,
so the same query gives the same result in both.

- Numeric strings follow Dart's `int.parse` / `double.parse`: surrounding whitespace is ignored,
  `int_` accepts `0x` hexadecimal numbers (`"0x10"` is 16), and `"1_000"`, `"inf"` and non-ASCII digits
  (e.g. full-width digits) are not converted.
- `datetime_` accepts only valid ISO 8601 date-times. Values such as month 13 or hour 24 are not converted.
- A value that cannot be converted makes a comparison false, and is sorted as null (to the end in ascending order).
- Timezone-aware and naive date-times are not compared with each other (treated as a conversion failure).
  Store date-times in UTC, or use `naive_utc_offset_minutes` (e.g. 540 for UTC+9) to interpret naive values.
- In a `MultiSort`, `v_type` and `naive_utc_offset_minutes` are set on each `SingleSort`, and the rules above apply to each of them.

## Support

This package is developed and maintained by me personally as an open-source project.  
For bug reports and feature requests, please use GitHub Issues.

If you need **paid support, consulting, or custom development**  
(e.g. priority support, design advice, or implementation help),
please contact my company:

**SimpleAppli Inc.**  
https://simpleappli.com/en/index_en.html

## About version control

The C part will be changed at the time of version upgrade.  
However, versions less than 1.0.0 may change the file structure regardless of the following rules.

- Changes such as adding variables, structure change that cause problems when reading previous
  files.
    - C.X.X
- Adding methods, etc.
    - X.C.X
- Minor changes and bug fixes.
    - X.X.C

## License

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

## Trademarks

- “Dart” and “Flutter” are trademarks of Google LLC.  
  *This package is not developed or endorsed by Google LLC.*

- “Python” is a trademark of the Python Software Foundation.  
  *This package is not affiliated with the Python Software Foundation.*

- GitHub and the GitHub logo are trademarks of GitHub, Inc.  
  *This package is not affiliated with GitHub, Inc.*
