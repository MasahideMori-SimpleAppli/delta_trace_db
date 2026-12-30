import 'package:delta_trace_db/delta_trace_db.dart';

/// (en) A builder class for easily constructing queries.
/// This version differs from the normal QueryBuilder in that it passes a Map
/// directly without using a ClonableFile.
/// In addition to constructors for creating each query,
/// there are methods for dynamically changing the paging parameters.
///
/// (ja) クエリを簡単に組み立てるためのビルダークラスです。
/// このバージョンは通常のQueryBuilderと異なり、ClonableFileを使用せずにMapを直接渡します。
/// 各クエリを作成するためのコンストラクタの他に、
/// ページング用のパラメータを動的に変更するためのメソッドがあります。
///
/// Paging setting methods
/// - [setOffset]
/// - [setStartAfter]
/// - [setEndBefore]
/// - [setLimit]
class RawQueryBuilder extends QueryBuilder {
  List<Map<String, dynamic>>? rawAddData;

  /// (en) Adds an item to the specified collection.
  /// If the specified collection does not already exist,
  /// it will be created automatically.
  ///
  /// (ja) 指定されたコレクションに要素を追加します。
  /// 指定されたコレクションがまだ存在しない場合はコレクションが自動で作成されます。
  ///
  /// * [target] : The collection name in DB.
  /// * [rawAddData] : Data specified when performing an add operation.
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
  RawQueryBuilder.add({
    required super.target,
    required List<Map<String, dynamic>> this.rawAddData,
    super.returnData = false,
    super.mustAffectAtLeastOne,
    super.serialKey,
    super.skipDuplicateKeys,
    super.cause,
  }) : super.add(addData: []);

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
  RawQueryBuilder.update({
    required super.target,
    required super.queryNode,
    required super.overrideData,
    super.returnData = false,
    super.sortObj,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.update();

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
  RawQueryBuilder.updateOne({
    required super.target,
    required super.queryNode,
    required super.overrideData,
    super.returnData = false,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.updateOne();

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
  RawQueryBuilder.delete({
    required super.target,
    required super.queryNode,
    super.returnData = false,
    super.sortObj,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.delete();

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
  RawQueryBuilder.deleteOne({
    required super.target,
    required super.queryNode,
    super.returnData = false,
    super.mustAffectAtLeastOne = true,
    super.cause,
  }) : super.deleteOne();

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
  /// * [limit] : Use search type only.
  /// The maximum number of search results will be limited to this value.
  /// If specified together with offset or startAfter,
  /// limit number of objects after the specified object will be returned.
  /// If specified together with endBefore,
  /// limit number of objects before the specified object will be returned.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  RawQueryBuilder.search({
    required super.target,
    required super.queryNode,
    super.sortObj,
    super.offset,
    super.startAfter,
    super.endBefore,
    super.limit,
    super.cause,
  }) : super.search();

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
  RawQueryBuilder.searchOne({
    required super.target,
    required super.queryNode,
    super.cause,
  }) : super.searchOne();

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
  RawQueryBuilder.getAll({
    required super.target,
    super.sortObj,
    super.offset,
    super.startAfter,
    super.endBefore,
    super.limit,
    super.cause,
  }) : super.getAll();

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
  /// * [mustAffectAtLeastOne] : If true, the operation will be marked as
  /// failed if it affects 0 objects.
  /// If the operation is treated as a failure, the isSuccess flag of the
  /// returned QueryResult will be set to false.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  RawQueryBuilder.conformToTemplate({
    required super.target,
    required super.template,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.conformToTemplate();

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
  RawQueryBuilder.renameField({
    required super.target,
    required super.renameBefore,
    required super.renameAfter,
    super.returnData = false,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.renameField();

  /// (en) Gets the number of elements in the specified collection.
  ///
  /// (ja) 指定されたコレクションの要素数を取得します。
  ///
  /// * [target] : The collection name in DB.
  /// * [cause] : Optional metadata for auditing or logging.
  /// Useful in high-security environments or for autonomous AI programs
  /// to record the reason or initiator of a query.
  RawQueryBuilder.count({required super.target, super.cause}) : super.count();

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
  RawQueryBuilder.aggregate({
    required super.target,
    required super.aggregations,
    super.queryNode,
    super.joins,
    super.groupBy,
    super.sortObj,
    super.cause,
  }) : super.aggregate();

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
  RawQueryBuilder.clear({
    required super.target,
    super.mustAffectAtLeastOne,
    super.resetSerial,
    super.cause,
  }) : super.clear();

  /// (en) Clears the specified collection and then add data.
  ///
  /// (ja) 指定されたコレクションをclearした後、dataをAddします。
  ///
  /// * [target] : The collection name in DB.
  /// * [rawAddData] : Data specified when performing an add operation.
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
  RawQueryBuilder.clearAdd({
    required super.target,
    required List<Map<String, dynamic>> this.rawAddData,
    super.returnData = false,
    super.mustAffectAtLeastOne,
    super.serialKey,
    super.resetSerial,
    super.cause,
  }) : super.clearAdd(addData: []);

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
  RawQueryBuilder.removeCollection({
    required super.target,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.removeCollection();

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
  RawQueryBuilder.merge({
    required super.mergeQueryParams,
    super.mustAffectAtLeastOne = true,
    super.cause,
  }) : super.merge();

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
  RawQueryBuilder.copyCollection({
    required super.target,
    required super.copyTo,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.copyCollection();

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
  RawQueryBuilder.mask({
    required super.target,
    required super.maskFields,
    required super.maskValue,
    super.addMissingFields,
    super.returnData,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.mask();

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
  RawQueryBuilder.getKeys({required super.target, super.cause})
    : super.getKeys();

  /// (en) Gets the overview of a collection, or of all collections.
  /// See QueryBuilder.getSchema.
  ///
  /// (ja) コレクションの概要、または全てのコレクションの概要を取得します。
  /// QueryBuilder.getSchema を参照してください。
  RawQueryBuilder.getSchema({super.target = "*", super.limit, super.cause})
    : super.getSchema();

  /// (en) See QueryBuilder.patch.
  ///
  /// (ja) QueryBuilder.patch を参照してください。
  RawQueryBuilder.patch({
    required super.target,
    required super.queryNode,
    required super.updates,
    super.returnData,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.patch();

  /// (en) See QueryBuilder.patchOne.
  ///
  /// (ja) QueryBuilder.patchOne を参照してください。
  RawQueryBuilder.patchOne({
    required super.target,
    required super.queryNode,
    required super.updates,
    super.returnData,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.patchOne();

  /// (en) See QueryBuilder.upsert.
  ///
  /// (ja) QueryBuilder.upsert を参照してください。
  RawQueryBuilder.upsert({
    required super.target,
    required List<Map<String, dynamic>> this.rawAddData,
    required super.matchKeys,
    super.serialKey,
    super.returnData,
    super.mustAffectAtLeastOne,
    super.cause,
  }) : super.upsert(addData: []);

  /// (en) See QueryBuilder.searchText.
  ///
  /// (ja) QueryBuilder.searchText を参照してください。
  RawQueryBuilder.searchText({
    required super.target,
    required super.text,
    super.textFields,
    super.queryNode,
    super.sortObj,
    super.offset,
    super.limit,
    super.cause,
  }) : super.searchText();

  /// (en) This method can be used if you want to change only the search position.
  ///
  /// (ja) 検索位置だけを変更したい場合に利用できるメソッドです。
  ///
  /// * [newOffset] : Offset for front-end paging support.
  /// If specified, data from the specified offset onwards will be retrieved.
  @override
  RawQueryBuilder setOffset(int? newOffset) {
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
  @override
  RawQueryBuilder setStartAfter(Map<String, dynamic>? newStartAfter) {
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
  @override
  RawQueryBuilder setEndBefore(Map<String, dynamic>? newEndBefore) {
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
  @override
  RawQueryBuilder setLimit(int? newLimit) {
    limit = newLimit;
    return this;
  }

  /// (en) If true, probable mistakes in the query are returned in
  /// QueryResult.warnings.
  ///
  /// (ja) true にすると、クエリの間違いと思われるものを QueryResult.warnings で返します。
  ///
  /// * [newWithWarnings] : The new value.
  @override
  RawQueryBuilder setWithWarnings([bool newWithWarnings = true]) {
    withWarnings = newWithWarnings;
    return this;
  }

  /// (en) Sets the fields of the items to return. Null returns all fields.
  ///
  /// (ja) 返す要素の項目を指定します。null なら全ての項目を返します。
  ///
  /// * [newResultFields] : The new value.
  @override
  RawQueryBuilder setResultFields(List<String>? newResultFields) {
    resultFields = newResultFields;
    return this;
  }

  /// (en) Sets the maximum size of the result
  /// (JSON without spaces, in UTF-8).
  ///
  /// (ja) 結果の大きさ（空白の無いJSONの、UTF-8でのバイト数）の上限を指定します。
  ///
  /// * [newMaxResultBytes] : The new value.
  @override
  RawQueryBuilder setMaxResultBytes(int? newMaxResultBytes) {
    maxResultBytes = newMaxResultBytes;
    return this;
  }

  /// (en) Commit the content and convert it into a query object.
  ///
  /// (ja) 内容を確定してクエリーオブジェクトに変換します。
  @override
  Query build() {
    return Query(
      target: target,
      type: type,
      addData: rawAddData,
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
