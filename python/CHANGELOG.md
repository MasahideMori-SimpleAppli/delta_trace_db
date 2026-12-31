## 0.12.0 (2026-12-31)

* The repository was merged into that of the Dart version. This package is now in `python/` of
  https://github.com/MasahideMori-SimpleAppli/delta_trace_db .
* Fixed a bug where a `delete` or `update` query in JSON changed all items if `conditions` of `and_` was `{}` or `""`.
  It now raises `QueryFormatError`.
* **Breaking change**: Values of a wrong kind in a query in JSON are now refused with `QueryFormatError`, the same as in the Dart version.
  - `returnData`, `mustAffectAtLeastOne`, `resetSerial` and `addMissingFields` must be `true` or `false`. Previously, `"false"` was
    treated as true.
  - Empty values of a wrong kind (e.g. `"queryNode": ""`), and wrong values in parameters that the query type does not use, are also refused.
  - A wrong `limit`, `offset`, `startAfter`, `endBefore`, `csvText`, `serialKey`, `maskFields` or `copyTo` now raises the exception
    instead of returning a failed result.
  - The same applies to `from_dict` of `Cause`, `Actor`, `Permission`, `TemporalTrace` and `TimestampNode`. For example, `id` of `Actor` must be a string,
    and `confidenceScore` of `Cause` is required.
  - Queries made with the query builders are not affected.
* A `conformToTemplate` query without `template` now always fails, even if the collection has no items.
* Updated the Agent Skill on the order of strings, because the Dart version now uses the same order as this package.
* **Breaking change**: Conditions (`and_`, `or_`, `not_`) nested more than 100 levels in a query in JSON are now refused with `QueryFormatError`,
  and values nested more than 100 levels with `ValueError`. Previously, very deep input could cause `RecursionError`.
* **Breaking change**: An `aggregate` query that contains `FieldMatchesRegex` is now not permitted if `deny_regex` is true for a joined collection.
  Previously, only that of the target collection was checked.
* **Breaking change**: `popped.N[]` without a path in `dslTmp` of a `merge` query now fails.
* **Breaking change**: Data with a dict key that is not a string (e.g. `{1: "a"}`) is now refused, because JSON cannot represent it.
* `DryRunQuery` now raises `ValueError` for anything other than `Query` and `TransactionQuery`.
* `Collection.from_dict` now raises `ValueError` if `data` or `serialNum` is of a wrong kind.
* Fixed a bug where `patch` could store data nested too deeply, after which the DB could not be saved.
* Fixed a bug where a collection stopped notifying its listeners if a transaction failed while it was being prepared.
* Fixed `groupBy` and `joins` of `aggregate` queries: maps with the same content are now treated as equal regardless of the order of the keys.
* Fixed `groupBy` with `unit` near the years 1 and 9999. It now fails with a clear message only if the resulting date is out of that range.
* Fixed `FieldIn` and `FieldNotIn` matching wrong items if `values` was an iterator that can be read only once, such as a generator.
* `withWarnings` now also reports unknown column names in `csvText` of `addCsv`.
* The schema now collects up to 5 examples of a field even if a value is longer than 40 characters.
* Improved the documentation on the order of strings, permissions and nesting limits.

## 0.11.4 (2026-12-30)

* The Agent Skill for AI coding assistants is now included in this package.
* Improved the README and the skills on the disk-based version (delta_trace_db_disk).

## 0.11.3 (2026-12-29)

* `searchText` now fails if `text` is longer than 1000 characters, because long texts take a long time with a lot of data.
* Added `deny_regex` to `Permission`. If true, queries that contain `FieldMatchesRegex` are not permitted on the collection.
  The default is false. Earlier versions ignore it, so update the server before using it.
* `max_result_bytes` now counts unpaired surrogates in strings as the Dart version writes them.
* Improved the documentation on `searchText` and `FieldMatchesRegex`.

## 0.11.2 (2026-12-29)

* Fixed a bug where `searchText` took a very long time (proportional to the square of the length) if the text had a long run of kanji.
* `max_result_bytes` now counts floats as the Dart version writes them. Previously, the two versions could return
  different numbers of items if the items had very large or very small floats (e.g. `1e16`).
* Improved the documentation on `maxResultBytes`.

## 0.11.1 (2026-12-28)

* Fixed a bug where a query in JSON with `withWarnings` could throw an exception after the DB was changed, if `maskFields`
  had a value of a wrong kind (e.g. `1`).

## 0.11.0 (2026-12-28)

* If a query in JSON has a wrong or missing value, the new `QueryFormatError` now says where it is and what can be used instead,
  e.g. `Query.type: "serch" cannot be used. Did you mean "search"?`. `UtilQuery.convert_from_json` also raises it.
  It is both a `ValueError` and a `KeyError`, so existing code that catches either of them still works.
  If a parameter required by the query type is missing, the error message of the failed result now names it.
* If a value in a query in JSON is of a wrong kind (e.g. a string in `limit`), the error now says which one, e.g.
  `Query.limit: must be an integer.`. `UtilQuery.convert_from_json` now also keeps the reason of other errors; previously, it was
  always `Unsupported object`. The type of the exception is the same.
* Queries in JSON can now be shorter: `vType` can be omitted if it is the same as the default.
* Added the `getSchema` query. It returns the names, types and example values of the fields of a collection, or of all
  collections. The examples are returned only with the `search` or `searchOne` permission.
* Added `DryRunQuery`. It returns what a query would change, without changing the database.
  `UtilQuery.convert_from_json` also accepts it.
* Added `with_warnings` to `Query`. If true, probable mistakes, such as a field name that does not exist or a value of a different
  type, are returned in `QueryResult.warnings`. The query is still executed.
* Added `result_fields` and `max_result_bytes` to `Query`, to return only the specified fields and to limit the size of the result.
  If items were left out because of the limit, `QueryResult.is_truncated` is true, and `next_offset` is set if the rest can be
  obtained with `offset`.
* Added `QueryResult.to_short_dict`, which leaves out the parts that have no meaning, e.g. to show the result to an AI.
* Added the `patch` and `patchOne` queries. They change only parts of the items with `FieldUpdate`: writing or removing a
  field (also a nested one), adding to a number, and adding to or removing from a list.
* Added the `upsert` query. It overwrites the items whose values of the `match_keys` are equal, and adds the others.
* Added the `searchText` query. It searches by words, and returns the closest items first. The scores are in
  `QueryResult.scores`.
* These types need their own permissions. For example, `patch` is not allowed with the `update` permission, because it can
  also remove fields.
* Added `UtilLlm` for local LLMs. From the result of `getSchema`, `query_schema` makes a JSON Schema of the queries (`search`,
  `aggregate`, `update` and `delete`), and `schema_text` makes a short text for a prompt.
* Earlier versions ignore the new parameters of `Query`, reject the new query types and `DryRunQuery`, and cannot load
  permissions that contain the new types. If you use them, update both the server and the apps.
* Sorting: a query in JSON with a wrong `vType` in `SingleSort` now fails, the same as in the Dart version. Previously, it was
  silently sorted with `auto_`.
* `skip_duplicate_keys`: an item whose key is `NaN` (or a list or dict that contains it) is no longer skipped as a
  duplicate, because `NaN` is not equal to any value. The Dart version is not affected.
* Fixed loading a saved database that contains `NaN` or an infinite value at the maximum nesting depth (99 levels).
  Previously, the data could be saved, but loading the whole database failed.
* Fixed a `Collection` obtained with `db.collection()` becoming outdated after a failed transaction. The database itself was
  restored correctly, but the `Collection` kept the canceled changes and did not get later ones.
  Rolling back a transaction is also faster now.
* `NaN` and infinite values in `dsl_tmp` of `MergeQueryParams` and in `confidence_score` of `Cause` are now also converted to
  valid JSON. Earlier versions cannot restore such values, so if you use them, update both the server and the apps.
* Improved the description of `start_after` and `end_before` of `Query`: add a field without duplicates, such as an ID, to the end of
  `sort_obj`. Otherwise, items with the same sort values can be skipped if the specified item was updated or deleted.
* Added a section about the use by AI to the README.
* Added documentation pages and skills for the new queries, `DryRunQuery` and the use by AI.

## 0.10.1 (2026-12-28)

* `UtilCsv.from_items`: `NaN` and `Infinity` in a dict or list are now written in the same form as in the saved database,
  e.g. `{"$float":"NaN"}`. Previously, one such value made the whole conversion fail.

## 0.10.0 (2026-12-28)

Conditions that use `datetime_` with a string as the compare value can now match items that they did not match before,
so check such conditions before updating, especially those of `update` and `delete` queries.

* `datetime_`: the compare value can now be an ISO 8601 string. Previously, a string never matched, but the same query
  matched after it was restored from JSON (e.g. on the server). An invalid value now never matches in both cases;
  previously, restoring such a query from JSON raised an error.
* `NaN`, `Infinity` and `-Infinity` can now be saved in valid JSON. `to_dict` of the database, queries and results converts
  them to a dict such as `{"$float": "NaN"}`, and `from_dict` converts it back to a float. Previously, `json.dumps` wrote
  them in a form that Dart and JavaScript cannot read. Data saved in that form can still be loaded, and other data is
  saved in the same format as before.
  Earlier versions read these values as dicts, so if you use them, update both the server and the apps.
* `floatEpsilon12_`: an infinite value is now equal to itself in conditions and sorting, the same as with `floatStrict_`.
  `FieldNotEquals` is now true for `NaN`.
* `string_`, `stringIgnoreCase_`, `FieldStartsWith`, `FieldEndsWith` and `FieldMatchesRegex`: floats, lists and dicts are
  now converted to the same strings as in the Dart version, e.g. `"NaN"` instead of `"nan"`, `"10000000000000000.0"` instead
  of `"1e+16"`, and `"[a, null]"` instead of `"['a', None]"`. Ordinary floats such as `1.5` are not affected.
* Fixed sorting with `auto_` returning a wrong order if the field contained `NaN`. `NaN` is now placed after `Infinity`,
  the same as the Dart version.
* Fixed listeners that add or remove a listener: the query returned a failed result although the data had been changed,
  and the remaining listeners were not called. A listener removed during a notification is no longer called.
* Fixed transactions executed in a listener: the notifications of the other collections changed by the outer transaction were lost.
* Fixed `remove_listener` creating an empty collection if the collection did not exist. Also, a collection removed in a
  listener during the notifications of a transaction is no longer recreated.
* Fixed `renameField` and `conformToTemplate` notifying the listeners if the collection was empty.
* Fixed `end_before` with `limit=0` returning all items of the range. A negative `limit` now fails, the same as the Dart version.
* `getAll` with `limit` is now much faster on large collections, because only the returned items are copied.
* `startAfter` and `endBefore`: if the specified item was updated or deleted, the position is now determined by its values
  of the `sortObj` fields. Without `sortObj`, the query now fails. Previously, the parameter was ignored and the first or
  last page was returned, so the same items could be read again and again. This also happened if the item contained `NaN`.
* `merge`: an expression with several references such as `[base.a, 0.b]` now fails as documented, instead of saving `[None]`.
  As a result, fields whose names contain a comma can no longer be referenced.
* `merge`: `0` and `popped.0[a]` are now `None` as documented if no source item matches. Previously, they were an empty dict.
* `merge`: `True` and `1` no longer match as relation keys, the same as in conditions and in the Dart version.
* `merge`: `int()`, `float()` and source numbers now accept the same forms as the Dart version. For example, `int(0x10)` is 16,
  and `int(1_0)`, `float(inf)` and `-1.a` fail.
* `merge` is now much faster on large collections.
* Loading a database and restoring queries from JSON are slower than before, because of the conversion of `NaN` and infinite
  values (e.g. about 0.62 seconds instead of 0.45 for a database of 100,000 items).
* `aggregate`: `scale` of `mean_` must now be 1000 or less, because a huge value could block a server for a long time.
* Added the saving of `NaN` and infinite values to the documentation site and the Agent Skills.
* Added speed tests of more queries, and updated the results in the README.
* Corrected the documentation of threads: one database can be shared by multiple threads (since version 0.0.30).
* Improved the documentation of permissions: the permissions of queries such as `update` and `delete` also allow reading.
  Also added a warning about `FieldMatchesRegex` in queries from untrusted users.
* Improved the documentation of conditions: patterns of `FieldMatchesRegex` that give different results in Dart and Python.
* Corrected the documentation of `renameField`, `conformToTemplate`, `endBefore` and sorting with `int_` / `boolean_`, which
  differed from the actual behavior.
* Improved the documentation of CSV import: columns whose names contain a dot must be renamed before use in conditions.

## 0.9.0 (2026-12-27)

The results of some conditions have changed so that the Dart and Python versions give the same results. The items that an
`update` or `delete` query applies to can change too, so check your conditions before updating.

* Added `skip_duplicate_keys` to `QueryBuilder.add` and `QueryBuilder.add_csv`. Items whose values of these keys are equal to those of an
  existing item are not added. If permissions are used, the search or searchOne permission is also required.
  `Query` was updated to version 11. Earlier versions ignore this argument and add the duplicates, so update the server first.
* `add` and `addCsv` no longer notify the listeners if no items were added.
* `auto_`, `FieldContains`, `FieldIn`, `FieldNotIn`, `start_after` and `end_before`: a bool is no longer equal to a
  number (`True` and `1` are different), also inside lists and dicts.
* `auto_`: a bool or a list is no longer greater or less than anything.
* `string_`, `stringIgnoreCase_`, `FieldStartsWith`, `FieldEndsWith` and `FieldMatchesRegex`: a bool is now converted to
  `"true"` / `"false"` instead of `"True"` / `"False"`. With `string_` and `stringIgnoreCase_`, None is converted to `"null"`.
* `deleteOne` no longer returns the deleted item if `return_data` is False.
* Fixed `update` and `delete` with `return_data` and `sort_obj`: if the values could not be sorted (e.g. a mix of ints
  and floats with `auto_`), the query failed but the data had already been changed or deleted.
* Fixed `add`, `addCsv`, `clearAdd` and `clearAddCsv` leaving an empty new collection when they failed.
* Fixed `clear`, `clearAdd` and `clearAddCsv` with `reset_serial` resetting the serial number when they failed because 0 items
  were affected. Set `must_affect_at_least_one` to False to reset the serial number of an empty collection.
* Added these changes to the documentation site and the Agent Skills.
* Improved the documentation on skipping duplicates when adding CSV data.

## 0.8.1 (2026-12-26)

* `Query` and `MergeQueryParams` now raise a ValueError if a value has the wrong type, e.g. if `add_data` is not a list of
  dicts. Previously, such values in a query received as JSON could be written to the database, and later searches or
  exports could fail. If you run a server that receives queries from outside, updating is recommended.
* Fixed `clearAdd` without `add_data` and `conformToTemplate` with an invalid template: they failed, but the existing data had
  already been deleted.
* `renameField` without `rename_before` or `rename_after` now fails without changing anything.

## 0.8.0 (2026-12-26)

* Added the `copyCollection` query type (`QueryBuilder.copy_collection`), which copies a collection under a new name
  (`copy_to`), including its serial number. It fails if the new name is already used, and cannot be used in a transaction.
  It requires the search or searchOne permission on the target and the copyCollection permission on the new collection.
* Added the `mask` query type (`QueryBuilder.mask`), which overwrites the specified fields (`mask_fields`) of all
  items with one value, e.g. to hide personal information. By default, the fields are also added to the items that do
  not have them, so that the absence of a value is hidden too (`add_missing_fields`).
* Added the `getKeys` query type (`QueryBuilder.get_keys`), which returns the names of all fields used in a
  collection, including nested fields (e.g. `address.city`).
* `Query`: added `copy_to`, `mask_fields`, `mask_value` and `add_missing_fields`, and updated the version to 10.
  Queries made with earlier versions can still be read.
  Queries that use the new types cannot be read by earlier versions, so update the server first.
* Fixed the `merge` query leaving an empty output collection when it failed because the base collection was empty.
* Fixed `update`, `updateOne`, `conformToTemplate` and `merge` (with `serial_base`): a value close to the nesting limit (100 levels)
  could be written although the database could not be saved afterwards. Such a value is now rejected without changing anything.
* Added the documentation of the new queries to the documentation site and the Agent Skills.

## 0.7.0 (2026-12-01)

* Added `UtilCsv.from_items`, which converts items to CSV text (the reverse of `UtilCsv.to_items`).
  Nested maps and lists are written as JSON, and doubles are written without exponent,
  so the output is the same in the Dart and Python versions.
* `UtilCsv.to_items`: a line of only `""` at the end of the CSV is now read as an item with an empty value
  (it was ignored as an empty line).
* Added links to the Agent Skills for AI coding assistants to the README.

## 0.6.0 (2026-12-01)

* Only `add`, `addCsv`, `clearAdd` and `clearAddCsv` queries create a missing collection.
  Other queries (e.g. `search`, `count`, `delete`, `clear` and `merge`) no longer create an empty
  collection, and return the same result as for an empty collection.
  Calling `collection()` directly or adding a listener with `add_listener` still creates a missing collection.
* `datetime_`: a time with hour 24 (e.g. `2025-01-01T24:00:00Z`) is now a conversion failure on Python 3.14
  and later as well, in the same way as the Dart version. Python 3.14 itself accepts it as 00:00 of the next day.
* Improved the documentation on date-time comparisons.

## 0.5.0 (2026-11-20)

* Updated `simple_portable_numeric` to 0.1.0.
  The rounding mode `up` (away from zero) can be used in `aggregate` queries,
  and the new methods such as `PortableDecimal.parse_lenient`, `pow`, `to_int` and `PortableRational.to_decimal_exact` are available.
* `clearAdd` and `clearAddCsv`: `updateCount` is now the number of cleared items plus the number of
  added items (it was the number of cleared items only). Previously, these queries failed with
  `mustAffectAtLeastOne` (the default) when the collection was empty, even though the items were added.
  A query that adds no items to an empty collection still fails.
* `aggregate` query: grouping by date-time (`AggregateGroupKey.unit`) is faster.
* `aggregate` query: aggregations with `field` are as fast as in 0.3.0 again. Since 0.4.0, they were
  calculated in the same way as `fields` (products of fields), which was slower.

## 0.4.0 (2026-11-17)

* Added the `addCsv` and `clearAddCsv` query types. They take CSV text (`csvText`) and add its rows
  to the collection as items of `{column name: cell text}` (all values are strings). `clearAddCsv`
  clears the collection first, in the same way as `clearAdd`.
  If the CSV is invalid, the query fails without changing anything, and `errorMessage` shows the kind
  of error and the line number (e.g. `CsvFormatError(columnCount, line 3)`).
* Added `QueryBuilder.add_csv` and `QueryBuilder.clear_add_csv` to the query builder.
* Added `UtilCsv`, `CsvFormatError` and `EnumCsvErrorKind`, which convert and check CSV text with the
  same rules as the queries above.
* `Query`: added `csv_text` (`csvText` in the dict), `joins` and `group_by` (`groupBy`), and updated the version to 9. Queries made with earlier versions can still be read.
  Queries that use the new types cannot be read by earlier versions.
  Earlier versions ignore `joins` and `groupBy` without an error and return the aggregation of all
  matched items, so send queries that use them only to version 0.4.0 or later (e.g. on the server).
* `aggregate` query: added joins, groups and products of fields.
  * `joins`: attaches the matching item of another collection to each item under an alias
    (`AggregateJoin`), so its fields can be used as `alias.field` in the query node, the group keys and
    the aggregations. Exactly one item must match; otherwise the query fails.
    The joined collections also require the search or searchOne permission.
  * `group_by`: calculates the aggregations per group (`AggregateGroupKey`). Date-time values can be
    grouped by day, week, month, quarter or year (`EnumAggregateGroupUnit`) in a given time zone, with
    a configurable first day of the week and first month of the year. The result contains one map per
    group, which can be sorted with `sort_obj`.
  * `Aggregation`: added `fields` to aggregate the product of several fields, and updated the version to 2.
  * Queries without these options return the same results as before.
* `aggregate` query: error messages no longer contain the values of items, so that data is not exposed
  through them (e.g. `Cannot convert the value of field 'qty' to decimal_.`).

## 0.3.0 (2026-11-15)

This version changes the behavior of some conversions so that the Dart and Python versions always
return the same results.

* `SingleSort`: a value that cannot be converted with `vType` is now treated as None for every type
  (it moves to the end in ascending order), instead of making the query fail.
  With `int_`, `floatStrict_` and `floatEpsilon12_`, `bool`, `NaN` and (for `int_`) infinite values are
  treated as conversion failures.
* `MultiSort` itself is unchanged (its version is still 1). The `SingleSort` changes in this version apply
  to each `SingleSort` in a `MultiSort`, and `naive_utc_offset_minutes` (added below) is set on each `SingleSort`.
* Strings are converted to numbers with the same rules as Dart's `int.parse` / `double.parse`:
  surrounding whitespace is ignored, `int_` accepts decimal digits and `0x` hexadecimal numbers
  (64-bit), and floating-point types accept forms such as `"1e3"`, `".5"`, `"Infinity"` and `"NaN"`.
  `"1_000"`, `"inf"`, `"nan"` and non-ASCII digits are not converted.
  In this version, `int()` / `float()` are no longer used directly, so `"1_000"`, `"inf"`, `"nan"`
  and non-ASCII digits are no longer converted, and `"0x10"` (hexadecimal) is converted to 16 with `int_`.
  In comparison nodes, `int_` no longer converts `float` and `bool` values, and the floating-point types
  no longer convert `bool` values (the same as the Dart version).
  `boolean_` comparisons now accept only `"true"` / `"false"` (case-insensitive), so `"yes" == "yes"` is no longer true.
* `datetime_` now accepts only valid ISO 8601 date-times. Out-of-range values (e.g. month 13,
  February 30, hour 24, minute 60), a lowercase `z`, mixed basic / extended formats, week dates and
  ordinal dates are conversion failures (previously the Dart version silently carried over values such as
  month 13 to the next year).
* `datetime_` no longer compares a timezone-aware value with a naive value.
  Comparison nodes return false (including `FieldNotEquals`), and `SingleSort` treats the naive value as None
  when it is compared with an aware one. Previously the Dart version interpreted naive values in the local
  timezone of the running machine.
* Added `naive_utc_offset_minutes` to the comparison nodes (`FieldEquals`, `FieldNotEquals`, `FieldGreaterThan`, `FieldLessThan`,
  `FieldGreaterThanOrEqual`, `FieldLessThanOrEqual`) and `SingleSort`. With `datetime_`, naive date-times are
  interpreted as times at UTC + this many minutes (e.g. 540 for UTC+9), so aware and naive values can be compared.
  A value of -1440 or less, or 1440 or more, raises `ValueError`.
  Queries that use it are read by older versions without an error but with the option ignored.
* Comparison node version is now 3, and `SingleSort` version is now 6 (added `naive_utc_offset_minutes`).

## 0.2.0 (2026-11-14)

* Added `decimal_` and `rational_` to `EnumValueType`.
  Values are converted with the `simple-portable-numeric` package and compared by value,
  so the results are identical to the Dart version
  (e.g. `"1.50"` equals `"1.5"`, and digits beyond double precision are not lost).
  Only `str`, `PortableDecimal` and `PortableRational` are converted.
  Numbers such as `int` and `float` are treated as conversion failures,
  because their exactness cannot be guaranteed. This also applies to the query value,
  so a comparison with an `int` value such as `FieldGreaterThan("v", 11, v_type=EnumValueType.decimal_)`
  is always false. Use `"11"` instead.
* The comparison nodes (`FieldEquals`, `FieldNotEquals`, `FieldGreaterThan`, `FieldLessThan`,
  `FieldGreaterThanOrEqual`, `FieldLessThanOrEqual`) set `v_type` automatically when
  a `PortableDecimal` or `PortableRational` is passed as the value, and save it as a str.
* `SingleSort` (and therefore `MultiSort`) supports `decimal_` and `rational_`.
  Values that cannot be converted are treated as None.
* Added `simple-portable-numeric` to the dependencies.
  `PortableDecimal`, `PortableRational` and `EnumRoundingMode` are re-exported from `delta_trace_db`.
* Queries using the new types cannot be read by older versions.
* Added the `aggregate` query type (`QueryBuilder.aggregate` / `RawQueryBuilder.aggregate`).
  It calculates `count_`, `sum_`, `min_`, `max_` and `mean_` (`EnumAggregateType`) for the items
  that match an optional query node, and returns the results as a single dict in `result`.
  Each `Aggregation` chooses the calculation type with `vType`:
  `floatStrict_` (float), `decimal_` or `rational_` (exact, results are strings).
  `mean_` with `decimal_` requires `scale` and `rounding`.
  Null and missing values are excluded, and values that cannot be converted make the query fail.
  The results are identical between the Dart and Python versions
  (floating-point sums use simple left-to-right addition in both).
  Security: treat the `aggregate` permission as equivalent to read (`search`) access,
  because the contents can be discovered through aggregations (e.g. repeating `count_` with
  `FieldStartsWith` while extending the prefix one character at a time), and `min_` / `max_`
  return field values directly.
* `Query` version is now 8 (added `aggregations`).
* Fixed the default value of `return_data` in `RawQueryBuilder` from `None` to `False`,
  the same as `QueryBuilder` and the Dart version.

## 0.1.6 (2026-04-30)

* Fixed `Cause.from_dict` to explicitly wrap `confidenceScore` with `float()`,
  preventing silent int retention when JSON-decoded values are integers.

## 0.1.5 (2026-04-12)

* Added `stringIgnoreCase_` to `EnumValueType`. When this type is used, string comparison is performed after converting both values to lowercase.
* Added test cases for `stringIgnoreCase_` in comparison nodes and `SingleSort`. These are test-only additions with no impact on library behavior.

## 0.1.3

* Added information about corporate/enterprise support in the README.

## 0.1.2

* Improve hash comparison accuracy for `Actor` class by updating internal dependencies. 
* Update hash calculation for `Permission` class (no significant behavior change).

## 0.1.1

* Merge queries now allow nested values in relationKey and sourceKeys, and you can access them using dot notation.

## 0.1.0

* A new query type, Merge, has been added.
* The priority of the must_affect_at_least_one error and other errors has been changed so that other errors take priority.
* Added get_serial_num method to Collection class.

## 0.0.40

* Updated version numbers for some classes to correspond to fixes in other language versions.

## 0.0.39

* The following optional parameters have been added to the Actor class: name, email, created_at, updated_at, last_access, last_access_day, operation_in_day, and device_ids.

## 0.0.38.post1

* Updated docs.

## 0.0.38

* Updated readme.

## 0.0.37

* Added docs.
* Refactoring was performed.
* Fixed an issue where the return type hints for initiated_at and finalized_at in TemporalTrace were incorrect.
* Fixed an issue where the Actor class did not inherit CloneableFile.
* Fixed an issue where the Query class did not inherit CloneableFile.

## 0.0.36

* Refactoring was performed.
* The Actor class has had roles and permissions removed, replaced by the simpler collectionPermissions.
* Fixed an issue where hash calculation for collectionPermissions was not done.
* The hash calculation method for the Actor class has been changed to be similar to the method used in other language versions.

## 0.0.35.post2

* Updates regarding version upgrades of libraries that this package depends on.

## 0.0.35.post1

* Added top-level exports, which allow classes to be imported from the top level of their package.

## 0.0.35

* The required Python version has been changed to 3.12 or later. This change makes it easier to interoperate with Datetime data in frontends.
* Added setOffset, setStartAfter, setEndBefore, setLimit method to QueryBuilder and RawQueryBuilder.

## 0.0.34.post1

* Fixed a bug in the SingleSort object that caused sorting to fail when v_type was EnumValueType.datetime_.

## 0.0.34

* In search queries, sortObj is no longer required when using offset, startAfter, or endBefore. If not specified, the queries will be processed in the order they were added to the database.
* The getAll query now supports offset, startAfter, endBefore, and limit, making it easier to implement paging within a collection.
* Fixed an error that occurred when specifying sortObj in getAll.
* Fixed bug that caused sorting to be disabled when returnData was true in delete and update query.

## 0.0.33

* The searchOne query has been added, which works quickly when searching for only one item. 
* The removeCollection query has been added.
* Fixed a bug in the clearAdd function where only clearing would be performed if the serial key was invalid. This change may affect past queries, so if any of your failing queries(version less than 6) have this, use a clear query to fix it.
* Updated readme and test.
* Refactored RawQueryBuilder to match the variable ordering to the Dart version and to make input types stricter.

## 0.0.32

* Security fixes. This is important, so please update if you are running an older version.
* Logging on the app has been changed to be handled using the default [logging](https://docs.python.org/ja/3/library/logging.html). The method for obtaining logs may change, so please refer to the logging explanation as necessary.
* Added findCollection and removeCollection method to DeltaTraceDataBase class.
* The name option has been added to the addListener and removeListener methods of the DeltaTraceDataBase and Collection classes.
* When executing listeners for the DeltaTraceDataBase class and Collection class, if an error occurs in the callback, processing will stop there. This has been changed so that subsequent processing can continue even if an error occurs during the callback.
* Fixed a bug that caused transaction queries to not work correctly under certain conditions.
* The collectionToDict method of the deltaTraceDatabase class has been modified to return null if a non-existent collection is specified.
* Added explanatory text for QueryBuilder and RawQueryBuilder.

## 0.0.31

* The QueryResult class now has a target parameter, which is set to the target at the time the query was issued, making debugging a bit easier.

## 0.0.30.post1

* To improve data consistency when saving, RLock has been extended to the entire DeltaTraceDatabase, excluding ineffective methods such as raw.

## 0.0.30

* Updated README.
* Some methods related to query execution are now thread-safe.

## 0.0.29

* The order of arguments in RawQueryBuilder's add has been corrected to align with other functions.
* Fixed an issue where TimestampNode times were not the same as in the Dart version.
* The returnData flag is now available for Add and ClearAdd queries.
* The returnData flag for various queries has been changed to an optional argument.
* The Actor class now has a collectionPermissions, which uses a dedicated Permissions type.
* As a result, the method for setting permissions in the DeltaTraceDatabase class has been changed from an Enum to a dedicated type.

## 0.0.26

* Several methods in the DeltaTraceDatabase class now have an allows parameter to grant permission
  to execute queries.
* When sorting, you can now convert to a specified type.
* The code documentation has been improved.

## 0.0.25

* Added reset serial option to the clear and clearAdd queries.

## 0.0.23

* The serialKey parameter has been added to Query(add, clearAdd).

## 0.0.21.post1

* Tweaked argument names to reduce discrepancies when compared to the Dart version.

## 0.0.21

* Added UtilQuery class.

## 0.0.20

* When executing a query, users can now specify which queries are explicitly disallowed via optional arguments.

## 0.0.19

* The README has been tweaked.

## 0.0.18.post1

* The GitHub link for the project was incorrect, so it has been fixed.

## 0.0.18

* initial release. The version number is standardized for compatibility with versions in other languages.
