"""Rules checked on a parsed program, shared by the interpreter and the compiler."""
import copy
import difflib
import re
from dataclasses import dataclass
from collections.abc import Callable, Iterable, Iterator
from typing import Any, NoReturn

from core.names import ACTIONS, ANSWERS, BLOCK_ACTIONS, Ref, TEXT_ACTIONS
from core.nodes import Calculation, Joined, refs_in
from core.reading import json_models
from core.source import LangError
from core.values import checked, display, element, EnumDef, Fields, is_group, is_list, is_map, own, NOTHING
from core.types import Block, Functions, Node


@dataclass(frozen=True)
class ActionRule:
    """How many values an action takes, and which types it works on (none means any)."""
    counts: tuple[int, ...]
    types: tuple[str, ...] = ()     # "list" stands for every kind of list


ACTION_RULES = {
    "Read": ActionRule((0, 1), ("string",)),
    "Int": ActionRule((1,), ("string",)),
    "Length": ActionRule((1,), ("string", "list", "map")),
    "At": ActionRule((2,), ("list", "map")),
    "Has": ActionRule((2,), ("map", "string")),
    **{action: ActionRule((takes + 1,), ("string",)) for action, takes in TEXT_ACTIONS.items()},
    **dict.fromkeys(("Keys", "Values", "Remove"), ActionRule((1,), ("map",))),
    "Split": ActionRule((2,), ("string", "listString")),
    "Add": ActionRule((1,), ("list",)),
    "Sum": ActionRule((1,), ("listInt", "listDouble")),
    "Max": ActionRule((1,), ("listInt", "listDouble")),
    "DivMod": ActionRule((3,)),
    "ToDouble": ActionRule((1,)),
    "FromJson": ActionRule((1,), ("string",)),
    "ToJson": ActionRule((1,)),
    **dict.fromkeys(("AtLeast", "AtMost", "Atan2", "RoundTo"), ActionRule((2,))),
    **dict.fromkeys(("Abs", "Sqrt", "Sin", "Cos", "Tan", "Floor", "Ceiling", "Round"), ActionRule((1,))),
    "Or": ActionRule((2,)),
    **dict.fromkeys(("Where", "Every", "Any"), ActionRule((2,), ("list",))),
}


def check_action(ref: Ref, args: list[Node]) -> None:
    """Reject a built-in action used on the wrong type or with the wrong number of values."""
    def fail(message: str) -> NoReturn:
        raise LangError(f"line {ref.line}: {message}", token=ref.line)

    rule = ACTION_RULES.get(ref.action)
    if rule is None:
        fail(f"{ref.action} needs a block")
    if rule.types and ref.type not in rule.types and not ("list" in rule.types and is_list(ref.type) or "map" in rule.types and is_map(ref.type)):
        fail(f"{ref.action} does not work on {ref.type}")
    if ref.action == "ToJson":
        json_models(ref.type, ref.models, ref.line, "ToJson writes")
    if ref.action in ANSWERS and len(args) == rule.counts[0] - 1:
        fail(f"end {'Round(2, ...)' if ref.action == 'RoundTo' else ref.action + '(...)'} with where the answer goes, such as {answer_type(ref, {})}New, or print it")
    if ref.action == "Round" and len(args) == 2:
        raise decimals_wanted(ref)
    if len(args) not in rule.counts:
        fail(f"wrong number of values for {ref.action}")


def answer_type(ref: Ref, functions: Functions) -> str:
    """The type of the one answer an action or function gives back."""
    if ref.action in functions:
        kind = functions[ref.action][0][-1].type
        if kind == NOTHING:
            raise LangError(f"line {ref.line}: {ref.action.split('.')[-1]} gives nothing back, so it has no value to use; "
                            "put it last, on its own line", token=ref.line)
        return kind
    if ref.action not in ANSWERS:
        raise LangError(f"line {ref.line}: {ref.action} does not give back one answer, so it needs its own line",
                        token=ref.line)
    if ref.action in ("Or", "Where"):
        return ref.type
    if ref.action in ("Every", "Any", "Has", "StartsWith", "EndsWith"):
        return "bool"
    if ref.action == "Values":
        return "list" + ref.type[3:]
    if ref.action == "ToJson":
        return "string"
    if ref.action in ("Split", "Keys"):
        return "listString"
    if ref.action in ("Length", "Floor", "Ceiling", "Round"):
        return "int"
    return element(ref.type) if is_group(ref.type) else ref.type


def decimals_wanted(ref: Ref) -> LangError:
    return LangError(f"line {ref.line}: write how many decimals as a number from 1 to 10, as in Round(2); "
                     "leave it out for a whole number", token=ref.line)


def check_answer(ref: Ref, args: list[Node], functions: Functions) -> None:
    """A call used as a value: everything in its parentheses goes in."""
    answer_type(ref, functions)
    if ref.action in functions:
        bind_inputs(ref, functions[ref.action][0], args)
        return
    count = ACTION_RULES[ref.action].counts[0] - 1
    if ref.action == "Round" and args:
        raise decimals_wanted(ref)
    if len(args) != count:
        raise LangError(f"line {ref.line}: {ref.action} takes {count or 'no'} value{'s' * (count != 1)} here, because "
                        "its answer is used directly", token=ref.line)
    check_action(ref, [*args, ("this",)])


def destinations(ref: Ref, args: list[Node]) -> list[Ref]:
    """The variables a call writes its answers to: its last value, or last two for DivMod."""
    if ref.action in ("Read", "Add", "Remove", *BLOCK_ACTIONS):
        return []
    last = args[-2:] if ref.action == "DivMod" else args[-1:]
    return [node[1] for node in last] if all(node[0] == "ref" for node in last) else []


def may_give_nothing(node: Node, functions: Functions) -> bool:
    """Whether this calls a function whose answer has a ?, so there may be none."""
    return bool(node[0] == "answer" and node[1].action in functions and functions[node[1].action][0][-1].nullable)


def may_be_null(node: Node, functions: Functions) -> bool:
    """Whether only a place with a ? can take this value as it is."""
    return node[0] == "null" or is_empty_name(node) or may_give_nothing(node, functions) \
        or node[0] == "rows" and node[8] or node[0] == "net" and node[3]


def nothing_here(node: Node, functions: Functions) -> LangError:
    """A value is needed, and this is null or may be."""
    if node[0] == "null":
        return LangError(f"line {node[1]}: null only goes where a value may be missing, as in int?Age = null; "
                         "to ask whether there is one, use HasValue", token=node[1])
    ref = node[1]
    kind = answer_type(ref, functions)
    return LangError(f"line {ref.line}: {ref.action.split('.')[-1]} may give nothing; put the answer in a name with ?, such as {kind}?Found, "
                     "or say what to use instead with Or(...)", token=ref.line)


def no_room(ref: Ref) -> LangError:
    """What may be null goes into a name that always has a value."""
    return LangError(f"line {ref.line}: this may give nothing, so name it {ref.type}?{ref.key[len(ref.type):]}, "
                     "or say what to use instead with Or(...)", token=ref.line)


def is_empty_name(node: Node) -> bool:
    """Whether this is a plain name with a ?, whose value may be empty."""
    return bool(node[0] == "ref" and node[1].nullable and not node[1].action and not node[1].lazy)


def answer_place(node: Node, line: int) -> LangError:
    """An answer needs a variable, and a name that ends in an action is a call instead."""
    if node[0] == "ref" and node[1].action:
        ref = node[1]
        word = ref.action.split(".")[-1]
        return LangError(f"line {ref.line}: {ref.path}{word} means {word} on {ref.path}, because {word} is "
                         f"{'an action' if word in ACTIONS else 'a function'}; give the answer another name", token=ref.line)
    return LangError(f"line {line}: end with where the answer goes: a variable, this or a lambda")


def needs_rounding(ref: Ref) -> LangError:
    """A value with a possible fraction cannot go into an int by itself."""
    name = "a whole number" if ref.key[0] == "_" else ref.key
    return LangError(f"line {ref.line}: {name} cannot hold a fraction; say how to round, "
                     "as in doubleSize / 2 | Round, or use Floor or Ceiling", token=ref.line)


def type_of(node: Node, functions: Functions, this: str) -> str:
    """The type a value will have, without working it out."""
    kind = node[0]
    if kind == "lit":
        return {bool: "bool", int: "int", float: "double"}.get(type(node[1]), "string")
    if kind == "enum":
        return node[1].type
    if kind == "ref":
        return node[1].type
    if kind == "this":
        return this
    if kind == "answer":
        return answer_type(node[1], functions)
    if kind == "pick":
        return picked_type([*(value for _, _, value in node[1]), node[2]], functions, this)
    if kind == "math":
        sides = [type_of(side, functions, this) for side in node[2:]]
        return "string" if "string" in sides else "double" if "double" in sides or node[1] == "/" else sides[0]
    if kind == "net":
        return node[2]
    return "bool" if kind == "is" else "py"


def picked_type(values: list[Node], functions: Functions, this: str) -> str:
    return one_type([type_of(value, functions, this) for value in values])


def one_type(found: list[str]) -> str:
    """The one type of every value in if(..., a)Else(b)."""
    kinds = list(dict.fromkeys(found))
    if set(kinds) == {"int", "double"}:
        return "double"
    if len(kinds) > 1:
        raise LangError(f"every value in an if must have the same type, not {kinds[0]} and {kinds[1]}")
    return kinds[0]


def constant(node: Node) -> Any:
    """The number a value always is, such as 5 or -5, or None."""
    if node[0] == "lit" and type(node[1]) in (int, float):
        return node[1]
    if node[0] == "math" and node[1] == "-" and node[2] == ("lit", 0) and node[3][0] == "lit":
        return -node[3][1]
    return None


def check_reachable(branches: list[Any]) -> None:
    """Reject a test that an earlier one always beats, such as Over(21) after Over(17)."""
    def plain(node: Any) -> Any:
        if isinstance(node, Ref):
            return ("name", node.path, node.owner, node.glob, node.action)
        if isinstance(node, (list, tuple)):
            return tuple(map(plain, node))
        return node

    def split(ref: Any, args: list[Node]) -> tuple[Any, Any, list[Node]]:
        """The value tested, the kind of test and what it is compared with."""
        if isinstance(ref, Calculation):
            return plain(args[0]), ref.action, args[1:]
        return plain(ref)[:-1], ref.action, args

    def remainder(ref: Any, args: list[Node]) -> tuple[Any, int, int] | None:
        """For this(%3)Equals(0): the value before the %, the 3 and the 0."""
        if not isinstance(ref, Calculation) or ref.action != "Equals" or args[0][:2] != ("math", "%"):
            return None
        by, rest = constant(args[0][3]), constant(args[1])
        return (plain(args[0][2]), by, rest) if type(by) is type(rest) is int and by > 0 else None

    def ends(action: str, values: list[Node]) -> tuple[Any, Any] | None:
        """The lowest and highest value that Equals or Within lets through."""
        found = [constant(v) for v in values] if action in ("Equals", "Within") else [None]
        return None if None in found else (found[0], found[-1])

    def implies(later: Any, earlier: Any) -> bool:
        """Whether the earlier test holds every time the later one does."""
        (ref, args), (before, given) = later, earlier
        if isinstance(ref, Joined) and ref.word == "or":
            return all(implies(part[1:], earlier) for part in args)
        if isinstance(before, Joined) and before.word == "and":
            return all(implies(later, part[1:]) for part in given)
        if isinstance(before, Joined) and any(implies(later, part[1:]) for part in given):
            return True
        if isinstance(ref, Joined):
            return any(implies(part[1:], earlier) for part in args)
        if isinstance(before, Joined):
            return False
        subject, action, values = split(ref, args)
        other, tested, bounds = split(before, given)
        if subject != other:
            wide, narrow = remainder(before, given), remainder(ref, args)       # (%15) is 0 only when (%3) is 0 too
            return bool(wide and narrow and wide[0] == narrow[0] and narrow[1] % wide[1] == 0
                        and narrow[2] % wide[1] == wide[2])
        if action == tested and plain(values) == plain(bounds):
            return True
        inner, outer = ends(action, values), ends(tested, bounds)
        if inner and tested == "Within" and outer:
            return outer[0] <= inner[0] and inner[1] <= outer[1]
        if inner and action == "Within" and tested in ("Over", "Under") and constant(bounds[0]) is not None:
            return inner[0] > constant(bounds[0]) if tested == "Over" else inner[1] < constant(bounds[0])
        a, b = (constant(v[0]) if len(v) == 1 else None for v in (values, bounds))
        if a is None or b is None:
            return False
        return (action, tested) == ("Over", "Over") and a >= b or (action, tested) == ("Under", "Under") and a <= b \
            or (action, tested) == ("Equals", "Over") and a > b or (action, tested) == ("Equals", "Under") and a < b

    def text(ref: Any, args: list[Node]) -> str:
        if isinstance(ref, (Joined, Calculation)) or len(args) > 1:
            return f"the test on line {ref.line}"
        name = "this" if ref.path[0] == "_" else ref.path
        value = constant(args[0]) if args else ""
        return f"{name}{ref.action or ''}({display(value)})" if args and value is not None else f"the test on line {ref.line}"

    for i, (ref, args, _) in enumerate(branches):
        for before, given, _ in branches[:i]:
            if implies((ref, args), (before, given)):
                raise LangError(f"line {ref.line}: this test is never reached, because {text(before, given)} above it already "
                                "covers it; put the narrower test first", code="NL108", token=ref.line)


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
                if ref.action in ("Add", "Remove"):
                    written.append(ref)
                elif ref.action != "Read":
                    read.add(ref.key)
                if ref.action == "Each":
                    args = args[1:]         # the first only names the item
                else:
                    args = args[:len(args) - len(destinations(ref, args))]      # an answer may be ignored
            elif args is not None or node[3] is not None:
                written.append(ref)
            uses(args, read, written)
            uses(list(node[3:]), read, written)
        elif kind == "map":
            _, ref, _, value, _, span, _ = node      # the answers may be ignored
            read.add(ref.key)
            uses([value, span or []], read, written)
        elif kind == "count":
            uses(list(node[2:]), read, written)
        elif kind == "lambda":
            uses(node[2], read, written)
        else:
            for item in node:
                uses(item, read, written)


def one_by_one(statements: Block) -> Iterator[Node]:
    """The statements, with a line whose calls each name their answer taken apart."""
    for s in statements:
        if s[0] == "then":
            yield from one_by_one([s[1], s[2]])
        else:
            yield s


def always_sets(statements: Block, key: str) -> bool:
    """Whether every path through the statements sets the result or returns."""
    for s in one_by_one(statements):
        while s[0] == "bind":
            s = s[3]
        if s[0] in ("return", "fail", "sql") or s[0] == "together" and always_sets(s[2], key) or s[0] == "pyset" and s[1] == key or s[0] == "change" and s[1].key == key and not s[1].field:
            return True
        if s[0] == "map" and s[4] and s[4][0] == "ref" and s[4][1].key == key and not s[4][1].field:
            return True
        if s[0] == "stmt":
            _, ref, args, value, _, block = s
            if ref.action:
                if block is None and any(out.key == key and not out.field for out in destinations(ref, args)):
                    return True
            elif ref.key == key and not ref.field and (args is not None or value is not None):
                return True
        elif s[0] == "failed":
            if always_sets([s[1]], key) and always_sets(s[3], key):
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


def read_before_set(statements: Block, key: str) -> int | None:
    """The line that reads a variable, or sets one field of it, before these statements have set it."""
    for s in one_by_one(statements):
        pieces: list[Block] = [[s]]
        if s[0] == "if":
            _, branches, otherwise = s
            tests: Block = [("test", ref, args) for ref, args, _ in branches]
            pieces = [tests, *(body for _, _, body in branches), otherwise or []]
        elif s[0] == "together":
            pieces = [[("test", s[1])], s[2]]
        elif s[0] == "failed":
            pieces = [[s[1]], s[3]]
        for piece in pieces:
            if len(pieces) > 1 and piece is not pieces[0]:
                line = read_before_set(piece, key)
                if line is not None:
                    return line
                continue
            read: set[str] = set()
            written: list[Ref] = []
            uses(piece, read, written)
            if key in read or any(ref.key == key and ref.field for ref in written):
                return next((ref.line for ref in refs_in(piece) if ref.key == key), 0)
        if always_sets([s], key):
            return None
    return None


def library_read(statements: Block, name: str) -> int | None:
    """The line that uses a py or net variable before these statements have given it a value."""
    def used(node: object) -> int | None:
        if not isinstance(node, (list, tuple)):
            return None
        if node[:2] == ("pyvar", name):
            return int(node[2])
        return next((line for item in node if (line := used(item)) is not None), None)

    for s in one_by_one(statements):
        line = used(s[2] if s[0] == "pyset" else s)
        if line is not None or always_sets([s], name):
            return line
    return None


def made_by(call: Node) -> list[Ref]:
    """The variables that a call on its own line sets."""
    if call[0] == "then":
        return [*made_by(call[1]), *made_by(call[2])]
    while call[0] == "bind":
        call = call[3]
    if call[0] == "stmt":
        return destinations(call[1], call[2]) if call[1].action else [call[1]]
    return [call[1]] if call[0] == "change" else []


def has_library(node: object) -> bool:
    """Whether a piece of the program uses a library, where anything may fail."""
    return isinstance(node, (list, tuple)) and (node[:1] in (("ext",), ("net",), ("netset",)) or any(map(has_library, node)))


def breaks_rule(node: Any) -> bool:
    """Whether this statement itself puts a value where a model has a rule."""
    if node[:1] == ("change",):
        return bool(node[1].rules)
    if node[:1] == ("map",):
        return bool(node[4]) and node[4][0] == "ref" and bool(node[4][1].rules)
    if node[:1] not in (("stmt",), ("call",)):
        return False
    ref, args = node[1], node[2]
    if ref.action:
        return any(out.rules for out in destinations(ref, args or []))
    return bool(ref.rules) or args is not None and isinstance(ref.fields, Fields) and bool(ref.fields.rules)


def failing(functions: Functions) -> Callable[[object], bool]:
    """Gives a test: whether a failure can leave this piece of the program."""
    known: dict[str, bool] = {}

    def function_fails(word: str) -> bool:
        if word not in known:
            known[word] = False
            params, body = functions[word]
            known[word] = body is None or any(p.checks and p.invalid_default is None for p in params) or fails(body)
        return known[word]

    def fails(node: object) -> bool:
        if isinstance(node, Ref):
            return node.action in ("FromJson", "Before", "After") or node.action == "At" and is_map(node.type) or node.action in functions and function_fails(node.action)
        if not isinstance(node, (list, tuple)):
            return False
        if node[:1] in (("fail",), ("sql",), ("rows",), ("together",), ("ext",), ("net",), ("netset",)):
            return True
        if node[:1] == ("failed",):
            return fails(node[3])
        if breaks_rule(node):
            return True
        if node[:1] == ("answer",) and node[1].action == "Or" and node[3] is not None:
            return fails(node[2])
        return any(map(fails, node))

    return fails


def check_failures(functions: Functions, code: object) -> None:
    """Reject Failed and Or after something that never fails."""
    fails = failing(functions)

    def check(node: object) -> None:
        if not isinstance(node, (list, tuple)):
            return
        if node[:1] == ("failed",) and not fails(node[1]):
            raise LangError(f"line {node[4]}: nothing on this line can fail, so leave out Failed", token=node[4])
        if node[:1] == ("answer",) and node[1].action == "Or" and node[3] is not None and not fails(node[3]) and not may_give_nothing(node[3], functions):
            raise LangError(f"line {node[1].line}: the call before Or always gives a value, so leave out Or", token=node[1].line)
        for item in node:
            check(item)

    check(code)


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
            label = re.compile(r"^((list|map)[A-Z])?[a-z]+\??")      # compare names, not their types
            others = {label.sub("", plain(k)): plain(k) for k in sorted(read) if k[0] != "_" or plain(k) != k}
            close = difflib.get_close_matches(label.sub("", name), others, 1, 0.75)
            hint = f"; did you mean {others[close[0]]}?" if close else ""
            raise LangError(f"line {ref.line}: {name} is set but never used{hint}", code="NL106", token=ref.line)

    for params, body in functions.values():
        if body is None:
            continue
        check_failures(functions, body)
        unused(body, [p.key for p in params])
        result = params[-1]
        pieces = result.nullable or is_group(result.type) or isinstance(result.fields, Fields)
        # A list or model may be built up piece by piece, and an empty list is a real answer.
        if body and body[0][0] == "sql":
            continue
        if result.type == NOTHING:
            check_effect(params, body)
            continue
        if not (any(ref.key == result.key for ref in refs_in(body)) or always_sets(body, result.key) if pieces
                else always_sets(body, result.key)):
            message = "not every path returns a value" if result.key == "_returnValue" else \
                f"{result.key} is never set" if pieces else \
                f"not every path sets {result.key}; start the function with {result.key} = ...;" + \
                ("" if any(ref.key == result.key for ref in refs_in(body)) else " or put null last if it gives nothing back")
            raise LangError(f"line {result.line}: {message}", code="NL107", token=result.line)
        needs = getattr(result.fields, "needs", "")
        if needs and not always_sets(body, result.key):
            raise LangError(f"line {result.line}: not every path sets {result.key}, and a {result.type} cannot stay empty, "
                            f"because {needs}", code="NL107", token=result.line)
        early = read_before_set(body, result.key) if needs else None
        if early is not None:
            raise LangError(f"line {early}: {result.key} has no value yet; give all its values first, as in {result.key}(...)", token=early)
    check_failures(functions, program)
    unused(program, published)


def check_effect(params: list[Ref], body: Block) -> None:
    """A function without an answer must run SQL or be able to fail. It works on copies, so nothing else of it is left."""
    def acts(node: Any) -> bool:
        return isinstance(node, (list, tuple)) and (node[:1] in (("fail",), ("run",), ("rows",), ("nothing",)) or any(map(acts, node)))

    changed: list[Ref] = []
    uses(body, set(), changed)
    lost = next((ref for ref in changed if ref.key == "self"), None)
    if lost:
        raise LangError(f"line {lost.line}: self is a copy, so this change would be lost; give the changed one back instead of null", token=lost.line)
    if not acts(body) and not any(p.checks and p.invalid_default is None for p in params):
        line = params[-1].line
        raise LangError(f"line {line}: this function does nothing: it gives nothing back, runs no SQL and cannot fail", token=line)


def matching_signature(required: list[Ref], actual: list[Ref]) -> bool:
    def shape(p: Ref) -> tuple[Any, ...]:
        return p.type, p.nullable, p.checks, p.invalid_default, p.argument_default
    return list(map(shape, required)) == list(map(shape, actual))


def needed(inputs: list[Ref]) -> int:
    """How many inputs a call must give. Only the last ones may be left out."""
    return max((i for i, p in enumerate(inputs, 1) if not p.optional), default=0)


def bind_inputs(ref: Ref, params: list[Ref], args: list[Node]) -> list[Any]:
    """One expression per input, for a call whose answer is used directly."""
    receiver, *inputs, _ = params
    minimum, maximum = needed(inputs), len(inputs)
    if ref.type != receiver.type or not minimum <= len(args) <= maximum:
        count = str(maximum) if minimum == maximum else f"{minimum} to {maximum}"
        raise LangError(f"line {ref.line}: {ref.action} works on {receiver.type} and takes {count} "
                        f"value{'s' * (count != '1')} here, because its answer is used directly", token=ref.line)
    for p, node in zip(inputs, args):
        if node[0] == "null" and not p.optional:
            raise LangError(f"line {node[1]}: {ref.action.split('.')[-1]} always needs {p.key}, so it cannot be null", token=node[1])
    subject = copy.copy(ref)
    subject.action = None
    return [("ref", subject), *args, *[None] * (maximum - len(args))]


def bind_arguments(ref: Ref, params: list[Ref], args: list[Node]) -> tuple[list[Any], Node]:
    """Normalize a call to one expression per input, keeping the output last."""
    receiver, *inputs, result = params
    if result.type == NOTHING and args[-1:] != [("nothing",)]:
        raise LangError(f"line {ref.line}: {ref.action} gives nothing back", token=ref.line)
    minimum = 1 + needed(inputs)
    maximum = len(inputs) + 1
    if ref.type != receiver.type or not minimum <= len(args) <= maximum:
        if result.type == NOTHING:
            minimum, maximum = minimum - 1, maximum - 1
        count = str(maximum) if minimum == maximum else f"{minimum} to {maximum}"
        if result.type == NOTHING:
            raise LangError(f"line {ref.line}: {ref.action} works on {receiver.type} and takes {count} "
                            f"value{'s' * (count != '1')}; it gives nothing back", token=ref.line)
        raise LangError(f"line {ref.line}: {ref.action} works on {receiver.type} "
                        f"and takes {count} value{'s' * (count != '1')} including the result; "
                        "end with where the answer goes, or print it")
    return bind_inputs(ref, params, args[:-1]), args[-1]
