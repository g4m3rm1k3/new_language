"""The pieces of a parsed program that are not plain tuples."""
import operator
import re
from dataclasses import dataclass, field
from collections.abc import Iterator
from typing import Any

from core.names import Ref
from core.source import LangError, SourceLine
from core.values import display, shown


NUMBER_IN_TEXT = 'to put a number in text, write it as a step: stringName("Total: ", +intTotal);'
FAIL_TEXT = "fail needs text, as in fail \"Not enough money\";"
STEPS = ("+", "-", "*", "/", "%")
LOW_FIRST = "Within takes the lower value first"
BY_ZERO = {"/": "cannot divide by 0", "%": "cannot take a remainder by 0"}


@dataclass(frozen=True)
class Calculation:
    """The test in if(intA(+1, %3)Equals(0)): both values are in the arguments.
    The action True tests a function's bool answer, as in if(intAIsLarge())."""
    action: str
    line: int


@dataclass(frozen=True)
class Joined:
    """Tests joined with one word: the arguments are ("test", ref, args) nodes."""
    word: str       # "and" or "or"
    line: int


@dataclass(frozen=True)
class Example:
    """example price(200, 3) = 600;   or   example pay(100, 500) fails;"""
    name: str
    values: tuple
    expected: object
    line: int
    fails: bool = False     # the contract must reject the call

    def __str__(self) -> str:
        return f"{self.name}({', '.join(map(shown, self.values))})"


class FunctionReturn(Exception):
    """Unwind nested blocks to the current function's result check."""


INVERSE = {">": "<=", "<": ">=", "==": "!=", "!=": "==", ">=": "<", "<=": ">"}
COMPARISONS = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
               ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


@dataclass(frozen=True)
class Check:
    op: str
    bound: int | float | str  # literal or input name
    why: str | None = field(default=None, compare=False)      # the reason after ? fail

    def allows(self, value: Any) -> bool:
        return bool(COMPARISONS[self.op](value, self.bound))

    def message(self, param: Ref) -> str:
        return self.reason(param.key)

    def reason(self, key: str) -> str:
        if self.why is not None:
            return self.why
        return f"contract failed: {key} {self.op} "\
            f"{self.bound if isinstance(self.bound, str) else display(self.bound)}"


def broken_rule(rules: tuple[Check, ...], key: str, value: Any) -> str | None:
    """Why a field cannot have this value. A field may be empty when its name has a ?."""
    return None if value is None else next((rule.reason(key) for rule in rules if not rule.allows(value)), None)


def located(error: LangError, node: Any) -> LangError:
    """The same error, saying which line it came from."""
    if re.search(r"line \d+:", str(error)):
        return error
    line = line_of(node)
    return error if line is None else \
        type(error)(f"line {line}: {error}", code=error.code, token=line, file=error.file)


def line_of(node: Any) -> int | None:
    """The line a statement starts on."""
    def places(piece: object) -> Iterator[int]:
        if isinstance(piece, SourceLine):
            yield piece
        elif isinstance(piece, (list, tuple)):
            for item in piece:
                yield from places(item)

    if node[0] in ("print", "return", "fail"):
        return int(node[2])
    if node[0] == "run":
        return int(node[1][5])
    if node[0] in ("pyset", "netset", "pycall", "net"):
        return next(places(node[-1:]), None) or next(places(node), None)
    return next((ref.line for ref in refs_in(node)), None) or next(places(node), None)


def refs_in(node: object) -> Iterator[Ref]:
    """Every Ref anywhere inside a piece of the program."""
    if isinstance(node, Ref):
        yield node
    elif isinstance(node, (list, tuple)):
        for item in node:
            yield from refs_in(item)
