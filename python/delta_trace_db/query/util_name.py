# coding: utf-8
from typing import Iterable, List


class UtilName:
    """
    (en) Utilities for finding names similar to a wrong name.
    The results are the same as in the Dart version.

    (ja) 間違った名前に近い名前を探すためのユーティリティです。
    結果は Dart版と同じになります。
    """

    @staticmethod
    def similar(name: str, names: Iterable[str], limit: int = 3) -> List[str]:
        """
        (en) Returns the similar names, the most similar first.
        Case, "_" and "-" are ignored.

        (ja) 近い名前を、近い順に返します。大文字と小文字、"_"、"-" の違いは無視します。

        Parameters
        ----------
        name: str
            The wrong name.
        names: Iterable[str]
            The existing names.
        limit: int
            The maximum number of names to return.
        """
        a = UtilName._normalize(name)
        near, partial = [], []
        for i, other in enumerate(names):
            b = UtilName._normalize(other)
            allowed = max(1, max(len(a), len(b)) // 3)
            distance = UtilName._distance(a, b, allowed)
            if distance <= allowed:
                near.append((distance, i, other))
            elif min(len(a), len(b)) >= 3 and (a in b or b in a):
                partial.append((abs(len(a) - len(b)), i, other))
        # username と name のように一方が他方を含むものは、近い名前が無い場合だけ使う。
        return [e[2] for e in sorted(near or partial)[:limit]]

    @staticmethod
    def quote(names: Iterable[str]) -> str:
        """
        (en) Returns the names for a message. A long name is shortened.
        (ja) メッセージに入れる形で名前を返します。長い名前は短くします。
        """
        return ", ".join(f'"{n if len(n) <= 50 else n[:50] + "…"}"' for n in names)

    @staticmethod
    def _normalize(name: str) -> str:
        return name.lower().replace("_", "").replace("-", "")

    @staticmethod
    def _distance(a: str, b: str, allowed: int) -> int:
        """
        (en) The number of edits (insert, delete, replace, swap neighbors) between
        the names, or allowed + 1 if it is clearly more than allowed.

        (ja) 名前の間の編集（挿入、削除、置換、隣同士の入れ替え）の回数です。
        明らかに allowed を超える場合は、allowed + 1 を返します。
        """
        if abs(len(a) - len(b)) > allowed:
            return allowed + 1
        before: List[int] = []
        row = list(range(len(b) + 1))
        for i in range(1, len(a) + 1):
            new = [i]
            for j in range(1, len(b) + 1):
                cost = 0 if a[i - 1] == b[j - 1] else 1
                d = min(row[j] + 1, new[j - 1] + 1, row[j - 1] + cost)
                if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                    d = min(d, before[j - 2] + 1)
                new.append(d)
            before, row = row, new
        return row[len(b)]
