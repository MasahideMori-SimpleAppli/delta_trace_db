import 'package:delta_trace_db/src/db/util_result.dart';
import 'package:collection/collection.dart';
import 'package:file_state_manager/file_state_manager.dart';
import 'package:logging/logging.dart';
import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/db/util_duplicate.dart';
import 'package:delta_trace_db/src/db/util_mask.dart';
import 'package:delta_trace_db/src/db/util_non_finite.dart';
import 'package:delta_trace_db/src/db/util_paging.dart';
import 'package:delta_trace_db/src/db/util_text.dart';
import 'package:delta_trace_db/src/query/aggregate/util_group.dart';
import 'package:delta_trace_db/src/query/aggregate/util_join.dart';
import 'package:delta_trace_db/src/query/util_field.dart';

final Logger _logger = Logger('delta_trace_db.db.delta_trace_db_collection');

/// (en) This class relates to the contents of each class in the DB.
/// It implements operations on the DB.
///
/// (ja) DB内のクラス単位の内容に関するクラスです。
/// DBに対する操作などが実装されています。
class Collection extends CloneableFile {
  static const String className = "Collection";
  static const String version = "17";
  List<Map<String, dynamic>> _data = [];

  /// A serial number is automatically assigned when a serial key is specified.
  /// It is automatically incremented and saved as the DB status.
  int _serialNum = 0;

  /// A set of callbacks to notify when linking with the UI, etc.
  Set<void Function()> listeners = {};
  Map<String, void Function()> namedListeners = {};

  /// A flag that is true only during a transaction.
  /// When this is ON, notifications will not be delivered.
  bool _isTransactionMode = false;

  /// True if notification is required at the end of the transaction.
  /// This is intended to be called only from DeltaTraceDB.
  /// Do not normally use this.
  bool runNotifyListenersInTransaction = false;

  /// (en) Called when switching to or from transaction mode.
  /// This is intended to be called only from DeltaTraceDB.
  /// Do not normally use this.
  ///
  /// (ja) トランザクションモードへの変更時、及び解除時に呼び出します。
  /// これはDeltaTraceDBからのみ呼び出されることを想定しています。
  /// 通常は使用しないでください。
  ///
  /// * [isTransactionMode] :  If true, change to transaction mode.
  void changeTransactionMode(bool isTransactionMode) {
    if (isTransactionMode) {
      _isTransactionMode = true;
      runNotifyListenersInTransaction = false;
    } else {
      _isTransactionMode = false;
      runNotifyListenersInTransaction = false;
    }
  }

  /// (en) The constructor.
  ///
  /// (ja) コンストラクタ。
  Collection();

  /// (en) Constructor for creating an object by adding data directly.
  ///
  /// (ja) 直接データを追加してオブジェクトを生成するためのコンストラクタ。
  ///
  /// * [data] : The Collection items.
  /// * [serialNum] : The serial number to be managed, starting with 0.
  Collection.fromData(List<Map<String, dynamic>> data, int serialNum) {
    _data = data;
    _serialNum = serialNum;
  }

  /// (en) Gets the value of the currently managed serial number.
  ///
  /// (ja) 現在管理中のシリアルナンバーの値を取得します。
  int getSerialNum() {
    return _serialNum;
  }

  /// (en) Restore this object from the dictionary.
  /// src is copied, so later changes to this object do not affect it.
  ///
  /// (ja) このオブジェクトを辞書から復元します。
  /// srcはコピーされるため、復元後にこのオブジェクトを変更してもsrcは変わりません。
  ///
  /// * [src] : A dictionary made with toDict of this class.
  ///
  /// Throws on [FormatException] if the [src] is invalid format.
  Collection.fromDict(Map<String, dynamic> src) {
    final dynamic rawData = src.containsKey("data") ? src["data"] : [];
    if (rawData is! List || rawData.any((e) => e is! Map<String, dynamic>)) {
      throw FormatException(
        "Invalid format: 'data' should be a List<Map<String, dynamic>>.",
      );
    }
    final dynamic serialNum = src.containsKey("serialNum")
        ? src["serialNum"]
        : 0;
    if (serialNum is! int) {
      throw FormatException("Invalid format: 'serialNum' should be an int.");
    }
    // NaN などを表す辞書の1段を深さに数えないように、数値に戻してから調べる。
    _data =
        (UtilCopy.jsonableDeepCopy(UtilNonFinite.decodeItems(rawData)) as List)
            .cast<Map<String, dynamic>>();
    _serialNum = serialNum;
  }

  @override
  Map<String, dynamic> toDict() {
    return {
      "className": className,
      "version": version,
      "data": (UtilNonFinite.encode(_data) as List)
          .cast<Map<String, dynamic>>(),
      "serialNum": _serialNum,
    };
  }

  @override
  Collection clone() {
    return Collection.fromData(
      (UtilCopy.jsonableDeepCopy(_data) as List).cast<Map<String, dynamic>>(),
      _serialNum,
    );
  }

  /// (en) Restores the contents to those of a copy made with [clone].
  /// The listeners are kept.
  /// This is intended to be called only from DeltaTraceDB,
  /// to roll back a transaction. Do not normally use this.
  ///
  /// (ja) [clone]で作った写しの内容に戻します。リスナーは維持されます。
  /// これはトランザクションの巻き戻しのために、DeltaTraceDBからのみ
  /// 呼び出されることを想定しています。通常は使用しないでください。
  ///
  /// * [backup] : The copy. Its contents are moved to this object,
  /// so do not use it after this call.
  void restore(Collection backup) {
    _data = backup._data;
    _serialNum = backup._serialNum;
  }

  /// (en) Returns the stored contents as a reference list.
  /// Be careful as it is dangerous to edit it directly.
  ///
  /// (ja) 保持している内容をリストの参照として返します。
  /// 直接編集すると危険なため注意してください。
  List<Map<String, dynamic>> get raw => _data;

  /// (en) Returns the number of data in the collection.
  ///
  /// (ja) コレクションのデータ数を返します。
  int get length => _data.length;

  /// (en) This is a callback setting function that can be used when linking
  /// the UI and DB.
  /// The callback set here will be called when the contents of this collection
  /// are changed.
  /// In other words, if you register it, you will be able to update the screen,
  /// etc. when the contents of the DB change.
  /// Normally you would register it in initState and then use removeListener
  /// to remove it when disposing.
  /// If you use this on the server side, it may be a good idea to set up a
  /// function that writes the backup to storage.
  /// Please note that notifications will not be restored even if the DB is
  /// deserialized. You will need to set them every time.
  ///
  /// Note: Listeners are not serialized.
  /// You must re-register them　each time after deserialization.
  ///
  /// (ja) UIとDBを連携する際に利用できる、コールバックの設定関数です。
  /// ここで設定したコールバックは、このコレクションの内容が変更されると呼び出されます。
  /// つまり、登録しておくとDBの内容変更時に画面更新等ができるようになります。
  /// 通常はinitStateで登録し、dispose時にremoveListenerを使って解除してください。
  /// これをサーバー側で使用する場合は、バックアップをストレージに書き込む関数などを設定
  /// するのも良いかもしれません。
  /// なお、通知に関してはDBをデシリアライズしても復元されません。毎回設定する必要があります。
  ///
  /// 注: リスナーはシリアライズされません。デシリアライズ後は毎回再登録する必要があります。
  ///
  /// * [cb] : The function to execute when the DB is changed.
  /// * [name] : If you set a non-null value, a listener will be registered
  /// with that name.
  /// Setting a name is useful if you want to be more precise about
  /// registration and release.
  void addListener(void Function() cb, {String? name}) {
    if (name == null) {
      listeners.add(cb);
    } else {
      namedListeners[name] = cb;
    }
  }

  /// (en) This function is used to cancel the set callback.
  /// Call it in the UI using dispose etc.
  ///
  /// (ja) 設定したコールバックを解除するための関数です。
  /// UIではdisposeなどで呼び出します。
  ///
  /// * [cb] : The function for which you want to cancel the notification.
  /// * [name] : If you registered with a name when you added Listener,
  /// you must unregister with the same name.
  void removeListener(void Function() cb, {String? name}) {
    if (name == null) {
      listeners.remove(cb);
    } else {
      namedListeners.remove(name);
    }
  }

  /// (en) Executes a registered callback.
  ///
  /// (ja) 登録済みのコールバックを実行します。
  void notifyListeners() {
    if (!_isTransactionMode) {
      // リスナーの中で登録や解除ができるように、写しを処理する。
      // 途中で解除されたものは呼ばず、途中で登録されたものは次の通知から呼ぶ。
      final currentListeners = [...listeners];
      final currentNamedListeners = [...namedListeners.entries];
      for (final cb in currentListeners) {
        if (!listeners.contains(cb)) continue;
        try {
          cb();
        } catch (e, stack) {
          _logger.severe("Callback in listeners failed", e, stack);
        }
      }

      for (final entry in currentNamedListeners) {
        if (namedListeners[entry.key] != entry.value) continue;
        try {
          entry.value();
        } catch (e, stack) {
          _logger.severe("Callback in namedListeners failed", e, stack);
        }
      }
    } else {
      runNotifyListenersInTransaction = true;
    }
  }

  /// (en) The evaluation function for the query.
  ///
  /// (ja) クエリの評価関数。
  ///
  /// * [item] : Items (objects) to compare.
  /// * [node] : The node of the query to use for the comparison.
  ///
  /// Returns: If true, the query matches the item.
  bool _evaluate(Map<String, dynamic> item, QueryNode node) =>
      node.evaluate(item);

  /// (en) Adds the data specified by the query.
  /// If the key specified by serialKey does not exist
  /// in the object being added, the operation will fail.
  /// If skipDuplicateKeys is specified, duplicate items are not added.
  ///
  /// (ja) クエリで指定されたデータを追加します。
  /// serialKeyで指定したキーが追加するオブジェクトに存在しない場合、操作は失敗します。
  /// skipDuplicateKeysを指定した場合、重複した要素は追加されません。
  ///
  /// * [q] : The query.
  QueryResult<T> addAll<T>(Query q) {
    List<Map<String, dynamic>> addData =
        (UtilCopy.jsonableDeepCopy(q.addData!) as List)
            .cast<Map<String, dynamic>>();
    final List<String>? skipKeys = q.skipDuplicateKeys;
    if (skipKeys != null &&
        (skipKeys.isEmpty || skipKeys.contains(q.serialKey))) {
      return QueryResult<T>(
        isSuccess: false,
        target: q.target,
        type: q.type,
        result: [],
        dbLength: _data.length,
        updateCount: 0,
        hitCount: 0,
        errorMessage:
            'skipDuplicateKeys must not be empty or contain the serialKey.',
      );
    }
    List<Map<String, dynamic>> addedItems = [];
    if (q.serialKey != null) {
      // 対象キーの存在チェック
      for (Map<String, dynamic> i in addData) {
        if (!i.containsKey(q.serialKey!)) {
          return QueryResult<T>(
            isSuccess: false,
            target: q.target,
            type: q.type,
            result: [],
            dbLength: _data.length,
            updateCount: 0,
            hitCount: 0,
            errorMessage: 'The target serialKey does not exist.',
          );
        }
      }
    }
    if (skipKeys != null) {
      addData = UtilDuplicate.skipDuplicates(addData, _data, skipKeys);
    }
    if (q.serialKey != null) {
      for (Map<String, dynamic> i in addData) {
        final int serialNum = _serialNum;
        i[q.serialKey!] = serialNum;
        _serialNum++;
        _data.add(i);
        if (q.returnData) {
          addedItems.add(i);
        }
      }
    } else {
      _data.addAll(addData);
      if (q.returnData) {
        addedItems.addAll(addData);
      }
    }
    final (rows, isTruncated) = UtilResult.toRows(q, addedItems);
    if (addData.isNotEmpty) notifyListeners();
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: rows,
      isTruncated: isTruncated,
      dbLength: _data.length,
      updateCount: addData.length,
      hitCount: 0,
    );
  }

  /// (en) Updates the contents of all objects that match the query.
  /// Only provided parameters will be overwritten;
  /// unprovided parameters will remain unchanged.
  /// The parameters directly below will be updated.
  /// For example, if the original data is {"a": 0, "b": {"c": 1}},
  /// and you update it by data of {"b": {"d": 2}},
  /// the result will be {"a": 0, "b": {"d": 2}}.
  ///
  /// (ja) クエリーにマッチする全てのオブジェクトの内容を更新します。
  /// 与えたパラメータのみが上書き対象になり、与えなかったパラメータは変化しません。
  /// 直下のパラメータが更新対象になるため、
  /// 例えば元のデータが {"a" : 0 , "b" : {"c" : 1} }の場合に、
  /// {"b" : {"d" : 2} }で更新すると、
  /// 結果は {"a" : 0, "b" : {"d" : 2} } になります。
  ///
  /// * [q] : The query.
  /// * [isSingleTarget] : If true, the target is single object.
  QueryResult<T> update<T>(Query q, {required bool isSingleTarget}) {
    final List<Map<String, dynamic>> targets = [];
    for (final item in _data) {
      if (_evaluate(item, q.queryNode!)) {
        targets.add(item);
        if (isSingleTarget) break;
      }
    }
    // 途中で失敗しても DB が変わらないように、変更の前に値と戻り値を用意する。
    final List<Map<String, dynamic>> overrides = [
      for (int i = 0; i < targets.length; i++)
        UtilCopy.jsonableDeepCopy(q.overrideData!, depth: 1)
            as Map<String, dynamic>,
    ];
    List<Map<String, dynamic>> result = [];
    bool isTruncated = false;
    if (q.returnData) {
      final updated = [
        for (int i = 0; i < targets.length; i++)
          <String, dynamic>{...targets[i], ...overrides[i]},
      ];
      (result, isTruncated) = UtilResult.toRows(q, _applySort(q, updated));
    }
    for (int i = 0; i < targets.length; i++) {
      targets[i].addAll(overrides[i]);
    }
    if (targets.isNotEmpty) {
      notifyListeners();
    }
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: result,
      isTruncated: isTruncated,
      dbLength: _data.length,
      updateCount: targets.length,
      hitCount: targets.length,
    );
  }

  /// (en) Changes parts of the objects that match the query, by FieldUpdate.
  /// If one of the updates cannot be applied, the operation fails and nothing
  /// is changed.
  ///
  /// (ja) クエリーにマッチするオブジェクトの一部を、FieldUpdate で変更します。
  /// 変更できないものがあれば失敗し、何も変わりません。
  ///
  /// * [q] : The query.
  /// * [isSingleTarget] : If true, the target is single object.
  QueryResult<T> patch<T>(Query q, {required bool isSingleTarget}) {
    final List<FieldUpdate> updates = q.updates!;
    final List<Map<String, dynamic>> targets = [];
    for (final item in _data) {
      if (_evaluate(item, q.queryNode!)) {
        targets.add(item);
        if (isSingleTarget) break;
      }
    }
    // 途中で失敗しても DB が変わらないように、変更の前に写しと戻り値を用意する。
    final List<Map<String, dynamic>> patched = [
      for (final item in targets)
        UtilCopy.jsonableDeepCopy(item) as Map<String, dynamic>,
    ];
    try {
      for (final item in patched) {
        FieldUpdate.apply(item, updates);
      }
    } on ArgumentError catch (e) {
      return _failed(q, "${e.message}");
    }
    final (result, isTruncated) = UtilResult.toRows(
      q,
      q.returnData ? patched : [],
    );
    for (int i = 0; i < targets.length; i++) {
      targets[i]
        ..clear()
        ..addAll(patched[i]);
    }
    if (targets.isNotEmpty) notifyListeners();
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: result,
      isTruncated: isTruncated,
      dbLength: _data.length,
      updateCount: targets.length,
      hitCount: targets.length,
    );
  }

  /// (en) Overwrites the objects whose values of the matchKeys are equal,
  /// and adds the others.
  ///
  /// (ja) matchKeys の値が等しいオブジェクトを上書きし、無いものは追加します。
  ///
  /// * [q] : The query.
  QueryResult<T> upsert<T>(Query q) {
    final List<String> matchKeys = q.matchKeys!;
    final String? serialKey = q.serialKey;
    final items = (UtilCopy.jsonableDeepCopy(q.addData!) as List)
        .cast<Map<String, dynamic>>();
    if (serialKey != null) {
      if (matchKeys.contains(serialKey)) {
        return _failed(q, "matchKeys must not contain the serialKey.");
      }
      if (items.any((i) => !i.containsKey(serialKey))) {
        return _failed(q, "The target serialKey does not exist");
      }
    }
    final (index, error) = UtilDuplicate.findSame(items, _data, matchKeys);
    if (error != null) return _failed(q, error);
    // 途中で失敗しても DB が変わらないように、変更の前に写しと戻り値を用意する。
    final Map<int, Map<String, dynamic>> old = {};
    final List<Map<String, dynamic>> added = [];
    final List<Map<String, dynamic>> rows = [];
    int serialNum = _serialNum;
    for (int i = 0; i < items.length; i++) {
      final (int? existing, int? first) = index[i];
      final Map<String, dynamic> row;
      if (existing != null) {
        if (!old.containsKey(existing)) {
          rows.add(old[existing] = {..._data[existing]});
        }
        row = old[existing]!;
      } else if (first != null) {
        row = items[first];
      } else {
        if (serialKey != null) items[i][serialKey] = serialNum++;
        added.add(items[i]);
        rows.add(items[i]);
        continue;
      }
      items[i].forEach((k, v) {
        if (k != serialKey) row[k] = v;
      });
    }
    final (result, isTruncated) = UtilResult.toRows(
      q,
      q.returnData ? rows : [],
    );
    old.forEach((i, row) => _data[i].addAll(row));
    _data.addAll(added);
    _serialNum = serialNum;
    if (rows.isNotEmpty) notifyListeners();
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: result,
      isTruncated: isTruncated,
      dbLength: _data.length,
      updateCount: rows.length,
      hitCount: old.length,
    );
  }

  /// (en) Finds objects by words, and returns the closest ones first.
  ///
  /// (ja) 言葉でオブジェクトを探し、近い順に返します。
  ///
  /// * [q] : The query.
  QueryResult<T> searchText<T>(Query q) {
    if ((q.offset ?? 0) < 0 || (q.limit ?? 0) < 0) {
      throw ArgumentError("offset and limit must be 0 or greater.");
    }
    if (q.text!.runes.length > maxTextLength) {
      return _failed(q, "text must be $maxTextLength characters or less.");
    }
    final TextSearch search = TextSearch(q.text!);
    if (search.words.isEmpty) {
      return _failed(q, "text has no words to look for.");
    }
    final List<Map<String, dynamic>> found = [];
    for (final item in _data) {
      if (q.queryNode != null && !_evaluate(item, q.queryNode!)) continue;
      final List<String> texts = [];
      for (final dynamic v
          in q.textFields?.map((f) => UtilField.getNestedFieldValue(item, f)) ??
              item.values) {
        collectText(v, texts);
      }
      if (search.add(texts.join("\n"))) found.add(item);
    }
    final ranked = [for (final (i, s) in search.ranked()) (found[i], s)];
    if (q.sortObj != null) {
      final compare = q.sortObj!.getComparator();
      // 点が同じものだけを並べ替える。
      mergeSort(ranked, compare: (a, b) => compare(a.$1, b.$1));
      mergeSort(ranked, compare: (a, b) => b.$2.compareTo(a.$2));
    }
    final page = ranked
        .skip(q.offset ?? 0)
        .take(q.limit ?? ranked.length)
        .toList();
    final (rows, isTruncated) = UtilResult.toRows(q, [
      for (final r in page) r.$1,
    ]);
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: rows,
      isTruncated: isTruncated,
      nextOffset: UtilResult.nextOffset(q, rows.length, ranked.length),
      scores: [for (final r in page.take(rows.length)) r.$2],
      dbLength: _data.length,
      updateCount: 0,
      hitCount: ranked.length,
    );
  }

  QueryResult<T> _failed<T>(Query q, String message) => QueryResult<T>(
    isSuccess: false,
    target: q.target,
    type: q.type,
    result: [],
    dbLength: _data.length,
    updateCount: 0,
    hitCount: 0,
    errorMessage: message,
  );

  /// (en) Deletes all objects that match a query.
  ///
  /// (ja) クエリーにマッチするオブジェクトを全て削除します。
  ///
  /// * [q] : The query.
  QueryResult<T> delete<T>(Query q) {
    final List<Map<String, dynamic>> deletedItems = [];
    final List<Map<String, dynamic>> rest = [];
    for (final item in _data) {
      (_evaluate(item, q.queryNode!) ? deletedItems : rest).add(item);
    }
    // 途中で失敗しても DB が変わらないように、変更の前に戻り値を用意する。
    final (result, isTruncated) = UtilResult.toRows(
      q,
      q.returnData ? _applySort(q, deletedItems) : [],
    );
    if (deletedItems.isNotEmpty) {
      _data.setAll(0, rest);
      _data.length = rest.length;
      notifyListeners();
    }
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: result,
      isTruncated: isTruncated,
      dbLength: _data.length,
      updateCount: deletedItems.length,
      hitCount: deletedItems.length,
    );
  }

  /// (en) Removes only the first object that matches the query.
  ///
  /// (ja) クエリーにマッチするオブジェクトのうち、最初の１つだけを削除します。
  ///
  /// * [q] : The query.
  QueryResult<T> deleteOne<T>(Query q) {
    if (q.returnData) {
      final List<Map<String, dynamic>> deletedItems = [];
      for (int i = 0; i < _data.length; i++) {
        final item = _data[i];
        final shouldDelete = _evaluate(item, q.queryNode!);
        if (shouldDelete) {
          deletedItems.add(item);
          _data.removeAt(i);
          break;
        }
      }
      final (rows, isTruncated) = UtilResult.toRows(q, deletedItems);
      if (deletedItems.isNotEmpty) {
        notifyListeners();
      }
      return QueryResult<T>(
        isSuccess: true,
        target: q.target,
        type: q.type,
        result: rows,
        isTruncated: isTruncated,
        dbLength: _data.length,
        updateCount: deletedItems.length,
        hitCount: deletedItems.length,
      );
    } else {
      int count = 0;
      for (int i = 0; i < _data.length; i++) {
        final item = _data[i];
        final shouldDelete = _evaluate(item, q.queryNode!);
        if (shouldDelete) {
          _data.removeAt(i);
          count++;
          break;
        }
      }
      if (count > 0) {
        notifyListeners();
      }
      return QueryResult<T>(
        isSuccess: true,
        target: q.target,
        type: q.type,
        result: [],
        dbLength: _data.length,
        updateCount: count,
        hitCount: count,
      );
    }
  }

  /// (en) Finds and returns objects that match a query.
  ///
  /// (ja) クエリーにマッチするオブジェクトを検索し、返します。
  ///
  /// * [q] : The query.
  QueryResult<T> search<T>(Query q) {
    List<Map<String, dynamic>> r = [];
    // 検索
    for (var i = 0; i < _data.length; i++) {
      if (_evaluate(_data[i], q.queryNode!)) {
        r.add(_data[i]);
      }
    }
    final int hitCount = r.length;
    // ソートやページングのオプション
    final page = _sortPagingLimit(q, r);
    if (page == null) return _positionNotFound<T>(q);
    final (rows, isTruncated) = UtilResult.toRows(q, page);
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: rows,
      isTruncated: isTruncated,
      nextOffset: UtilResult.nextOffset(q, rows.length, hitCount),
      dbLength: _data.length,
      updateCount: 0,
      hitCount: hitCount,
    );
  }

  /// (en) Sorting, paging, and limits are applied before returning the result.
  /// Returns null if the position of the page cannot be determined.
  ///
  /// (ja) ソートとページング、リミットをそれぞれ適用して返します。
  /// ページの位置を決められない場合は null を返します。
  ///
  /// * [q] : The query.
  /// * [preR] : Pre result.
  List<Map<String, dynamic>>? _sortPagingLimit(
    Query q,
    List<Map<String, dynamic>> preR,
  ) {
    final r = UtilPaging.applyPosition(q, _applySort(q, preR));
    return r == null ? null : _applyLimit(q, r);
  }

  /// (en) Apply sort.
  ///
  /// (ja) ソートを適用します。
  ///
  /// * [q] : The query.
  /// * [preR] : Pre result.
  List<Map<String, dynamic>> _applySort(
    Query q,
    List<Map<String, dynamic>> preR,
  ) {
    List<Map<String, dynamic>> r = preR;
    if (q.sortObj != null) {
      final sorted = [...r];
      // List.sort は同じ値の順番を保たないため、安定ソートを使う。
      mergeSort(sorted, compare: q.sortObj!.getComparator());
      r = sorted;
    }
    return r;
  }

  /// (en) Returns the result used when the position of the page
  /// cannot be determined.
  ///
  /// (ja) ページの位置を決められない場合の結果を返します。
  ///
  /// * [q] : The query.
  QueryResult<T> _positionNotFound<T>(Query q) => QueryResult<T>(
    isSuccess: false,
    target: q.target,
    type: q.type,
    result: [],
    dbLength: _data.length,
    updateCount: 0,
    hitCount: 0,
    errorMessage:
        'The item of ${q.startAfter != null ? 'startAfter' : 'endBefore'} was not found',
  );

  /// (en)Applies a limit. Behavior is as follows:
  /// - Normal: Return limit items from the beginning.
  /// - If endBefore is enabled: Return limit items from the end of the range.
  ///
  /// (ja) リミットを適用します。動作は以下の通りです。
  /// - 通常: 先頭から limit 件を返す。
  /// - endBefore が有効な場合: 対象範囲の末尾から limit 件を返す。
  ///
  /// * [q] : The query.
  /// * [preR] : Pre result.
  List<Map<String, dynamic>> _applyLimit(
    Query q,
    List<Map<String, dynamic>> preR,
  ) {
    List<Map<String, dynamic>> r = preR;
    if (q.limit == null) return r;
    if (q.limit! < 0) {
      throw ArgumentError("limit must be 0 or greater.");
    }
    if (q.offset == null && q.startAfter == null && q.endBefore != null) {
      return r.length > q.limit! ? r.sublist(r.length - q.limit!) : r;
    }
    return r.take(q.limit!).toList();
  }

  /// (en) Finds and returns objects that match a query.
  /// It is faster than a "search query" when searching for a single item
  /// because the search stops once a hit is found.
  ///
  /// (ja) クエリーにマッチするオブジェクトを検索し、返します。
  /// 1件のヒットがあった時点で探索を打ち切るため、
  /// 単一のアイテムを検索する場合はsearchよりも高速に動作します。
  ///
  /// * [q] : The query.
  QueryResult<T> searchOne<T>(Query q) {
    List<Map<String, dynamic>> r = [];
    // 検索
    for (var i = 0; i < _data.length; i++) {
      if (_evaluate(_data[i], q.queryNode!)) {
        r.add(_data[i]);
        break;
      }
    }
    final (rows, isTruncated) = UtilResult.toRows(q, r);
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: rows,
      isTruncated: isTruncated,
      dbLength: _data.length,
      updateCount: 0,
      hitCount: r.length,
    );
  }

  /// (en) Gets all the contents of the collection.
  /// This is useful if you just want to sort the contents.
  /// By specifying paging-related parameters,
  /// you can easily create paging through all items.
  ///
  /// (ja) コレクションの内容を全件取得します。
  /// 内容をソートだけしたいような場合に便利です。
  /// ページング関係のパラメータを指定することで、
  /// 全アイテムからのページングを簡単に作ることもできます。
  ///
  /// * [q] : The query.
  QueryResult<T> getAll<T>(Query q) {
    List<Map<String, dynamic>> r = [];
    r.addAll(_data);
    final int hitCount = r.length;
    // ソートやページングのオプション
    final page = _sortPagingLimit(q, r);
    if (page == null) return _positionNotFound<T>(q);
    final (rows, isTruncated) = UtilResult.toRows(q, page);
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: rows,
      isTruncated: isTruncated,
      nextOffset: UtilResult.nextOffset(q, rows.length, hitCount),
      dbLength: _data.length,
      updateCount: 0,
      hitCount: hitCount,
    );
  }

  /// (en) Changes the structure of the database according to
  /// the specified template.
  /// Keys and values that are not in the specified template are deleted.
  /// Keys that exist only in the specified template are added and
  /// initialized with the values from the template.
  ///
  /// (ja) データベースの構造を、指定のテンプレートに沿って変更します。
  /// 指定したテンプレートに無いキーと値は削除されます。
  /// 指定したテンプレートにのみ存在するキーは追加され、テンプレートの値で初期化されます。
  ///
  /// * [q] : The query.
  QueryResult<T> conformToTemplate<T>(Query q) {
    // 不正な値や、書き込むとDBを保存できなくなる深さの値は、変更前に例外にする。
    final Map<String, dynamic> template = UtilCopy.jsonableDeepCopy(
      q.template!,
      depth: 1,
    );
    for (Map<String, dynamic> item in _data) {
      // 1. 削除処理：itemにあるがtmpに無いキーは削除
      final keysToRemove = item.keys
          .where((key) => !template.containsKey(key))
          .toList();
      for (String key in keysToRemove) {
        item.remove(key);
      }
      // 2. 追加処理：tmpにあるがitemに無いキーを追加
      for (String key in template.keys) {
        if (!item.containsKey(key)) {
          item[key] = UtilCopy.jsonableDeepCopy(template[key]);
        }
      }
    }
    if (_data.isNotEmpty) notifyListeners();
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: [],
      dbLength: _data.length,
      updateCount: _data.length,
      hitCount: _data.length,
    );
  }

  /// (en) Renames the specified key in the database.
  /// The operation will fail if the target key does not exist or
  /// if you try to change it to an existing key.
  ///
  /// (ja) データベースの、指定したキーの名前を変更します。
  /// 対象のキーが存在しなかったり、既に存在するキーに変更しようとすると操作は失敗します。
  ///
  /// * [q] : The query.
  QueryResult<T> renameField<T>(Query q) {
    if (q.renameBefore == null || q.renameAfter == null) {
      throw ArgumentError("renameBefore and renameAfter are required.");
    }
    int updateCount = 0;
    List<Map<String, dynamic>> r = [];
    for (Map<String, dynamic> item in _data) {
      if (!item.containsKey(q.renameBefore!)) {
        return QueryResult<T>(
          isSuccess: false,
          target: q.target,
          type: q.type,
          result: [],
          dbLength: _data.length,
          updateCount: 0,
          hitCount: 0,
          errorMessage: 'The renameBefore key does not exist.',
        );
      }
      if (item.containsKey(q.renameAfter!)) {
        return QueryResult<T>(
          isSuccess: false,
          target: q.target,
          type: q.type,
          result: [],
          dbLength: _data.length,
          updateCount: 0,
          hitCount: 0,
          errorMessage: 'An existing key was specified as the new key',
        );
      }
    }
    for (Map<String, dynamic> item in _data) {
      item[q.renameAfter!] = item[q.renameBefore!];
      item.remove(q.renameBefore!);
      updateCount += 1;
      if (q.returnData) {
        r.add(item);
      }
    }
    final (rows, isTruncated) = UtilResult.toRows(q, r);
    if (_data.isNotEmpty) notifyListeners();
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: rows,
      isTruncated: isTruncated,
      dbLength: _data.length,
      updateCount: updateCount,
      hitCount: updateCount,
    );
  }

  /// (en) Overwrites the specified fields of all items with the mask value.
  /// The operation will fail without changing anything if a specified field
  /// does not exist in any item.
  ///
  /// (ja) 全ての要素の指定フィールドを、マスク値で上書きします。
  /// どの要素にも存在しないフィールドが指定された場合は、何も変更せずに失敗します。
  ///
  /// * [q] : The query.
  QueryResult<T> mask<T>(Query q) {
    if (_data.isNotEmpty) {
      for (final field in q.maskFields!) {
        if (!_data.any((item) => UtilField.hasField(item, field))) {
          return QueryResult<T>(
            isSuccess: false,
            target: q.target,
            type: q.type,
            result: [],
            dbLength: _data.length,
            updateCount: 0,
            hitCount: 0,
            errorMessage:
                'The field specified in maskFields does not exist in any item: $field',
          );
        }
      }
    }
    final List<Map<String, dynamic>> r = UtilMask.maskItems(
      _data,
      q.maskFields!,
      q.maskValue,
      q.addMissingFields,
    );
    if (r.isNotEmpty) {
      notifyListeners();
    }
    final (rows, isTruncated) = UtilResult.toRows(q, q.returnData ? r : []);
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: rows,
      isTruncated: isTruncated,
      dbLength: _data.length,
      updateCount: r.length,
      hitCount: r.length,
    );
  }

  /// (en) Gets the names of all fields used in the items,
  /// including nested fields.
  ///
  /// (ja) 要素で使われている全てのフィールドの名前を、ネストしたものも含めて取得します。
  ///
  /// * [q] : The query.
  QueryResult<T> getKeys<T>(Query q) {
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: [
        {"keys": UtilField.collectKeys(_data)},
      ],
      dbLength: _data.length,
      updateCount: 0,
      hitCount: _data.length,
    );
  }

  /// (en) Calculates the aggregations of the query for the matched items.
  /// The joins of the query are applied before the query node is evaluated,
  /// and the items are grouped by the group keys of the query.
  /// If the definitions are invalid, a join fails or a value cannot be
  /// converted, a failed result with the reason in errorMessage is returned.
  ///
  /// (ja) 条件に一致したアイテムについて、クエリの集計を計算します。
  /// クエリの結合は検索ノードの評価の前に適用され、
  /// アイテムはクエリのグループキーでグループ化されます。
  /// 定義が不正な場合、結合に失敗した場合、値を変換できない場合は、
  /// errorMessage に理由を入れた失敗の結果を返します。
  ///
  /// * [q] : The query.
  /// * [joinSources] : The items of each joined collection, keyed by the
  /// collection name. A collection that does not exist must not be included.
  QueryResult<T> aggregate<T>(
    Query q, {
    Map<String, List<Map<String, dynamic>>> joinSources = const {},
  }) {
    final List<Map<String, dynamic>> items = [];
    try {
      final List<Map<String, dynamic>> rows = q.joins == null
          ? _data
          : UtilJoin.join(_data, q.joins!, joinSources);
      for (final Map<String, dynamic> row in rows) {
        if (q.queryNode == null || _evaluate(row, q.queryNode!)) {
          items.add(row);
        }
      }
      final List<Map<String, dynamic>> r = UtilGroup.calculate(
        items,
        q.groupBy ?? [],
        q.aggregations ?? [],
      );
      // 結果が両言語で同じ順になるように、安定ソートを使う。
      if (q.groupBy != null && q.sortObj != null) {
        mergeSort(r, compare: q.sortObj!.getComparator());
      }
      final (result, isTruncated) = UtilResult.toRows(q, r);
      return QueryResult<T>(
        isSuccess: true,
        target: q.target,
        type: q.type,
        result: result,
        dbLength: _data.length,
        updateCount: 0,
        hitCount: items.length,
        isTruncated: isTruncated,
      );
    } on ArgumentError catch (e) {
      return QueryResult<T>(
        isSuccess: false,
        target: q.target,
        type: q.type,
        result: [],
        dbLength: _data.length,
        updateCount: 0,
        hitCount: items.length,
        errorMessage: "${e.message}",
      );
    }
  }

  /// (en) Returns the total number of items stored in the collection.
  ///
  /// (ja) コレクション内のデータの総数を返します。
  ///
  /// * [q] : The query.
  QueryResult<T> count<T>(Query q) {
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: [],
      dbLength: _data.length,
      updateCount: 0,
      hitCount: _data.length,
    );
  }

  /// (en) Clear the contents of the collection.
  ///
  /// (ja) コレクションの内容を破棄します。
  ///
  /// * [q] : The query.
  QueryResult<T> clear<T>(Query q) {
    final int preLen = _data.length;
    if (q.mustAffectAtLeastOne && preLen == 0) {
      // 0件なら、連番も戻さず何も変更しない（呼び出し元で失敗として扱われる）。
      return QueryResult<T>(
        isSuccess: true,
        target: q.target,
        type: q.type,
        result: [],
        dbLength: 0,
        updateCount: 0,
        hitCount: 0,
      );
    }
    _data.clear();
    if (q.resetSerial) {
      _serialNum = 0;
    }
    notifyListeners();
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: [],
      dbLength: 0,
      updateCount: preLen,
      hitCount: preLen,
    );
  }

  /// (en) Clear the contents stored in the collection and then adds data.
  /// This can be used, for example, to update a front-end database with
  /// search results from a back-end.
  /// If the key specified by serialKey does not exist
  /// in the object being added, the operation will fail.
  ///
  /// (ja) コレクションの内容を破棄してからデータを追加します。
  /// これは例えば、バックエンドからの検索内容でフロントエンドのDBを更新したい場合などに
  /// 使用できます。
  /// serialKeyで指定したキーが追加するオブジェクトに存在しない場合、操作は失敗します。
  ///
  /// * [q] : The query.
  QueryResult<T> clearAdd<T>(Query q) {
    final addData = (UtilCopy.jsonableDeepCopy(q.addData!) as List)
        .cast<Map<String, dynamic>>();
    if (q.serialKey != null) {
      // 対象キーの存在チェック
      for (Map<String, dynamic> i in addData) {
        if (!i.containsKey(q.serialKey!)) {
          return QueryResult<T>(
            isSuccess: false,
            target: q.target,
            type: q.type,
            result: [],
            dbLength: _data.length,
            updateCount: 0,
            hitCount: 0,
            errorMessage: 'The target serialKey does not exist',
          );
        }
      }
    }
    final int preLen = _data.length;
    if (q.mustAffectAtLeastOne && preLen + addData.length == 0) {
      // 0件なら、連番も戻さず何も変更しない（呼び出し元で失敗として扱われる）。
      return QueryResult<T>(
        isSuccess: true,
        target: q.target,
        type: q.type,
        result: [],
        dbLength: 0,
        updateCount: 0,
        hitCount: 0,
      );
    }
    _data.clear();
    if (q.resetSerial) {
      _serialNum = 0;
    }
    List<Map<String, dynamic>> addedItems = [];
    if (q.serialKey != null) {
      for (Map<String, dynamic> i in addData) {
        final int serialNum = _serialNum;
        i[q.serialKey!] = serialNum;
        _serialNum++;
        _data.add(i);
        if (q.returnData) {
          addedItems.add(i);
        }
      }
    } else {
      _data.addAll(addData);
      if (q.returnData) {
        addedItems.addAll(addData);
      }
    }
    final (rows, isTruncated) = UtilResult.toRows(q, addedItems);
    notifyListeners();
    return QueryResult<T>(
      isSuccess: true,
      target: q.target,
      type: q.type,
      result: rows,
      isTruncated: isTruncated,
      dbLength: _data.length,
      updateCount: preLen + addData.length,
      hitCount: preLen,
    );
  }
}
