"""Rules checked on a parsed program, shared by the interpreter and the compiler."""
import copy
import difflib
import re
from dataclasses import dataclass
from collections.abc import Iterable
from typing import Any, NoReturn

from core.names import ANSWERS, BLOCK_ACTIONS, Ref
from core.nodes import refs_in
from core.source import LangError
from core.values import checked, element, EnumDef, Fields, is_list, own
from core.types import Block, Functions, Node


@dataclass(frozen=True)
class ActionRule:
    """How many values an action takes, and which types it works on (none means any)."""
    counts: tuple[int, ...]
    types: tuple[str, ...] = ()     # "list" stands for every kind of list


ACTION_RULES = {
    "Read": ActionRule((0, 1), ("string",)),
    "Int": ActionRule((1,), ("string",)),
    "Length": ActionRule((1,), ("string", "list")),
    "Add": ActionRule((1,), ("list",)),
    "Sum": ActionRule((1,), ("listInt", "listDouble")),
    "Max": ActionRule((1,), ("listInt", "listDouble")),
    "DivMod": ActionRule((3,)),
    "ToDouble": ActionRule((1,)),
    **dict.fromkeys(("AtLeast", "AtMost", "Atan2"), ActionRule((2,))),
    **dict.fromkeys(("Abs", "Sqrt", "Sin", "Cos", "Tan", "Floor", "Ceiling", "Round"), ActionRule((1,))),
    "Or": ActionRule((2,)),
    "For": ActionRule((1, 2, 3), ("list",)),
    "ForUpdate": ActionRule((1,), ("list",)),
}


def check_action(ref: Ref, args: list[Node]) -> None:
    """Reject a built-in action used on the wrong type or with the wrong number of values."""
    def fail(message: str) -> NoReturn:
        raise LangError(f"line {ref.line}: {message}", token=ref.line)

    rule = ACTION_RULES.get(ref.action)
    if rule is None:
        fail(f"{ref.action} needs a block")
    if rule.types and ref.type not in rule.types and not ("list" in rule.types and is_list(ref.type)):
        fail(f"{ref.action} does not work on {ref.type}")
    if len(args) not in rule.counts:
        fail(f"wrong number of values for {ref.action}")


def answer_type(ref: Ref, functions: Functions) -> str:
    """The type of the one answer an action or function gives back."""
    if ref.action in functions:
        return functions[ref.action][0][-1].type
    if ref.action not in ANSWERS:
        raise LangError(f"line {ref.line}: {ref.action} does not give back one answer, so it needs its own line",
                        token=ref.line)
    if ref.action in ("Length", "Floor", "Ceiling", "Round"):
        return "int"
    return element(ref.type) if is_list(ref.type) else ref.type


def check_answer(ref: Ref, args: list[Node], functions: Functions) -> None:
    """A call used as a value: everything in its parentheses goes in."""
    answer_type(ref, functions)
    if ref.action in functions:
        bind_inputs(ref, functions[ref.action][0], args)
        return
    count = ACTION_RULES[ref.action].counts[0] - 1
    if len(args) != count:
        raise LangError(f"line {ref.line}: {ref.action} takes {count or 'no'} value{'s' * (count != 1)} here, because "
                        "its answer is used directly", token=ref.line)
    check_action(ref, [*args, ("this",)])


def destinations(ref: Ref, args: list[Node]) -> list[Ref]:
    """The variables a call writes its answers to: its last value, or last two for DivMod."""
    if ref.action in ("Read", "Add", "ForUpdate", *BLOCK_ACTIONS) or ref.action == "For" and len(args) != 2:
        return []
    last = args[-2:] if ref.action == "DivMod" else args[-1:]
    return [node[1] for node in last] if all(node[0] == "ref" for node in last) else []


def whole_division(node: Node) -> bool:
    """Whether an int calculation divides, which drops the fraction."""
    return node[0] == "math" and (node[1] == "/" or whole_division(node[2]) or whole_division(node[3]))


def check_widening(node: Node) -> None:
    """An int may become a double, but not after it has lost its fraction."""
    if whole_division(node):
        raise LangError("/ between ints drops the fraction before this becomes a double; "
                        "make one side a double, as in 5.0 / 2")


def uses(node: object, read: set[str], written: list[Ref]) -> None:
    """Collect the keys a piece of the program reads, and the refs it sets itself."""
    if isinstance(node, Ref):
        read.add(node.key)
    elif isinstance(node, list):
        for item in node:
            uses(item, read, written)
    elif isinstance(node, tuple) and node:
        kind = node[0]
        if kind == "lazy":
            return
        if kind == "change":
            _, ref, value, first = node
            written.append(ref)
            if first is None:
                return uses(value, read, written)
            while value[0] == "math" and value[2] != ("ref", ref):      # each step's own value
                uses(value[3], read, written)
                value = value[2]
            uses(value[3], read, written)
        elif kind in ("stmt", "call"):
            ref, args = node[1], node[2]
            if ref.action:
                if ref.action == "Add":
                    written.append(ref)
                elif ref.action != "Read":
                    read.add(ref.key)
                if ref.action == "Each":
                    args = []               # only names the item
                else:
                    args = args[:len(args) - len(destinations(ref, args))]      # an answer may be ignored
            elif args is not None or node[3] is not None:
                written.append(ref)
            uses(args, read, written)
            uses(list(node[3:]), read, written)
        elif kind == "count":
            uses(list(node[2:]), read, written)
        elif kind == "lambda":
            uses(node[2], read, written)
        else:
            for item in node:
                uses(item, read, written)


def always_sets(statements: Block, key: str) -> bool:
    """Whether every path through the statements sets the result or returns."""
    for s in statements:
        while s[0] == "bind":
            s = s[3]
        if s[0] == "return" or s[0] == "change" and s[1].key == key and not s[1].field:
            return True
        if s[0] == "stmt":
            _, ref, args, value, _, block = s
            if ref.action:
                if block is None and any(out.key == key and not out.field for out in destinations(ref, args)):
                    return True
            elif ref.key == key and not ref.field and (args is not None or value is not None):
                return True
        elif s[0] == "if":
            _, branches, otherwise = s
            subjects = {None if not isinstance(ref, Ref) or not isinstance(ref.fields, EnumDef)
                        or ref.action != "Equals" or args[0][0] != "enum" else ref.path
                        for ref, args, _ in branches}
            # Without an else, a chain over one enum was already checked to cover every member.
            complete = otherwise is not None or len(subjects) == 1 and None not in subjects
            bodies = [body for _, _, body in branches] + ([otherwise] if otherwise is not None else [])
            if complete and all(always_sets(body, key) for body in bodies):
                return True
    return False


def audit(functions: Functions, program: Block, published: Iterable[str] = ()) -> None:
    """Reject variables that are set but never used, and results that may be forgotten."""
    def plain(key: str) -> str:
        return re.sub(r"^_scope\d+_", "", key)

    def unused(body: Block, known: Iterable[str]) -> None:
        read = set(known)
        written: list[Ref] = []
        uses(body, read, written)
        for ref in written:
            if ref.key in read or ref.loop_item:
                continue
            name = plain(ref.key)
            label = re.compile(r"^(list[A-Z])?[a-z]+\??")      # compare names, not their types
            others = {label.sub("", plain(k)): plain(k) for k in sorted(read) if k[0] != "_" or plain(k) != k}
            close = difflib.get_close_matches(label.sub("", name), others, 1, 0.75)
            hint = f"; did you mean {others[close[0]]}?" if close else ""
            raise LangError(f"line {ref.line}: {name} is set but never used{hint}", code="NL106", token=ref.line)

    for params, body in functions.values():
        if body is None:
            continue
        unused(body, [p.key for p in params])
        result = params[-1]
        pieces = is_list(result.type) or isinstance(result.fields, Fields)
        # A list or model may be built up piece by piece, and an empty list is a real answer.
        if not (any(ref.key == result.key for ref in refs_in(body)) if pieces
                else always_sets(body, result.key)):
            message = "not every path returns a value" if result.key == "_returnValue" else \
                f"{result.key} is never set" if pieces else \
                f"not every path sets {result.key}; start the function with {result.key} = ...;"
            raise LangError(f"line {result.line}: {message}", code="NL107", token=result.line)
    unused(program, published)


def matching_signature(required: list[Ref], actual: list[Ref]) -> bool:
    def shape(p: Ref) -> tuple[Any, ...]:
        return p.type, p.checks, p.invalid_default, p.argument_default
    return list(map(shape, required)) == list(map(shape, actual))


def bind_inputs(ref: Ref, params: list[Ref], args: list[Node]) -> list[Any]:
    """One expression per input, for a call whose answer is used directly."""
    receiver, *inputs, _ = params
    minimum, maximum = sum(p.argument_default is None for p in inputs), len(inputs)
    if ref.type != receiver.type or not minimum <= len(args) <= maximum:
        count = str(maximum) if minimum == maximum else f"{minimum} to {maximum}"
        raise LangError(f"line {ref.line}: {ref.action} works on {receiver.type} and takes {count} "
                        f"value{'s' * (count != '1')} here, because its answer is used directly", token=ref.line)
    subject = copy.copy(ref)
    subject.action = None
    return [("ref", subject), *args, *[None] * (maximum - len(args))]


def bind_arguments(ref: Ref, params: list[Ref], args: list[Node]) -> tuple[list[Any], Node]:
    """Normalize a call to one expression per input, keeping the output last."""
    receiver, *inputs, _ = params
    minimum = 1 + sum(p.argument_default is None for p in inputs)
    maximum = len(inputs) + 1
    if ref.type != receiver.type or not minimum <= len(args) <= maximum:
        count = str(maximum) if minimum == maximum else f"{minimum} to {maximum}"
        raise LangError(f"line {ref.line}: {ref.action} works on {receiver.type} "
                        f"and takes {count} value{'s' * (count != '1')} including the result; "
                        "end with where the answer goes, or print it")
    return bind_inputs(ref, params, args[:-1]), args[-1]
