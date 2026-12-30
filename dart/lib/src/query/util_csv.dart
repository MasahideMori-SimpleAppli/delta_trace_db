import 'dart:convert';

import 'package:delta_trace_db/src/db/util_non_finite.dart';

/// (en) The kind of error found while reading a CSV file.
///
/// (ja) CSV ファイルの読み込みで見つかったエラーの種類です。
enum EnumCsvErrorKind {
  /// (en) The header has an empty or duplicate column name.
  ///
  /// (ja) ヘッダーに空の列名または重複した列名がある。
  header,

  /// (en) A row has a different number of columns from the header.
  ///
  /// (ja) 列数がヘッダーと一致しない行がある。
  columnCount,

  /// (en) A quoted value is not closed, or a character follows a closing quote.
  ///
  /// (ja) 引用符で囲んだ値が閉じていない、または閉じた引用符の後に文字がある。
  format,
}

/// (en) An error found while reading a CSV file.
///
/// (ja) CSV ファイルの読み込みで見つかったエラーです。
class CsvFormatError implements Exception {
  /// (en) The kind of error.
  ///
  /// (ja) エラーの種類。
  final EnumCsvErrorKind kind;

  /// (en) The line number (1-based) where the record with the error starts.
  /// 0 for header errors.
  ///
  /// (ja) エラーのあるレコードが始まる行番号（1始まり）。ヘッダーのエラーでは 0。
  final int line;

  /// * [kind] : The kind of error.
  /// * [line] : The line number where the record with the error starts.
  CsvFormatError(this.kind, this.line);

  @override
  String toString() => 'CsvFormatError(${kind.name}, line $line)';
}

/// (en) Converts between CSV text and items of DeltaTraceDB.
/// Reading is used by the addCsv and clearAddCsv queries.
///
/// (ja) CSV のテキストと DeltaTraceDB の要素を相互に変換します。
/// 読み込みは addCsv 及び clearAddCsv クエリで使用されます。
class UtilCsv {
  /// (en) Converts CSV text to a list of maps.
  /// The first record is the header, and each following record becomes
  /// a map of {column name: cell text}. All values are kept as strings.
  /// Values are separated by commas, may be enclosed in double quotes
  /// (`""` inside quotes is a quote, and quoted values may contain line breaks),
  /// and lines end with LF, CRLF or CR. A leading BOM and trailing empty lines
  /// are ignored. A line of only `""` is not an empty line, but a record with
  /// an empty value.
  ///
  /// (ja) CSV のテキストを Map のリストに変換します。
  /// 最初のレコードをヘッダーとし、以降の各レコードを {列名: セルの文字列} の
  /// Map にします。値は全て文字列のままです。
  /// 値はカンマ区切りで、ダブルクォートで囲めます（囲んだ中の `""` は引用符1つで、
  /// 改行も含められます）。行末は LF、CRLF、CR のいずれかです。
  /// 先頭の BOM と末尾の空行は無視します。`""` だけの行は空行ではなく、
  /// 空の値を持つレコードです。
  ///
  /// * [text] : The CSV text.
  ///
  /// Throws [CsvFormatError] if the CSV is invalid.
  static List<Map<String, dynamic>> toItems(String text) {
    final records = _parse(
      text.startsWith('\uFEFF') ? text.substring(1) : text,
    );
    while (records.isNotEmpty && records.last.$3) {
      records.removeLast();
    }
    if (records.isEmpty) return [];
    final header = records.first.$2;
    if (header.any((e) => e.isEmpty) ||
        header.toSet().length != header.length) {
      throw CsvFormatError(EnumCsvErrorKind.header, 0);
    }
    final items = <Map<String, dynamic>>[];
    for (final (line, cells, _) in records.skip(1)) {
      if (cells.length != header.length) {
        throw CsvFormatError(EnumCsvErrorKind.columnCount, line);
      }
      items.add({for (var i = 0; i < header.length; i++) header[i]: cells[i]});
    }
    return items;
  }

  /// (en) Converts a list of maps to CSV text. This is the reverse of
  /// [toItems]. The first record is the header, and the columns are the
  /// top-level keys of all items in the order they first appear.
  /// Values are written as follows: null and missing keys as empty cells,
  /// strings as they are, bools as `true` / `false`, ints in decimal,
  /// doubles in plain notation without exponent (e.g. `10000000000000000.0`,
  /// `0.00001`, and `NaN`, `Infinity`, `-Infinity`), and maps and lists as
  /// JSON without spaces, at any depth. NaN and Infinity in a map or list are
  /// written in the same form as in toDict of the database, e.g.
  /// `{"$float":"NaN"}`. The output is the same as the Python version. Records end with CRLF, and only values that contain a comma,
  /// a double quote or a line break are enclosed in double quotes.
  /// With only one column, an empty value is written as `""`, so that it is
  /// not read as an empty line. No BOM is added.
  ///
  /// (ja) Map のリストを CSV のテキストに変換します。[toItems] の逆の変換です。
  /// 最初のレコードはヘッダーで、列は全要素の第1階層のキーを最初に出てきた順で
  /// 並べたものです。値は次のように書きます：null とキーが無い場合は空のセル、
  /// 文字列はそのまま、bool は `true` / `false`、int は10進数、double は指数を
  /// 使わない表記（例：`10000000000000000.0`、`0.00001`、及び `NaN`、`Infinity`、
  /// `-Infinity`）、Map とリストは深さに関係なく空白無しの JSON。Map とリストの中の
  /// NaN と無限大は、データベースの toDict と同じ形（例：`{"$float":"NaN"}`）で書きます。
  /// 出力は Python 版と同じです。各レコードは CRLF で終わり、カンマ、
  /// ダブルクォート、改行を含む値だけをダブルクォートで囲みます。
  /// 列が1つだけの場合、空の値は空行と読まれないように `""` と書きます。
  /// BOM は付けません。
  ///
  /// * [items] : The items to convert.
  ///
  /// Throws [ArgumentError] if a value cannot be converted, such as
  /// a DateTime.
  static String fromItems(List<Map<String, dynamic>> items) {
    final columns = <String>{for (final item in items) ...item.keys};
    if (columns.isEmpty) return '';
    final sb = StringBuffer();
    void writeRecord(Iterable<String> cells) {
      final line = cells.map(_quote).join(',');
      sb.write(line.isEmpty ? '""' : line);
      sb.write('\r\n');
    }

    writeRecord(columns);
    for (final item in items) {
      writeRecord(columns.map((c) => _cell(item[c])));
    }
    return sb.toString();
  }

  /// (en) Returns the cell text of a value. See [fromItems].
  ///
  /// (ja) 値のセルの文字列を返します。[fromItems] を参照してください。
  ///
  /// * [value] : The value.
  static String _cell(dynamic value) {
    if (value == null) return '';
    if (value is String) return value;
    if (value is bool || value is int) return value.toString();
    if (value is double) return _plainDouble(value);
    if (value is Map || value is List) {
      try {
        return jsonEncode(UtilNonFinite.encode(value, strict: false));
      } on JsonUnsupportedObjectError {
        throw ArgumentError('A map or list value cannot be converted to JSON.');
      }
    }
    throw ArgumentError('Unsupported value type: ${value.runtimeType}');
  }

  /// (en) Returns a double in plain notation without exponent.
  /// The digits are the shortest ones that give the same double,
  /// which are the same as those of the Python version.
  ///
  /// (ja) double を指数を使わない表記で返します。桁は同じ double に戻る最短のもので、
  /// Python 版と同じです。
  ///
  /// * [value] : The value.
  static String _plainDouble(double value) {
    if (value.isNaN) return 'NaN';
    if (value.isInfinite) return value > 0 ? 'Infinity' : '-Infinity';
    final s = value.toString();
    final e = s.indexOf('e');
    if (e < 0) return s;
    final sign = s.startsWith('-') ? '-' : '';
    final mantissa = s.substring(sign.length, e);
    final dot = mantissa.indexOf('.');
    final digits = mantissa.replaceFirst('.', '');
    final point =
        (dot < 0 ? mantissa.length : dot) + int.parse(s.substring(e + 1));
    if (point <= 0) return '${sign}0.${'0' * -point}$digits';
    if (point >= digits.length) {
      return '$sign$digits${'0' * (point - digits.length)}.0';
    }
    return '$sign${digits.substring(0, point)}.${digits.substring(point)}';
  }

  /// (en) Encloses a cell in double quotes if it contains a comma,
  /// a double quote or a line break.
  ///
  /// (ja) カンマ、ダブルクォート、改行を含むセルをダブルクォートで囲みます。
  ///
  /// * [cell] : The cell text.
  static String _quote(String cell) {
    if (!cell.contains(RegExp('[,"\\r\\n]'))) return cell;
    return '"${cell.replaceAll('"', '""')}"';
  }

  /// (en) Splits CSV text into records of cells,
  /// each with the line number where it starts and whether it is an empty line.
  ///
  /// (ja) CSV のテキストを、開始行番号と空行かどうか付きのセルのレコードに分割します。
  ///
  /// * [text] : The CSV text without a BOM.
  static List<(int, List<String>, bool)> _parse(String text) {
    final records = <(int, List<String>, bool)>[];
    var cells = <String>[];
    final cell = StringBuffer();
    var line = 1;
    var recordLine = 1;
    var inQuotes = false;
    var afterQuote = false;
    var i = 0;
    void endRecord() {
      final isEmptyLine = cells.isEmpty && cell.isEmpty && !afterQuote;
      cells.add(cell.toString());
      cell.clear();
      records.add((recordLine, cells, isEmptyLine));
      cells = <String>[];
      afterQuote = false;
    }

    while (i < text.length) {
      final c = text[i];
      if (inQuotes) {
        if (c == '"') {
          if (i + 1 < text.length && text[i + 1] == '"') {
            cell.write('"');
            i++;
          } else {
            inQuotes = false;
            afterQuote = true;
          }
        } else {
          if (c == '\n' || (c == '\r' && !_isCrLf(text, i))) line++;
          cell.write(c);
        }
      } else if (c == ',') {
        cells.add(cell.toString());
        cell.clear();
        afterQuote = false;
      } else if (c == '\r' || c == '\n') {
        if (_isCrLf(text, i)) i++;
        endRecord();
        line++;
        recordLine = line;
      } else if (afterQuote) {
        throw CsvFormatError(EnumCsvErrorKind.format, recordLine);
      } else if (c == '"' && cell.isEmpty) {
        inQuotes = true;
      } else {
        cell.write(c);
      }
      i++;
    }
    if (inQuotes) throw CsvFormatError(EnumCsvErrorKind.format, recordLine);
    if (cells.isNotEmpty || cell.isNotEmpty || afterQuote) endRecord();
    return records;
  }

  /// (en) Returns true if [text] has CRLF at [i].
  ///
  /// (ja) [text] の [i] の位置が CRLF なら true を返します。
  static bool _isCrLf(String text, int i) =>
      text[i] == '\r' && i + 1 < text.length && text[i + 1] == '\n';
}
