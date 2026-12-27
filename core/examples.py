"""Running the `example` lines of a program."""
import copy
import math
import re
from typing import Any

from core.checks import needed
from core.interpreter import Interpreter
from core.source import ContractError, LangError
from core.values import holds, shown, widened, NOTHING
from core.types import Functions, Value
from core.names import Ref
from core.nodes import Example


def run_example(functions: Functions, example: Example) -> str | None:
    """Call the function for real. Return what went wrong, or None."""
    def wrong(message: str) -> str:
        raise LangError(f"line {example.line}: {message}", token=example.line)

    def fits(param: Ref, value: Value) -> None:
        if value is None and param.optional:
            return
        if not holds(widened(value, param.type), param.type):
            wrong(f"{param.key if param.key[0] != '_' else 'the result'} in example "
                  f"{example.name} is a {param.type}, not {shown(value)}")

    word = example.name[:1].upper() + example.name[1:]
    if "." in word or word not in functions:
        wrong(f"there is no function '{example.name}' for this example")
    *inputs, result = functions[word][0]
    if not needed(inputs) <= len(example.values) <= len(inputs):
        wrong(f"example {example.name} takes {', '.join(p.key for p in inputs)}")
    for p, value in zip(inputs, example.values):
        fits(p, value)
    if result.type == NOTHING and not example.fails:
        wrong(f"{example.name} gives nothing back, so an example can only say it fails")
    if not example.fails:
        fits(result, example.expected)

    receiver, answer = copy.copy(inputs[0]), copy.copy(result)
    receiver.line, receiver.nullable = example.line, receiver.nullable or example.values[:1] in ((), (None,))
    answer.key = "_exampleResult"
    scope = Interpreter([], functions)
    scope.put(receiver, example.values[0] if example.values else None)
    receiver.action = word
    nodes = [("null", example.line) if v is None else ("lit", v) for v in example.values[1:]]
    try:
        scope.user_call(receiver, [*nodes, ("nothing",) if result.type == NOTHING else ("ref", answer)], None)
    except ContractError as e:
        if example.fails:
            return None
        return "was rejected: " + e.why.removeprefix("contract failed: ")
    except LangError as e:
        return "could not run: " + re.sub(r"^line \d+: ", "", str(e))
    if result.type == NOTHING:
        return "worked, but should fail"
    actual = scope.get(answer, allow_null=True)
    if example.fails:
        return f"gave {shown(actual)}, but should fail"
    expected: Any = example.expected
    close = isinstance(actual, float) and math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9)
    if actual != example.expected and not close:
        return f"gave {shown(actual)}, expected {shown(example.expected)}"
    return None
