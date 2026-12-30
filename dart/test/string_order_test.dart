import 'package:delta_trace_db/delta_trace_db.dart';
import 'package:test/test.dart';

void main() {
  // コードポイント順。UTF-16 の順では、絵文字が半角カナと全角英字より前になる。
  const List<String> sorted = [
    "",
    "a",
    "ab",
    "あ",
    "漢",
    "Ａ",
    "ｱ",
    "😀",
    "😀a",
    "😁",
  ];

  test('strings are sorted in the order of code points', () {
    for (final vType in [EnumValueType.auto_, EnumValueType.string_]) {
      final List<Map<String, dynamic>> items = [
        for (final s in sorted.reversed) {"s": s},
      ];
      items.sort(SingleSort(field: "s", vType: vType).getComparator());
      expect(items.map((e) => e["s"]), sorted);
    }
  });

  test('strings are compared in the order of code points', () {
    for (final vType in [
      EnumValueType.auto_,
      EnumValueType.string_,
      EnumValueType.stringIgnoreCase_,
    ]) {
      for (int i = 0; i < sorted.length; i++) {
        for (int j = 0; j < sorted.length; j++) {
          final Map<String, dynamic> d = {"s": sorted[i]};
          final String v = sorted[j];
          final String reason = "$vType $i $j";
          expect(
            FieldGreaterThan("s", v, vType: vType).evaluate(d),
            i > j,
            reason: reason,
          );
          expect(
            FieldLessThan("s", v, vType: vType).evaluate(d),
            i < j,
            reason: reason,
          );
          expect(
            FieldGreaterThanOrEqual("s", v, vType: vType).evaluate(d),
            i >= j,
            reason: reason,
          );
          expect(
            FieldLessThanOrEqual("s", v, vType: vType).evaluate(d),
            i <= j,
            reason: reason,
          );
        }
      }
    }
  });
}
