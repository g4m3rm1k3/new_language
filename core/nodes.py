"""The pieces of a parsed program that are not plain tuples."""
import operator
from dataclasses import dataclass
from collections.abc import Iterator
from typing import Any

from core.names import Ref
from core.values import display, shown


NUMBER_IN_TEXT = 'to put a number in text, write it as a step: stringName("Total: ", +intTotal);'
STEPS = ("+", "-", "*", "/", "%")
BY_ZERO = {"/": "cannot divide by 0", "%": "cannot take a remainder by 0"}


@dataclass(frozen=True)
class Calculation:
    """The test in ifIntA(+1, %3)Equals(0): both values are in the arguments.
    The action True tests a function's bool answer, as in ifIntAIsLarge()."""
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
    expected: object    # None means the contract must reject the call
    line: int

    def __str__(self) -> str:
        return f"{self.name}({', '.join(map(shown, self.values))})"


class FunctionReturn(Exception):
    """Unwind nested blocks to the current function's result check."""


COMPARISONS = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
               ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


@dataclass(frozen=True)
class Check:
    op: str
    bound: int | float | str  # literal or input name

    def message(self, param: Ref) -> str:
        return f"line {param.line}: contract failed: {param.key} {self.op} "\
            f"{self.bound if isinstance(self.bound, str) else display(self.bound)}"


def refs_in(node: object) -> Iterator[Ref]:
    """Every Ref anywhere inside a piece of the program."""
    if isinstance(node, Ref):
        yield node
    elif isinstance(node, (list, tuple)):
        for item in node:
            yield from refs_in(item)
