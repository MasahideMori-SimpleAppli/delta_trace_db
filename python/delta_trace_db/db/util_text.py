# coding: utf-8
"""
ゆるい検索（searchText）の、言葉の分け方と点の付け方。

辞書や形態素解析は使わない。Dart でも同じ結果になるように、文字の変換は自前の表で行う。
"""
import heapq
import math
import re
from typing import Any, Dict, List, Optional, Tuple

MAX_TEXT_LENGTH = 1000  # 探す文章の長さの上限（文字数）。時間は、長さとデータの量の積に比例する

_HALF = "ｦｧｨｩｪｫｬｭｮｯｰｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ"
_FULL = "をぁぃぅぇぉゃゅょっーあいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわん"
_VOICED = dict(zip("ウカキクケコサシスセソタチツテトハヒフヘホ", "ヴガギグゲゴザジズゼゾダヂヅデドバビブベボ"))
_SEMI = dict(zip("ハヒフヘホ", "パピプペポ"))


def _tables() -> Tuple[Dict[int, str], Dict[str, str]]:
    one = {i: chr(i - 0xFEE0) for i in range(0xFF01, 0xFF5F)}  # 全角の英数字と記号
    one[0x3000] = " "
    one.update({i: chr(i - 0x60) for i in range(0x30A1, 0x30F7)})  # カタカナ → ひらがな
    one.update({ord(a): b for a, b in zip(_HALF, _FULL)})
    two = {}
    kata = {chr(ord(b) + 0x60) if "ぁ" <= b <= "ん" else b: a for a, b in zip(_HALF, _FULL)}
    for table, mark in ((_VOICED, "ﾞ"), (_SEMI, "ﾟ")):
        for a, b in table.items():
            two[kata[a] + mark] = chr(ord(b) - 0x60)
    return one, two


_ONE, _TWO = _tables()
_pairs = re.compile("[ｦ-ﾝ][ﾞﾟ]")


def normalize(s: str) -> str:
    """大文字と小文字、全角と半角、ひらがなとカタカナの違いを無くす。"""
    if s.isascii():
        return s.lower()
    s = _pairs.sub(lambda m: _TWO.get(m[0], m[0]), s)
    return s.translate(_ONE).lower().replace("ς", "σ")  # Python だけが、語の終わりの Σ を ς にする


_KATA = [(chr(i), chr(i - 0x60)) for i in range(0x30A1, 0x30F7)]
_has_kata = re.compile("[ァ-ヶ]")
_has_width = re.compile("[！-～　ｦ-ﾟ]")


def normalize_all(docs: List[str]) -> List[str]:
    """[normalize(d) for d in docs] と同じ。1文字ずつ変換すると遅いので、つなげてまとめて置き換える。"""
    s = "\0".join(docs)
    if not s.isascii():
        if _has_width.search(s):
            return [normalize(d) for d in docs]
        if _has_kata.search(s):
            for a, b in _KATA:
                s = s.replace(a, b)
    out = s.lower().replace("ς", "σ").split("\0")
    return out if len(out) == len(docs) else [normalize(d) for d in docs]


# 言葉の区切り。英数字は、delta_trace_db や 0.10.1 のような並びを1語にする
_LATIN = re.compile(r"[0-9a-z]+(?:[_.\-][0-9a-z]+)*")
_KANJI = "々〆㐀-䶿一-鿿豈-﫿"
_HIRA = "ぁ-ゟー"
_OKURI = "いきぎしちびみりえけげせてねべめれ"  # 漢字の間に入る送り仮名（取り消し、問い合わせ、受け付け）
_CHUNK = re.compile(f"[^\\s、。・，．「」『』（）()\\[\\]{{}}<>【】〈〉《》,;:!?\"'`/\\\\|=+*&^%$#@~…‥！？：；｜]+")
_BAR = re.compile("[|｜]")
_TOKEN = re.compile(f"[0-9A-Za-z０-９Ａ-Ｚａ-ｚ_.\\-]+|[{_KANJI}]+[{_HIRA}]?|[ァ-ヺーｦ-ﾟ]{{2,}}|[^\\x00-\\x7f{_HIRA}{_KANJI}ァ-ヺーｦ-ﾟ０-９Ａ-Ｚａ-ｚ]+")
# 先頭の条件が無いと、漢字が長く続くときに、時間が長さの2乗になる
_COMPOUND = re.compile(f"(?<![{_KANJI}])[{_KANJI}]+(?:[{_OKURI}][{_KANJI}]+)+[{_OKURI}]?")
_ONE_KANJI = re.compile(f"[{_KANJI}]")
_WORD = 0.5  # 言葉の一部だけが見つかったとき、これより少なければ無関係とみなす
_LOOSE = 0.9  # 送り仮名か長音だけが違うとき


class Word:
    """
    探す言葉。そのまま見つからないときは、次の方法で似ているかどうかを調べる。
    loose は、送り仮名の有無（取消と取り消し）か、終わりの長音（サーバーとサーバ）だけが違うもの。
    grams は文字の組。stem は送り仮名を除いた漢字1文字（「消し」と「消す」を近いとみなす）。
    """
    __slots__ = ("text", "grams", "stem", "loose")

    def __init__(self, text: str, size: int, phrase: bool = False, stem: Optional[str] = None):
        # phrase は、文章の中の並びそのもの
        self.text = text
        self.stem = stem
        self.grams = () if phrase or len(text) <= size else tuple(
            dict.fromkeys(text[i:i + size] for i in range(len(text) - size + 1)))
        self.loose = None
        if _COMPOUND.fullmatch(text) or re.fullmatch(f"[{_KANJI}]{{2,4}}", text):
            kanji = "".join(_ONE_KANJI.findall(text))
            if len(kanji) <= 4:
                self.loose = re.compile(f"[{_OKURI}]?".join(kanji))
        elif len(text) > 2 and text[-1] == "ー" and not phrase:
            self.loose = re.compile(re.escape(text[:-1]) + "(?!ー)")

    def match(self, doc: str) -> float:
        """0（無い）から 1（そのままある）。"""
        if self.text in doc:
            return 1.0
        if self.loose is not None and self.loose.search(doc):
            return _LOOSE
        if self.stem is not None:
            return 0.5 if self.stem in doc else 0.0
        if not self.grams:
            return 0.0
        c = sum([g in doc for g in self.grams]) / len(self.grams)
        return 0.8 * c if c >= _WORD else 0.0


class Group:
    """「取り消し|undo|キャンセル」のように、同じ意味として扱う言葉。一番近いものの点になる。"""
    __slots__ = ("alts",)

    def __init__(self, alts: List[Tuple[str, List[Word]]]):
        self.alts = alts  # (そのままの文字列, それを分けた言葉)

    @property
    def text(self) -> str:
        return "|".join(t for t, _ in self.alts)

    def match(self, doc: str) -> float:
        best = 0.0
        for t, ws in self.alts:
            x = 1.0 if t in doc else sum([w.match(doc) for w in ws]) / len(ws)
            if x > best:
                best = x
        return best


def words(text: str) -> List[Any]:
    """
    文章を、探す言葉（Word か Group）に分ける。日本語は言葉の間に空白が無いので、文字の種類で分ける。
    漢字の並び、カタカナの並び、英数字の並びを1語とし、助詞などのひらがなは捨てる。
    """
    out: Dict[str, Any] = {}

    # 「a|b」の並びを取り出す。正規表現で探すと、長い文章で時間が長さの2乗になる。
    rest: List[str] = []
    for part in text.split():
        run: List[str] = []
        for a in _BAR.split(part) + [""]:  # 空の部分で、並びが切れる
            if a:
                run.append(a)
                continue
            alts = [(normalize(b), ws) for b in run if (ws := words(b))] if len(run) > 1 else []
            if len(alts) > 1:
                g = Group(alts)
                out.setdefault(g.text, g)
            else:
                rest += run
            run = []
    text = " ".join(rest)

    def add(w: str, size: int, phrase: bool = False, stem: Optional[str] = None) -> None:
        if w not in out:
            out[w] = Word(w, size, phrase, stem)

    for chunk in _CHUNK.findall(_pairs.sub(lambda m: chr(ord(_TWO[m[0]]) + 0x60) if m[0] in _TWO else m[0], text)):
        chunk = chunk.strip(".-_")
        whole = normalize(chunk)
        if not whole:
            continue
        n = len(out)
        # カタカナは、ひらがなに変換する前に見分ける
        for m in _TOKEN.finditer(chunk):
            w = normalize(m[0])
            if w[0].isascii():
                for x in _LATIN.findall(w):
                    add(x, 3)
                continue
            if re.fullmatch(f"[{_KANJI}]+[{_HIRA}]", w):
                if len(w) == 2:
                    add(w, 2, stem=w[0])
                    continue
                w = w[:-1]  # 漢字が2文字以上なら、送り仮名は要らない
            add(w, 2)
        if len(out) == n and whole not in out:  # ひらがなだけの言葉
            if not whole.isascii():
                add(whole, 2)
        elif len(out) - n > 1:
            for m in _COMPOUND.finditer(whole):
                add(m[0], 2, True)
            add(whole, 2, True)  # 並びのまま見つかれば、より近い
    return list(out.values())


def collect_text(value: Any, out: List[str]) -> None:
    """値の中の文字列を全て集める。"""
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, dict):
        for v in value.values():
            collect_text(v, out)
    elif isinstance(value, list):
        for v in value:
            collect_text(v, out)


class TextSearch:
    """
    1回の検索。要素を順に add し、最後に ranked を呼ぶ。
    df は、その言葉をそのまま（送り仮名などの違いは除いて）含む要素の数。
    点は 0 より大きく 1 以下で、全ての言葉がそのままあれば 1。多くの要素にある言葉は、点への影響が小さい。
    """

    def __init__(self, text: str):
        self.words = words(text)
        self.count = 0
        self.df = [0] * len(self.words)
        self.found: List[Tuple[Tuple[float, ...], int]] = []  # (言葉ごとの一致, 文字列の長さ)

    def add(self, docs: List[str]) -> List[int]:
        """要素の文字列（要素ごとに1つ）を加える。言葉が1つでも見つかった要素の位置を返す。"""
        self.count += len(docs)
        out = []
        for i, doc in enumerate(normalize_all(docs)):
            m = tuple([w.match(doc) for w in self.words])
            if not any(m):
                continue
            for k, v in enumerate(m):
                self.df[k] += v >= _LOOSE
            self.found.append((m, len(doc)))
            out.append(i)
        return out

    def ranked(self, limit: Optional[int] = None) -> List[Tuple[int, float]]:
        """見つかった要素の (そのうちの何番目か, 点) を、点の高い順に limit 件まで返す。同点なら、文字列の短い順。"""
        weight = [math.log(1 + (self.count + 1) / (d + 1)) for d in self.df]
        total = sum(weight) or 1.0
        score = {m: round(sum(w * x for w, x in zip(weight, m)) / total, 4) for m in {m for m, _ in self.found}}
        rows = [(-score[m], n, i) for i, (m, n) in enumerate(self.found)]
        if limit is not None and limit * 10 < len(rows):
            rows = heapq.nsmallest(limit, rows)
        else:
            rows = sorted(rows)[:limit]
        return [(i, -x) for x, _, i in rows]
