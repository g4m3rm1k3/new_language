"""Types and the values programs work with."""
import re
from dataclasses import dataclass
from typing import Any

from core.source import LangError
from core.types import Value


def is_list(kind: str) -> bool:
    """listInt, listString or a list of a user type such as listCustomer."""
    return re.match(r"list[A-Z]", kind) is not None


def element(kind: str) -> str:
    return kind[4].lower() + kind[5:]


def shown(value: Value) -> str:
    if isinstance(value, EnumValue):
        return f"{value.type}.{value.name}"
    return f'"{value}"' if isinstance(value, str) else str(value)


def checked(value: Value) -> Value:
    """Ints are 32-bit, the same as in the compiled C#."""
    for v in value if isinstance(value, list) else [value]:
        if isinstance(v, int) and not -2**31 <= v < 2**31:
            raise LangError(f"int overflow: {v}")
    return value


@dataclass(frozen=True)
class EnumValue:
    type: str
    name: str

    def __str__(self) -> str:
        return self.name


@dataclass
class EnumDef:
    members: tuple


class Interface:
    def __init__(self) -> None:
        self.methods: dict[str, list[Any]] = {}
        self.implementations: set[str] = set()


class Fields(dict):
    implements: str | None = None


class Record(dict):
    """A model value: field name -> value."""
    def __init__(self, model: str, fields: dict[str, Value]) -> None:
        super().__init__(fields)
        self.model = model

    def copy(self) -> "Record":
        return Record(self.model, {k: list(v) if isinstance(v, list) else v
                                   for k, v in self.items()})

    def __str__(self) -> str:
        parts = ", ".join(f"{NAME_LABEL.sub('', k)}={'null' if v is None else v}"
                          for k, v in self.items())
        return f"{self.model[0].upper()}{self.model[1:]}({parts})"


NAME_LABEL = re.compile(r"^(string|int)\??")


def holds(value: Value, kind: str) -> bool:
    """Whether a value has exactly this type."""
    if is_list(kind):
        return isinstance(value, list) and all(holds(v, element(kind)) for v in value)
    if kind in ("int", "string"):
        return type(value) is {"int": int, "string": str}[kind]
    return getattr(value, "type" if isinstance(value, EnumValue) else "model", None) == kind


def own(value: Value) -> Value:
    """A copy that shares nothing, so changing an item never changes a list by surprise."""
    if isinstance(value, list):
        return [own(v) for v in value]
    return value.copy() if isinstance(value, Record) else value


def display(value: Value) -> str:
    return f"[{', '.join(map(str, value))}]" if isinstance(value, list) else str(value)
