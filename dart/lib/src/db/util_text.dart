import 'dart:math' as math;

/// (en) The maximum number of characters (code points) of the text to look for.
/// The time is proportional to the length and to the amount of data.
///
/// (ja) 探す文章の長さの上限（文字数、コードポイント単位）です。
/// 時間は、長さとデータの量の積に比例します。
const int maxTextLength = 1000;

const String _half = "ｦｧｨｩｪｫｬｭｮｯｰｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ";
const String _full = "をぁぃぅぇぉゃゅょっーあいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわん";
const String _voicedHalf = "ｳｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾊﾋﾌﾍﾎ";
const String _voicedFull = "ゔがぎぐげござじずぜぞだぢづでどばびぶべぼ";
const String _semiHalf = "ﾊﾋﾌﾍﾎ";
const String _semiFull = "ぱぴぷぺぽ";
const String _kanji = "々〆㐀-䶿一-鿿豈-﫿";
const String _hira = "ぁ-ゟー";

/// 漢字の間に入る送り仮名（取り消し、問い合わせ、受け付け）。
const String _okuri = "いきぎしちびみりえけげせてねべめれ";

/// 1文字ずつの変換: 全角の英数字と記号、全角の空白、カタカナ、半角カナ。
final Map<int, int> _one = {
  for (int i = 0xFF01; i < 0xFF5F; i++) i: i - 0xFEE0,
  0x3000: 0x20,
  for (int i = 0x30A1; i < 0x30F7; i++) i: i - 0x60,
  for (int i = 0; i < _half.length; i++)
    _half.codeUnitAt(i): _full.codeUnitAt(i),
};

/// 濁点と半濁点の付いた半角カナの変換。
final Map<String, String> _two = {
  for (int i = 0; i < _voicedHalf.length; i++)
    "${_voicedHalf[i]}ﾞ": _voicedFull[i],
  for (int i = 0; i < _semiHalf.length; i++) "${_semiHalf[i]}ﾟ": _semiFull[i],
};

final RegExp _pairs = RegExp("[ｦ-ﾝ][ﾞﾟ]");

/// 英数字の並び。delta_trace_db や 0.10.1 のような並びを1語にする。
final RegExp _latin = RegExp(r"[0-9a-z]+(?:[_.\-][0-9a-z]+)*");
final RegExp _chunk = RegExp(
  "[^\\s、。・，．「」『』（）()\\[\\]{}<>【】〈〉《》,;:!?\"'`/\\\\|=+*&^%\$#@~…‥！？：；｜]+",
  unicode: true,
);
final RegExp _kinds = RegExp(
  "[0-9A-Za-z０-９Ａ-Ｚａ-ｚ_.\\-]+|[$_kanji]+[$_hira]?|[ァ-ヺーｦ-ﾟ]{2,}"
  "|[^\\x00-\\x7f$_kanji$_hiraァ-ヺーｦ-ﾟ０-９Ａ-Ｚａ-ｚ]+",
  unicode: true,
);
final RegExp _okurigana = RegExp("^[$_kanji]+[$_hira]\$", unicode: true);
final RegExp _space = RegExp(r"\s+");
final RegExp _bar = RegExp("[|｜]");
// 先頭の条件が無いと、漢字が長く続くときに、時間が長さの2乗になる。
final RegExp _compound = RegExp(
  "(?<![$_kanji])[$_kanji]+(?:[$_okuri][$_kanji]+)+[$_okuri]?",
  unicode: true,
);
final RegExp _joined = RegExp(
  "^(?:[$_kanji]+(?:[$_okuri][$_kanji]+)+[$_okuri]?|[$_kanji]{2,4})\$",
  unicode: true,
);
final RegExp _oneKanji = RegExp("[$_kanji]", unicode: true);

bool _isAscii(String s) {
  for (int i = 0; i < s.length; i++) {
    if (s.codeUnitAt(i) > 0x7F) return false;
  }
  return true;
}

/// 両端の . - _ を取り除く。正規表現で探すと、時間が長さの2乗になる。
String _trimMarks(String s) {
  int start = 0;
  int end = s.length;
  while (start < end && ".-_".contains(s[start])) {
    start++;
  }
  while (end > start && ".-_".contains(s[end - 1])) {
    end--;
  }
  return s.substring(start, end);
}

/// (en) Removes the differences of upper and lower case, full and half width,
/// and hiragana and katakana.
///
/// (ja) 大文字と小文字、全角と半角、ひらがなとカタカナの違いを無くします。
String normalizeText(String s) {
  if (_isAscii(s)) return s.toLowerCase();
  final String t = s.replaceAllMapped(_pairs, (m) => _two[m[0]] ?? m[0]!);
  final List<int> units = List.of(t.codeUnits);
  for (int i = 0; i < units.length; i++) {
    final int? c = _one[units[i]];
    if (c != null) units[i] = c;
  }
  // 言語によって違う、語の終わりの Σ の小文字を揃える。
  return String.fromCharCodes(units).toLowerCase().replaceAll("ς", "σ");
}

/// (en) Something to look for: a word, or words with the same meaning.
///
/// (ja) 探すものです。1つの言葉か、同じ意味として扱う言葉の組です。
abstract class TextTarget {
  String get text;

  /// 0（無い）から 1（そのままある）。
  double match(String doc);
}

/// 送り仮名か長音だけが違うときの点。
const double _loosePoint = 0.9;

/// (en) A word to look for.
///
/// (ja) 探す言葉です。そのまま見つからないときは、送り仮名の有無（取消と取り消し）か
/// 終わりの長音（サーバーとサーバ）だけが違うもの [loose]、文字の組 [grams]、
/// 送り仮名を除いた漢字1文字 [stem] で、似ているかどうかを調べます。
class TextWord implements TextTarget {
  @override
  final String text;
  final List<String> grams;
  final String? stem;
  final RegExp? loose;

  TextWord(this.text, int size, {bool isPhrase = false, this.stem})
    : grams = isPhrase ? const [] : _grams(text, size),
      loose = _loose(text, isPhrase);

  static RegExp? _loose(String text, bool isPhrase) {
    if (_joined.hasMatch(text)) {
      final List<String> kanji = [
        for (final RegExpMatch m in _oneKanji.allMatches(text)) m[0]!,
      ];
      return kanji.length > 4
          ? null
          : RegExp(kanji.join("[$_okuri]?"), unicode: true);
    }
    if (!isPhrase && text.runes.length > 2 && text.endsWith("ー")) {
      final String base = text.substring(0, text.length - 1);
      return RegExp("${RegExp.escape(base)}(?!ー)");
    }
    return null;
  }

  static List<String> _grams(String text, int size) {
    final List<int> r = text.runes.toList();
    if (r.length <= size) return const [];
    return {
      for (int i = 0; i + size <= r.length; i++)
        String.fromCharCodes(r, i, i + size),
    }.toList();
  }

  @override
  double match(String doc) {
    if (doc.contains(text)) return 1;
    if (loose != null && loose!.hasMatch(doc)) return _loosePoint;
    if (stem != null) return doc.contains(stem!) ? 0.5 : 0;
    if (grams.isEmpty) return 0;
    int n = 0;
    for (final String g in grams) {
      if (doc.contains(g)) n++;
    }
    final double c = n / grams.length;
    return c >= 0.5 ? 0.8 * c : 0; // 半分より少なければ、無関係とみなす
  }
}

/// (en) Words with the same meaning, such as "undo|cancel".
///
/// (ja) 「取り消し|undo|キャンセル」のように、同じ意味として扱う言葉です。一番近いものの点になります。
class TextGroup implements TextTarget {
  /// そのままの文字列と、それを分けた言葉。
  final List<(String, List<TextTarget>)> alternatives;

  TextGroup(this.alternatives);

  @override
  String get text => alternatives.map((a) => a.$1).join("|");

  @override
  double match(String doc) {
    double best = 0;
    for (final (String t, List<TextTarget> ws) in alternatives) {
      double x = 1;
      if (!doc.contains(t)) {
        x = 0;
        for (final TextTarget w in ws) {
          x += w.match(doc);
        }
        x /= ws.length;
      }
      if (x > best) best = x;
    }
    return best;
  }
}

/// (en) Splits the text into words. Japanese is split by the kinds of
/// characters, without a dictionary.
///
/// (ja) 文章を、探す言葉に分けます。日本語は言葉の間に空白が無いので、文字の種類で分けます。
/// 漢字の並び、カタカナの並び、英数字の並びを1語とし、助詞などのひらがなは捨てます。
List<TextTarget> splitText(String text) {
  final Map<String, TextTarget> out = {};
  void add(String w, int size, {bool isPhrase = false, String? stem}) => out
      .putIfAbsent(w, () => TextWord(w, size, isPhrase: isPhrase, stem: stem));

  // 「a|b」の並びを取り出す。正規表現で探すと、長い文章で時間が長さの2乗になる。
  final List<String> rest = [];
  for (final String part in text.split(_space)) {
    List<String> run = [];
    for (final String a in [...part.split(_bar), ""]) {
      if (a.isNotEmpty) {
        run.add(a);
        continue;
      }
      // 空の部分で、並びが切れる。
      final List<(String, List<TextTarget>)> alternatives = [];
      if (run.length > 1) {
        for (final String b in run) {
          final List<TextTarget> ws = splitText(b);
          if (ws.isNotEmpty) alternatives.add((normalizeText(b), ws));
        }
      }
      if (alternatives.length > 1) {
        final TextGroup g = TextGroup(alternatives);
        out.putIfAbsent(g.text, () => g);
      } else {
        rest.addAll(run);
      }
      run = [];
    }
  }
  final String joined = rest.join(" ").replaceAllMapped(_pairs, (m) {
    final String? c = _two[m[0]];
    return c == null ? m[0]! : String.fromCharCode(c.codeUnitAt(0) + 0x60);
  });
  for (final RegExpMatch c in _chunk.allMatches(joined)) {
    final String chunk = _trimMarks(c[0]!);
    final String whole = normalizeText(chunk);
    if (whole.isEmpty) continue;
    final int n = out.length;
    // カタカナは、ひらがなに変換する前に見分ける。
    for (final RegExpMatch m in _kinds.allMatches(chunk)) {
      String w = normalizeText(m[0]!);
      if (w.codeUnitAt(0) <= 0x7F) {
        for (final RegExpMatch x in _latin.allMatches(w)) {
          add(x[0]!, 3);
        }
        continue;
      }
      if (_okurigana.hasMatch(w)) {
        if (w.length == 2) {
          add(w, 2, stem: w[0]);
          continue;
        }
        w = w.substring(0, w.length - 1); // 漢字が2文字以上なら、送り仮名は要らない
      }
      add(w, 2);
    }
    if (out.length == n && !out.containsKey(whole)) {
      if (!_isAscii(whole)) add(whole, 2); // ひらがなだけの言葉
    } else if (out.length - n > 1) {
      for (final RegExpMatch m in _compound.allMatches(whole)) {
        add(m[0]!, 2, isPhrase: true);
      }
      add(whole, 2, isPhrase: true); // 並びのまま見つかれば、より近い
    }
  }
  return out.values.toList();
}

/// (en) Collects all strings in the value.
///
/// (ja) 値の中の文字列を全て集めます。
void collectText(dynamic value, List<String> out) {
  if (value is String) {
    out.add(value);
  } else if (value is Map) {
    for (final dynamic v in value.values) {
      collectText(v, out);
    }
  } else if (value is List) {
    for (final dynamic v in value) {
      collectText(v, out);
    }
  }
}

/// (en) One search. Call [add] for each item, and then [ranked].
/// The score is 1.0 if all words are found as they are. Words that many items
/// have count less.
///
/// (ja) 1回の検索です。要素を順に [add] し、最後に [ranked] を呼びます。
/// 点は、全ての言葉がそのままあれば 1.0 です。多くの要素にある言葉は、点への影響が小さくなります。
class TextSearch {
  final List<TextTarget> words;
  final List<int> _df; // その言葉をそのまま（送り仮名などの違いは除いて）含む要素の数
  final List<(List<double>, int)> _found = []; // 言葉ごとの一致と、文字列の長さ
  int _count = 0;

  TextSearch(String text) : this._(splitText(text));

  TextSearch._(this.words) : _df = List.filled(words.length, 0);

  /// 要素の文字列を加える。言葉が1つでも見つかれば true を返す。
  bool add(String text) {
    _count++;
    final String doc = normalizeText(text);
    final List<double> m = [for (final TextTarget w in words) w.match(doc)];
    if (m.every((x) => x == 0)) return false;
    for (int i = 0; i < m.length; i++) {
      if (m[i] >= _loosePoint) _df[i]++;
    }
    _found.add((m, doc.runes.length));
    return true;
  }

  /// 見つかった要素の (そのうちの何番目か, 点) を、点の高い順に返す。同点なら、文字列の短い順。
  List<(int, double)> ranked() {
    final List<double> weight = [
      for (final int d in _df) math.log(1 + (_count + 1) / (d + 1)),
    ];
    final double total = weight.fold(0, (a, b) => a + b);
    final List<(int, double)> out = [];
    for (int i = 0; i < _found.length; i++) {
      double s = 0;
      for (int k = 0; k < weight.length; k++) {
        s += weight[k] * _found[i].$1[k];
      }
      out.add((i, double.parse((s / total).toStringAsFixed(4))));
    }
    out.sort((a, b) {
      final int c = b.$2.compareTo(a.$2);
      if (c != 0) return c;
      final int d = _found[a.$1].$2.compareTo(_found[b.$1].$2);
      return d != 0 ? d : a.$1.compareTo(b.$1);
    });
    return out;
  }
}
