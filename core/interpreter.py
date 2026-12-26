"""Running a parsed program directly."""
import copy
import importlib
import re
from collections.abc import Callable
from typing import Any

from core.checks import bind_arguments, check_action, destination
from core.names import BLOCK_ACTIONS, Ref
from core.nodes import BY_ZERO, Calculation, COMPARISONS, FunctionReturn, Joined, NUMBER_IN_TEXT
from core.source import ContractError, LangError
from core.values import checked, display, element, EnumDef, EnumValue, holds, Interface, is_list, own, Record
from core.types import Block, Functions, Node, Value


def from_library(value: Value, kind: str, line: int) -> Value:
    if type(value) is not {"int": int, "string": str}.get(kind):
        raise LangError(f"line {line}: the library gave {value!r}, not a {kind}")
    return value


class Interpreter:
    def __init__(self, global_refs: list[Ref], functions: Functions | None = None,
                 libs: dict[str, tuple[str, str | None]] | None = None) -> None:
        self.functions = functions or {}
        self.libs: dict[str, Any] = {}
        self.handlers: dict[str, Callable[..., None]] = {}
        for local, (module, member) in (libs or {}).items():
            found = importlib.import_module(module)
            if member:
                found = getattr(found, member, None) or importlib.import_module(f"{module}.{member}")
            self.libs[local] = found
        # globals and top-level py variables, which handlers can see; then the program
        self.scopes = [{r.key: r.base_default() for r in global_refs}, {}]
        self.global_keys = set(self.scopes[0])
        self.ranges: dict[tuple[int, str], Any] = {}

    def find(self, key: str) -> dict[str, Value] | None:
        for scope in reversed(self.scopes):
            if key in scope:
                return scope
        return None

    def get(self, ref: Ref, allow_null: bool = False) -> Value:
        scope = self.find(ref.key)
        if scope is None:
            raise LangError(f"line {ref.line}: {ref.key} does not exist here")
        value = scope[ref.key]
        if ref.field:
            if value is None:
                raise LangError(f"line {ref.line}: check HasValue before accessing {ref.path}")
            value = value[ref.field]
        if value is None and not allow_null:
            raise LangError(f"line {ref.line}: {ref.path} is null; check HasValue or use Or")
        return value

    def put(self, ref: Ref, value: Value) -> None:
        """Set a variable, creating it in this block on first use."""
        wanted = list if is_list(ref.type) else {"int": int, "string": str}.get(ref.type, Record)
        if isinstance(ref.fields, EnumDef):
            if not isinstance(value, EnumValue) or value.type != ref.type:
                raise LangError(f"line {ref.line}: {ref.path} needs a {ref.type}")
            wanted = EnumValue
        if isinstance(ref.fields, Interface):
            if getattr(value, "model", None) not in ref.fields.implementations:
                raise LangError(f"line {ref.line}: expected an implementation of {ref.type}")
        elif wanted is Record and getattr(value, "model", None) != ref.type:
            raise LangError(f"line {ref.line}: {ref.path} needs a {ref.type}")
        if not (isinstance(value, wanted) or (value is None and ref.nullable)):
            raise LangError(f"line {ref.line}: {ref.key} cannot hold {value!r}")
        if wanted is list and not holds(value, ref.type):
            raise LangError(f"line {ref.line}: {ref.key} only holds {element(ref.type)} values")
        scope = self.find(ref.key)
        value = own(checked(value))
        if ref.field:
            if scope is None:
                raise LangError(f"line {ref.line}: {ref.key} does not exist here")
            if scope[ref.key] is None:
                raise LangError(f"line {ref.line}: check HasValue before accessing {ref.path}")
            scope[ref.key][ref.field] = value
        else:
            (self.scopes[-1] if scope is None else scope)[ref.key] = value

    def target(self, node: Node, line: int) -> Ref:
        if node[0] != "ref":
            raise LangError(f"line {line}: expected a variable to put the answer in")
        return node[1]

    def number(self, node: Node, this: Any = None) -> int:
        value = self.eval(node, this)
        if not isinstance(value, int):
            raise LangError(f"expected an int, got {value!r}")
        return value

    def eval(self, node: Node, this: Any = None) -> Value:
        kind = node[0]
        if kind in ("lit", "enum"):
            return node[1]
        if kind == "ref":
            return self.get(node[1])
        if kind == "this":
            if this is None:
                raise LangError("'this' only works inside For")
            return self.get(this) if isinstance(this, Ref) else this[0]
        if kind == "ext":
            return self.external(node, this)
        if kind == "handlerref":
            return self.handlers[node[1]]
        if kind == "math":
            _, op, a, b = node
            a, b = self.eval(a, this), self.eval(b, this)
            if op == "join":
                if isinstance(a, str) and isinstance(b, (int, str, EnumValue)):
                    return a + str(b)
                op = "+"
            if op == "+" and {type(a), type(b)} == {int, str}:
                raise LangError(NUMBER_IN_TEXT)
            if type(a) is not type(b) or not isinstance(a, (int, str)) or (isinstance(a, str) and op != "+"):
                raise LangError(f"cannot do {a!r} {op} {b!r}")
            if op in BY_ZERO:   # rounds down, so % 3 is always 0, 1 or 2
                if b == 0:
                    raise LangError(BY_ZERO[op])
                return checked(a // b if op == "/" else a % b)
            return checked(a + b if op == "+" else a - b if op == "-" else a * b)
        raise LangError(f"'{kind}' cannot be used as a value")

    def external(self, node: Node, this: Any) -> Any:
        _, (kind, name, line), attrs, args, named = node
        target: Any
        if kind == "lib":
            target = self.libs[name]
        else:
            scope = self.find(name)
            if scope is None:
                raise LangError(f"line {line}: {name} does not exist here")
            target = scope[name]
        values = None if args is None else [self.eval(a, this) for a in args]
        options = {k: self.eval(v, this) for k, v in named}
        try:
            for attr in attrs:
                target = getattr(target, attr)
            if values is None:
                return target
            return target(*[list(v) if isinstance(v, list) else v for v in values], **options)
        except LangError:
            raise
        except Exception as e:
            raise LangError(f"line {line}: {name}: {e}")

    def make_handler(self, name: str, body: Block) -> None:
        def call(*_: object) -> None:
            saved, self.scopes = self.scopes, [self.scopes[0], {}]
            try:
                self.run(body)
            finally:
                self.scopes = saved
        self.handlers[name] = call

    def run(self, statements: Block, this: Any = None) -> None:
        for s in statements:
            if s[0] == "return":
                raise FunctionReturn(self.eval(s[1], this))
            elif s[0] == "lazy":
                self.scopes[-1][s[1].key] = None
            elif s[0] == "setthis":
                if this is None:
                    raise LangError("'this' only works inside For")
                value = checked(self.eval(s[1], this))
                if isinstance(this, Ref):
                    self.put(this, value)
                else:
                    this[0] = self.fit(value, this[1])
            elif s[0] == "stmt":
                self.statement(s, this)
            elif s[0] == "print":
                print(display(self.eval(s[1], this)))
            elif s[0] == "if":
                self.conditional(s, this)
            elif s[0] == "count":
                self.count(s, this)
            elif s[0] == "change":
                self.change(s, this)
            elif s[0] == "handler":
                self.make_handler(s[1], s[2])
            elif s[0] == "pycall":
                self.external(s[1], this)
            elif s[0] == "pyset":
                _, name, node, line = s
                value = self.eval(node, this)
                scope = self.find(name)
                if scope is None:       # top-level ones are visible to handlers
                    scope = self.scopes[0] if len(self.scopes) == 2 else self.scopes[-1]
                scope[name] = value
            else:
                raise LangError("this line does nothing")

    def statement(self, s: Node, this: Any) -> None:
        _, ref, args, value, limit, block = s
        if ref.action:
            if ref.action == "Each" and block is not None:
                return self.each(ref, args, limit, block, this)
            if ref.action in BLOCK_ACTIONS and block is not None:
                return self.branch(ref, args, limit, block, this)
            return self.call(ref, args, this)
        if value is not None:
            result = self.eval(value, this)
            if value[0] == "ext":
                result = from_library(result, ref.type, ref.line)
            self.put(ref, result)
        elif args is not None:
            values = [self.eval(a, this) for a in args]
            if ref.fields is not None and not ref.field:
                return self.put(ref, self.create(ref, values))
            self.put(ref, values)
        elif ref.lazy and self.get(ref, allow_null=True) is None:
            self.put(ref, ref.default())
        elif self.find(ref.key) is None:
            self.scopes[-1][ref.key] = ref.default()

    def create(self, ref: Ref, values: list[Any]) -> Record:
        record = ref.base_default()
        keys = list(record)
        required = max((i + 1 for i, k in enumerate(keys) if not ref.fields[k][1]), default=0)
        if not required <= len(values) <= len(keys):
            raise LangError(f"line {ref.line}: {ref.type} takes {', '.join(keys)}")
        for key, value in zip(keys, values):
            if type(value) is not (int if key.startswith("int") else str):
                raise LangError(f"line {ref.line}: {key} cannot hold {value!r}")
            record[key] = value
        return record

    def change(self, node: Node, this: Any) -> None:
        _, ref, value, first = node
        missing = self.get(ref, allow_null=True) is None if ref.lazy else self.find(ref.key) is None
        if missing and first is not None:       # a new value starts from nothing
            if ref.field or first not in ("+", "-"):
                raise LangError(f"line {ref.line}: {ref.path} has no value for {first} yet")
            self.put(ref, ref.default())
        self.put(ref, self.eval(value, this))

    def count(self, node: Node, this: Any) -> None:
        _, item, first, last, body = node
        first, last = self.number(first, this), self.number(last, this)
        for i in range(first, last + 1):
            self.scopes.append({item.key: i})
            try:
                self.run(body, item)
            finally:
                self.scopes.pop()

    def test(self, ref: Ref | Calculation | Joined, args: list[Node], this: Any) -> bool:
        if isinstance(ref, Joined):         # stops at the first test that decides it
            results = (self.test(r, a, this) for _, r, a in args)
            return all(results) if ref.word == "and" else any(results)
        if isinstance(ref, Calculation):
            left, right = (self.eval(a, this) for a in args)
            if type(left) is not type(right) or ref.action != "Equals" and not isinstance(left, int):
                raise LangError(f"line {ref.line}: cannot compare {left!r} with {right!r}")
            return left == right if ref.action == "Equals" else \
                left > right if ref.action == "Over" else left < right
        if ref.action == "HasValue":
            return self.get(ref, allow_null=True) is not None
        if len(args) != 1:
            raise LangError(f"line {ref.line}: {ref.action} takes one value")
        if ref.action == "Equals":
            left, right = self.get(ref), self.eval(args[0], this)
            if isinstance(left, EnumValue) or isinstance(right, EnumValue):
                if not isinstance(left, EnumValue) or not isinstance(right, EnumValue) or left.type != right.type:
                    raise LangError(f"line {ref.line}: expected two members of the same enum")
            return left == right
        if ref.type != "int":
            raise LangError(f"line {ref.line}: {ref.action} only works on int")
        other = self.number(args[0], this)
        return self.get(ref) > other if ref.action == "Over" else self.get(ref) < other

    def scoped(self, statements: Block, this: Any) -> None:
        self.scopes.append({})
        try:
            self.run(statements, this)
        finally:
            self.scopes.pop()

    def conditional(self, node: Node, this: Any) -> None:
        _, branches, otherwise = node
        for ref, args, body in branches:
            if self.test(ref, args, this):
                return self.scoped(body, this)
        if otherwise is not None:
            self.scoped(otherwise, this)

    def branch(self, ref: Ref, args: list[Node], limit: Node, block: Block, this: Any) -> None:
        """condition untilMax(n) { }: repeat until true, at most n times."""
        for _ in range(self.number(limit, this)):
            if self.test(ref, args, this):
                break
            self.scoped(block, this)

    def each(self, ref: Ref, args: list[Node], limit: Node | None, block: Block, this: Any) -> None:
        if limit is not None:
            raise LangError(f"line {ref.line}: Each does not take untilMax")
        item = args[0][1]
        items = self.get(ref)
        for i in self.indexes(ref, items):
            self.scopes.append({item.key: own(items[i])})
            try:
                self.run(block, item)
            finally:
                self.scopes.pop()

    def fit(self, value: Value, kind: str) -> Value:
        if not holds(value, kind):
            raise LangError(f"expected a {kind}, got {display(value)}")
        return own(value)

    def indexes(self, ref: Ref, items: list[Any]) -> list[int]:
        scope_id = (id(self.find(ref.key)), ref.key)
        start, stop, step = self.ranges.get(scope_id, [0, None, 1])
        last = len(items) - 1
        start = last if start in (None, -1) else start
        stop = last if stop in (None, -1) else stop
        out = list(range(start, stop + (1 if step > 0 else -1), step)) if items else []
        if any(i < 0 or i > last for i in out):
            raise LangError(f"line {ref.line}: range goes outside {ref.key}")
        return out

    def user_call(self, ref: Ref, args: list[Node], this: Any) -> None:
        params, body = self.functions[ref.action]
        if body is None:
            method = ref.action.split(".")[1]
            ref = copy.copy(ref)
            ref.type = self.get(ref).model
            ref.action = f"{ref.type}.{method}"
            params, body = self.functions[ref.action]
        *inputs, result = params
        nodes, destination = bind_arguments(ref, params, args)
        inner = Interpreter([], self.functions)     # sees only its parameters
        missing = set()
        for p, node in zip(inputs, nodes):
            if node is None:
                value = None
            elif p.argument_default is not None and node[0] == "ref" and node[1].nullable:
                if node[1].type != p.type or node[1].action:
                    raise LangError(f"line {ref.line}: {p.key} needs a {p.type}")
                value = self.get(node[1], allow_null=True)
            else:
                value = self.eval(node, this)
            if value is None and p.argument_default is not None:
                missing.add(p.key)
                value = p.argument_default
            inner.put(p, value)
        inner.put(result, result.default())
        original: dict[str, int] = {}

        def validate(p: Ref) -> None:
            value = inner.get(p)
            for check in p.checks:
                bound = original[check.bound] if isinstance(check.bound, str) else check.bound
                if COMPARISONS[check.op](value, bound):
                    continue
                if p.invalid_default is None:
                    raise ContractError(check.message(p))
                inner.put(p, p.invalid_default)
                return  # The fallback is final, even when it fails another comparison.

        for p in inputs:
            if p.key not in missing:
                validate(p)
            if p.type == "int":
                original[p.key] = inner.get(p)
        try:
            inner.run(body, inputs[0] if inputs[0].type == "int" else None)
        except FunctionReturn as returned:
            inner.put(result, returned.args[0])
        validate(result)
        self.put(self.target(destination, ref.line), inner.get(result))

    def call(self, ref: Ref, args: list[Node], this: Any) -> None:
        a, line = ref.action, ref.line
        if a in self.functions:
            return self.user_call(ref, args, this)
        check_action(ref, args)
        if a == "Read":
            if args:        # the message to show before waiting
                message = self.eval(args[0], this)
                if not isinstance(message, str):
                    raise LangError(f"line {line}: the message for Read must be a string")
                print(message, end="", flush=True)
            try:
                self.put(ref, input())
            except EOFError:
                self.put(ref, "")
        elif a == "Int":
            out = self.target(args[0], line)
            if out.type != "int" or not out.nullable:
                raise LangError(f"line {line}: text may not be a number, so use int?")
            text = self.get(ref).strip()
            number = int(text) if re.fullmatch(r"[+-]?[0-9]+", text) else None
            if number is not None and not -2**31 <= number < 2**31:
                number = None
            self.put(out, number)
        elif a == "Or":
            value = self.get(ref, allow_null=True)
            self.put(self.target(args[1], line),
                     self.eval(args[0], this) if value is None else value)
        elif a == "Length":
            self.put(self.target(args[0], line), len(self.get(ref)))
        elif a == "Add":
            added = self.fit(checked(self.eval(args[0], this)), element(ref.type))
            if ref.lazy and self.get(ref, allow_null=True) is None:
                self.put(ref, ref.default())
            if self.find(ref.key) is None:
                self.put(ref, [])
            self.get(ref).append(added)
        elif a in ("Sum", "Max"):
            items = self.get(ref)
            if a == "Max" and not items:
                raise LangError(f"line {line}: Max of an empty list")
            self.put(self.target(args[0], line), checked(sum(items)) if a == "Sum" else max(items))
        else:
            self.loop(ref, args, this)

    def loop(self, ref: Ref, args: list[Node], this: Any) -> None:
        line = ref.line
        items = self.get(ref)
        scope_id = (id(self.find(ref.key)), ref.key)

        # Three values: remember the range (start, end, step).
        if ref.action == "For" and len(args) == 3:
            bounds = [None if n == ("end",) else self.number(n, this) for n in args]
            if not bounds[2]:
                raise LangError(f"line {line}: step must be a number other than 0")
            self.ranges[scope_id] = bounds
            return

        indexes = self.indexes(ref, items)
        body = args[0]
        out = None
        if len(args) == 2:
            out = self.target(args[1], line)
            if body[0] != "lambda" or not is_list(out.type):
                raise LangError(f"line {line}: use For(lambda, resultList)")
        elif body[0] == "lambda" and ref.action != "ForUpdate":
            raise LangError(f"line {line}: name a result list, or use ForUpdate")
        results, kind = [], element(ref.type)

        for i in indexes:
            current = [own(items[i]), kind]
            if body[0] == "lambda":
                _, param, expr = body
                if param.type != kind:
                    raise LangError(f"line {line}: the lambda's input must be a plain {kind}")
                self.scopes.append({param.key: current[0]})
                try:
                    results.append(self.fit(checked(self.eval(expr)), element(out.type) if out else kind))
                finally:
                    self.scopes.pop()
                if out is None:
                    current[0] = results[-1]
            elif body[0] == "print":
                print(display(self.eval(body[1], current)))
            elif body[0] == "setthis":
                current[0] = self.fit(checked(self.eval(body[1], current)), kind)
            elif body[0] == "call":
                self.call(body[1], body[2], current)
            elif body[0] == "change":
                self.change(body, current)
            else:
                raise LangError(f"line {line}: For does not know what to do with that")
            items[i] = current[0]
        if out is not None:
            self.put(out, results)
