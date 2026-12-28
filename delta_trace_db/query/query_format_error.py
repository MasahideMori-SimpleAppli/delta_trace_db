# coding: utf-8
from enum import Enum
from typing import Any, Dict, List, Type, TypeVar

from delta_trace_db.query.util_name import UtilName

_E = TypeVar("_E", bound=Enum)


class QueryFormatError(ValueError, KeyError):
    """
    (en) Thrown when a query in JSON has a wrong or missing value.
    The message says what can be used instead, so it can be returned to an AI as it is.

    (ja) JSONのクエリに、間違った値や足りない値がある場合の例外です。
    代わりに使える値がメッセージに入るため、そのままAIに返せます。
    """

    def __init__(self, where: str, name: Any, candidates: List[str], message: str):
        """
        Parameters
        ----------
        where: str
            The place in the query (e.g. Query.type).
        name: Any
            The wrong value, or the name of the missing key.
        candidates: List[str]
            The similar names, or all names if none is similar.
        message: str
            The message.
        """
        super().__init__(message)
        self.where = where
        self.name = name
        self.candidates = candidates

    def __str__(self) -> str:
        return self.args[0]  # KeyError は、メッセージを引用符で囲んでしまう。

    def to_dict(self) -> Dict[str, Any]:
        """
        (en) Returns the contents in the form of a failed result.
        (ja) 失敗の結果の形で、内容を返します。
        """
        return {"className": "QueryFormatError", "isSuccess": False, "where": self.where, "name": self.name,
                "candidates": self.candidates, "errorMessage": str(self)}

    @staticmethod
    def parse_enum(enum_class: Type[_E], name: Any, where: str) -> _E:
        """
        (en) Returns the enum value of the name. (ja) 名前に対応する Enum の値を返します。
        """
        if isinstance(name, str) and name in enum_class.__members__:
            return enum_class.__members__[name]
        names = list(enum_class.__members__)
        similar = UtilName.similar(name, names) if isinstance(name, str) else []
        shown = UtilName.quote([name]) if isinstance(name, str) else "the value"
        hint = f"Did you mean {UtilName.quote(similar)}?" if similar else f"Use one of {UtilName.quote(names)}."
        raise QueryFormatError(where, name if isinstance(name, str) else None, similar or names,
                               f"{where}: {shown} cannot be used. {hint}")

    @staticmethod
    def require(src: Dict[str, Any], key: str, where: str) -> Any:
        """
        (en) Returns the value of a required key. (ja) 必須のキーの値を返します。
        """
        if key in src:
            return src[key]
        similar = UtilName.similar(key, list(src))
        hint = f" Rename {UtilName.quote(similar[:1])} to it." if similar else ""
        raise QueryFormatError(where, key, similar, f'{where}: "{key}" is required.{hint}')
