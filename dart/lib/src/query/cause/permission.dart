import 'package:collection/collection.dart';
import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:file_state_manager/file_state_manager.dart';

/// (en) This class deals with database permissions.
///
/// (ja) データベースのパーミッションに関するクラスです。
class Permission extends CloneableFile {
  static const String className = "Permission";
  static const String version = "2";

  List<EnumQueryType> allows;
  bool denyRegex;

  /// * [allows] : Only calls of the specified type are allowed.
  /// If you attempt to process a query of a type not specified here,
  /// the QueryResult will return false.
  /// * [denyRegex] : If true, queries whose queryNode contains
  /// FieldMatchesRegex are not permitted. Versions before 0.11.3 ignore this.
  Permission(this.allows, {this.denyRegex = false});

  /// (en) Recover this class from the dictionary.
  ///
  /// (ja) 辞書からこのクラスを復元します。
  factory Permission.fromDict(Map<String, dynamic> src) {
    final List<EnumQueryType> allows = [
      for (final String e in QueryFormatError.list<String>(
        src,
        "allows",
        "Permission",
        "a list of strings",
      ))
        QueryFormatError.parseEnum(
          EnumQueryType.values,
          e,
          "Permission.allows",
        ),
    ];
    return Permission(
      allows,
      denyRegex:
          QueryFormatError.value<bool?>(
            src,
            "denyRegex",
            "Permission",
            "true or false",
          ) ??
          false,
    );
  }

  @override
  Permission clone() {
    return Permission.fromDict(toDict());
  }

  @override
  Map<String, dynamic> toDict() {
    List<String>? mAllows = [];
    for (EnumQueryType i in allows) {
      mAllows.add(i.name);
    }
    return {
      "className": className,
      "version": version,
      "allows": mAllows,
      "denyRegex": denyRegex,
    };
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is Permission &&
        denyRegex == other.denyRegex &&
        const ListEquality<EnumQueryType>().equals(allows, other.allows);
  }

  @override
  int get hashCode => Object.hash(UtilObjectHash.calcList(allows), denyRegex);
}
