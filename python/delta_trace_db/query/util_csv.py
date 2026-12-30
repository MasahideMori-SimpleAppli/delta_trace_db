# coding: utf-8
import json
import math
import re
from enum import Enum
from typing import Any, Dict, List, Tuple

from delta_trace_db.db.util_non_finite import UtilNonFinite


class EnumCsvErrorKind(Enum):
    """
    (en) The kind of error found while reading a CSV file.

    (ja) CSV ファイルの読み込みで見つかったエラーの種類です。
    """
    header = "header"  # The header has an empty or duplicate column name.
    columnCount = "columnCount"  # A row has a different number of columns from the header.
    format = "format"  # A quoted value is not closed, or a character follows a closing quote.


class CsvFormatError(Exception):
    def __init__(self, kind: EnumCsvErrorKind, line: int):
        """
        (en) An error found while reading a CSV file.

        (ja) CSV ファイルの読み込みで見つかったエラーです。

        Parameters
        ----------
        kind: EnumCsvErrorKind
            The kind of error.
        line: int
            The line number (1-based) where the record with the error starts.
            0 for header errors.
        """
        super().__init__(kind, line)
        self.kind = kind
        self.line = line

    def __str__(self) -> str:
        return f"CsvFormatError({self.kind.name}, line {self.line})"


class UtilCsv:
    """
    (en) Converts between CSV text and items of DeltaTraceDB.
    Reading is used by the addCsv and clearAddCsv queries.

    (ja) CSV のテキストと DeltaTraceDB の要素を相互に変換します。
    読み込みは addCsv 及び clearAddCsv クエリで使用されます。
    """

    @staticmethod
    def to_items(text: str) -> List[Dict[str, Any]]:
        """
        (en) Converts CSV text to a list of dicts.
        The first record is the header, and each following record becomes
        a dict of {column name: cell text}. All values are kept as strings.
        Values are separated by commas, may be enclosed in double quotes
        ('""' inside quotes is a quote, and quoted values may contain line breaks),
        and lines end with LF, CRLF or CR. A leading BOM and trailing empty lines
        are ignored. A line of only '""' is not an empty line, but a record with
        an empty value.

        (ja) CSV のテキストを dict のリストに変換します。
        最初のレコードをヘッダーとし、以降の各レコードを {列名: セルの文字列} の
        dict にします。値は全て文字列のままです。
        値はカンマ区切りで、ダブルクォートで囲めます（囲んだ中の '""' は引用符1つで、
        改行も含められます）。行末は LF、CRLF、CR のいずれかです。
        先頭の BOM と末尾の空行は無視します。'""' だけの行は空行ではなく、
        空の値を持つレコードです。

        Parameters
        ----------
        text: str
            The CSV text.

        Raises
        ------
        CsvFormatError
            If the CSV is invalid.
        """
        records = UtilCsv._parse(text[1:] if text.startswith("﻿") else text)
        while records and records[-1][2]:
            records.pop()
        if not records:
            return []
        header = records[0][1]
        if any(e == "" for e in header) or len(set(header)) != len(header):
            raise CsvFormatError(EnumCsvErrorKind.header, 0)
        items: List[Dict[str, Any]] = []
        for line, cells, _ in records[1:]:
            if len(cells) != len(header):
                raise CsvFormatError(EnumCsvErrorKind.columnCount, line)
            items.append({header[i]: cells[i] for i in range(len(header))})
        return items

    @staticmethod
    def from_items(items: List[Dict[str, Any]]) -> str:
        """
        (en) Converts a list of dicts to CSV text. This is the reverse of to_items.
        The first record is the header, and the columns are the top-level keys of
        all items in the order they first appear.
        Values are written as follows: None and missing keys as empty cells,
        strings as they are, bools as 'true' / 'false', ints in decimal,
        floats in plain notation without exponent (e.g. '10000000000000000.0',
        '0.00001', and 'NaN', 'Infinity', '-Infinity'), and dicts and lists as
        JSON without spaces, at any depth. NaN and Infinity in a dict or list are
        written in the same form as in to_dict of the database, e.g.
        '{"$float":"NaN"}'. The output is the same as the Dart version.
        Records end with CRLF, and only values that contain a comma,
        a double quote or a line break are enclosed in double quotes.
        With only one column, an empty value is written as '""', so that it is
        not read as an empty line. No BOM is added.

        (ja) dict のリストを CSV のテキストに変換します。to_items の逆の変換です。
        最初のレコードはヘッダーで、列は全要素の第1階層のキーを最初に出てきた順で
        並べたものです。値は次のように書きます：None とキーが無い場合は空のセル、
        文字列はそのまま、bool は 'true' / 'false'、int は10進数、float は指数を
        使わない表記（例：'10000000000000000.0'、'0.00001'、及び 'NaN'、'Infinity'、
        '-Infinity'）、dict とリストは深さに関係なく空白無しの JSON。
        dict とリストの中の NaN と無限大は、データベースの to_dict と同じ形
        （例：'{"$float":"NaN"}'）で書きます。
        出力は Dart 版と同じです。各レコードは CRLF で終わり、カンマ、
        ダブルクォート、改行を含む値だけをダブルクォートで囲みます。
        列が1つだけの場合、空の値は空行と読まれないように '""' と書きます。
        BOM は付けません。

        Parameters
        ----------
        items: List[Dict[str, Any]]
            The items to convert.

        Raises
        ------
        ValueError
            If a value cannot be converted, such as a datetime.
        """
        columns = list(dict.fromkeys(k for item in items for k in item))
        if not columns:
            return ""
        records = [columns] + [[UtilCsv._cell(item.get(c)) for c in columns] for item in items]
        lines = (",".join(UtilCsv._quote(c) for c in r) for r in records)
        return "".join((line or '""') + "\r\n" for line in lines)

    @staticmethod
    def _cell(value: Any) -> str:
        """
        (en) Returns the cell text of a value. See from_items.

        (ja) 値のセルの文字列を返します。from_items を参照してください。

        Parameters
        ----------
        value: Any
            The value.
        """
        if value is None:
            return ""
        if isinstance(value, str):
            return value
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, int):
            return str(value)
        if isinstance(value, float):
            return UtilCsv.plain_float(value)
        if isinstance(value, (dict, list)):
            try:
                return json.dumps(UtilNonFinite.encode(value, strict=False), ensure_ascii=False,
                                  separators=(",", ":"), allow_nan=False)
            except (TypeError, ValueError, RecursionError):
                raise ValueError("A dict or list value cannot be converted to JSON.") from None
        raise ValueError(f"Unsupported value type: {type(value).__name__}")

    @staticmethod
    def plain_float(value: float) -> str:
        """
        (en) Returns a float in plain notation without exponent.
        The digits are the shortest ones that give the same float,
        which are the same as those of the Dart version.

        (ja) float を指数を使わない表記で返します。桁は同じ float に戻る最短のもので、
        Dart 版と同じです。

        Parameters
        ----------
        value: float
            The value.
        """
        if math.isnan(value):
            return "NaN"
        if math.isinf(value):
            return "Infinity" if value > 0 else "-Infinity"
        s = repr(value)
        e = s.find("e")
        if e < 0:
            return s
        sign = "-" if s.startswith("-") else ""
        mantissa = s[len(sign):e]
        dot = mantissa.find(".")
        digits = mantissa.replace(".", "", 1)
        point = (len(mantissa) if dot < 0 else dot) + int(s[e + 1:])
        if point <= 0:
            return f"{sign}0.{'0' * -point}{digits}"
        if point >= len(digits):
            return f"{sign}{digits}{'0' * (point - len(digits))}.0"
        return f"{sign}{digits[:point]}.{digits[point:]}"

    @staticmethod
    def _quote(cell: str) -> str:
        """
        (en) Encloses a cell in double quotes if it contains a comma,
        a double quote or a line break.

        (ja) カンマ、ダブルクォート、改行を含むセルをダブルクォートで囲みます。

        Parameters
        ----------
        cell: str
            The cell text.
        """
        if not re.search(r'[,"\r\n]', cell):
            return cell
        return '"' + cell.replace('"', '""') + '"'

    @staticmethod
    def _parse(text: str) -> List[Tuple[int, List[str], bool]]:
        """
        (en) Splits CSV text into records of cells,
        each with the line number where it starts and whether it is an empty line.

        (ja) CSV のテキストを、開始行番号と空行かどうか付きのセルのレコードに分割します。

        Parameters
        ----------
        text: str
            The CSV text without a BOM.
        """
        records: List[Tuple[int, List[str], bool]] = []
        cells: List[str] = []
        cell: List[str] = []
        line = 1
        record_line = 1
        in_quotes = False
        after_quote = False
        n = len(text)
        i = 0
        while i < n:
            c = text[i]
            if in_quotes:
                if c == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        cell.append('"')
                        i += 1
                    else:
                        in_quotes = False
                        after_quote = True
                else:
                    if c == "\n" or (c == "\r" and not UtilCsv._is_crlf(text, i)):
                        line += 1
                    cell.append(c)
            elif c == ",":
                cells.append("".join(cell))
                cell = []
                after_quote = False
            elif c == "\r" or c == "\n":
                if UtilCsv._is_crlf(text, i):
                    i += 1
                is_empty_line = not cells and not cell and not after_quote
                cells.append("".join(cell))
                cell = []
                records.append((record_line, cells, is_empty_line))
                cells = []
                after_quote = False
                line += 1
                record_line = line
            elif after_quote:
                raise CsvFormatError(EnumCsvErrorKind.format, record_line)
            elif c == '"' and not cell:
                in_quotes = True
            else:
                cell.append(c)
            i += 1
        if in_quotes:
            raise CsvFormatError(EnumCsvErrorKind.format, record_line)
        if cells or cell or after_quote:
            cells.append("".join(cell))
            records.append((record_line, cells, False))
        return records

    @staticmethod
    def _is_crlf(text: str, i: int) -> bool:
        """
        (en) Returns true if text has CRLF at i.

        (ja) text の i の位置が CRLF なら true を返します。

        Parameters
        ----------
        text: str
            The CSV text.
        i: int
            The position to check.
        """
        return text[i] == "\r" and i + 1 < len(text) and text[i + 1] == "\n"
