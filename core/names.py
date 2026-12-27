"""Splitting a name such as listIntPricesSum into type, variable and action."""
import re
from collections.abc import Container, Iterable, Sequence
from typing import Any

from core.source import LangError
from core.values import element, EnumDef, EnumValue, holds, Interface, is_group, is_list, is_map, Map, NUMBERS, own, Record
from core.types import Models, Value


# Order is irrelevant. Reject competing suffixes instead of guessing.
ACTIONS = ["HasValue", "Equals", "Not", "Length", "Under",
           "Read", "Over", "Each", "Int", "Add", "Sum", "Max", "Or",
           "DivMod", "AtLeast", "AtMost", "Abs", "Sqrt", "Sin", "Cos", "Tan", "Atan2",
           "Floor", "Ceiling", "Round", "Near", "Within", "ToDouble", "FromJson", "ToJson", "Where", "Every", "Any", "At", "Split", "Has", "Keys", "Values", "Remove",
           "Trim", "Upper", "Lower", "Before", "After", "RemoveStart", "RemoveEnd", "StartsWith", "EndsWith"]
# The actions on text with one answer, and how many texts each takes.
TEXT_ACTIONS = {"Trim": 0, "Upper": 0, "Lower": 0, **dict.fromkeys(("Before", "After", "RemoveStart", "RemoveEnd", "StartsWith", "EndsWith"), 1)}
# RoundTo is what Round(2) becomes, because its answer is a double. Nobody writes it.
# These are only actions on these types, so intFirstRound and stringNear stay ordinary names.
# "list" stands for every kind of list.
ONLY_ON = {**dict.fromkeys(TEXT_ACTIONS, ("string",)), **dict.fromkeys(("Where", "Every", "Any"), ("list",)), "At": ("list", "map"), "Has": ("map", "string"), **dict.fromkeys(("Keys", "Values", "Remove"), ("map",)), "Split": ("string", "listString"), "DivMod": ("int",), "Within": NUMBERS, "AtLeast": NUMBERS, "AtMost": NUMBERS, "Abs": NUMBERS, **dict.fromkeys(("ToDouble", "FromJson"), ("string",)),
           **dict.fromkeys(("Sqrt", "Sin", "Cos", "Tan", "Atan2", "Floor", "Ceiling", "Round", "RoundTo", "Near"), ("double",))}
# These follow a call, so no function can have their name.
AFTER_CALL = ("Failed",)
# These take a test for every item of a list.
ITEM_TESTS = ("Where", "Every", "Any")
BLOCK_ACTIONS = ("Equals", "Not", "HasValue", "Over", "Under", "Near", "Within", "Each")
# These give back one answer, so a call to them can be used as a value.
ANSWERS = ("Length", "Sum", "Max", "Or", "AtLeast", "AtMost", "Abs", "Sqrt", "Sin", "Cos", "Tan", "Atan2",
           "Floor", "Ceiling", "Round", "RoundTo", "At", "Split", "Has", "Keys", "Values", "ToJson", *TEXT_ACTIONS, *ITEM_TESTS)
BUILTIN_TYPES = ("string", "int", "double", "bool")
# comparison -> how many values it takes
CONDITIONS = {"Equals": 1, "Not": 1, "Over": 1, "Under": 1, "HasValue": 0, "Near": 2, "Within": 2}


# What other languages call them.
ELSEWHERE = {"Contains": "Has", "ContainsKey": "Has", "Includes": "Has", "Strip": "Trim"}


def works_on(action: str, kind: str) -> bool:
    """Whether a name of this type can end in the action."""
    kinds = ONLY_ON.get(action, (kind,))
    return kind in kinds or "list" in kinds and is_list(kind) or "map" in kinds and is_map(kind)


def misplaced(kind: str, name: str) -> str:
    """Why a call on a plain name is wrong, when the name ends in an action for another type or from another language."""
    for word in sorted((*ACTIONS, *ELSEWHERE), key=len, reverse=True):
        if name.endswith(word) and len(name) > len(word):
            if word in ELSEWHERE:
                return f"write {ELSEWHERE[word]} instead of {word}" if works_on(ELSEWHERE[word], kind) else ""
            return "" if works_on(word, kind) else f"{'an' if kind[0] in 'aeiou' else 'a'} {kind} has no {word}"
    return ""


def name_pattern(models: Iterable[str] = ()) -> re.Pattern[str]:
    plain = (*BUILTIN_TYPES, *models)
    types = "|".join(f"[{t[0].upper()}{t[0]}]{t[1:]}"
                     for t in (*(f"{group}{p[0].upper()}{p[1:]}" for group in ("list", "map") for p in plain), *plain))
    return re.compile(rf"^(global(?=[A-Z]))?({types})(\??)([A-Z]\w*)$")


class Ref:
    """A name split into scope, type, variable and action."""
    action: Any                     # None for a plain variable
    fields: Any                     # the definition of an enum, model or interface type
    base_fields: Any                # the same for the variable before any dot
    field: str | None
    checks: tuple[Any, ...] = ()    # the contract's Checks
    rules: tuple[Any, ...] = ()     # what the field must be, as Checks
    invalid_default: Value = None
    argument_default: Value = None
    lazy = False
    lazy_field = False
    loop_item = False
    piped = False                   # follows a |, so its answer may be set with =
    owner: str | None = None
    models: Any = None              # what FromJson may fill and ToJson may write

    def __init__(self, word: str, line: int, actions: Sequence[str] = ACTIONS,
                 models: Models | None = None, functions: Container[str] = ()) -> None:
        models = models or {}
        word, dot, member = word.partition(".")
        m = name_pattern(models).match(word)
        if not m:
            other = re.match(r"(dict|dictionary|hash|hashmap|table|lookup)([A-Z]\w*)$", word)
            if other and name_pattern(models).match("map" + other[2]):
                raise LangError(f"line {line}: call it map{other[2]}; map is the word for a {other[1]} here", token=line)
            if re.match(r"(list)?[Rr]ow\??[A-Z]", word):
                raise LangError(f"line {line}: a plain row is only for what self.sql gives, inside a function of a database", token=line)
            raise LangError(f"line {line}: '{word}' needs a type and a Capitalized name")
        scope, self.type, q, rest = m.groups()
        # globalIntAge declares intAge; a type is capitalized only after global.
        if bool(scope) != self.type[0].isupper():
            raise LangError(f"line {line}: bad type in '{word}'")
        self.type = self.type[0].lower() + self.type[1:]
        self.glob, self.nullable, self.action = bool(scope), bool(q), None
        every = actions
        actions = [a for a in actions if works_on(a, self.type)]
        if dot and (self.type in BUILTIN_TYPES or is_group(self.type)) and member in actions:
            self.action = member
            dot = ""
        else:
            candidates = [a for a in actions if rest.endswith(a) and len(rest) > len(a)]
            # Over/Under require a number. A list's KeepOver cannot mean Keep.Over.
            if self.type not in NUMBERS and len(candidates) > 1:
                candidates = [a for a in candidates if a not in ("Over", "Under")]
            if len(candidates) > 1:
                choices = " or ".join(f"{word[:-len(a)]}(+...)" if a == "Add" and not is_list(self.type)
                                      else f"{word[:-len(a)]}.{a}" for a in sorted(candidates))
                raise LangError(f"line {line}: NL101 ambiguous name '{word}': {choices}",
                                code="NL101", token=line)
            if candidates:
                self.action = candidates[0]
                rest = rest[:-len(self.action)]
        if self.nullable and is_group(self.type):
            raise LangError(f"line {line}: {"lists" if is_list(self.type) else "maps"} cannot be nullable")
        if is_group(self.type) and isinstance(models.get(element(self.type)), Interface):
            raise LangError(f"line {line}: a {"list" if is_list(self.type) else "map"} holds one concrete type, not an interface")
        self.key = self.type + q + rest
        self.line = line
        self.field = None
        self.base_type, self.base_nullable = self.type, self.nullable
        self.fields = self.base_fields = models.get(self.type)
        if self.nullable and (isinstance(self.fields, Interface) or getattr(self.fields, "sql", None)):
            raise LangError(f"line {line}: {'an interface' if isinstance(self.fields, Interface) else 'a database'} cannot be nullable")
        if dot:
            self.member(member, every, models, functions)
        self.path = self.key + (f".{self.field}" if self.field else "")
        if self.action == "ToJson":
            self.models = models

    def member(self, member: str, actions: Sequence[str], models: Models, functions: Container[str]) -> None:
        """The part after the dot: a field (with any action) or a method."""
        line = self.line
        if self.fields is None or isinstance(self.fields, EnumDef) or self.action:
            if is_list(self.type) and not self.action and member[0].islower():
                raise LangError(f"line {line}: a list has no {member}, but its items may; say so with Each, as in "
                                f"{self.type}{self.key[len(self.type):]}Each(this.{member}, ...)", token=line)
            raise LangError(f"line {line}: only a model variable can be followed by '.'")
        method = f"{self.type}.{member[:1].upper()}{member[1:]}"
        if method in functions:
            if member[0].isupper():
                raise LangError(f"line {line}: write .{member[0].lower()}{member[1:]}(...) with a small letter, "
                                f"because it is {self.type}'s own function", token=line)
            self.action = method
            return
        if isinstance(self.fields, Interface):
            raise LangError(f"line {line}: unknown interface method {member}")
        if not name_pattern(models).match(member.partition(".")[0]):
            raise LangError(f"line {line}: {self.type} has no field or method '{member}'")
        whole = member.partition(".")[0] in self.fields       # a column such as feed_max may end like an action
        inner = Ref(member, line, () if whole and "." not in member else actions, models, functions)
        if inner.glob or inner.key not in self.fields and not inner.action:
            raise LangError(f"line {line}: {self.type} has no field or method '{member}'")
        if inner.key not in self.fields:
            raise LangError(f"line {line}: {self.type} has no field '{inner.key}'")
        self.rules = inner.rules if inner.field else self.fields.rules.get(inner.key, ())
        self.field, self.action = inner.key + (f".{inner.field}" if inner.field else ""), inner.action
        self.type, self.nullable = inner.type, inner.nullable
        self.fields = models.get(self.type)

    @property
    def optional(self) -> bool:
        """Whether a call may leave this input out."""
        return self.nullable or self.argument_default is not None

    @property
    def code(self) -> str:
        """What generated code calls it."""
        return self.key.replace("?", "OrNull")

    def base_default(self) -> Value:
        if self.base_nullable:
            return None
        if isinstance(self.base_fields, EnumDef):
            return EnumValue(self.base_type, self.base_fields.members[0])
        if isinstance(self.base_fields, Interface):
            raise LangError(f"line {self.line}: interfaces are input parameters only")
        if self.base_fields is not None:
            return Record(self.base_type, {k: own(f[0]) for k, f in self.base_fields.items()})
        if is_map(self.base_type):
            return Map()
        return [] if is_list(self.base_type) else {"int": 0, "string": "", "double": 0.0, "bool": False}[self.base_type]

    def default(self) -> Value:
        return self.base_default()
