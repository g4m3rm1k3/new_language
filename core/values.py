"""Types and the values programs work with."""
import decimal
import math
import re
from dataclasses import dataclass
from typing import Any

from core.source import LangError
from core.types import Value


def is_list(kind: str) -> bool:
    """listInt, listString or a list of a user type such as listCustomer."""
    return re.match(r"list[A-Z]", kind) is not None


def is_map(kind: str) -> bool:
    """mapInt, mapString or a map to a user type: every value has a text to find it by."""
    return re.match(r"map[A-Z]", kind) is not None


def is_group(kind: str) -> bool:
    return is_list(kind) or is_map(kind)


def element(kind: str) -> str:
    start = 4 if is_list(kind) else 3
    return kind[start].lower() + kind[start + 1:]


KINDS = {"int": int, "string": str, "double": float, "bool": bool}
NUMBERS = ("int", "double")


def kind_of(value: Value) -> str:
    """The NL type of a value."""
    if isinstance(value, list):
        return "list"
    return value.type if isinstance(value, EnumValue) else value.model if isinstance(value, Record) else \
        next((kind for kind, python in KINDS.items() if type(value) is python), type(value).__name__)


def number_text(value: float) -> str:
    """The shortest digits that give back this double, written as JavaScript writes them."""
    if value == 0:
        return "0"
    digits, _, power = f"{abs(value)!r}".partition("e")
    whole, _, part = digits.partition(".")
    point = len(whole) + int(power or 0)
    digits = whole + part
    point -= len(digits) - len(digits.lstrip("0"))
    digits = digits.strip("0")
    sign, size = "-" if value < 0 else "", len(digits)
    if size <= point <= 21:
        return sign + digits.ljust(point, "0")
    if 0 < point <= 21:
        return f"{sign}{digits[:point]}.{digits[point:]}"
    if -6 < point <= 0:
        return f"{sign}0.{'0' * -point}{digits}"
    fraction = "." + digits[1:] if size > 1 else ""
    return f"{sign}{digits[0]}{fraction}e{point - 1:+d}"


def no_key(key: str) -> str:
    return f'there is no "{key}" in the map'


def text_upper(text: str) -> str:
    return text.upper() if text.isascii() else "".join(c.upper() if len(c.upper()) == 1 else c for c in text)


def text_lower(text: str) -> str:
    return text.lower() if text.isascii() else "".join(c.lower() if len(c.lower()) == 1 else c for c in text)


def round_to(value: float, places: int) -> float:
    """Rounds the digits you see, so 2.675 is 2.68. Halves go up."""
    if abs(value) >= 1e15:      # nothing is left after the point
        return value
    size = decimal.Decimal(10) ** places
    return float((decimal.Decimal(repr(value)) * size + decimal.Decimal("0.5")).to_integral_value(decimal.ROUND_FLOOR) / size)


def no_text(part: str) -> str:
    return f'there is no "{part}" in the text'


def no_item(at: int, size: int) -> str:
    return f"there is no item {at} in a list of {size}; the first is 0"


def text_split(text: str, by: str) -> list[str]:
    """The pieces between the separators. Two in a row have an empty piece between them."""
    if by == "":
        raise LangError("cannot split on an empty text; leave it out to get the letters")
    return text.split(by) if text else []


def text_lines(text: str) -> list[str]:
    """The lines of a text. An end of line at the very end starts no new line."""
    found = re.split("\r\n|\n|\r", text)
    return found[:-1] if found[-1] == "" else found


def shown(value: Value) -> str:
    if isinstance(value, EnumValue):
        return f"{value.type}.{value.name}"
    return f'"{value}"' if isinstance(value, str) else display(value)


def checked(value: Value) -> Value:
    """Ints are 32-bit, the same as in the compiled C#. Doubles are always finite."""
    for v in value if isinstance(value, list) else [value]:
        if isinstance(v, int) and not -2**31 <= v < 2**31:
            raise LangError(f"int overflow: {v}")
        if isinstance(v, float) and not math.isfinite(v):
            raise LangError("double overflow")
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
    """A model's fields: name -> (default, may be left out)."""
    implements: str | None = None

    def __init__(self) -> None:
        super().__init__()
        self.types: dict[str, str] = {}     # name -> type
        self.names: dict[str, str] = {}     # name -> its name in the code being written
        self.rules: dict[str, tuple[Any, ...]] = {}     # name -> what its value must be, as Checks
        self.sql: Any = None                # for a database, its SqlFile
        self.models: dict[str, Any] = {}    # for a database, the types its rows may fill
        self.whole = False                  # whether Python reads and writes its JSON with the shared helpers
        self.optional = False               # whether a name with ? may hold one, which SQL can leave empty
        self.title = ""                     # what Python calls a type that has no name here
        self.needs = ""                     # the rule that an empty one would break, as in intFlutes > 0


class Map(dict):
    """A map's values: text -> value, in the order they came."""
    def __str__(self) -> str:
        return "{" + ", ".join(f"{key}: {display(value)}" for key, value in self.items()) + "}"


class Record(dict):
    """A model value: field name -> value."""
    def __init__(self, model: str, fields: dict[str, Value]) -> None:
        super().__init__(fields)
        self.model = model

    def copy(self) -> "Record":
        return Record(self.model, {k: own(v) for k, v in self.items()})

    def __str__(self) -> str:
        parts = ", ".join(f"{label(k)}={display(v)}"
                          for k, v in self.items())
        title = re.sub(r"\d", "", self.model)         # a plain row has a hidden number
        return f"{title[0].upper()}{title[1:]}({parts})"


def label(key: str) -> str:
    """A name without its type: doubleSpeed -> Speed, listPointPath -> Path."""
    return re.sub(r"^((list|map)[A-Z])?[a-z]+\??", "", key)


NOTHING = "null"       # in the last place of a function: it gives nothing back


def snake(name: str) -> str:
    """diffLines is diff_lines, and OldNo is old_no."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).lower()


def holds(value: Value, kind: str) -> bool:
    """Whether a value has exactly this type."""
    if is_list(kind):
        return isinstance(value, list) and all(holds(v, element(kind)) for v in value)
    if is_map(kind):
        return isinstance(value, Map) and all(holds(v, element(kind)) for v in value.values())
    if kind in KINDS:
        return type(value) is KINDS[kind]
    return getattr(value, "type" if isinstance(value, EnumValue) else "model", None) == kind


def own(value: Value) -> Value:
    """A copy that shares nothing, so changing an item never changes a list by surprise."""
    if isinstance(value, list):
        return [own(v) for v in value]
    if isinstance(value, Map):
        return Map({key: own(v) for key, v in value.items()})
    return value.copy() if isinstance(value, Record) else value


def display(value: Value) -> str:
    """The text print shows."""
    if isinstance(value, list):
        return f"[{', '.join(map(display, value))}]"
    if isinstance(value, float):
        return number_text(value)
    return "null" if value is None else str(value).lower() if isinstance(value, bool) else str(value)


def widened(value: Value, kind: str) -> Value:
    """An int fits wherever a double is wanted."""
    if kind == "double" and type(value) is int:
        return float(value)
    if kind == "listDouble" and isinstance(value, list):
        return [widened(v, "double") for v in value]
    return value
