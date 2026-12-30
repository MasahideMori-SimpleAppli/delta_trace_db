import 'package:file_state_manager/file_state_manager.dart';

import 'package:delta_trace_db/delta_trace_db.dart';

/// (en) A builder class for easily constructing queries.
/// In addition to constructors for creating each query,
/// there are methods for dynamically changing the paging parameters.
///
/// (ja) クエリを簡単に組み立てるためのビルダークラスです。
/// 各クエリを作成するためのコンストラクタの他に、
/// ページング用のパラメータを動的に変更するためのメソッドがあります。
///
/// Paging setting methods
/// - [setOffset]
/// - [setStartAfter]
/// - [setEndBefore]
/// - [setLimit]
class QueryBuilder {
  String target;
  EnumQueryType type;
  List<CloneableFile>? addData;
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
  bool returnData = false;
  bool mustAffectAtLeastOne = true;
  String? serialKey;
  bool resetSerial = false;
  MergeQueryParams? mergeQueryParams;
  List<Aggregation>? aggregations;
  List<AggregateJoin>? joins;
  List<AggregateGroupKey>? groupBy;
  String? copyTo;
  List<String>? maskFields;
  dynamic maskValue;
  bool addMissingFields = true;
  List<String>? skipDuplicateKeys;
  bool withWarnings = false;
  List<String>? resultFields;
  int? maxResultBytes;
  List<FieldUpdate>? updates;
  List<String>? matchKeys;
  String? text;
  List<String>? textFields;
  Cause? cause;

  /// (en) Adds an item to the specified collection.
  /// If the specified collection does not already exist,
  /// it will be created automatically.
  ///
  /// (ja) 指定されたコレクションに要素を追加します。
  /// 指定されたコレクションがまだ存在しない場合はコレクションが自動で作成されます。
  ///
  /// * [target] : The collection name in DB.
  /// * [addData] : Data specified when performing an add operation.
  /// Typically, this is assigned the list that results from calling toDict on
  /// a subclass of ClonableFile.
  /// * [returnData] : If true, return the changed objs.
  /// If serialKey is set, the object will be returned with
  /// the serial number added.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [serialKey] : If not null, the add query will assign a unique serial
  /// number (integer value) to the specified key.
  /// This value is unique per collection.
  /// Note that only variables directly under the class can be specified as
  /// keys, not nested fields.
  /// * [skipDuplicateKeys] : If set, items whose values of all these keys are
  /// equal to those of an existing item (or of an earlier item to add) are
  /// not added. An item in which a key is missing or null is always added.
  /// Nested fields can be specified with "." (e.g. address.city). The serial
  /// key cannot be specified. This does not guarantee uniqueness, because
  /// other queries can still create duplicates. If permissions are used, the
  /// search or searchOne permission on the target is also required.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.add({
    required this.target,
    required List<CloneableFile> this.addData,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.serialKey,
    this.skipDuplicateKeys,
    this.cause,
  }) : type = EnumQueryType.add;

  /// (en) Overwrites the parameters of all objects in the specified collection
  /// that match the conditions.
  /// Parameters not specified for overwriting remain unchanged.
  ///
  /// (ja) 指定されたコレクションのうち、条件にマッチする全てのオブジェクトのパラメータを
  /// 上書きします。上書き対象に指定していないパラメータは変化しません。
  ///
  /// * [target] : The collection name in DB.
  /// * [queryNode] : This is the node object used for the search.
  /// You can build queries by combining the various nodes defined in
  /// comparison_node.dart.
  /// * [overrideData] : This is not a serialized version of the full class,
  /// but a dictionary containing only the parameters you want to update.
  /// The parameters directly below will be updated.
  /// For example, if the original data is {"a": 0, "b": {"c": 1}},
  /// and you update it by data of {"b": {"d": 2}},
  /// the result will be {"a": 0, "b": {"d": 2}}.
  /// * [returnData] : If true, return the changed objs.
  /// * [sortObj] : An object for sorting the return values.
  ///   - SingleSort or MultiSort can be used.
  ///   - Optional. If omitted, results will be returned in the order
  ///   they were added to the database.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.update({
    required this.target,
    required QueryNode this.queryNode,
    required Map<String, dynamic> this.overrideData,
    this.returnData = false,
    this.sortObj,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.update;

  /// (en) Overwrites the parameters of one object in the specified collection
  /// that matches the conditions. Parameters not specified for overwriting
  /// remain unchanged.
  ///
  /// (ja) 指定されたコレクションのうち、条件にマッチする１つのオブジェクトのパラメータを
  /// 上書きします。上書き対象に指定していないパラメータは変化しません。
  ///
  /// * [target] : The collection name in DB.
  /// * [queryNode] : This is the node object used for the search.
  /// You can build queries by combining the various nodes defined in
  /// comparison_node.dart.
  /// * [overrideData] : This is not a serialized version of the full class,
  /// but a dictionary containing only the parameters you want to update.
  /// The parameters directly below will be updated.
  /// For example, if the original data is {"a": 0, "b": {"c": 1}},
  /// and you update it by data of {"b": {"d": 2}},
  /// the result will be {"a": 0, "b": {"d": 2}}.
  /// * [returnData] : If true, return the changed objs.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.updateOne({
    required this.target,
    required QueryNode this.queryNode,
    required Map<String, dynamic> this.overrideData,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.updateOne;

  /// (en) Deletes all objects in the specified collection that match
  /// the specified criteria.
  ///
  /// (ja) 指定されたコレクションのうち、条件にマッチするオブジェクトを全て削除します。
  ///
  /// * [target] : The collection name in DB.
  /// * [queryNode] : This is the node object used for the search.
  /// You can build queries by combining the various nodes defined in
  /// comparison_node.dart.
  /// * [returnData] : If true, return the changed objs.
  /// * [sortObj] : An object for sorting the return values.
  ///   - SingleSort or MultiSort can be used.
  ///   - Optional. If omitted, results will be returned in the order
  ///   they were added to the database.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.delete({
    required this.target,
    required QueryNode this.queryNode,
    this.returnData = false,
    this.sortObj,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.delete;

  /// (en) Deletes only one object that matches the specified criteria from
  /// the specified collection.
  ///
  /// (ja) 指定されたコレクションのうち、条件にマッチするオブジェクトを１件だけ削除します。
  ///
  /// * [target] : The collection name in DB.
  /// * [queryNode] : This is the node object used for the search.
  /// You can build queries by combining the various nodes defined in
  /// comparison_node.dart.
  /// * [returnData] : If true, return the changed objs.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.deleteOne({
    required this.target,
    required QueryNode this.queryNode,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.deleteOne;

  /// (en) Gets objects from the specified collection that match
  /// the specified criteria.
  ///
  /// (ja) 指定されたコレクションから、条件にマッチするオブジェクトを取得します。
  ///
  /// * [target] : The collection name in DB.
  /// * [queryNode] : This is the node object used for the search.
  /// You can build queries by combining the various nodes defined in
  /// comparison_node.dart.
  /// * [sortObj] : An object for sorting the return values.
  ///   - SingleSort or MultiSort can be used.
  ///   - Optional. If omitted, results will be returned in the order
  ///   they were added to the database.
  /// * [offset] : Offset for front-end paging support.
  /// If specified, data from the specified offset onwards will be retrieved.
  /// * [startAfter] : If you pass in a serialized version of a search result
  /// object, the search will return results from objects after that object,
  /// and if an offset is specified, it will be ignored.
  /// This does not work if there are multiple identical objects because it
  /// compares the object values, and is slightly slower than specifying an
  /// offset, but it works fine even if new objects are added during the search.
  /// * [endBefore] : If you pass in a serialized version of a search result
  /// object, the search will return results from the object before that one,
  /// but it is ignored if offset or startAfter is specified.
  /// This does not work if there are multiple identical objects because it
  /// compares the object values, and is slightly slower than specifying an
  /// offset, but it works fine even if new objects are added during the search.
  /// * [limit] : The maximum number of search results.
  ///   - With offset/startAfter: returns up to [limit] items after the
  ///   specified position.
  ///   - With endBefore: returns up to [limit] items before the specified
  ///   position.
  ///   - If no offset/startAfter/endBefore is specified, the first [limit]
  ///   items in addition order are returned.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.search({
    required this.target,
    required QueryNode this.queryNode,
    this.sortObj,
    this.offset,
    this.startAfter,
    this.endBefore,
    this.limit,
    this.cause,
  }) : type = EnumQueryType.search;

  /// (en) Gets objects from the specified collection that match
  /// the specified criteria.
  /// It is faster than a "search query" when searching for a single item
  /// because the search stops once a hit is found.
  ///
  /// (ja) 指定されたコレクションから、条件にマッチするオブジェクトを取得します。
  /// 1件のヒットがあった時点で探索を打ち切るため、
  /// 単一のアイテムを検索する場合はsearchよりも高速に動作します。
  ///
  /// * [target] : The collection name in DB.
  /// * [queryNode] : This is the node object used for the search.
  /// You can build queries by combining the various nodes defined in
  /// comparison_node.dart.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.searchOne({
    required this.target,
    required QueryNode this.queryNode,
    this.cause,
  }) : type = EnumQueryType.searchOne;

  /// (en) Gets all items in the specified collection.
  /// If a limit(limit, offset, startAfter, endBefore, limit) is set,
  /// items from the specified location and quantity will be retrieved from
  /// all items.
  ///
  /// (ja) 指定されたコレクションの全てのアイテムを取得します。
  /// 制限(limit, offset, startAfter, endBefore, limit)をかけた場合は、
  /// 全てのアイテムから指定の位置と量のアイテムを取得します。
  ///
  /// * [target] : The collection name in DB.
  /// * [sortObj] : An object for sorting the return values.
  ///   - SingleSort or MultiSort can be used.
  ///   - Optional. If omitted, results will be returned in the order
  ///   they were added to the database.
  /// * [offset] : Offset for front-end paging support.
  /// If specified, data from the specified offset onwards will be retrieved.
  /// * [startAfter] : If you pass in a serialized version of a search result
  /// object, the search will return results from objects after that object,
  /// and if an offset is specified, it will be ignored.
  /// This does not work if there are multiple identical objects because it
  /// compares the object values, and is slightly slower than specifying an
  /// offset, but it works fine even if new objects are added during the search.
  /// * [endBefore] : If you pass in a serialized version of a search result
  /// object, the search will return results from the object before that one,
  /// but it is ignored if offset or startAfter is specified.
  /// This does not work if there are multiple identical objects because it
  /// compares the object values, and is slightly slower than specifying an
  /// offset, but it works fine even if new objects are added during the search.
  /// * [limit] : The maximum number of search results.
  ///   - With offset/startAfter: returns up to [limit] items after the
  ///   specified position.
  ///   - With endBefore: returns up to [limit] items before the specified
  ///   position.
  ///   - If no offset/startAfter/endBefore is specified, the first [limit]
  ///   items in addition order are returned.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.getAll({
    required this.target,
    this.sortObj,
    this.offset,
    this.startAfter,
    this.endBefore,
    this.limit,
    this.cause,
  }) : type = EnumQueryType.getAll;

  /// (en) Formats the contents of the specified collection to match the
  /// specified template.
  /// Fields not present in the template will be removed,
  /// and fields that are only present in the template will be added
  /// with the template's value as their initial value.
  ///
  /// (ja) 指定されたコレクションの内容を、指定したテンプレートに一致するように整形します。
  /// テンプレートに存在しないフィールドは削除され、テンプレートにのみ存在するフィールドは、
  /// テンプレートの値を初期値として追加されます。
  ///
  /// * [target] : The collection name in DB.
  /// * [template] : Specify this when changing the structure of the DB class.
  /// Fields that do not exist in the existing structure but exist in the
  /// template will be added with the template value as the initial value.
  /// Fields that do not exist in the template will be deleted.
  /// Usually, you pass a dictionary created by converting CloneableFile to
  /// Map (call toDict).
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.conformToTemplate({
    required this.target,
    required Map<String, dynamic> this.template,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.conformToTemplate;

  /// (en) Renames a specific field in the specified collection.
  ///
  /// (ja) 指定されたコレクションの特定のフィールドの名前を変更します。
  ///
  /// * [target] : The collection name in DB.
  /// * [renameBefore] : The old variable name when querying for a rename.
  /// * [renameAfter] : The new name of the variable when querying for a rename.
  /// * [returnData] : If true, return the changed objs.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.renameField({
    required this.target,
    required String this.renameBefore,
    required String this.renameAfter,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.renameField;

  /// (en) Gets the number of elements in the specified collection.
  ///
  /// (ja) 指定されたコレクションの要素数を取得します。
  ///
  /// * [target] : The collection name in DB.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.count({required this.target, this.cause})
    : type = EnumQueryType.count;

  /// (en) Calculates aggregations such as count, sum, min, max and mean
  /// for the items that match the criteria.
  /// Without [groupBy], the result is returned as a single map in
  /// QueryResult.result, whose keys are the Aggregation.outputKey values.
  /// With [groupBy], QueryResult.result contains one map per group, which has
  /// the AggregateGroupKey.outputKey values followed by the aggregation
  /// results. The groups are in the order in which they first appear,
  /// or sorted by [sortObj].
  /// QueryResult.hitCount is the number of matched items.
  /// If a value cannot be converted or a join fails, the query fails.
  /// Security: treat the aggregate permission as equivalent to read (search)
  /// access. Even though no items are returned, the contents can be discovered,
  /// e.g. by repeating count_ with FieldStartsWith while extending the prefix
  /// one character at a time, and min_ / max_ and the group keys return
  /// field values directly. With [joins], the executing user also needs the
  /// search or searchOne permission on each joined collection.
  ///
  /// (ja) 条件に一致するアイテムについて、件数・合計・最小・最大・平均などの
  /// 集計を計算します。
  /// [groupBy] がない場合、結果は QueryResult.result に1つのマップとして返され、
  /// そのキーは Aggregation.outputKey の値です。
  /// [groupBy] がある場合、QueryResult.result にはグループごとに1つのマップが入り、
  /// AggregateGroupKey.outputKey の値と、それに続く集計結果を持ちます。
  /// グループは最初に現れた順、または [sortObj] で並べ替えた順になります。
  /// QueryResult.hitCount は条件に一致した件数です。
  /// 値を変換できない場合や結合に失敗した場合、クエリは失敗します。
  /// セキュリティ：aggregate の権限は、読み取り（search）の権限と同等に扱って
  /// ください。アイテム自体は返されませんが、例えば FieldStartsWith の前方一致を
  /// 1文字ずつ伸ばしながら count_ を繰り返すことで内容を特定できます。
  /// また、min_ / max_ とグループキーはフィールドの値をそのまま返します。
  /// [joins] を使う場合、実行するユーザーは結合する各コレクションについても
  /// search または searchOne の権限が必要です。
  ///
  /// * [target] : The collection name in DB.
  /// * [aggregations] : The aggregation definitions.
  /// * [queryNode] : This is the node object used for the search.
  /// If null, all items are targeted. With [joins], it is evaluated on the
  /// joined items, so the fields of joined items can be specified as
  /// "alias.field".
  /// * [joins] : The items of other collections joined to each item.
  /// See AggregateJoin.
  /// * [groupBy] : The keys used to group the items. See AggregateGroupKey.
  /// * [sortObj] : Used only with [groupBy]. Sorts the result maps.
  /// Specify the output keys of the group keys or aggregations as the fields.
  /// Output keys that contain a dot cannot be specified, so set an alias.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.aggregate({
    required this.target,
    required List<Aggregation> this.aggregations,
    this.queryNode,
    this.joins,
    this.groupBy,
    this.sortObj,
    this.cause,
  }) : type = EnumQueryType.aggregate;

  /// (en) This query empties the contents of the specified collection.
  ///
  /// (ja) このクエリは指定したコレクションの内容を空にします。
  ///
  /// * [target] : The collection name in DB.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [resetSerial] : If true, resets the managed serial number to 0 on
  /// a clear or clearAdd query.
  /// It is not reset if the query fails because 0 objects are affected
  /// (see [mustAffectAtLeastOne]).
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.clear({
    required this.target,
    this.mustAffectAtLeastOne = true,
    this.resetSerial = false,
    this.cause,
  }) : type = EnumQueryType.clear;

  /// (en) Clears the specified collection and then add data.
  ///
  /// (ja) 指定されたコレクションをclearした後、dataをAddします。
  ///
  /// * [target] : The collection name in DB.
  /// * [addData] : Data specified when performing an add operation.
  /// Typically, this is assigned the list that results from calling toDict on
  /// a subclass of ClonableFile.
  /// * [returnData] : If true, return the changed objs.
  /// If serialKey is set, the object will be returned with
  /// the serial number added.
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
  /// a clear or clearAdd query.
  /// It is not reset if the query fails because 0 objects are affected
  /// (see [mustAffectAtLeastOne]).
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.clearAdd({
    required this.target,
    required List<CloneableFile> this.addData,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.serialKey,
    this.resetSerial = false,
    this.cause,
  }) : type = EnumQueryType.clearAdd;

  /// (en) Adds the items converted from CSV text to the specified collection.
  /// The first record is the header, and each following record becomes
  /// an item of {column name: cell text}. All values are added as strings.
  /// See UtilCsv for the CSV format.
  /// If the specified collection does not already exist,
  /// it will be created automatically.
  /// If the CSV is invalid, the query fails and nothing is changed.
  ///
  /// (ja) CSV のテキストから変換した要素を指定されたコレクションに追加します。
  /// 最初のレコードをヘッダーとし、以降の各レコードを {列名: セルの文字列} の
  /// 要素として追加します。値は全て文字列のままです。
  /// CSV の形式は UtilCsv を参照してください。
  /// 指定されたコレクションがまだ存在しない場合はコレクションが自動で作成されます。
  /// CSV が不正な場合はクエリが失敗し、何も変更されません。
  ///
  /// * [target] : The collection name in DB.
  /// * [csvText] : The CSV text to add.
  /// * [returnData] : If true, return the changed objs.
  /// If serialKey is set, the object will be returned with
  /// the serial number added.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [serialKey] : If not null, the add query will assign a unique serial
  /// number (integer value) to the specified key.
  /// This value is unique per collection.
  /// The key must be one of the CSV column names.
  /// * [skipDuplicateKeys] : If set, items whose values of all these keys are
  /// equal to those of an existing item (or of an earlier item to add) are
  /// not added. An item in which a key is missing or null is always added.
  /// Nested fields can be specified with "." (e.g. address.city). The serial
  /// key cannot be specified. This does not guarantee uniqueness, because
  /// other queries can still create duplicates. If permissions are used, the
  /// search or searchOne permission on the target is also required.
  /// An empty cell is an empty string, not null, so empty cells are equal to
  /// each other. All values are strings, so they are never equal to existing
  /// numbers.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.addCsv({
    required this.target,
    required String this.csvText,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.serialKey,
    this.skipDuplicateKeys,
    this.cause,
  }) : type = EnumQueryType.addCsv;

  /// (en) Clears the specified collection and then adds the items converted
  /// from CSV text.
  /// The first record is the header, and each following record becomes
  /// an item of {column name: cell text}. All values are added as strings.
  /// See UtilCsv for the CSV format.
  /// If the CSV is invalid, the query fails and nothing is changed.
  ///
  /// (ja) 指定されたコレクションを clear した後、CSV のテキストから変換した要素を
  /// 追加します。
  /// 最初のレコードをヘッダーとし、以降の各レコードを {列名: セルの文字列} の
  /// 要素として追加します。値は全て文字列のままです。
  /// CSV の形式は UtilCsv を参照してください。
  /// CSV が不正な場合はクエリが失敗し、何も変更されません。
  ///
  /// * [target] : The collection name in DB.
  /// * [csvText] : The CSV text to add.
  /// * [returnData] : If true, return the changed objs.
  /// If serialKey is set, the object will be returned with
  /// the serial number added.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// As with clearAdd, the number of affected objects is the number of
  /// cleared objects plus the number of added objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [serialKey] : If not null, the add query will assign a unique serial
  /// number (integer value) to the specified key.
  /// This value is unique per collection.
  /// The key must be one of the CSV column names.
  /// * [resetSerial] : If true, resets the managed serial number to 0.
  /// It is not reset if the query fails because 0 objects are affected
  /// (see [mustAffectAtLeastOne]).
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.clearAddCsv({
    required this.target,
    required String this.csvText,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.serialKey,
    this.resetSerial = false,
    this.cause,
  }) : type = EnumQueryType.clearAddCsv;

  /// (en) Deletes the specified collection.
  /// This query is special because it deletes the collection itself.
  /// Therefore, it cannot be included as part of a transaction query.
  /// Additionally, any callbacks associated with the target collection will
  /// not be called when executed.
  /// This is a maintenance function for administrators who need to change
  /// the database structure.
  /// Typically, the database should be designed so that it never needs to be
  /// called.
  ///
  /// (ja) 指定されたコレクションを削除します。
  /// このクエリは特殊で、コレクションそのものが削除されるため
  /// トランザクションクエリの一部として含めることはできません。
  /// また、実行時には対象のコレクションに紐付いたコールバックも呼ばれません。
  /// これはDBの構造変更が必要な管理者のためのメンテナンス機能であり、
  /// 通常はこれを呼び出さないでも問題ない設計にしてください。
  ///
  /// * [target] : The collection name in DB.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.removeCollection({
    required this.target,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.removeCollection;

  /// (en) Merges collections according to the specified template and
  /// creates a new collection.
  /// This query is special and cannot be included as part of a
  /// transaction query.
  /// Also, any callbacks associated with the target collection will not be
  /// called when it is executed.
  /// This is a maintenance function for administrators who need to change
  /// the database structure.
  /// Normally, you should design your database so that it does not need to
  /// be called.
  ///
  /// (ja) 指定されたテンプレートに沿ってコレクションをマージし、
  /// 新しいコレクションを作成します。
  /// このクエリは特殊で、トランザクションクエリの一部として含めることはできません。
  /// また、実行時には対象のコレクションに紐付いたコールバックも呼ばれません。
  /// これはDBの構造変更が必要な管理者のためのメンテナンス機能であり、
  /// 通常はこれを呼び出さないでも問題ない設計にしてください。
  ///
  /// * [mergeQueryParams] : Parameter object specifically for merge queries.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.merge({
    required this.mergeQueryParams,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.merge,
       target = mergeQueryParams!.base;

  /// (en) Copies the specified collection under a new name.
  /// All items are deep copied and the current serial number is inherited.
  /// Listeners are not copied.
  /// The query fails if the target does not exist or if a collection named
  /// [copyTo] already exists.
  /// This query cannot be included as part of a transaction query.
  /// The executing user needs the search or searchOne permission on the
  /// target, and the copyCollection permission on [copyTo].
  ///
  /// (ja) 指定されたコレクションを別名で複製します。
  /// 全ての要素がディープコピーされ、現在のシリアルナンバーも引き継がれます。
  /// リスナーは複製されません。
  /// 複製元が存在しない場合や、[copyTo] のコレクションが既に存在する場合は失敗します。
  /// このクエリはトランザクションクエリの一部として含めることはできません。
  /// 実行には、[target] の search または searchOne の権限と、
  /// [copyTo] の copyCollection の権限が必要です。
  ///
  /// * [target] : The name of the collection to copy.
  /// * [copyTo] : The name of the new collection.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.copyCollection({
    required this.target,
    required String this.copyTo,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.copyCollection;

  /// (en) Overwrites the specified fields of all items with a single value,
  /// e.g. to hide personal information.
  /// The original values cannot be restored,
  /// so copy the collection first if they are still needed.
  /// The query fails without changing anything if a specified field does not
  /// exist in any item. If both a field and its nested field are specified,
  /// the whole field is masked.
  /// If the parent of a nested field is not a map (e.g. address is a string
  /// for address.city), the parent is replaced with a map that contains only
  /// the masked field, because it may contain the information to hide.
  /// The inside of a list is not searched; specify the list itself.
  ///
  /// (ja) 全ての要素の指定フィールドを、1つの値で上書きします。
  /// 個人情報を隠す場合などに使用します。
  /// 元の値は復元できないため、必要な場合は先にコレクションを複製してください。
  /// どの要素にも存在しないフィールドが指定された場合は、何も変更せずに失敗します。
  /// フィールドとその内側のフィールドが両方指定された場合は、外側の全体をマスクします。
  /// ネストしたフィールドの親がマップではない場合（address.city に対して address が
  /// 文字列の場合など）は、隠すべき情報が含まれている可能性があるため、
  /// 親をマスク済みのフィールドのみを持つマップに置き換えます。
  /// リストの内側は探索されないため、リスト自体を指定してください。
  ///
  /// * [target] : The collection name in DB.
  /// * [maskFields] : The fields to mask.
  /// Nested fields can be specified with "." (e.g. address.city).
  /// * [maskValue] : The value written to the fields.
  /// Any JSON serializable value.
  /// * [addMissingFields] : If true, the fields are also added to the items
  /// that do not have them, and the masked fields are moved to the end of every
  /// item, so that neither the keys nor their order reveal which items had a
  /// value. If false, items without the field are left unchanged.
  /// A nested field whose parent is null is treated as missing.
  /// * [returnData] : If true, return the changed objs.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.mask({
    required this.target,
    required List<String> this.maskFields,
    required this.maskValue,
    this.addMissingFields = true,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.mask;

  /// (en) Gets the names of all fields used in the specified collection.
  /// All items are scanned, so fields that only some items have are included.
  /// QueryResult.result contains one map, {"keys": [...]}, whose list is in
  /// the order in which the fields first appear.
  /// Nested fields are also included, joined with "."
  /// (e.g. address, address.city). The inside of a list is not searched.
  ///
  /// (ja) 指定されたコレクションで使われている全てのフィールドの名前を取得します。
  /// 全ての要素を走査するため、一部の要素だけが持つフィールドも含まれます。
  /// QueryResult.result には {"keys": [...]} という1つのマップが入り、
  /// リストはフィールドが最初に現れた順になります。
  /// ネストしたフィールドも "." で連結して含まれます（例: address, address.city）。
  /// リストの内側は探索されません。
  ///
  /// * [target] : The collection name in DB.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  QueryBuilder.getKeys({required this.target, this.cause})
    : type = EnumQueryType.getKeys;

  /// (en) Gets the overview of a collection, or of all collections.
  /// QueryResult.result contains one map for each collection:
  /// {"collection", "length" (number of items),
  /// "scanned" (number of scanned items),
  /// "fields": [{"name", "count" (items that have the field),
  /// "types": {type name: number}, "examples": [up to 5 different values],
  /// "isAllValues" (true if there are no other values)}],
  /// "isFieldsTruncated" (true if there are more than 200 fields)}.
  /// If permissions are used, "*" returns only the collections with the
  /// getSchema permission, and the examples are returned only with the search
  /// or searchOne permission.
  /// The examples can contain personal information. To leave them out, e.g.
  /// before sending the result to an external AI service, execute the query
  /// with only the getSchema permission.
  /// For a list, only the values directly in it that are not a map or list are
  /// used for "examples" and "isAllValues".
  ///
  /// (ja) コレクションの概要、または全てのコレクションの概要を取得します。
  /// QueryResult.result には、コレクションごとに1つのマップが入ります。
  /// 権限を使う場合、"*" は getSchema の権限があるコレクションだけを返し、
  /// 値の例は search または searchOne の権限がある場合だけ返します。
  /// 値の例には、個人情報が含まれることがあります。外部のAIサービスに渡す場合など、
  /// 例を含めたくないときは、getSchema の権限だけでクエリを実行してください。
  /// リストでは、直下にある、マップとリスト以外の値だけを "examples" と
  /// "isAllValues" の対象にします。
  ///
  /// * [target] : The collection name in DB, or "*" for all collections.
  /// * [limit] : The maximum number of items to scan in each collection, not of
  /// items to return. They are taken from the whole collection. If null, all
  /// items are scanned. To see the first items themselves, use limit of getAll.
  /// * [cause] : Optional metadata for auditing or logging.
  QueryBuilder.getSchema({this.target = "*", this.limit, this.cause})
    : type = EnumQueryType.getSchema;

  /// (en) Changes parts of all items that match the condition, such as adding
  /// to a number or a list, or writing one nested field. Everything else in the
  /// items stays as it is. If a change cannot be applied to one of the items
  /// (e.g. append_ to a number), the query fails and nothing is changed.
  /// Unlike update, it can also remove fields (remove_), so it needs the patch
  /// permission.
  ///
  /// (ja) 条件に合う全ての要素の、一部だけを変更します。数への加算、リストへの追加、
  /// ネストした項目1つの書き換えなどができ、他の部分は変わりません。1件でも変更できないものが
  /// あれば（数値への append_ など）、クエリは失敗し、何も変わりません。
  /// update と違って項目を消すこともできるため（remove_）、patch の権限が必要です。
  ///
  /// * [target] : The collection name in DB.
  /// * [queryNode] : The condition of the items to change.
  /// * [updates] : The changes, applied in order.
  /// * [returnData] : If true, return the changed objs.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// * [cause] : Optional metadata for auditing or logging.
  QueryBuilder.patch({
    required this.target,
    required QueryNode this.queryNode,
    required List<FieldUpdate> this.updates,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.patch;

  /// (en) The same as [QueryBuilder.patch], but only the first item that
  /// matches is changed.
  ///
  /// (ja) [QueryBuilder.patch] と同じですが、条件に合う最初の1件だけを変更します。
  ///
  /// * [target] : The collection name in DB.
  /// * [queryNode] : The condition of the item to change.
  /// * [updates] : The changes, applied in order.
  /// * [returnData] : If true, return the changed objs.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// * [cause] : Optional metadata for auditing or logging.
  QueryBuilder.patchOne({
    required this.target,
    required QueryNode this.queryNode,
    required List<FieldUpdate> this.updates,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.patchOne;

  /// (en) For each item, if there is an item whose values of all [matchKeys]
  /// are equal, its fields are overwritten with those of the given item
  /// (the [serialKey] is kept). Otherwise, the item is added.
  /// In the result, hitCount is the number of the existing items that match the
  /// [matchKeys] (all of them are overwritten), and updateCount is that of the
  /// written items, so updateCount - hitCount is that of the added items.
  /// A map in a field is replaced as a whole. To change only a part of it, use
  /// [QueryBuilder.patch]. The query fails and
  /// changes nothing if a match key is missing, null or NaN, or if two or more
  /// items already have the same keys.
  ///
  /// (ja) 要素ごとに、[matchKeys] の値が全て等しい要素があれば、渡した項目で上書きします
  /// （[serialKey] は変えません）。無ければ追加します。結果の hitCount は [matchKeys] が
  /// 一致した既存の要素の数（全て上書きされます）、updateCount は書き込んだ数で、
  /// updateCount - hitCount が追加した数です。項目の値がマップの場合は、丸ごと置き換わります。
  /// 一部だけを変えるには、[QueryBuilder.patch] を使ってください。[matchKeys] の項目が無いか、null か NaN の
  /// 場合と、合う要素が既に2件以上ある場合は失敗し、何も変わりません。
  ///
  /// * [target] : The collection name in DB.
  /// * [addData] : The items to write.
  /// * [matchKeys] : The keys that identify an item.
  /// Nested fields can be specified with ".".
  /// * [serialKey] : If not null, a unique serial number is assigned to this key
  /// of the added items.
  /// * [returnData] : If true, return the changed objs.
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// * [cause] : Optional metadata for auditing or logging.
  QueryBuilder.upsert({
    required this.target,
    required List<CloneableFile> this.addData,
    required List<String> this.matchKeys,
    this.serialKey,
    this.returnData = false,
    this.mustAffectAtLeastOne = true,
    this.cause,
  }) : type = EnumQueryType.upsert;

  /// (en) Searches by words, and returns the closest items first.
  /// Upper and lower case, full and half width, and hiragana and katakana are
  /// not distinguished. Not all of the words have to be found, and rare words
  /// count more. QueryResult.scores has a value of up to 1.0 for each item.
  /// All items are scanned. It compares characters, not meanings, so "京都" also
  /// finds "東京都".
  ///
  /// (ja) 言葉で探し、近い順に返します。大文字と小文字、全角と半角、ひらがなとカタカナは
  /// 区別しません。全ての言葉が無くても見つかり、珍しい言葉ほど重く数えます。
  /// QueryResult.scores に、要素ごとの点（最大 1.0）が入ります。全ての要素を走査します。
  /// 意味ではなく文字を比べるため、「京都」で「東京都」も見つかります。
  ///
  /// * [target] : The collection name in DB.
  /// * [text] : The words to look for, up to 1000 characters.
  /// A sentence can also be used.
  /// Words with the same meaning can be joined with "|", such as "undo|cancel".
  /// * [textFields] : The fields to look in. If null, all strings in the items
  /// are used, including nested ones.
  /// * [queryNode] : Only the items that match this condition are searched.
  /// * [sortObj] : The order of the items with the same score.
  /// If null, items with shorter texts come first.
  /// * [offset] : The number of items to skip.
  /// * [limit] : The maximum number of items to return.
  /// hitCount is the number without this limit.
  /// * [cause] : Optional metadata for auditing or logging.
  QueryBuilder.searchText({
    required this.target,
    required String this.text,
    this.textFields,
    this.queryNode,
    this.sortObj,
    this.offset,
    this.limit,
    this.cause,
  }) : type = EnumQueryType.searchText;

  /// (en) This method can be used if you want to change only the search position.
  ///
  /// (ja) 検索位置だけを変更したい場合に利用できるメソッドです。
  ///
  /// * [newOffset] : Offset for front-end paging support.
  /// If specified, data from the specified offset onwards will be retrieved.
  QueryBuilder setOffset(int? newOffset) {
    offset = newOffset;
    return this;
  }

  /// (en) This method can be used if you want to change only the search position.
  ///
  /// (ja) 検索位置だけを変更したい場合に利用できるメソッドです。
  ///
  /// * [newStartAfter] : If you pass in a serialized version of a search result
  /// object, the search will return results from objects after that object,
  /// and if an offset is specified, it will be ignored.
  /// This does not work if there are multiple identical objects because it
  /// compares the object values, and is slightly slower than specifying an
  /// offset, but it works fine even if new objects are added during the search.
  QueryBuilder setStartAfter(Map<String, dynamic>? newStartAfter) {
    startAfter = newStartAfter;
    return this;
  }

  /// (en) This method can be used if you want to change only the search position.
  ///
  /// (ja) 検索位置だけを変更したい場合に利用できるメソッドです。
  ///
  /// * [newEndBefore] : If you pass in a serialized version of a search result
  /// object, the search will return results from the object before that one,
  /// but it is ignored if offset or startAfter is specified.
  /// This does not work if there are multiple identical objects because it
  /// compares the object values, and is slightly slower than specifying an
  /// offset, but it works fine even if new objects are added during the search.
  QueryBuilder setEndBefore(Map<String, dynamic>? newEndBefore) {
    endBefore = newEndBefore;
    return this;
  }

  /// (en) This method can be used if you want to change only the limit.
  ///
  /// (ja) limitだけを変更したい場合に利用できるメソッドです。
  ///
  /// * [newLimit] : The maximum number of search results.
  ///   - With offset/startAfter: returns up to [limit] items after the
  ///   specified position.
  ///   - With endBefore: returns up to [limit] items before the specified
  ///   position.
  ///   - If no offset/startAfter/endBefore is specified, the first [limit]
  ///   items in addition order are returned.
  QueryBuilder setLimit(int? newLimit) {
    limit = newLimit;
    return this;
  }

  /// (en) If true, probable mistakes in the query are returned in
  /// QueryResult.warnings. The query is executed even if there are warnings.
  ///
  /// (ja) true にすると、クエリの間違いと思われるものを QueryResult.warnings で返します。
  /// 警告がある場合も、クエリは実行されます。
  ///
  /// * [newWithWarnings] : The new value.
  QueryBuilder setWithWarnings([bool newWithWarnings = true]) {
    withWarnings = newWithWarnings;
    return this;
  }

  /// (en) Sets the fields of the items to return. Null returns all fields.
  ///
  /// (ja) 返す要素の項目を指定します。null なら全ての項目を返します。
  ///
  /// * [newResultFields] : The new value.
  QueryBuilder setResultFields(List<String>? newResultFields) {
    resultFields = newResultFields;
    return this;
  }

  /// (en) Sets the maximum size of QueryResult.result
  /// (JSON without spaces, in UTF-8).
  ///
  /// (ja) QueryResult.result の大きさ（空白の無いJSONの、UTF-8でのバイト数）の
  /// 上限を指定します。
  ///
  /// * [newMaxResultBytes] : The new value.
  QueryBuilder setMaxResultBytes(int? newMaxResultBytes) {
    maxResultBytes = newMaxResultBytes;
    return this;
  }

  /// (en) Commit the content and convert it into a query object.
  ///
  /// (ja) 内容を確定してクエリーオブジェクトに変換します。
  Query build() {
    List<Map<String, dynamic>>? mData = [];
    if (addData != null) {
      for (CloneableFile i in addData!) {
        mData.add(i.toDict());
      }
    } else {
      mData = null;
    }
    return Query(
      target: target,
      type: type,
      addData: mData,
      csvText: csvText,
      overrideData: overrideData,
      template: template,
      queryNode: queryNode,
      sortObj: sortObj,
      offset: offset,
      startAfter: startAfter,
      endBefore: endBefore,
      renameBefore: renameBefore,
      renameAfter: renameAfter,
      limit: limit,
      returnData: returnData,
      mustAffectAtLeastOne: mustAffectAtLeastOne,
      serialKey: serialKey,
      resetSerial: resetSerial,
      mergeQueryParams: mergeQueryParams,
      aggregations: aggregations,
      joins: joins,
      groupBy: groupBy,
      copyTo: copyTo,
      maskFields: maskFields,
      maskValue: maskValue,
      addMissingFields: addMissingFields,
      skipDuplicateKeys: skipDuplicateKeys,
      withWarnings: withWarnings,
      resultFields: resultFields,
      maxResultBytes: maxResultBytes,
      updates: updates,
      matchKeys: matchKeys,
      text: text,
      textFields: textFields,
      cause: cause,
    );
  }
}
