import 'package:file_state_manager/file_state_manager.dart';
import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/db/util_non_finite.dart';

/// (en) This is a query class for DB operations. It is usually built using
/// QueryBuilder or RawQueryBuilder.
/// This class allows you to set the operation target and operation type,
/// as well as specify paging and
/// Track operations by Cause. If you output this class directly to a log on
/// the server side, the log will be a complete history of DB operations.
///
/// (ja) DB操作用のクエリクラスです。通常はQueryBuilderまたはRawQueryBuilderを使用して構築されます。
/// このクラスは、操作対象の設定、操作の種類の設定の他、ページングの指定や
/// Causeによる操作追跡機能を持っています。このクラスをサーバー側でそのままログに出力すると、
/// そのログは完全なDB操作の履歴になります。
class Query extends CloneableFile {
  static const String className = "Query";
  static const String version = "12";

  String target;
  EnumQueryType type;
  List<Map<String, dynamic>>? addData;
  String? csvText;
  Map<String, dynamic>? overrideData;
  Map<String, dynamic>? template;
  QueryNode? queryNode;
  AbstractSort? sortObj;
  int? offset;
  Map<String, dynamic>? startAfter;
  Map<String, dynamic>? endBefore;
  String? renameBefore;
  String? renameAfter;
  int? limit;
  bool returnData;
  bool mustAffectAtLeastOne;
  String? serialKey;
  bool resetSerial;
  MergeQueryParams? mergeQueryParams;
  List<Aggregation>? aggregations;
  List<AggregateJoin>? joins;
  List<AggregateGroupKey>? groupBy;
  String? copyTo;
  List<String>? maskFields;
  dynamic maskValue;
  bool addMissingFields;
  List<String>? skipDuplicateKeys;
  bool withWarnings;
  List<String>? resultFields;
  int? maxResultBytes;
  List<FieldUpdate>? updates;
  List<String>? matchKeys;
  String? text;
  List<String>? textFields;
  Cause? cause;

  /// (en) This is a query class for DB operations. It is usually built using
  /// QueryBuilder or RawQueryBuilder.
  /// This class allows you to set the operation target and operation type,
  /// as well as specify paging and
  /// Track operations by Cause. If you output this class directly to a log on
  /// the server side, the log will be a complete history of DB operations.
  ///
  /// (ja) DB操作用のクエリクラスです。通常はQueryBuilderまたはRawQueryBuilderを使用して構築されます。
  /// このクラスは、操作対象の設定、操作の種類の設定の他、ページングの指定や
  /// Causeによる操作追跡機能を持っています。このクラスをサーバー側でそのままログに出力すると、
  /// そのログは完全なDB操作の履歴になります。
  ///
  /// * [target] : The collection name in DB.
  /// * [type] : The query type.
  /// * [addData] : Use add type only.
  /// Data specified when performing an add operation.
  /// Typically, this is assigned the list that results from calling toDict on
  /// a subclass of ClonableFile.
  /// * [csvText] : Use addCsv or clearAddCsv type only.
  /// The CSV text to add. The first record is the header, and each following
  /// record becomes an item of {column name: cell text}.
  /// All values are added as strings. See UtilCsv for the format.
  /// * [overrideData] : Use update or updateOne type only.
  /// This is not a serialized version of the full class,
  /// but a dictionary containing only the parameters you want to update.
  /// * [template] : Use conformToTemplate type only.
  /// Specify this when changing the structure of the DB class.
  /// Fields that do not exist in the existing structure but exist in the
  /// template will be added with the template value as the initial value.
  /// Fields that do not exist in the template will be deleted.
  /// * [queryNode] : This is the node object used for the search.
  /// You can build queries by combining the various nodes.
  /// * [sortObj] : An object for sorting the return values.
  /// SingleSort or MultiSort can be used.
  /// If you set returnData to true, the return values of an update or delete
  /// query will be sorted by this object.
  /// * [offset] : Used only with search or getAll types.
  /// An offset for paging support in the front end.
  /// This is only valid when sorting is specified, and allows you to specify
  /// that the results returned will be from a specific index after sorting.
  /// * [startAfter] : Used only with search or getAll types.
  /// If you pass in a serialized version of a search result
  /// object, the search will return results from objects after that object,
  /// and if an offset is specified, it will be ignored.
  /// This does not work if there are multiple identical objects because it
  /// compares the object values, and is slightly slower than specifying an
  /// offset, but it works fine even if new objects are added during the search.
  /// If that object was updated or deleted, the position is determined by its
  /// values of the sort fields, and other objects with the same values can be
  /// skipped. To avoid this, add a field without duplicates, such as an ID, to
  /// the end of [sortObj].
  /// * [endBefore] : Used only with search or getAll types.
  /// If you pass in a serialized version of a search result
  /// object, the search will return results from the object before that one,
  /// but it is ignored if offset or startAfter is specified.
  /// This does not work if there are multiple identical objects because it
  /// compares the object values, and is slightly slower than specifying an
  /// offset, but it works fine even if new objects are added during the search.
  /// If that object was updated or deleted, the same applies as for [startAfter].
  /// * [renameBefore] : Use rename type only.
  /// The old variable name when querying for a rename.
  /// * [renameAfter] : Use rename type only.
  /// The new name of the variable when querying for a rename.
  /// * [limit] : Used only with search or getAll types.
  /// The maximum number of search results will be limited to this value.
  /// If specified together with offset or startAfter,
  /// limit number of objects after the specified object will be returned.
  /// If specified together with endBefore,
  /// limit number of objects before the specified object will be returned.
  /// * [returnData] : If true, return the changed objs.
  /// Not valid for clear, clearAdd, conformToTemplate and merge.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [serialKey] : If not null, the add query will assign a unique serial
  /// number (integer value) to the specified key.
  /// This value is unique per collection.
  /// Note that only variables directly under the class can be specified as
  /// keys, not nested fields.
  /// * [resetSerial] : If true, resets the managed serial number to 0 on
  /// a clear, clearAdd or clearAddCsv query.
  /// It is not reset if the query fails because 0 objects are affected
  /// (see [mustAffectAtLeastOne]).
  /// * [mergeQueryParams] : Dedicated parameters when issuing a merge query.
  /// * [aggregations] : Use aggregate type only. The aggregation definitions.
  /// * [joins] : Use aggregate type only. The items of other collections
  /// joined to each item before the query node is evaluated.
  /// * [groupBy] : Use aggregate type only. The keys used to group the items.
  /// If set, the result contains one map per group, which can be sorted
  /// with [sortObj].
  /// * [copyTo] : Use copyCollection type only.
  /// The name of the new collection. It must not exist yet.
  /// * [maskFields] : Use mask type only. The fields to mask.
  /// Nested fields can be specified with "." (e.g. address.city).
  /// * [maskValue] : Use mask type only.
  /// The value written to the masked fields.
  /// * [addMissingFields] : Use mask type only. If true, the masked fields are
  /// also added to the items that do not have them, so that their absence is
  /// hidden.
  /// * [skipDuplicateKeys] : Use add and addCsv types only. If set, items
  /// whose values of all these keys are equal to those of an existing item
  /// (or of an earlier item to add) are not added. An item in which a key is
  /// missing or null is always added. Nested fields can be specified with "."
  /// (e.g. address.city). The serial key cannot be specified. This does not
  /// guarantee uniqueness, because other queries can still create duplicates.
  /// If permissions are used, the search or searchOne permission on the
  /// target is also required.
  /// * [withWarnings] : If true, probable mistakes in the query, such as a
  /// field name that no item has, are returned in QueryResult.warnings.
  /// Field names are checked only if the user has a permission to read them.
  /// The query is executed even if there are warnings.
  /// Use DryRunQuery to check it first.
  /// Unknown keys are reported only for a single query passed to
  /// executeQueryObject as a map, and only for the keys directly in the query.
  /// * [resultFields] : If set, only these fields of the items are returned.
  /// Nested fields can be specified with "." (e.g. address.city). A field that
  /// an item does not have is left out.
  /// Not valid for aggregate, getKeys and getSchema.
  /// This does not replace permissions, because the sender of the query chooses
  /// the fields.
  /// Include the fields of [sortObj] if you use a returned item as
  /// [startAfter] or [endBefore].
  /// * [maxResultBytes] : If set, QueryResult.result ends before the item with
  /// which it would exceed this size (as JSON without spaces, in UTF-8), and
  /// QueryResult.isTruncated becomes true. The other parts of QueryResult are
  /// not counted. Not valid for getKeys.
  /// Items left out of the result of a delete query cannot be obtained later.
  /// * [updates] : Use patch and patchOne types only.
  /// The changes of the fields, applied in order.
  /// * [matchKeys] : Use upsert type only. An existing item whose values of all
  /// these keys are equal to those of an item in [addData] is overwritten.
  /// Nested fields can be specified with ".".
  /// * [text] : Use searchText type only. The words to look for.
  /// Words with the same meaning can be joined with "|", such as "undo|cancel".
  /// * [textFields] : Use searchText type only. The fields to look in. If null,
  /// all fields are used. Nested fields can be specified with ".".
  /// * [cause] : You can add further parameters such as why this query was
  /// made and who made it.
  /// This is useful if you have high security requirements or want to run the
  /// program autonomously using artificial intelligence.
  /// By saving the entire query including this as a log,
  /// the DB history is recorded.
  Query({
    required this.target,
    required this.type,
    this.addData,
    this.csvText,
    this.overrideData,
    this.template,
    this.queryNode,
    this.sortObj,
    this.offset,
    this.startAfter,
    this.endBefore,
    this.renameBefore,
    this.renameAfter,
    this.limit,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.serialKey,
    this.resetSerial = false,
    this.mergeQueryParams,
    this.aggregations,
    this.joins,
    this.groupBy,
    this.copyTo,
    this.maskFields,
    this.maskValue,
    this.addMissingFields = true,
    this.skipDuplicateKeys,
    this.withWarnings = false,
    this.resultFields,
    this.maxResultBytes,
    this.updates,
    this.matchKeys,
    this.text,
    this.textFields,
    this.cause,
  }) {
    if (resultFields != null && resultFields!.isEmpty) {
      throw ArgumentError("resultFields must not be empty.");
    }
    if (maxResultBytes != null && maxResultBytes! < 0) {
      throw ArgumentError("maxResultBytes must be 0 or greater.");
    }
    for (final (String name, List<dynamic>? value) in [
      ("updates", updates),
      ("matchKeys", matchKeys),
      ("textFields", textFields),
    ]) {
      if (value != null && value.isEmpty) {
        throw ArgumentError("$name must not be empty.");
      }
    }
  }

  /// (en) Restore this object from the dictionary.
  ///
  /// (ja) このオブジェクトを辞書から復元します。
  ///
  /// * [src] : A dictionary made with toDict of this class.
  factory Query.fromDict(Map<String, dynamic> src) {
    final EnumQueryType type = QueryFormatError.parseEnum(
      EnumQueryType.values,
      QueryFormatError.require(src, "type", "Query"),
      "Query.type",
    );
    final dynamic target = QueryFormatError.require(src, "target", "Query");
    if (target is! String) throw _wrongKind("target", "a string");
    final Map<String, dynamic>? mqp = _map(src, "mergeQueryParams");
    final Map<String, dynamic>? queryNode = _map(src, "queryNode");
    final Map<String, dynamic>? sortObj = _map(src, "sortObj");
    final Map<String, dynamic>? cause = _map(src, "cause");
    // 要素の種類は、その項目を使うクエリでだけ調べる。他のクエリでは無視される。
    final List<Map<String, dynamic>>? addData = _maps(
      src,
      "addData",
      checksItems: const {
        EnumQueryType.add,
        EnumQueryType.clearAdd,
        EnumQueryType.upsert,
      }.contains(type),
    );
    return Query(
      target: target,
      type: type,
      addData: addData != null
          ? UtilNonFinite.decodeItems(src["addData"])
          : null,
      csvText: _value(src, "csvText", "a string"),
      overrideData: UtilNonFinite.decodeMap(_map(src, "overrideData")),
      template: UtilNonFinite.decodeMap(_map(src, "template")),
      queryNode: queryNode != null ? QueryNode.fromDict(queryNode) : null,
      sortObj: sortObj != null ? AbstractSort.fromDict(sortObj) : null,
      offset: _value(src, "offset", "an integer"),
      startAfter: UtilNonFinite.decodeMap(_map(src, "startAfter")),
      endBefore: UtilNonFinite.decodeMap(_map(src, "endBefore")),
      renameBefore: _value(src, "renameBefore", "a string"),
      renameAfter: _value(src, "renameAfter", "a string"),
      limit: _value(src, "limit", "an integer"),
      returnData: _bool(src, "returnData") ?? false,
      mustAffectAtLeastOne: _bool(src, "mustAffectAtLeastOne") ?? true,
      serialKey: _value(src, "serialKey", "a string"),
      resetSerial: _bool(src, "resetSerial") ?? false,
      mergeQueryParams: mqp != null ? MergeQueryParams.fromDict(mqp) : null,
      aggregations: _maps(
        src,
        "aggregations",
      )?.map(Aggregation.fromDict).toList(),
      joins: _maps(src, "joins")?.map(AggregateJoin.fromDict).toList(),
      groupBy: _maps(src, "groupBy")?.map(AggregateGroupKey.fromDict).toList(),
      copyTo: _value(src, "copyTo", "a string"),
      maskFields: _strings(
        src,
        "maskFields",
        checksItems: type == EnumQueryType.mask,
      ),
      maskValue: UtilNonFinite.decode(src["maskValue"]),
      addMissingFields: _bool(src, "addMissingFields") ?? true,
      skipDuplicateKeys: _strings(
        src,
        "skipDuplicateKeys",
        checksItems: type == EnumQueryType.add || type == EnumQueryType.addCsv,
      ),
      withWarnings: src["withWarnings"] == true,
      resultFields: _strings(src, "resultFields"),
      maxResultBytes: _value(src, "maxResultBytes", "an integer"),
      updates: _maps(src, "updates")?.map(FieldUpdate.fromDict).toList(),
      matchKeys: _strings(src, "matchKeys"),
      text: _value(src, "text", "a string"),
      textFields: _strings(src, "textFields"),
      cause: cause == null || cause.isEmpty ? null : Cause.fromDict(cause),
    );
  }

  /// JSONの値を取り出す。種類が違う場合は、理由の分かる例外にする。
  static T? _value<T>(Map<String, dynamic> src, String key, String kind) {
    return QueryFormatError.value<T?>(src, key, "Query", kind);
  }

  static bool? _bool(Map<String, dynamic> src, String key) =>
      _value(src, key, "true or false");

  static Map<String, dynamic>? _map(Map<String, dynamic> src, String key) =>
      _value(src, key, "a map");

  static List<Map<String, dynamic>>? _maps(
    Map<String, dynamic> src,
    String key, {
    bool checksItems = true,
  }) => _list(src, key, "a list of maps", checksItems);

  static List<String>? _strings(
    Map<String, dynamic> src,
    String key, {
    bool checksItems = true,
  }) => _list(src, key, "a list of strings", checksItems);

  static List<T>? _list<T>(
    Map<String, dynamic> src,
    String key,
    String kind,
    bool checksItems,
  ) {
    final List<dynamic>? v = _value(src, key, kind);
    if (v == null) return null;
    if (!checksItems) return null;
    if (!v.every((e) => e is T)) {
      throw _wrongKind(key, kind);
    }
    return v.cast<T>();
  }

  static QueryFormatError _wrongKind(String key, String kind) =>
      QueryFormatError("Query.$key", null, [], "Query.$key: must be $kind.");

  @override
  Map<String, dynamic> toDict() {
    return {
      "className": className,
      "version": version,
      "target": target,
      "type": type.name,
      "addData": addData != null
          ? (UtilNonFinite.encode(addData) as List).cast<Map<String, dynamic>>()
          : null,
      "csvText": csvText,
      "overrideData": UtilNonFinite.encode(overrideData),
      "template": UtilNonFinite.encode(template),
      "queryNode": queryNode?.toDict(),
      "sortObj": sortObj?.toDict(),
      "offset": offset,
      "startAfter": UtilNonFinite.encode(startAfter),
      "endBefore": UtilNonFinite.encode(endBefore),
      "renameBefore": renameBefore,
      "renameAfter": renameAfter,
      "limit": limit,
      "returnData": returnData,
      "mustAffectAtLeastOne": mustAffectAtLeastOne,
      "serialKey": serialKey,
      "resetSerial": resetSerial,
      "mergeQueryParams": mergeQueryParams?.toDict(),
      "aggregations": aggregations?.map((e) => e.toDict()).toList(),
      "joins": joins?.map((e) => e.toDict()).toList(),
      "groupBy": groupBy?.map((e) => e.toDict()).toList(),
      "copyTo": copyTo,
      "maskFields": maskFields == null ? null : [...maskFields!],
      "maskValue": UtilNonFinite.encode(maskValue),
      "addMissingFields": addMissingFields,
      "skipDuplicateKeys": skipDuplicateKeys == null
          ? null
          : [...skipDuplicateKeys!],
      "withWarnings": withWarnings,
      "resultFields": resultFields == null ? null : [...resultFields!],
      "maxResultBytes": maxResultBytes,
      "updates": updates?.map((e) => e.toDict()).toList(),
      "matchKeys": matchKeys == null ? null : [...matchKeys!],
      "text": text,
      "textFields": textFields == null ? null : [...textFields!],
      "cause": cause?.toDict(),
    };
  }

  @override
  Query clone() {
    return Query.fromDict(toDict());
  }
}
