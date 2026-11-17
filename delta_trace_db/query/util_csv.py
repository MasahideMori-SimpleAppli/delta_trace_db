# coding: utf-8
from enum import Enum
from typing import Any, Dict, List, Tuple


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
    (en) Reads CSV text into items for DeltaTraceDB.
    This is used by the addCsv and clearAddCsv queries.

    (ja) CSV のテキストを DeltaTraceDB の要素に変換します。
    addCsv 及び clearAddCsv クエリで使用されます。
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
        are ignored.

        (ja) CSV のテキストを dict のリストに変換します。
        最初のレコードをヘッダーとし、以降の各レコードを {列名: セルの文字列} の
        dict にします。値は全て文字列のままです。
        値はカンマ区切りで、ダブルクォートで囲めます（囲んだ中の '""' は引用符1つで、
        改行も含められます）。行末は LF、CRLF、CR のいずれかです。
        先頭の BOM と末尾の空行は無視します。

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
        while records and len(records[-1][1]) == 1 and records[-1][1][0] == "":
            records.pop()
        if not records:
            return []
        header = records[0][1]
        if any(e == "" for e in header) or len(set(header)) != len(header):
            raise CsvFormatError(EnumCsvErrorKind.header, 0)
        items: List[Dict[str, Any]] = []
        for line, cells in records[1:]:
            if len(cells) != len(header):
                raise CsvFormatError(EnumCsvErrorKind.columnCount, line)
            items.append({header[i]: cells[i] for i in range(len(header))})
        return items

    @staticmethod
    def _parse(text: str) -> List[Tuple[int, List[str]]]:
        """
        (en) Splits CSV text into records of cells,
        each with the line number where it starts.

        (ja) CSV のテキストを、開始行番号付きのセルのレコードに分割します。

        Parameters
        ----------
        text: str
            The CSV text without a BOM.
        """
        records: List[Tuple[int, List[str]]] = []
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
                cells.append("".join(cell))
                cell = []
                records.append((record_line, cells))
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
            records.append((record_line, cells))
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
