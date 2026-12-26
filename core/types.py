"""Names for the shapes passed around, used in type hints."""
from typing import Any

Token = tuple[str, str, int]        # kind, text, line
Node = tuple[Any, ...]              # ("lit", 5); the first item is its kind
Block = list[Node]
Value = Any                         # int, str, EnumValue, Record, a list of those, or None
Models = dict[str, Any]             # name -> Fields, EnumDef or Interface
Functions = dict[str, tuple[list[Any], Any]]    # Name -> (parameters and result as Refs, body)
