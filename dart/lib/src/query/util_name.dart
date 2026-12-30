/// (en) Utilities for finding names similar to a wrong name.
/// The results are the same as in the Python version.
///
/// (ja) 間違った名前に近い名前を探すためのユーティリティです。
/// 結果は Python版と同じになります。
class UtilName {
  /// (en) Returns the similar names, the most similar first.
  /// Case, "_" and "-" are ignored.
  ///
  /// (ja) 近い名前を、近い順に返します。大文字と小文字、"_"、"-" の違いは無視します。
  ///
  /// * [name] : The wrong name.
  /// * [names] : The existing names.
  /// * [limit] : The maximum number of names to return.
  static List<String> similar(
    String name,
    Iterable<String> names, {
    int limit = 3,
  }) {
    final String a = _normalize(name);
    final List<int> ra = a.runes.toList();
    final List<(int, int, String)> near = [];
    final List<(int, int, String)> partial = [];
    int i = 0;
    for (final String other in names) {
      final String b = _normalize(other);
      final List<int> rb = b.runes.toList();
      final int longer = ra.length > rb.length ? ra.length : rb.length;
      final int shorter = ra.length > rb.length ? rb.length : ra.length;
      final int allowed = longer ~/ 3 > 1 ? longer ~/ 3 : 1;
      final int distance = _distance(ra, rb, allowed);
      if (distance <= allowed) {
        near.add((distance, i, other));
      } else if (shorter >= 3 && (a.contains(b) || b.contains(a))) {
        partial.add((longer - shorter, i, other));
      }
      i++;
    }
    // username と name のように一方が他方を含むものは、近い名前が無い場合だけ使う。
    final r = near.isNotEmpty ? near : partial;
    r.sort((x, y) => x.$1 != y.$1 ? x.$1 - y.$1 : x.$2 - y.$2);
    return [for (final e in r.take(limit)) e.$3];
  }

  /// (en) Returns the names for a message. A long name is shortened.
  ///
  /// (ja) メッセージに入れる形で名前を返します。長い名前は短くします。
  ///
  /// * [names] : The names.
  static String quote(Iterable<String> names) => names
      .map(
        (n) => n.runes.length <= 50
            ? '"$n"'
            : '"${String.fromCharCodes(n.runes.take(50))}…"',
      )
      .join(", ");

  static String _normalize(String name) =>
      name.toLowerCase().replaceAll("_", "").replaceAll("-", "");

  /// (en) The number of edits (insert, delete, replace, swap neighbors) between
  /// the names, or allowed + 1 if it is clearly more than allowed.
  ///
  /// (ja) 名前の間の編集（挿入、削除、置換、隣同士の入れ替え）の回数です。
  /// 明らかに allowed を超える場合は、allowed + 1 を返します。
  static int _distance(List<int> a, List<int> b, int allowed) {
    if ((a.length - b.length).abs() > allowed) return allowed + 1;
    List<int> before = [];
    List<int> row = [for (int j = 0; j <= b.length; j++) j];
    for (int i = 1; i <= a.length; i++) {
      final List<int> next = [i];
      for (int j = 1; j <= b.length; j++) {
        final int cost = a[i - 1] == b[j - 1] ? 0 : 1;
        int d = row[j] + 1;
        if (next[j - 1] + 1 < d) d = next[j - 1] + 1;
        if (row[j - 1] + cost < d) d = row[j - 1] + cost;
        if (i > 1 &&
            j > 1 &&
            a[i - 1] == b[j - 2] &&
            a[i - 2] == b[j - 1] &&
            before[j - 2] + 1 < d) {
          d = before[j - 2] + 1;
        }
        next.add(d);
      }
      before = row;
      row = next;
    }
    return row[b.length];
  }
}
