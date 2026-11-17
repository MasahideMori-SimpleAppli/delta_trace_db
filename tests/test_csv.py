# coding: utf-8
import pytest

from delta_trace_db import (
    CsvFormatError,
    DeltaTraceDatabase,
    EnumCsvErrorKind,
    EnumQueryType,
    Query,
    QueryBuilder,
    UtilCsv,
)


def test_quotes_line_breaks_bom_and_trailing_empty_lines():
    items = UtilCsv.to_items(
        '﻿name,price,memo\r\n"Smith, J","10.50","a ""b""\nc"\r\n2,,\r\n\r\n'
    )
    assert items == [
        {"name": "Smith, J", "price": "10.50", "memo": 'a "b"\nc'},
        {"name": "2", "price": "", "memo": ""},
    ]


def test_errors_report_the_line_where_the_record_starts():
    def err(text):
        with pytest.raises(CsvFormatError) as e:
            UtilCsv.to_items(text)
        return e.value

    assert err("a,a\n1,2").kind == EnumCsvErrorKind.header
    assert err("a,\n1,2").kind == EnumCsvErrorKind.header
    c = err('a,b\n"x\ny",1\n1')
    assert (c.kind, c.line) == (EnumCsvErrorKind.columnCount, 4)
    f = err('a,b\n"x"y,1')
    assert (f.kind, f.line) == (EnumCsvErrorKind.format, 2)
    u = err('a,b\n1,"x')
    assert (u.kind, u.line) == (EnumCsvErrorKind.format, 2)


def test_add_csv_and_clear_add_csv_queries():
    db = DeltaTraceDatabase()
    bad = QueryBuilder.add_csv(target="item", csv_text="a,b\n1").build()
    r_bad = db.execute_query(bad)
    assert r_bad.is_success is False
    assert r_bad.error_message == "CsvFormatError(columnCount, line 2)"
    assert db.find_collection("item") is None

    add = QueryBuilder.add_csv(
        target="item",
        csv_text="id,name\n,x\n,y",
        serial_key="id",
        return_data=True,
    ).build()
    r1 = db.execute_query(Query.from_dict(add.to_dict()))
    assert r1.is_success is True
    assert r1.type == EnumQueryType.addCsv
    assert r1.result == [
        {"id": 0, "name": "x"},
        {"id": 1, "name": "y"},
    ]

    clear_add = QueryBuilder.clear_add_csv(
        target="item",
        csv_text="id,name\n,z",
        serial_key="id",
        reset_serial=True,
    ).build()
    r2 = db.execute_query(clear_add)
    assert r2.is_success is True
    assert db.collection("item").raw == [{"id": 0, "name": "z"}]
