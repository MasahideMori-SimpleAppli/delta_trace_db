# coding: utf-8
from typing import List, Dict, Any, override

from file_state_manager.cloneable_file import CloneableFile
from file_state_manager.util_object_hash import UtilObjectHash

from delta_trace_db.query.enum_query_type import EnumQueryType
from delta_trace_db.query.query_format_error import QueryFormatError


class Permission(CloneableFile):
    className: str = "Permission"
    version: str = "2"

    def __init__(self, allows: List[EnumQueryType], deny_regex: bool = False):
        """
        (en) This class deals with database permissions.

        (ja) データベースのパーミッションに関するクラスです。

        Parameters
        ----------
        allows: List[EnumQueryType]
            Only calls of the specified type are allowed.
            If you attempt to process a query of a type not specified here,
            the QueryResult will return false.
        deny_regex: bool
            If True, queries whose query_node contains FieldMatchesRegex are not permitted.
            Versions before 0.11.3 ignore this.

        Raises
        ------
        ValueError
            Throws on ValueError if the allows is None.
        """
        super().__init__()
        if allows is None:
            raise ValueError("allows cannot be None")
        self.allows: List[EnumQueryType] = allows
        self.deny_regex: bool = deny_regex

    @classmethod
    def from_dict(cls, src: Dict[str, Any]) -> "Permission":
        allows = [QueryFormatError.parse_enum(EnumQueryType, e, "Permission.allows")
                  for e in QueryFormatError.value(src, "allows", "a list of strings", "Permission", True)]
        return cls(allows, deny_regex=QueryFormatError.value(src, "denyRegex", "true or false", "Permission") is True)

    @override
    def clone(self) -> "Permission":
        return Permission.from_dict(self.to_dict())

    @override
    def to_dict(self) -> Dict[str, Any]:
        m_allows: List[str] = [i.name for i in self.allows]
        return {
            "className": self.className,
            "version": self.version,
            "allows": m_allows,
            "denyRegex": self.deny_regex,
        }

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Permission):
            return False
        return self.allows == other.allows and self.deny_regex == other.deny_regex

    def __hash__(self) -> int:
        return hash((UtilObjectHash.calc_list(self.allows), self.deny_regex))
