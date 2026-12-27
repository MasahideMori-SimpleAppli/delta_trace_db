import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

/// The cell of a single value written by UtilCsv.fromItems.
String cellOf(dynamic v) => UtilCsv.fromItems([
  {"v": v},
]).split('\r\n')[1];

void main() {
  test('fromItems writes values, quotes and nested JSON', () {
    final items = [
      {"id": 1, "name": "Alice", "active": true, "score": 1e16},
      {
        "id": 2,
        "name": 'Bob, "B"\nJr.',
        "note": null,
        "address": {
          "city": "東京",
          "geo": {
            "lat": 35.5,
            "tags": ["a", "b"],
          },
        },
      },
      {"id": 3, "small": 0.00001},
    ];
    final csv = UtilCsv.fromItems(items);
    expect(
      csv,
      'id,name,active,score,note,address,small\r\n'
      '1,Alice,true,10000000000000000.0,,,\r\n'
      '2,"Bob, ""B""\nJr.",,,,"{""city"":""東京"",""geo"":{""lat"":35.5,""tags"":[""a"",""b""]}}",\r\n'
      '3,,,,,,0.00001\r\n',
    );
    expect(UtilCsv.toItems(csv)[1], {
      "id": "2",
      "name": 'Bob, "B"\nJr.',
      "active": "",
      "score": "",
      "note": "",
      "address": '{"city":"東京","geo":{"lat":35.5,"tags":["a","b"]}}',
      "small": "",
    });
  });

  test('fromItems writes doubles without exponent', () {
    final cases = <double, String>{
      0.1: "0.1",
      1 / 3: "0.3333333333333333",
      1.0: "1.0",
      -0.0: "-0.0",
      1e16: "10000000000000000.0",
      1e21: "1000000000000000000000.0",
      1.25e22: "12500000000000000000000.0",
      1e-7: "0.0000001",
      1.5e-7: "0.00000015",
      -1e-5: "-0.00001",
      5e-324: "0.${'0' * 323}5",
      1.7976931348623157e308: "17976931348623157${'0' * 292}.0",
      double.infinity: "Infinity",
      double.negativeInfinity: "-Infinity",
    };
    cases.forEach((v, expected) => expect(cellOf(v), expected, reason: '$v'));
    expect(cellOf(double.nan), "NaN");
    // Map とリストの中は、データベースの toDict と同じ形。
    expect(
      cellOf({
        "a": [1.5, double.nan, double.negativeInfinity],
      }),
      r'"{""a"":[1.5,{""$float"":""NaN""},{""$float"":""-Infinity""}]}"',
    );
  });

  test('fromItems throws for values that cannot be converted', () {
    expect(() => cellOf(DateTime.utc(2026)), throwsArgumentError);
    expect(() => cellOf({"a": DateTime.utc(2026)}), throwsArgumentError);
  });

  test('fromItems returns an empty text without columns', () {
    expect(UtilCsv.fromItems([]), "");
    expect(UtilCsv.fromItems([{}]), "");
  });

  test('an empty value in a single column is kept when read back', () {
    final csv = UtilCsv.fromItems([
      {"a": "x"},
      {"a": ""},
      {"a": null},
    ]);
    expect(csv, 'a\r\nx\r\n""\r\n""\r\n');
    expect(UtilCsv.toItems(csv), [
      {"a": "x"},
      {"a": ""},
      {"a": ""},
    ]);
    expect(UtilCsv.toItems('a\nx\n\n\n'), [
      {"a": "x"},
    ]);
  });
}
