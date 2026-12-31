## 0.12.0 (2026-12-31)

* Strings are now sorted and compared (`>`, `<`, `>=`, `<=`) in the order of Unicode code points, as in the Python version.
  Only comparisons of characters above U+FFFF, such as emoji, with U+E000 to U+FFFF, such as full-width letters and half-width katakana, are affected.
* A value of a wrong kind in the parts of a query in JSON (conditions, `sortObj`, `aggregations`, `joins`, `groupBy`,
  `mergeQueryParams`, `cause`, etc.) now throws `QueryFormatError`, which says where it is. Previously, it threw a `TypeError` or
  another exception.
* A `renameField` query without `renameBefore` or `renameAfter` now always fails, even if the collection has no items.
* Fixed an exception of `Query.fromDict` if `cause` is an empty map. It is now treated as no cause, as in the Python version.
* The repository now contains both the Dart and Python versions, and this package was moved to `dart/`.
  If you use this package directly from Git, add `path: dart` to the dependency.
* **Breaking change**: Conditions (`and_`, `or_`, `not_`) nested more than 100 levels in a query in JSON are now refused with `QueryFormatError`,
  and values nested more than 100 levels with `ArgumentError`. Previously, very deep input could cause a stack overflow.
* **Breaking change**: An `aggregate` query that contains `FieldMatchesRegex` is now not permitted if `denyRegex` is true for a joined collection.
  Previously, only that of the target collection was checked.
* **Breaking change**: `popped.N[]` without a path in `dslTmp` of a `merge` query now fails.
* Date-times in the year 0000 are no longer read as date-times, as in the Python version.
* `Collection.fromDict` now throws `FormatException` if `data` or `serialNum` is of a wrong kind.
* Fixed a bug where `patch` could store data nested too deeply, after which the DB could not be saved.
* Fixed a bug where a collection stopped notifying its listeners if a transaction failed while it was being prepared.
* Fixed `groupBy` and `joins` of `aggregate` queries: maps with the same content are now treated as equal regardless of the order of the keys.
* Fixed `groupBy` with `unit` near the years 1 and 9999. It now fails with a clear message only if the resulting date is out of that range.
* `withWarnings` now also reports unknown column names in `csvText` of `addCsv`.
* The schema now collects up to 5 examples of a field even if a value is longer than 40 characters.
* Improved the documentation on the order of strings, permissions and nesting limits.

## 0.11.4 (2026-12-30)

* The Agent Skill for AI coding assistants is now included in this package.
* Improved the README and the skills on the disk-based version (delta_trace_db_disk).

## 0.11.3 (2026-12-29)

* `searchText` now fails if `text` is longer than 1000 characters, because long texts take a long time with a lot of data.
  This also fixes an exception with a very long word that ends with `ー`.
* Added `denyRegex` to `Permission`. If true, queries that contain `FieldMatchesRegex` are not permitted on the collection.
  The default is false. Earlier versions ignore it, so update the server before using it.
* Improved the documentation on `searchText` and `FieldMatchesRegex`.

## 0.11.2 (2026-12-29)

* Fixed a bug where `searchText` took a very long time (proportional to the square of the length) if the text had a long run of kanji,
  or a long run of `_`, `-` or `.`.
* Improved the documentation on `maxResultBytes`.

## 0.11.1 (2026-12-28)

* Fixed a bug where a query in JSON with `withWarnings` could throw an exception after the DB was changed, if a list
  that the query type does not use (`maskFields`, `skipDuplicateKeys` or `addData`) had an item of a wrong kind (e.g. `[1]`).

## 0.11.0 (2026-12-28)

* Conditions in JSON without `value` now fail, the same as in the Python version. Previously, they were compared with null,
  so a `delete` query could also delete the items that do not have the field.
* If a query in JSON has a wrong or missing value, the new `QueryFormatError` now says where it is and what can be used instead,
  e.g. `Query.type: "serch" cannot be used. Did you mean "search"?`. `UtilQuery.convertFromJson` also throws it.
  It is a subclass of `ArgumentError`.
  If a parameter required by the query type is missing, the error message of the failed result now names it.
* If a value in a query in JSON is of a wrong kind (e.g. a string in `limit`), the error now says which one, e.g.
  `Query.limit: must be an integer.`. `UtilQuery.convertFromJson` now also keeps the reason of other errors; previously, it was
  always `Unsupported object`. The type of the exception is the same.
* Queries in JSON can now be shorter: `vType`, `returnData` and `mustAffectAtLeastOne` can be omitted if they are the same as
  the defaults.
* Added the `getSchema` query. It returns the names, types and example values of the fields of a collection, or of all
  collections. The examples are returned only with the `search` or `searchOne` permission.
* Added `DryRunQuery`. It returns what a query would change, without changing the database.
  `UtilQuery.convertFromJson` also accepts it.
* Added `withWarnings` to `Query`. If true, probable mistakes, such as a field name that does not exist or a value of a different
  type, are returned in `QueryResult.warnings`. The query is still executed.
* Added `resultFields` and `maxResultBytes` to `Query`, to return only the specified fields and to limit the size of the result.
  If items were left out because of the limit, `QueryResult.isTruncated` is true, and `nextOffset` is set if the rest can be
  obtained with `offset`.
* Added `QueryResult.toShortDict`, which leaves out the parts that have no meaning, e.g. to show the result to an AI.
* Added the `patch` and `patchOne` queries. They change only parts of the items with `FieldUpdate`: writing or removing a
  field (also a nested one), adding to a number, and adding to or removing from a list.
* Added the `upsert` query. It overwrites the items whose values of the `matchKeys` are equal, and adds the others.
* Added the `searchText` query. It searches by words, and returns the closest items first. The scores are in
  `QueryResult.scores`.
* These types need their own permissions. For example, `patch` is not allowed with the `update` permission, because it can
  also remove fields.
* Added `UtilLlm` for local LLMs. From the result of `getSchema`, `querySchema` makes a JSON Schema of the queries (`search`,
  `aggregate`, `update` and `delete`), and `schemaText` makes a short text for a prompt.
* Earlier versions ignore the new parameters of `Query`, reject the new query types and `DryRunQuery`, and cannot load
  permissions that contain the new types. If you use them, update both the server and the apps.
* `getSchema`, `patch`, `patchOne`, `upsert` and `searchText` were added to `EnumQueryType`, so a `switch` that covers all
  values without `default` needs new cases.
* `merge`: a list or map that contains `NaN` no longer matches itself when the same collection is used as both `base` and
  `source`, the same as in the Python version.
* The repository now contains both the Dart and Python versions, and this package was moved to `dart/`.
  If you use this package directly from Git, add `path: dart` to the dependency.
* Fixed a `Collection` obtained with `db.collection()` becoming outdated after a failed transaction. The database itself was
  restored correctly, but the `Collection` kept the canceled changes and did not get later ones.
  Rolling back a transaction is also faster now.
* `NaN` and infinite values in `dslTmp` of `MergeQueryParams` and in `confidenceScore` of `Cause` can now be saved in JSON.
  Previously, `jsonEncode(query.toDict())` failed. Earlier versions cannot restore such values, so if you use them, update
  both the server and the apps.
* Improved the description of `startAfter` and `endBefore` of `Query`: add a field without duplicates, such as an ID, to the end of
  `sortObj`. Otherwise, items with the same sort values can be skipped if the specified item was updated or deleted.
* Added a section about the use by AI to the README.
* Added documentation pages and skills for the new queries, `DryRunQuery` and the use by AI.

## 0.10.1 (2026-12-28)

* `UtilCsv.fromItems`: `NaN` and `Infinity` in a map or list are now written in the same form as in the saved database,
  e.g. `{"$float":"NaN"}`. Previously, one such value made the whole conversion fail.

## 0.10.0 (2026-12-28)

Conditions that use `datetime_` with a string as the compare value can now match items that they did not match before,
so check such conditions before updating, especially those of `update` and `delete` queries.

* `datetime_`: the compare value can now be an ISO 8601 string. Previously, a string never matched, but the same query
  matched after it was restored from JSON (e.g. on the server). An invalid value now never matches in both cases;
  previously, restoring such a query from JSON raised an error.
* `NaN`, `Infinity` and `-Infinity` can now be saved. `toDict` of the database, queries and results converts them to a map
  such as `{"$float": "NaN"}`, and `fromDict` converts it back to a double. Previously, `jsonEncode(db.toDict())` failed
  if the database contained such a value. Other data is saved in the same format as before.
  Earlier versions read these values as maps, so if you use them, update both the server and the apps.
* `DeltaTraceDatabase.fromDict` now copies the passed map, the same as the Python version. Previously, changing the restored
  database also changed the map.
* `floatEpsilon12_`: an infinite value is now equal to itself in conditions and sorting, the same as with `floatStrict_`.
  `FieldNotEquals` is now true for `NaN`.
* Fixed `aggregate` failing if a key of `groupBy` or `joins` was `NaN` or infinite.
* Fixed listeners that add or remove a listener: the query returned a failed result although the data had been changed,
  and the remaining listeners were not called. A listener removed during a notification is no longer called.
* Fixed `removeListener` creating an empty collection if the collection did not exist. Also, a collection removed in a
  listener during the notifications of a transaction is no longer recreated.
* Fixed `renameField` and `conformToTemplate` notifying the listeners if the collection was empty.
* Fixed sorting on the web (compiled to JavaScript): sorting a field that contains both values such as `1.5` and `2.0` failed.
* `startAfter` and `endBefore`: if the specified item was updated or deleted, the position is now determined by its values
  of the `sortObj` fields. Without `sortObj`, the query now fails. Previously, the parameter was ignored and the first or
  last page was returned, so the same items could be read again and again. This also happened if the item contained `NaN`.
* `merge`: an expression with several references such as `[base.a, 0.b]` now fails as documented, instead of saving `[null]`.
  As a result, fields whose names contain a comma can no longer be referenced.
* `merge`: `0` and `popped.0[a]` are now null as documented if no source item matches. Previously, they were an empty map.
* `merge`: lists and maps with equal contents now match as relation keys, the same as in conditions and in the Python version.
* `merge` is now much faster on large collections.
* Loading a database and restoring queries from JSON are slower than before, because of the conversion of `NaN` and infinite
  values (e.g. about 0.37 seconds instead of 0.22 for a database of 100,000 items).
* `aggregate`: `scale` of `mean_` must now be 1000 or less, because a huge value could block a server for a long time.
* Added the saving of `NaN` and infinite values to the documentation site and the Agent Skills.
* Added speed tests of more queries, and updated the results in the README.
* Improved the documentation of permissions: the permissions of queries such as `update` and `delete` also allow reading.
  Also added a warning about `FieldMatchesRegex` in queries from untrusted users.
* Improved the documentation of conditions: patterns of `FieldMatchesRegex` that give different results in Dart and Python.
* Corrected the documentation of `renameField`, `conformToTemplate`, `endBefore` and sorting with `int_` / `boolean_`, which
  differed from the actual behavior.
* Improved the documentation of CSV import: columns whose names contain a dot must be renamed before use in conditions.

## 0.9.0 (2026-12-27)

The results of some conditions have changed so that the Dart and Python versions give the same results. The items that an
`update` or `delete` query applies to can change too, so check your conditions before updating.

* Added `skipDuplicateKeys` to `QueryBuilder.add` and `QueryBuilder.addCsv`. Items whose values of these keys are equal to those of an
  existing item are not added. If permissions are used, the search or searchOne permission is also required.
  `Query` was updated to version 11. Earlier versions ignore this argument and add the duplicates, so update the server first.
* `add` and `addCsv` no longer notify the listeners if no items were added.
* `auto_`: strings can now be compared with `FieldGreaterThan`, `FieldLessThan`, `FieldGreaterThanOrEqual` and
  `FieldLessThanOrEqual`. Previously the result was always false.
* `auto_`, `FieldContains`, `FieldIn` and `FieldNotIn`: lists and maps are now compared by their contents.
  Previously they were never equal.
* Sorting now keeps the order of items with equal values.
* Fixed `update` and `delete` with `returnData` and `sortObj`: if the values could not be sorted (e.g. a mix of ints
  and doubles with `auto_`), the query failed but the data had already been changed or deleted.
* Fixed `add`, `addCsv`, `clearAdd` and `clearAddCsv` leaving an empty new collection when they failed.
* Fixed `clear`, `clearAdd` and `clearAddCsv` with `resetSerial` resetting the serial number when they failed because 0 items
  were affected. Set `mustAffectAtLeastOne` to false to reset the serial number of an empty collection.
* Added these changes to the documentation site and the Agent Skills.
* Improved the documentation on skipping duplicates when adding CSV data.

## 0.8.1 (2026-12-26)

* Fixed `MergeQueryParams.fromDict` throwing an error when a `merge` query was restored from JSON text.

## 0.8.0 (2026-12-26)

* Added the `copyCollection` query type (`QueryBuilder.copyCollection`), which copies a collection under a new name
  (`copyTo`), including its serial number. It fails if the new name is already used, and cannot be used in a transaction.
  It requires the search or searchOne permission on the target and the copyCollection permission on the new collection.
* Added the `mask` query type (`QueryBuilder.mask`), which overwrites the specified fields (`maskFields`) of all
  items with one value, e.g. to hide personal information. By default, the fields are also added to the items that do
  not have them, so that the absence of a value is hidden too (`addMissingFields`).
* Added the `getKeys` query type (`QueryBuilder.getKeys`), which returns the names of all fields used in a
  collection, including nested fields (e.g. `address.city`).
* `Query`: added `copyTo`, `maskFields`, `maskValue` and `addMissingFields`, and updated the version to 10.
  Queries made with earlier versions can still be read.
  Queries that use the new types cannot be read by earlier versions, so update the server first.
* Fixed the `merge` query leaving an empty output collection when it failed because the base collection was empty.
* Fixed `update`, `updateOne`, `conformToTemplate` and `merge` (with `serialBase`): a value close to the nesting limit (100 levels)
  could be written although the database could not be saved afterwards. Such a value is now rejected without changing anything.
* Added the documentation of the new queries to the documentation site and the Agent Skills.

## 0.7.0 (2026-12-01)

* Added `UtilCsv.fromItems`, which converts items to CSV text (the reverse of `UtilCsv.toItems`).
  Nested maps and lists are written as JSON, and doubles are written without exponent,
  so the output is the same in the Dart and Python versions.
* `UtilCsv.toItems`: a line of only `""` at the end of the CSV is now read as an item with an empty value
  (it was ignored as an empty line).
* Added links to the Agent Skills for AI coding assistants to the README.

## 0.6.0 (2026-12-01)

* Only `add`, `addCsv`, `clearAdd` and `clearAddCsv` queries create a missing collection.
  Other queries (e.g. `search`, `count`, `delete`, `clear` and `merge`) no longer create an empty
  collection, and return the same result as for an empty collection.
  Calling `collection()` directly or adding a listener with `addListener` still creates a missing collection.
* Improved the documentation on date-time comparisons.

## 0.5.0 (2026-11-20)

* Updated `simple_portable_numeric` to 0.1.0.
  The rounding mode `up` (away from zero) can be used in `aggregate` queries,
  and the new methods such as `PortableDecimal.parseLenient`, `pow`, `toBigInt` and `PortableRational.toDecimalExact` are available.
* `clearAdd` and `clearAddCsv`: `updateCount` is now the number of cleared items plus the number of
  added items (it was the number of cleared items only). Previously, these queries failed with
  `mustAffectAtLeastOne` (the default) when the collection was empty, even though the items were added.
  A query that adds no items to an empty collection still fails.
* Grouping by date-time in `aggregate` queries (`AggregateGroupKey.unit`) and sorting with `datetime_`
  are faster.
* `datetime_` values without a time zone are no longer converted to the local time of the running
  machine in comparisons, sorts and date-time grouping, so the results no longer depend on its time zone.
  Previously, on a machine with daylight saving time, a time skipped by it (e.g. 02:30 on the day the
  clocks go forward) was shifted by an hour, and the results could differ from the Python version.
  A `DateTime` made in local time by the application (including one restored with `fromDict`) is still
  subject to this shift by Dart itself, so use a UTC `DateTime` for such times.
* `aggregate` query: aggregations with `field` are as fast as in 0.3.0 again. Since 0.4.0, they were
  calculated in the same way as `fields` (products of fields), which was slower.

## 0.4.0 (2026-11-17)

* Added the `addCsv` and `clearAddCsv` query types. They take CSV text (`csvText`) and add its rows
  to the collection as items of `{column name: cell text}` (all values are strings). `clearAddCsv`
  clears the collection first, in the same way as `clearAdd`.
  If the CSV is invalid, the query fails without changing anything, and `errorMessage` shows the kind
  of error and the line number (e.g. `CsvFormatError(columnCount, line 3)`).
* Added `QueryBuilder.addCsv` and `QueryBuilder.clearAddCsv` to the query builder.
* Added `UtilCsv`, `CsvFormatError` and `EnumCsvErrorKind`, which convert and check CSV text with the
  same rules as the queries above.
* `Query`: added `csvText`, `joins` and `groupBy`, and updated the version to 9. Queries made with earlier versions can still be read.
  Queries that use the new types cannot be read by earlier versions.
  Earlier versions ignore `joins` and `groupBy` without an error and return the aggregation of all
  matched items, so send queries that use them only to version 0.4.0 or later (e.g. on the server).
* `aggregate` query: added joins, groups and products of fields.
  * `joins`: attaches the matching item of another collection to each item under an alias
    (`AggregateJoin`), so its fields can be used as `alias.field` in the query node, the group keys and
    the aggregations. Exactly one item must match; otherwise the query fails.
    The joined collections also require the search or searchOne permission.
  * `groupBy`: calculates the aggregations per group (`AggregateGroupKey`). Date-time values can be
    grouped by day, week, month, quarter or year (`EnumAggregateGroupUnit`) in a given time zone, with
    a configurable first day of the week and first month of the year. The result contains one map per
    group, which can be sorted with `sortObj`.
  * `Aggregation`: added `fields` to aggregate the product of several fields, and updated the version to 2.
  * Queries without these options return the same results as before.
* `aggregate` query: error messages no longer contain the values of items, so that data is not exposed
  through them (e.g. `Cannot convert the value of field 'qty' to decimal_.`).

## 0.3.0 (2026-11-15)

This version changes the behavior of some conversions so that the Dart and Python versions always
return the same results.

* `SingleSort`: a value that cannot be converted with `vType` is now treated as null for every type
  (it moves to the end in ascending order), instead of making the query fail.
  With `int_`, `floatStrict_` and `floatEpsilon12_`, `bool`, `NaN` and (for `int_`) infinite values are
  treated as conversion failures.
* `MultiSort` itself is unchanged (its version is still 1). The `SingleSort` changes in this version apply
  to each `SingleSort` in a `MultiSort`, and `naiveUtcOffsetMinutes` (added below) is set on each `SingleSort`.
* Strings are converted to numbers with the same rules as Dart's `int.parse` / `double.parse`:
  surrounding whitespace is ignored, `int_` accepts decimal digits and `0x` hexadecimal numbers
  (64-bit), and floating-point types accept forms such as `"1e3"`, `".5"`, `"Infinity"` and `"NaN"`.
  `"1_000"`, `"inf"`, `"nan"` and non-ASCII digits are not converted.
* `datetime_` now accepts only valid ISO 8601 date-times. Out-of-range values (e.g. month 13,
  February 30, hour 24, minute 60), a lowercase `z`, mixed basic / extended formats, week dates and
  ordinal dates are conversion failures (previously the Dart version silently carried over values such as
  month 13 to the next year).
* `datetime_` no longer compares a timezone-aware value with a naive value.
  Comparison nodes return false (including `FieldNotEquals`), and `SingleSort` treats the naive value as null
  when it is compared with an aware one. Previously the Dart version interpreted naive values in the local
  timezone of the running machine.
* Added `naiveUtcOffsetMinutes` to the comparison nodes (`FieldEquals`, `FieldNotEquals`, `FieldGreaterThan`, `FieldLessThan`,
  `FieldGreaterThanOrEqual`, `FieldLessThanOrEqual`) and `SingleSort`. With `datetime_`, naive date-times are
  interpreted as times at UTC + this many minutes (e.g. 540 for UTC+9), so aware and naive values can be compared.
  A value of -1440 or less, or 1440 or more, throws `ArgumentError`.
  Queries that use it are read by older versions without an error but with the option ignored.
* Comparison node version is now 3, and `SingleSort` version is now 6 (added `naiveUtcOffsetMinutes`).

## 0.2.0 (2026-11-14)

* Added `decimal_` and `rational_` to `EnumValueType`.
  Values are converted with the `simple_portable_numeric` package and compared by value,
  so the results are identical to the Python version
  (e.g. `"1.50"` equals `"1.5"`, and digits beyond double precision are not lost).
  Only `String`, `PortableDecimal` and `PortableRational` are converted.
  Numbers such as `int` and `double` are treated as conversion failures,
  because their exactness cannot be guaranteed. This also applies to the query value,
  so a comparison with an `int` value such as `FieldGreaterThan("v", 11, vType: EnumValueType.decimal_)`
  is always false. Use `"11"` instead.
* The comparison nodes (`FieldEquals`, `FieldNotEquals`, `FieldGreaterThan`, `FieldLessThan`,
  `FieldGreaterThanOrEqual`, `FieldLessThanOrEqual`) set `vType` automatically when
  a `PortableDecimal` or `PortableRational` is passed as the value, and save it as a String.
* `SingleSort` (and therefore `MultiSort`) supports `decimal_` and `rational_`.
  Values that cannot be converted are treated as null.
* Added `simple_portable_numeric` to the dependencies.
  `PortableDecimal`, `PortableRational` and `EnumRoundingMode` are re-exported from this package.
* Queries using the new types cannot be read by older versions.
* Added the `aggregate` query type (`QueryBuilder.aggregate` / `RawQueryBuilder.aggregate`).
  It calculates `count_`, `sum_`, `min_`, `max_` and `mean_` (`EnumAggregateType`) for the items
  that match an optional query node, and returns the results as a single map in `result`.
  Each `Aggregation` chooses the calculation type with `vType`:
  `floatStrict_` (double), `decimal_` or `rational_` (exact, results are strings).
  `mean_` with `decimal_` requires `scale` and `rounding`.
  Null and missing values are excluded, and values that cannot be converted make the query fail.
  The results are identical between the Dart and Python versions
  (floating-point sums use simple left-to-right addition in both).
  Security: treat the `aggregate` permission as equivalent to read (`search`) access,
  because the contents can be discovered through aggregations (e.g. repeating `count_` with
  `FieldStartsWith` while extending the prefix one character at a time), and `min_` / `max_`
  return field values directly.
* `Query` version is now 8 (added `aggregations`).

## 0.1.6 (2026-04-30)

* Fixed a type error in `Cause.fromDict` where `confidenceScore` could be deserialized
  as `int` instead of `double` in certain environments (e.g. iOS app mode on macOS).
  Added `_d()` helper and applied it to the `confidenceScore` assignment.

## 0.1.5 (2026-04-12)

* Delete the old test files.

## 0.1.4 (2026-04-12)

* Added `stringIgnoreCase_` to `EnumValueType`. When this type is used, string comparison is performed after converting both values to lowercase.
* Fixed test file names: `verson_up_test.dart` (typo) → `version_up_test.dart`, `transaction_test2.dart` → `transaction2_test.dart`. These are test-only changes with no impact on library behavior.
* Fixed a test assertion in `transaction2_test.dart` that used `MapEquality` for nested map comparison; replaced with `DeepCollectionEquality`. This is a test-only fix with no impact on library behavior.

## 0.1.3

* Added information about corporate/enterprise support in the README.

## 0.1.2

* Improve hash comparison accuracy for `Actor` class by updating internal dependencies. 
* Update hash calculation for `Permission` class (no significant behavior change).

## 0.1.1

* Merge queries now allow nested values in relationKey and sourceKeys, and you can access them using dot notation.

## 0.1.0

* A new query type, Merge, has been added.
* The priority of the mustAffectAtLeastOne error and other errors has been changed so that other errors take priority.
* Added getSerialNum method to Collection class.

## 0.0.40

* Removed unnecessary generics from TransactionQueryResult.

## 0.0.39

* The following optional parameters have been added to the Actor class: name, email, createdAt, updatedAt, lastAccess, lastAccessDay, operationInDay, and deviceIds.

## 0.0.38

* Updated readme.
* Updated example.

## 0.0.37

* Refactoring was performed.
* Documentation additions and corrections have been made.
* The argument of FieldNotIn has been changed from Iterable to list.
* The return type of RawQueryBuilder's setOffset, setStartAfter, setEndBefore, and setLimit has been corrected to RawQueryBuilder.

## 0.0.36

* Refactoring was performed.
* The Actor class has had roles and permissions removed, replaced by the simpler collectionPermissions.
* Fixed an issue where hash calculation for collectionPermissions was not done.

## 0.0.35

* Added a description about time zone handling to the README.
* Added setOffset, setStartAfter, setEndBefore, setLimit method to QueryBuilder and RawQueryBuilder.

## 0.0.34

* In search queries, sortObj is no longer required when using offset, startAfter, or endBefore. If not specified, the queries will be processed in the order they were added to the database.
* The getAll query now supports offset, startAfter, endBefore, and limit, making it easier to implement paging within a collection.
* Improved QueryBuilder and RawQueryBuilder descriptions.

## 0.0.33

* The searchOne query has been added, which works quickly when searching for only one item. 
* The removeCollection query has been added.
* Fixed a bug in the clearAdd function where only clearing would be performed if the serial key was invalid. This change may affect past queries, so if any of your failing queries(version less than 6) have this, use a clear query to fix it.
* Fixed a bug where the resetSerial parameter was disabled in RawQueryBuilder.
* Updated readme and test.

## 0.0.32

* Security fixes. This is important, so please update if you are running an older version.
* Logging on the app has been changed to be handled using the [logging](https://pub.dev/packages/logging) package, so if you want to get error logs, please refer to the logging package.
* Added findCollection and removeCollection method to DeltaTraceDataBase class.
* The name option has been added to the addListener and removeListener methods of the DeltaTraceDataBase and Collection classes.
* When executing listeners for the DeltaTraceDataBase class and Collection class, if an error occurs in the callback, processing will stop there. This has been changed so that subsequent processing can continue even if an error occurs during the callback.
* Fixed a bug that caused transaction queries to not work correctly under certain conditions.
* The collectionToDict method of the deltaTraceDatabase class has been modified to return null if a non-existent collection is specified.
* Added explanatory text for QueryBuilder and RawQueryBuilder.

## 0.0.31

* The QueryResult class now has a target parameter, which is set to the target at the time the query was issued, making debugging a bit easier.
* The documentation for the QueryResult class has been improved.

## 0.0.30

* Added a note to the Readme.
* Added automated tests.

## 0.0.29

* Fixed a bug where Actor class comparisons ignored element order.

## 0.0.28

* Fixed an issue where internal class version number changes were missing.
* Automated tests have been added.

## 0.0.27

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

* Updated document in code.

## 0.0.24

* Added reset serial option to the clear and clearAdd queries.

## 0.0.23

* Bugfix of speed test.

## 0.0.22

* The serialKey parameter has been added to Query(add, clearAdd).

## 0.0.21

* Added UtilQuery class.

## 0.0.20

* When executing a query, users can now specify which queries are explicitly disallowed via optional
  arguments.

## 0.0.19

* The README has been tweaked.

## 0.0.18

* Fixed a bug where specifying an endBefore in a search query would result in unexpected behavior if
  user accidentally specified an offset or startAfter, which are not actually required.

## 0.0.17

* The speed test code was out of date so I updated it.
* The new test stores dates and times in the more commonly used ISO 8601 format, which means the
  amount of data increases and the test takes longer.

## 0.0.16

* Improved type safety when using QueryBuilder and RawQueryBuilder. The conformToTemplate method now
  takes a Map as an argument.

## 0.0.15

* Added missing mustAffectAtLeastOne to RawQueryBuilder.
* Improved documentation text for QueryBuilder and RawQueryBuilder.

## 0.0.14

+ Changed the initial offset value to null when initializing a QueryBuilder.

## 0.0.13

* Fixed a bug that caused callbacks to be lost when a transaction failed.
* When processing a transaction, the notification functionality for each collection is now processed
  on a per-transaction basis.
* QueryResult now has a type variable.
* Added collectionFromDictKeepListener to DeltaTraceDatabase.
* Other minor changes.

## 0.0.12

* Added raw variables to DeltaTraceDatabase.
* Refactoring has been performed.

## 0.0.11

* Fixed a bug that prevented multi-sort objects from being restored when restoring query objects.

## 0.0.10

* I did some refactoring.

## 0.0.9

* The isNoErrors variable of QueryResult and TransactionQueryResult has been changed to the
  isSuccess variable.
* Fixed README.

## 0.0.8

* The TransactionQuery class and TransactionQueryResult class have been added.
* The DeltaTraceDatabase class now has an executeQueryObject method that can execute Query,
  TransactionQuery, or Map.
* The executeTransactionQuery method has now been added to the DeltaTraceDatabase class.
* The Query class now has a new parameter, mustAffectAtLeastOne. This value is initially set to true
  so that the DB behaves differently than before.
* The description of the QueryResult class has been adjusted to match the new specifications.
* For add queries, the return value updateCount has been changed to describe the number of objects
  appended.
* deleteOne has been added to the query types.
* Runtime errors in renameField are now checked before execution. This prevents the possibility of
  partial updates.

## 0.0.7

* I performed a refactoring.

## 0.0.6

* Added RawQueryBuilder class, which is useful for certain purposes.
* Several query nodes now support automatic DateTime conversion, improving search speed when
  comparing DateTime values.
* Added operation instructions to the README.

## 0.0.5

* The SingleSort class has been improved to allow sorting on null and Boolean values.

## 0.0.4

* A listener has been added that will call back when the DB state changes.

## 0.0.3

* Fixed an issue where a dependency on Flutter was still present.

## 0.0.2

* This package has been changed to a Dart package and no longer depends on Flutter.

## 0.0.1

* initial release.
