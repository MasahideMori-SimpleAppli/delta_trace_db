# coding: utf-8
from typing import Any, Dict, List, Optional


class UtilField:
    """
    (en) Utility for field access used in internal DB processing.

    (ja) DBの内部処理で利用する、フィールドアクセスに関するユーティリティです。
    """

    @staticmethod
    def get_nested_field_value(map_: Dict[str, Any], path: str) -> Optional[Any]:
        """
        (en) Access nested fields of a dictionary.
        Returns the found value, or None if it doesn't exist.

        (ja) 辞書の、ネストされたフィールドにアクセスするための関数です。
        見つかった値、または存在しなければ None を返します。

        Parameters
        ----------
        map_: Dict[str, Any]
            A map to explore.
        path: str
            A "." separated search path, such as user.name.
        """
        keys = path.split('.')
        current: Optional[Any] = map_
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        return current

    @staticmethod
    def has_field(map_: Dict[str, Any], path: str) -> bool:
        """
        (en) Returns whether the (nested) field exists.
        A field whose value is None also exists.

        (ja) （ネストされた）フィールドが存在するかどうかを返します。
        値が None のフィールドも存在するとみなします。

        Parameters
        ----------
        map_: Dict[str, Any]
            A map to explore.
        path: str
            A "." separated search path, such as user.name.
        """
        current: Any = map_
        for key in path.split('.'):
            if not isinstance(current, dict) or key not in current:
                return False
            current = current[key]
        return True

    @staticmethod
    def collect_keys(items: List[Dict[str, Any]]) -> List[str]:
        """
        (en) Returns the names of all fields used in the items, without
        duplicates, in the order in which they first appear.
        Nested fields are joined with ".". The inside of a list is not searched.

        (ja) 要素で使われている全てのフィールドの名前を、重複なしで
        最初に現れた順に返します。
        ネストしたフィールドは "." で連結します。リストの内側は探索しません。

        Parameters
        ----------
        items: List[Dict[str, Any]]
            The items to scan.
        """
        keys: Dict[str, None] = {}

        def scan(map_: Dict[str, Any], prefix: str) -> None:
            for key, value in map_.items():
                path = f"{prefix}{key}"
                keys[path] = None
                if isinstance(value, dict):
                    scan(value, f"{path}.")

        for item in items:
            scan(item, "")
        return list(keys)
