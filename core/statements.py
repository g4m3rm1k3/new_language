"""Turning tokens into statements and expressions.

Each is a tuple whose first item is its kind, such as ("num", 5) or ("stmt", ref, args).
"""
import copy
import math
import pathlib
import re
from typing import Any

from core.checks import uses
from core.names import ACTIONS, BLOCK_ACTIONS, CONDITIONS, Ref
from core.nodes import BY_ZERO, Calculation, Example, Joined, refs_in, STEPS
from core.source import LangError
from core.values import checked, element, EnumDef, EnumValue, Fields, Interface, is_list, shown
from core.types import Block, Functions, Models, Node, Token


PRINTS = ("print", "printLine")        # printLine ends the line, print stays on it
WORDS = {"true": True, "false": False, "pi": math.pi}


def number(text: str) -> int | float:
    """2 is an int; 2.0 and 2e3 are doubles."""
    return checked(int(text) if text.isdigit() else float(text))


class StatementParser:
    def __init__(self, tokens: list[Token], folder: str | pathlib.Path = ".", loading: tuple[Any, ...] = ()) -> None:
        self.t, self.i = tokens, 0
        self.folder, self.loading = pathlib.Path(folder), loading
        self.libs: dict[str, tuple[str, str | None]] = {}       # local name -> (Python module, member or None)
        self.handlers: list[str] = []
        self.origin: dict[str, Any] = {}     # imported definition -> the file it came from
        self.globals: list[Ref] = []
        self.targets: list[str] = []
        self.examples: list[Example] = []
        self.check_examples = True      # off when a caller reports them itself
        self.functions: Functions = {}          # Word -> (parameters, body)
        self.owners: list[tuple[str, set[str], dict[str, Ref], int]] = []
        self.each_items: list[Ref] = []
        self.receiver: Ref | None = None
        self.has_return = False
        self.serial = 0
        self.actions = list(ACTIONS)
        self.models: Models = {}             # name -> {field: (default,)}
        depth = 0
        for (_, a, _), (_, name, line) in zip(tokens, tokens[1:]):
            depth += (a == "{") - (a == "}")
            if a == "function" and depth == 0:
                word = name[:1].upper() + name[1:]
                if word in self.actions:
                    raise LangError(f"line {line}: '{name}' is already an action")
                self.actions.append(word)

    def peek(self, ahead: int = 0) -> str:
        return self.t[self.i + ahead][1]

    def next(self) -> Token:
        tok = self.t[self.i]
        self.i += 1
        return tok

    def expect(self, text: str) -> None:
        kind, got, line = self.next()
        if got != text:
            raise LangError(f"line {line}: expected '{text}' but found '{got or 'end of file'}'", token=line)

    def external(self, word: str, line: int) -> Node | None:
        """A library call or a py variable. Returns None for ordinary names."""
        head, *attrs = word.split(".")
        if re.fullmatch(r"py[A-Z]\w*", head):
            root = ("pyvar", head, line)
        elif head in self.libs:
            root = ("lib", head, line)
        else:
            return None
        args, named = None, []
        if self.peek() == "(":
            self.next()
            args = []
            while self.peek() != ")":
                if self.t[self.i][0] == "word" and self.peek(1) == "=":
                    key = self.next()[1]
                    self.next()
                    named.append((key, self.value()))
                elif named:
                    raise LangError(f"line {line}: named values go last")
                else:
                    args.append(self.value())
                if self.peek() != ")":
                    self.expect(",")
            self.next()
        return ("ext", root, attrs, args, named)

    def value(self) -> Node:
        if self.peek() in self.handlers:
            return ("handlerref", self.next()[1])
        return self.expr()

    def start_owner(self, name: str, reserved: set[str]) -> None:
        self.serial += 1
        self.owners.append((name, reserved, {}, self.serial))

    def finish_owner(self, body: Block) -> None:
        """Bind all uses in this lexical scope, including reads before the first write."""
        name, _, declarations, serial = self.owners.pop()
        if not declarations:
            return
        slots = {}
        for key, ref in declarations.items():
            slot = copy.copy(ref)
            slot.action = None
            slot.lazy = True
            slot.key = f"_scope{serial}_{key}"
            slots[key] = slot
        for ref in refs_in(body):
            if ref.key not in slots or ref.glob or ref.loop_item or ref.owner not in (None, name):
                continue
            ref.key = slots[ref.key].key
            ref.lazy_field = ref.field is not None
            ref.lazy = not ref.lazy_field
        body[:0] = [("lazy", slot) for slot in slots.values()]

    def return_statement(self) -> Node:
        line = self.next()[2]
        if self.receiver is None:
            raise LangError(f"line {line}: return only works inside a function")
        self.has_return = True
        return ("return", self.expr(), line)

    def print_statement(self) -> Node:
        """printLine "Fizz"; or print intTotal; or printLine; to only end the line"""
        word, line = self.next()[1:]
        ends = word == "printLine"
        if self.peek() in (";", ")"):
            if ends:
                return ("print", ("lit", ""), line, ends)
            raise LangError(f"line {line}: print needs a value, as in print \"hello\";", token=line)
        node = self.expr()
        if node[0] in ("setthis", "lambda", "change", "call", "end"):
            raise LangError(f"line {line}: {word} shows one value", token=line)
        return ("print", node, line, ends)

    def statement(self) -> Node:
        kind, word, line = self.t[self.i]
        if word == "return":
            node = self.return_statement()
            if self.peek() != "}":
                self.expect(";")
            return node
        if word in PRINTS:
            node = self.print_statement()
            self.expect(";")
            return node
        if re.match(r"if[A-Z]", word):
            return self.chain()
        if word == "else" or re.match(r"elseIf", word):
            raise LangError(f"line {line}: '{word}' must come straight after an if")
        if re.fullmatch(r"py[A-Z]\w*", word) and self.peek(1) == "=":
            self.i += 2
            node = ("pyset", word, self.value(), line)
            self.expect(";")
            return node
        head = word.split(".")[0]
        if head in self.libs or re.fullmatch(r"py[A-Z]\w*", head):
            self.next()
            call = self.external(word, line)
            if call is None or call[3] is None:
                raise LangError(f"line {line}: this line does nothing")
            self.expect(";")
            return ("pycall", call)
        if word == "this":
            node = self.expr()
            self.expect(";")
            return node
        if word == "loop" and self.peek(1) == "(":
            return self.count()
        self.next()
        if kind != "word":
            raise LangError(f"line {line}: a statement must start with a name, not '{word}'")
        ref = self.ref(word, line)
        if self.changes(ref):
            node = self.changed(ref, word)
            self.expect(";")
            return node
        args = self.args(PRINTS if ref.action in ("For", "ForUpdate") else ()) if self.peek() == "(" else None
        if not ref.action and isinstance(ref.fields, Interface):
            raise LangError(f"line {line}: interfaces are input parameters only")
        if not ref.action and isinstance(ref.fields, EnumDef) and args is not None:
            raise LangError(f"line {line}: assign an enum member with '='")
        value = None
        if args is None and self.peek() == "=":
            self.next()
            value = self.truth() if ref.type == "bool" and not ref.action else self.expr()
        if ref.type == "bool" and not ref.action and args is not None:
            raise LangError(f"line {line}: set a bool with =, as in {word} = true;", token=line)
        limit, block = None, None
        if self.peek() == "untilMax":
            self.next()
            limits = self.args()
            if len(limits) != 1:
                raise LangError(f"line {line}: untilMax takes one number")
            limit = limits[0]
        if self.peek() == "{":
            if ref.action not in BLOCK_ACTIONS:
                raise LangError(f"line {line}: '{word}' does not take a block")
            if ref.action == "Each":
                if not is_list(ref.type):
                    raise LangError(f"line {line}: Each works on lists, not on {ref.type}")
                if args == []:
                    args = [("ref", self.hidden_item(element(ref.type), line))]
                if not args or len(args) != 1 or args[0][0] != "ref":
                    raise LangError(f"line {line}: use Each() or Each({element(ref.type)}Item)")
                block = self.item_block(args[0][1], element(ref.type), line)
            else:
                block = self.braces(line)
        else:
            self.expect(";")
        if ref.action and args is None:
            raise LangError(f"line {line}: '{word}' ends in the action word "
                            f"'{ref.action}', so it needs () or a different name")
        if block is not None and limit is None and ref.action in CONDITIONS:
            raise LangError(f"line {line}: start a condition with if, "
                            f"as in if{word[0].upper()}{word[1:]}(...)")
        if limit is not None and block is None:
            raise LangError(f"line {line}: untilMax needs a block")
        if ref.field and not ref.action and args is None and value is None:
            raise LangError(f"line {line}: this line does nothing with {ref.path}")
        return ("stmt", ref, args, value, limit, block)

    def hidden_item(self, kind: str, line: int) -> Ref:
        item = Ref(f"{kind}Item", line, (), self.models)
        item.key = item.path = f"_each{self.serial + 1}"
        return item

    def item_block(self, item: Ref, kind: str, line: int) -> Block:
        """The body of a loop; its current item is 'this' and owns scoped values."""
        if item.type != kind or item.nullable or item.action or item.glob or item.field or item.owner:
            raise LangError(f"line {line}: the item must be a plain {kind}")
        item.loop_item = True
        self.each_items.append(item)
        self.start_owner(item.key, {item.key})
        block = self.braces(line)
        self.finish_owner(block)
        self.each_items.pop()
        return block

    def count(self) -> Node:
        """loop(first, last) { } or loop(first, last, intName) { }"""
        line = self.next()[2]
        args = self.args()
        if len(args) == 2:
            args.append(("ref", self.hidden_item("int", line)))
        if len(args) != 3 or args[2][0] != "ref":
            raise LangError(f"line {line}: use loop(1, 15) or loop(1, 15, intRow)", token=line)
        first, last, (_, item) = args
        return ("count", item, first, last, self.item_block(item, "int", line))

    def changes(self, ref: Ref) -> bool:
        """Numbers and text take steps in parentheses. Lists and models take contents."""
        return not ref.action and ref.type in ("int", "string", "double") and self.peek() == "("

    def changed(self, ref: Ref, word: str) -> Node:
        """stringLine("Total: ", +intTotal) starts fresh; intTotal(+5, *2) changes it."""
        first = self.peek(1)
        if first in STEPS:
            return ("change", ref, self.steps(("ref", ref), word), first)
        if first == ")":
            raise LangError(f"line {ref.line}: {word}() needs a value, as in {word}(...)", token=ref.line)
        self.expect("(")
        start = self.atom()
        if ref.type == "string" and not (start[0] == "lit" and isinstance(start[1], str)):
            start = ("math", "join", ("lit", ""), start)
        if self.peek() != ")":
            self.expect(",")
        return ("change", ref, self.steps(start, word, opened=True), None)

    def steps(self, left: Node, word: str, opened: bool = False) -> Node:
        """(+2, *3, %5) after a value: each step applies to the result so far."""
        if not opened:
            self.expect("(")
        while self.peek() != ")":
            _, op, at = self.next()
            if op not in STEPS:
                raise LangError(f"line {at}: a step starts with +, -, *, / or %, as in {word}(+...)",
                                token=at)
            right = self.atom()
            if op in BY_ZERO and right == ("lit", 0):
                raise LangError(f"line {at}: {BY_ZERO[op]}", token=at)
            if op == "%" and left[:2] == ("math", "%") and left[3][0] == right[0] == "lit" \
                    and right[1] >= left[3][1]:
                a, b = left[3][1], right[1]
                raise LangError(f"line {at}: each step uses the last result, so %{b} changes nothing "
                                f"after %{a}; test each one: this(%{a})Equals(0) and this(%{b})Equals(0)",
                                token=at)
            left = ("math", "join" if op == "+" else op, left, right)
            if self.peek() != ")":
                self.expect(",")
        self.next()
        return left

    def truth(self) -> Node:
        """The value after boolDeep = : true, another bool, or a whole test."""
        kind, word, line = self.t[self.i]
        if kind != "word" or word in WORDS or self.peek(1) == ";" or word.split(".")[0] in self.libs:
            return self.expr()
        self.next()
        ref, args = self.exact_test(word, line)
        if self.peek() in ("and", "or"):
            ref, args = self.joined(ref, args)
        return ("is", ref, args)

    def exact_test(self, word: str, line: int) -> tuple[Any, list[Node]]:
        ref, args = self.test(word, word, line)
        if not isinstance(ref, Calculation) and ref.action and len(args) != CONDITIONS[ref.action]:
            raise LangError(f"line {line}: wrong number of values for {word}", token=line)
        return ref, args

    def test(self, word: str, name: str, line: int) -> tuple[Any, list[Node]]:
        """One test, such as ThisOver(3) after if, or intAOver(3) after and."""
        if self.peek() == "(" and self.peek(1) in (*STEPS, ")") and (
                name == "this" or not self.ref(name, line).action):
            return self.test_steps(word, name, line)
        ref = self.ref(name, line)
        if ref.type == "bool" and not ref.action and self.peek() != "(":
            return ref, []              # a bool is a test by itself
        if ref.action not in CONDITIONS:
            raise LangError(f"line {line}: '{word}' needs to end in "
                            "Over, Under, Equals or HasValue")
        args = self.args(effects=("return", "print"))
        if ref.type == "bool" and ref.action == "Equals" and args[:1] == [("lit", True)]:
            raise LangError(f"line {line}: a bool is already a test, so write {word[:-6].rstrip('.')}", token=line)
        return ref, args

    def test_steps(self, word: str, name: str, line: int) -> tuple[Calculation, list[Node]]:
        """ifIntA(+2, *3, %5)Equals(0): the variable itself does not change."""
        subject = None if name == "this" else self.ref(name, line)
        left = self.steps(("ref", subject) if subject else ("this",), word)
        action = self.next()[1]
        if action not in ("Equals", "Over", "Under"):
            raise LangError(f"line {line}: follow the steps with Equals, Over or Under, "
                            f"as in {word}(%3)Equals(0)", token=line)
        if left[0] != "math":
            raise LangError(f"line {line}: there are no steps, so write {word}{action}(...)", token=line)
        args = self.args()
        if len(args) != 1:
            raise LangError(f"line {line}: {action} takes one value after steps, then a {{ }} block",
                            token=line)
        return Calculation(action, line), [left, *args]

    def joined(self, ref: Any, args: list[Node]) -> tuple[Joined, list[Node]]:
        """The rest of: ifThis(%3)Equals(0) and this(%5)Equals(0) { }"""
        joiner, first = self.peek(), self.t[self.i][2]
        tests: list[Node] = [("test", ref, args)]
        while self.peek() in ("and", "or"):
            _, got, at = self.next()
            if got != joiner:
                raise LangError(f"line {at}: do not mix 'and' with 'or' in one test; "
                                "put one if inside another", token=at)
            kind, word, at = self.next()
            if kind != "word":
                raise LangError(f"line {at}: follow '{got}' with a whole test, "
                                "such as this(%5)Equals(0)", token=at)
            plain = re.sub(r"^if(?=[A-Z])", "", word)
            if plain[0].isupper():
                raise LangError(f"line {at}: write {plain[0].lower()}{plain[1:]} after '{got}', "
                                f"not {word}", token=at)
            tests.append(("test", *self.exact_test(word, at)))
        return Joined(joiner, first), tests

    def chain(self) -> Node:
        """if... / elseIf... / else, either all blocks or all one-liners."""
        branches: list[Any] = []
        otherwise: Block | None = None
        style: bool | None = None
        while True:
            _, word, line = self.next()
            if word != "else":
                name = word[2:] if word.startswith("if") else word[6:]
                ref, args = self.test(word, name[:1].lower() + name[1:], line)
                one_line = False
                if not isinstance(ref, Calculation) and ref.action:
                    count = CONDITIONS[ref.action]
                    if len(args) not in (count, count + 1):
                        raise LangError(f"line {line}: wrong number of values for {word}")
                    one_line = len(args) > count
                if self.peek() in ("and", "or"):
                    if one_line:
                        raise LangError(f"line {line}: tests joined with '{self.peek()}' need a {{ }} block",
                                        token=line)
                    ref, args = self.joined(ref, args)
                    if self.peek() != "{":
                        raise LangError(f"line {line}: tests joined with '{ref.word}' need a {{ }} block", token=line)
                if isinstance(ref, Calculation) and self.peek() != "{":
                    raise LangError(f"line {line}: a test with steps needs a {{ }} block", token=line)
                if one_line:
                    subject = copy.copy(ref)
                    subject.action = None
                    body = [self.one_liner(args.pop(), subject, line)]
                    if body[0][0] != "return" or self.peek() == ";":
                        self.expect(";")
                else:
                    body = self.braces(line)
                branches.append((ref, args, body))
            else:
                one_line = self.peek() == "("
                if one_line and style is False:
                    raise LangError(f"line {line}: write else {{ ... }} here; "
                                    "do not mix one-line and { } forms in a chain", token=line)
                if one_line:
                    args = self.args(effects=("return", "print"))
                    if len(args) != 1:
                        raise LangError(f"line {line}: else takes one thing to run")
                    paths = {r.path for r, _, _ in branches}
                    subject = None
                    if len(paths) == 1:
                        subject = copy.copy(branches[0][0])
                        subject.action = None
                    otherwise = [self.one_liner(args[0], subject, line)]
                    if otherwise[0][0] != "return" or self.peek() == ";":
                        self.expect(";")
                else:
                    otherwise = self.braces(line)
            if style is not None and style != one_line:
                raise LangError(f"line {line}: do not mix one-line and {{ }} forms in a chain")
            style = one_line
            following = self.peek()
            if word == "else" or not (following == "else" or following.startswith("elseIf")):
                self.check_enum_cases(branches, otherwise)
                return ("if", branches, otherwise)

    @staticmethod
    def check_enum_cases(branches: list[Any], otherwise: Block | None) -> None:
        """Only literal comparisons prove coverage. An explicit else covers the rest."""
        groups: dict[Any, Any] = {}
        for ref, args, _ in branches:
            if not isinstance(ref, Ref) or not isinstance(ref.fields, EnumDef) \
                    or ref.action != "Equals" or args[0][0] != "enum":
                continue
            value = args[0][1]
            if value.type != ref.type:
                raise LangError(f"line {ref.line}: expected a {ref.type} member", token=ref.line)
            key = (ref.owner, ref.glob, ref.path)
            _, seen = groups.setdefault(key, (ref, set()))
            if value.name in seen:
                raise LangError(f"line {ref.line}: duplicate case {ref.type}.{value.name}",
                                code="NL103", token=ref.line)
            seen.add(value.name)
        if otherwise is None:
            for ref, seen in groups.values():
                missing = [f"{ref.type}.{m}" for m in ref.fields.members if m not in seen]
                if missing:
                    raise LangError(f"line {ref.line}: incomplete enum cases for {ref.path}: "
                                    f"add {', '.join(missing)} or an explicit else",
                                    code="NL102", token=ref.line)

    def braces(self, line: int) -> Block:
        self.expect("{")
        body = []
        while self.peek() != "}":
            if self.t[self.i][0] == "eof":
                raise LangError(f"line {line}: missing '}}'")
            body.append(self.statement())
        self.next()
        return body

    def one_liner(self, node: Node, subject: Ref | None, line: int) -> Node:
        """Turn the thing to run into an ordinary statement; 'this' is the tested value."""
        def swap(n: Any) -> Any:
            if isinstance(n, list):
                return [swap(x) for x in n]
            if not isinstance(n, tuple):
                return n
            if n[0] in ("this", "setthis") and subject is None:
                raise LangError(f"line {line}: 'this' is unclear here, because the "
                                "conditions test different things")
            if n == ("this",):
                return ("ref", subject)
            return tuple(swap(x) for x in n)

        if node[0] == "setthis":
            value = swap(node[1])
            if subject is None:
                raise LangError(f"line {line}: 'this' is unclear here, because the "
                                "conditions test different things")
            return ("stmt", subject, None, value, None, None)
        node = swap(node)
        if node[0] in ("return", "change", "print"):
            return node
        if node[0] == "call":
            return ("stmt", node[1], node[2], None, None, None)
        raise LangError(f"line {line}: run printLine this, a call, or this = ...")

    def ref(self, word: str, line: int) -> Ref:
        if word.endswith("Print") and self.peek() == "(" and not any(
                name.endswith("Print") for name in (*self.actions, *self.functions)):
            raise LangError(f"line {line}: write printLine {word[:-5].rstrip('.')};", token=line)
        owner: str | None = None
        if "::" in word:
            owner, word = word.split("::")
        if self.receiver and not self.each_items and re.match(r"this[A-Z.]", word):
            word = self.receiver.key + word[4:]
        if self.each_items and re.match(r"this[A-Z.]", word):
            item = self.each_items[-1]
            ref = Ref(f"{item.type}Item{word[4:]}", line, self.actions, self.models, self.functions)
            if ref.key != f"{item.type}Item" or not (ref.action or ref.field) or owner:
                raise LangError(f"line {line}: expected an action or a field on this")
            ref.key = item.key
            ref.path = ref.key + (f".{ref.field}" if ref.field else "")
        else:
            ref = Ref(word, line, self.actions, self.models, self.functions)
        ref.loop_item = not owner and ref.key in [item.key for item in self.each_items]
        if owner:
            for name, reserved, declarations, _ in reversed(self.owners):
                if name == owner:
                    if ref.glob or ref.nullable or ref.field or ref.key in reserved:
                        raise LangError(f"line {line}: invalid scoped variable {owner}::{ref.key}")
                    ref.owner = owner
                    declarations.setdefault(ref.key, ref)
                    break
            else:
                raise LangError(f"line {line}: '{owner}' is not an enclosing loop or function")
        if isinstance(ref.fields, (Fields, Interface)) and ref.action in self.actions \
                and ref.action not in ACTIONS:
            raise LangError(f"line {line}: put {ref.action} inside model {ref.type} "
                            "and call it with '.'")
        if ref.action == "Add" and not is_list(ref.type):
            raise LangError(f"line {line}: write {re.sub(r'[.]?Add$', '', word)}(+...); "
                            "Add is for lists", token=line)
        if ref.glob:
            self.globals.append(ref)
        return ref

    def args(self, effects: tuple[str, ...] = ()) -> list[Node]:
        self.expect("(")
        out = []
        while self.peek() != ")":
            if "return" in effects and self.peek() == "return":
                out.append(self.return_statement())
                if self.peek() != ")":
                    raise LangError("return must end a one-line condition")
            elif "print" in effects and self.peek() in PRINTS:
                out.append(self.print_statement())
            else:
                out.append(self.expr())
            if self.peek() != ")":
                self.expect(",")
        self.next()
        return out

    def expr(self) -> Node:
        left = self.sum()
        if self.peek() in ("=", "=>"):
            op = self.next()[1]
            right = self.expr()
            if op == "=":
                if left != ("this",):
                    raise LangError("inside (), only 'this' can be assigned with '='")
                return ("setthis", right)
            if left[0] != "ref" or left[1].action:
                raise LangError("a lambda starts with a name, like intPrice => ...")
            return ("lambda", left[1], right)
        return left

    def sum(self) -> Node:
        left = self.term()
        while self.peek() in ("+", "-"):
            op = self.next()[1]
            left = ("math", op, left, self.term())
        return left

    def term(self) -> Node:
        left = self.atom()
        while self.peek() in ("*", "/", "%"):
            _, op, line = self.next()
            right = self.atom()
            if op in BY_ZERO and right == ("lit", 0):
                raise LangError(f"line {line}: {BY_ZERO[op]}", token=line)
            left = ("math", op, left, right)
        return left

    def atom(self) -> Node:
        kind, text, line = self.next()
        if kind == "num":
            return ("lit", number(text))
        if kind == "str":
            return ("lit", text[1:-1])
        if text == "-":
            return ("math", "-", ("lit", 0), self.atom())
        if text == "(":
            inner = self.expr()
            self.expect(")")
            return inner
        if text == "this":
            if self.peek() != "(":
                return ("this",)
            if self.peek(1) not in STEPS:
                raise LangError(f"line {line}: write this = ...; or start with a step, as in this(+...)",
                                token=line)
            return ("setthis", self.steps(("this",), "this"))
        if text == "end":
            return ("end",)
        if text in WORDS:
            return ("lit", WORDS[text])
        if text in PRINTS:
            raise LangError(f"line {line}: {text} is a statement of its own, not a value", token=line)
        if kind == "word":
            enum, _, member = text.partition(".")
            definition = self.models.get(enum)
            if isinstance(definition, EnumDef):
                if member not in definition.members:
                    raise LangError(f"line {line}: unknown member '{text}' of enum {enum}", token=line)
                return ("enum", EnumValue(enum, member))
            node = self.external(text, line)
            if node:
                return node
            ref = self.ref(text, line)
            if self.changes(ref):
                return self.changed(ref, text)
            args = self.args() if self.peek() == "(" else None
            if ref.action and args is not None:
                return ("call", ref, args)
            return ("ref", ref)
        raise LangError(f"line {line}: unexpected '{text or 'end of file'}'")
