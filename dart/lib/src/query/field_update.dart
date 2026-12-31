import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:delta_trace_db/src/db/util_non_finite.dart';
import 'package:delta_trace_db/src/query/util_compare.dart';
import 'package:file_state_manager/file_state_manager.dart';

/// (en) The types of FieldUpdate.
///
/// (ja) FieldUpdate の種類です。
enum EnumFieldUpdateType {
  set_, // write the value.
  remove_, // remove the field.
  increment_, // add to the number.
  append_, // add values to the end of the list.
  appendUnique_, // add only the values that the list does not have.
  removeValues_, // remove all equal values from the list.
}

/// (en) A change of one field, used by the patch and patchOne queries.
/// Other fields, and other values in the same list or map, are not touched.
///
/// (ja) patch と patchOne のクエリで使う、1つの項目の変更です。
/// 他の項目や、同じリストやマップの中の他の値には触れません。
class FieldUpdate extends CloneableFile {
  static const String className = "FieldUpdate";
  static const String version = "1";

  EnumFieldUpdateType type;
  String field;
  dynamic value;
  List<dynamic>? values;

  /// * [type] : The type of the change.
  /// * [field] : The field name. Nested fields can be specified with "."
  /// (e.g. address.city). Maps on the way are created if they are missing or
  /// null (set_, increment_, append_, appendUnique_).
  /// * [value] : For set_ and increment_ (a number).
  /// * [values] : For append_, appendUnique_ and removeValues_.
  /// Always a list, even for one value.
  ///
  /// Throws : ArgumentError if the arguments are invalid.
  FieldUpdate(this.type, this.field, {this.value, this.values}) {
    final String name = "FieldUpdate(${type.name})";
    if (field.split(".").any((k) => k.isEmpty)) {
      throw ArgumentError("$name: field must be a field name.");
    }
    if (_needsValues(type)) {
      if (values == null) {
        throw ArgumentError(
          '$name: "values" (a list) is required for "$field".',
        );
      }
      if (value != null) {
        throw ArgumentError(
          '$name: use "values" (a list), not "value", for "$field".',
        );
      }
    } else if (values != null) {
      throw ArgumentError('$name: use "value", not "values", for "$field".');
    }
    if (type == EnumFieldUpdateType.increment_ && value is! num) {
      throw ArgumentError(
        '$name: "value" (a number) is required for "$field".',
      );
    }
  }

  static bool _needsValues(EnumFieldUpdateType type) =>
      type == EnumFieldUpdateType.append_ ||
      type == EnumFieldUpdateType.appendUnique_ ||
      type == EnumFieldUpdateType.removeValues_;

  /// (en) Restore this object from the dictionary.
  ///
  /// (ja) このオブジェクトを辞書から復元します。
  ///
  /// * [src] : A dictionary made with toDict of this class.
  factory FieldUpdate.fromDict(Map<String, dynamic> src) {
    final EnumFieldUpdateType type = QueryFormatError.parseEnum(
      EnumFieldUpdateType.values,
      QueryFormatError.require(src, "type", "FieldUpdate"),
      "FieldUpdate.type",
    );
    final String where = "FieldUpdate(${type.name})";
    final dynamic field = QueryFormatError.require(src, "field", where);
    if (type != EnumFieldUpdateType.remove_) {
      // 書き忘れで null が入るのを防ぐ。
      QueryFormatError.require(
        src,
        _needsValues(type) ? "values" : "value",
        where,
      );
    }
    final dynamic values = UtilNonFinite.decode(src["values"]);
    return FieldUpdate(
      type,
      field is String ? field : "",
      value: UtilNonFinite.decode(src["value"]),
      values: values is List ? values : null,
    );
  }

  @override
  Map<String, dynamic> toDict() => {
    "className": className,
    "version": version,
    "type": type.name,
    "field": field,
    if (_needsValues(type))
      "values": UtilNonFinite.encode(values)
    else if (type != EnumFieldUpdateType.remove_)
      "value": UtilNonFinite.encode(value),
  };

  @override
  FieldUpdate clone() => FieldUpdate.fromDict(toDict());

  /// (en) Changes the item with the updates, in order. If one of them cannot
  /// be applied, an ArgumentError is thrown and the item can be half changed,
  /// so pass a copy.
  ///
  /// (ja) 要素を、順番に書き換えます。できない変更があれば ArgumentError になり、
  /// 要素は途中まで変わっていることがあるので、写しを渡してください。
  ///
  /// * [item] : The item to change.
  /// * [updates] : The changes.
  static void apply(Map<String, dynamic> item, List<FieldUpdate> updates) {
    for (final FieldUpdate u in updates) {
      final List<String> path = u.field.split(".");
      // コレクションのリスト(0)と要素(1)の2階層も含めて深さを数える。
      final int depth = path.length + 1;
      if (u.type != EnumFieldUpdateType.remove_ &&
          u.type != EnumFieldUpdateType.removeValues_ &&
          depth > 100) {
        throw ArgumentError('Exceeded max allowed nesting depth');
      }
      final Map<String, dynamic>? parent = _parent(item, u, path);
      if (parent == null) continue;
      final String key = path.last;
      final dynamic old = parent[key];
      switch (u.type) {
        case EnumFieldUpdateType.set_:
          parent[key] = UtilCopy.jsonableDeepCopy(u.value, depth: depth);
        case EnumFieldUpdateType.remove_:
          parent.remove(key);
        case EnumFieldUpdateType.increment_:
          if (old != null && old is! num) {
            throw _wrongType(u, u.field, old, "a number");
          }
          parent[key] = _add(u, old ?? 0, u.value);
        case EnumFieldUpdateType.append_:
        case EnumFieldUpdateType.appendUnique_:
        case EnumFieldUpdateType.removeValues_:
          if (old == null && u.type == EnumFieldUpdateType.removeValues_) {
            continue;
          }
          if (old != null && old is! List) {
            throw _wrongType(u, u.field, old, "a list");
          }
          final List<dynamic> list = [...?old as List?];
          if (u.type == EnumFieldUpdateType.removeValues_) {
            list.removeWhere((v) => UtilCompare.contains(u.values!, v));
          } else {
            for (final dynamic v in u.values!) {
              if (u.type == EnumFieldUpdateType.append_ ||
                  !UtilCompare.contains(list, v)) {
                list.add(UtilCopy.jsonableDeepCopy(v, depth: depth + 1));
              }
            }
          }
          parent[key] = list;
      }
    }
  }

  /// 項目を持つマップを返す。無ければ作る。消すだけの変更で無ければ null を返す。
  static Map<String, dynamic>? _parent(
    Map<String, dynamic> item,
    FieldUpdate u,
    List<String> path,
  ) {
    Map<String, dynamic> d = item;
    for (int i = 0; i < path.length - 1; i++) {
      final dynamic v = d[path[i]];
      if (v == null) {
        if (u.type == EnumFieldUpdateType.remove_ ||
            u.type == EnumFieldUpdateType.removeValues_) {
          return null;
        }
        d = d[path[i]] = <String, dynamic>{};
      } else if (v is Map<String, dynamic>) {
        d = v;
      } else {
        throw _wrongType(u, path.take(i + 1).join("."), v, "a map");
      }
    }
    return d;
  }

  static num _add(FieldUpdate u, num a, num b) {
    final num r = a + b;
    // 64ビットからあふれると、符号が反対になる。
    if (a is int && b is int && r is int && ((a ^ r) & (b ^ r)) < 0) {
      throw ArgumentError('increment_: "${u.field}" does not fit in 64 bits.');
    }
    return r;
  }

  static ArgumentError _wrongType(
    FieldUpdate u,
    String field,
    dynamic value,
    String expected,
  ) {
    final String kind = switch (value) {
      null => "null",
      bool() => "bool",
      num() => "a number",
      String() => "a string",
      List() => "a list",
      _ => "a map",
    };
    return ArgumentError('${u.type.name}: "$field" is $kind, not $expected.');
  }
}
