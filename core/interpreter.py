"""Running a parsed program directly."""
import copy
import functools
import importlib
import math
import operator
import re
from collections.abc import Callable
from typing import Any

from core.checks import always_sets, answer_place, bind_arguments, bind_inputs, check_action, check_answer, has_library, is_empty_name, made_by, may_give_nothing, needs_rounding, no_room, nothing_here, picked_type
from core.names import ANSWERS, BLOCK_ACTIONS, ITEM_TESTS, ONLY_ON, Ref, TEXT_ACTIONS
from core.nodes import BY_ZERO, Calculation, COMPARISONS, FAIL_TEXT, broken_rule, FunctionReturn, Joined, located, LOW_FIRST, NUMBER_IN_TEXT
from core import sql
from core.reading import read_json, write_json
from core.source import ContractError, LangError
from core.values import is_map, Map, no_item, no_key, no_text, text_lines, text_lower, text_split, text_upper, round_to, checked, display, element, EnumDef, EnumValue, Fields, holds, Interface, is_list, KINDS, NUMBERS, own, Record, widened, NOTHING
from core.types import Block, Functions, Node, Value


DOUBLE_TEXT = r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?"


def from_library(value: Value, kind: str, line: int) -> Value:
    value = widened(value, kind)
    if type(value) is not KINDS.get(kind):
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
        self.self_ref: Any = None           # in a database's function, the database and the answer
        self.result_ref: Any = None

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
            for part in ref.field.split("."):
                value = value[part]
        if value is None and not allow_null:
            raise LangError(f"line {ref.line}: {ref.path} is null; check HasValue or use Or")
        return value

    def put(self, ref: Ref, value: Value) -> None:
        """Set a variable, creating it in this block on first use."""
        wanted = list if is_list(ref.type) else Map if is_map(ref.type) else KINDS.get(ref.type, Record)
        value = widened(value, ref.type)
        if isinstance(ref.fields, EnumDef):
            if not (value is None and ref.nullable) and (not isinstance(value, EnumValue) or value.type != ref.type):
                raise LangError(f"line {ref.line}: {ref.path} needs a {ref.type}")
            wanted = EnumValue
        if isinstance(ref.fields, Interface):
            if getattr(value, "model", None) not in ref.fields.implementations:
                raise LangError(f"line {ref.line}: expected an implementation of {ref.type}")
        elif wanted is Record and not (value is None and ref.nullable) and getattr(value, "model", None) != ref.type:
            raise LangError(f"line {ref.line}: {ref.path} needs a {ref.type}")
        exact = type(value) is wanted if wanted in KINDS.values() else isinstance(value, wanted)
        if ref.type == "int" and type(value) is float:
            raise needs_rounding(ref)
        if not (exact or (value is None and ref.nullable)):
            raise LangError(f"line {ref.line}: {ref.key} cannot hold {value!r}")
        if ref.type == "listInt" and any(type(item) is float for item in value):
            raise needs_rounding(ref)
        if wanted in (list, Map) and not holds(value, ref.type):
            raise LangError(f"line {ref.line}: {ref.key} only holds {element(ref.type)} values")
        scope = self.find(ref.key)
        value = own(checked(value))
        if ref.field:
            if scope is None:
                raise LangError(f"line {ref.line}: {ref.key} does not exist here")
            if scope[ref.key] is None:
                raise LangError(f"line {ref.line}: check HasValue before accessing {ref.path}")
            self.obey(ref.rules, ref.field.split(".")[-1], value)
            *parts, last = ref.field.split(".")
            record = scope[ref.key]
            for part in parts:
                record = record[part]
            record[last] = value
        else:
            (self.scopes[-1] if scope is None else scope)[ref.key] = value

    def obey(self, rules: tuple[Any, ...], key: str, value: Value) -> None:
        broken = broken_rule(rules, key, value)
        if broken:
            raise ContractError(broken)

    def target(self, node: Node, line: int) -> Ref:
        if node[0] != "ref" or node[1].action:
            raise answer_place(node, line)
        return node[1]

    def number(self, node: Node, this: Any = None) -> int:
        value = self.eval(node, this)
        if type(value) is not int:
            raise LangError(f"expected an int, got {display(value)}")
        return value

    def eval(self, node: Node, this: Any = None) -> Value:
        kind = node[0]
        if kind in ("lit", "enum"):
            return node[1]
        if kind == "ref":
            return self.get(node[1])
        if kind == "this":
            if this is None:
                raise LangError("'this' only works inside a loop")
            return self.get(this) if isinstance(this, Ref) else this[0]
        if kind == "ext":
            return self.external(node, this)
        if kind == "handlerref":
            return self.handlers[node[1]]
        if kind == "math":
            _, op, a, b = node
            a, b = self.eval(a, this), self.eval(b, this)
            if op == "join":
                if isinstance(a, str) and isinstance(b, (int, float, str, EnumValue)):
                    return a + display(b)
                op = "+"
            if {type(a), type(b)} == {int, float}:
                a, b = float(a), float(b)
            if op == "+" and {type(a), type(b)} in ({int, str}, {float, str}):
                raise LangError(NUMBER_IN_TEXT)
            if type(a) is not type(b) or type(a) not in (int, float, str) or (isinstance(a, str) and op != "+"):
                raise LangError(f"cannot do {a!r} {op} {b!r}")
            if op in BY_ZERO:   # / keeps the fraction, and % 3 is always 0, 1 or 2
                if b == 0:
                    raise LangError(BY_ZERO[op])
                return checked(a % b if op == "%" else a / b)
            return checked(a + b if op == "+" else a - b if op == "-" else a * b)
        if kind == "null" or may_give_nothing(node, self.functions):
            raise nothing_here(node, self.functions)
        if kind == "answer":
            return self.answered(node, this)
        if kind == "pick":
            _, branches, otherwise = node
            this_type = "" if this is None else this.type if isinstance(this, Ref) else this[1]
            wanted = picked_type([*(value for _, _, value in branches), otherwise], self.functions, this_type)
            for ref, args, value in branches:
                if self.test(ref, args, this):
                    return self.wanted(value, wanted, this)
            return self.wanted(otherwise, wanted, this)
        if kind == "rows":
            return self.rows(node[1:5], node[6], node[7], node[8])
        if kind == "is":
            return self.test(node[1], node[2], this)
        raise LangError(f"'{kind}' cannot be used as a value")

    def answered(self, node: Node, this: Any) -> Value:
        """What a call gives, which is None when there is no answer."""
        _, ref, args, start = node
        check_answer(ref, args, self.functions)
        if start is None:
            return self.answer(ref, args, this)
        if ref.action == "Or":
            try:
                if start[0] == "ext":
                    return from_library(self.eval(start, this), ref.type, ref.line)
                found = self.loose(start, ref.type, True, this)
            except (LangError if has_library(start) else ContractError):
                found = None
            return self.fit(self.wanted(args[0], ref.type, this), ref.type) if found is None else found
        self.scopes.append({ref.key: self.eval(start, this)})
        try:
            return self.answer(ref, args, this)
        finally:
            self.scopes.pop()

    def wanted(self, node: Node, kind: str, this: Any) -> Value:
        """A value for a place of this type. An int becomes a double there."""
        return widened(self.eval(node, this), kind)

    def loose(self, node: Node, kind: str, optional: bool, this: Any) -> Value:
        """A value for a place that may be empty when it is optional."""
        if optional and node[0] == "null":
            return None
        if optional and is_empty_name(node):
            return self.get(node[1], allow_null=True)
        if optional and may_give_nothing(node, self.functions):
            return widened(self.answered(node, this), kind)
        return self.wanted(node, kind, this)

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
            raise LangError(f"line {line}: {e}")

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
            try:
                self.step(s, this)
            except LangError as error:
                raise located(error, s) from None

    def step(self, s: Node, this: Any) -> None:
        if s[0] == "return":
            raise FunctionReturn(self.loose(s[1], self.result_ref.type, self.result_ref.nullable, this))
        elif s[0] == "fail":
            why = self.eval(s[1], this)
            if not isinstance(why, str):
                raise LangError(FAIL_TEXT)
            raise ContractError(f"line {s[2]}: {why}", token=s[2])
        elif s[0] == "failed":
            self.failed(s, this)
        elif s[0] == "sql":         # the whole function: the answer leaves it
            raise FunctionReturn(self.rows(s[1:5], self.result_ref.type, self.self_ref, self.result_ref.nullable))
        elif s[0] == "run":
            self.eval(s[1], this)
        elif s[0] == "together":
            self.together(s, this)
        elif s[0] == "lazy":
            self.scopes[-1][s[1].key] = None
        elif s[0] == "setthis":
            if this is None:
                raise LangError("'this' only works inside a loop")
            value = checked(self.eval(s[1], this))
            if isinstance(this, Ref):
                self.put(this, value)
            else:
                this[0] = self.fit(widened(value, this[1]), this[1])
        elif s[0] == "stmt":
            self.statement(s, this)
        elif s[0] == "print":
            print(display(self.eval(s[1], this)), end="\n" if s[3] else "")
        elif s[0] == "if":
            self.conditional(s, this)
        elif s[0] == "count":
            self.count(s, this)
        elif s[0] == "change":
            self.change(s, this)
        elif s[0] == "map":
            self.mapped(s, this)
        elif s[0] == "entries":
            _, ref, key, item, body, _ = s
            for name, value in list(self.get(ref).items()):
                self.scopes.append({key.key: name, item.key: own(value)})
                try:
                    self.run(body, item)
                finally:
                    self.scopes.pop()
        elif s[0] == "bind":
            _, ref, node, then = s
            self.scopes[-1][ref.key] = self.fit(self.wanted(node, ref.type, this), ref.type)
            self.run([then], this)
        elif s[0] == "then":        # every call on the line names its answer
            self.run([s[1], s[2]], this)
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

    def rows(self, query: Node, kind: str, me: Ref, empty: bool = False) -> Value:
        """What the SQL of a database gives, or how many rows it changed."""
        name, gives, keys, nodes = query
        fields: Any = me.fields
        path = self.get(me)["stringFile"]
        values = {key: self.get(node[1], allow_null=True) for key, node in zip(keys, nodes)}
        if not gives:
            return sql.sql_change(fields.sql, path, name, values)
        rows = sql.sql_rows(fields.sql, path, name, values, sql.special(kind, fields.models), fields.sql.names.get(name, {}))
        return sql.read_rows(rows, kind, fields.models, empty)

    def together(self, s: Node, this: Any) -> None:
        _, ref, block, _ = s
        answer = None
        with sql.sql_together(ref.fields.sql, self.get(ref)["stringFile"]):
            try:
                self.scoped(block, this)
            except FunctionReturn as returned:      # it leaves the block, but nothing went wrong
                answer = returned
        if answer:
            raise answer

    def failed(self, s: Node, this: Any) -> None:
        """A call, and what to do when it fails."""
        _, call, why, block, line = s
        for ref in made_by(call):
            if self.find(ref.key) is None and not always_sets(block, ref.key):
                raise LangError(f"line {line}: {ref.key} has no value when this fails; give it one above this line "
                                "or in the Failed block", token=line)
        try:
            self.run([call], this)
        except (LangError if has_library(call) else ContractError) as error:
            for ref in made_by(call):       # the block gives these their value
                if self.find(ref.key) is None:
                    self.scopes[-1][ref.key] = ref.default()
            if call[0] == "pyset" and self.find(call[1]) is None:
                (self.scopes[0] if len(self.scopes) == 2 else self.scopes[-1])[call[1]] = None
            self.scopes.append({why.key: re.sub(r"^line \d+: ", "", str(error))} if why else {})
            try:
                self.scoped(block, this)
            finally:
                self.scopes.pop()

    def statement(self, s: Node, this: Any) -> None:
        _, ref, args, value, limit, block = s
        if ref.action:
            if ref.action == "Each" and block is not None:
                return self.each(ref, args, limit, block, this)
            if ref.action in BLOCK_ACTIONS and block is not None:
                return self.branch(ref, args, limit, block, this)
            return self.call(ref, args, this)
        if value is not None:
            result = self.loose(value, ref.type, ref.nullable, this)
            if value[0] == "ext":
                result = from_library(result, ref.type, ref.line)
            self.put(ref, result)
        elif args is not None and is_map(ref.type):
            if ref.lazy and self.get(ref, allow_null=True) is None or not args or self.find(ref.key) is None:
                self.put(ref, Map())
            for key, value in zip(args[::2], args[1::2]):
                name, item = self.wanted(key, "string", this), checked(self.wanted(value, element(ref.type), this))
                if type(item) is float and element(ref.type) == "int":
                    raise needs_rounding(ref)
                self.get(ref)[self.fit(name, "string")] = self.fit(item, element(ref.type))
        elif args is not None:
            wanted = "double" if ref.type == "listDouble" else ""
            into = [("?" in key) for key in ref.fields] if isinstance(ref.fields, Fields) else []
            values = [self.loose(a, wanted, empty, this)
                      for a, empty in zip(args, into + [False] * len(args))]
            if isinstance(ref.fields, Fields):
                return self.put(ref, self.create(ref, values))
            self.put(ref, values)
        elif ref.lazy and self.get(ref, allow_null=True) is None:
            self.put(ref, ref.default())
        elif self.find(ref.key) is None:
            self.scopes[-1][ref.key] = ref.default()

    def create(self, ref: Ref, values: list[Any]) -> Record:
        record = Record(ref.type, {k: own(default) for k, (default, _) in ref.fields.items()})
        keys = list(record)
        required = max((i + 1 for i, k in enumerate(keys) if not ref.fields[k][1]), default=0)
        if not required <= len(values) <= len(keys):
            raise LangError(f"line {ref.line}: {ref.type} takes {', '.join(keys)}")
        for key, value in zip(keys, values):
            value = widened(value, ref.fields.types[key])
            if not holds(value, ref.fields.types[key]) and not (value is None and "?" in key):
                raise LangError(f"line {ref.line}: {key} cannot hold {display(value)}")
            record[key] = own(value)
            self.obey(ref.fields.rules.get(key, ()), key, value)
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
            if ref.action == "True":
                return self.eval(args[0], this)
            if ref.action == "HasValue":
                return self.loose(args[0], "", True, this) is not None
            if ref.action in ("Near", "Within"):
                return self.measured(ref, *(self.wanted(a, "double", this) for a in args))
            left, right = (self.eval(a, this) for a in args)
            self.exact(ref, left, right)
            if type(left) is not type(right) and not {type(left), type(right)} == {int, float} \
                    or ref.action not in ("Equals", "Not") and type(left) not in (int, float):
                raise LangError(f"line {ref.line}: cannot compare {left!r} with {right!r}")
            return left == right if ref.action == "Equals" else left != right if ref.action == "Not" else \
                left > right if ref.action == "Over" else left < right
        if ref.action == "HasValue":
            return self.get(ref, allow_null=True) is not None
        if ref.type == "bool" and not ref.action:
            return self.get(ref)
        if ref.action in ("Near", "Within"):
            return self.measured(ref, widened(self.get(ref), "double"), *(self.wanted(a, "double", this) for a in args))
        if len(args) != 1:
            raise LangError(f"line {ref.line}: {ref.action} takes one value")
        if ref.action in ("Equals", "Not"):
            left, right = self.get(ref), self.eval(args[0], this)
            self.exact(ref, left, right)
            if isinstance(left, EnumValue) or isinstance(right, EnumValue):
                if not isinstance(left, EnumValue) or not isinstance(right, EnumValue) or left.type != right.type:
                    raise LangError(f"line {ref.line}: expected two members of the same enum")
            elif type(left) is not type(right) and {type(left), type(right)} != {int, float}:
                raise LangError(f"line {ref.line}: cannot compare {display(left)} with {display(right)}")
            return (left == right) == (ref.action == "Equals")
        if ref.type not in NUMBERS:
            raise LangError(f"line {ref.line}: {ref.action} only works on int and double")
        other = self.eval(args[0], this)
        if type(other) not in (int, float):
            raise LangError(f"line {ref.line}: expected a number, got {display(other)}")
        return self.get(ref) > other if ref.action == "Over" else self.get(ref) < other

    @staticmethod
    def measured(ref: Any, value: Value, first: Value, second: Value) -> bool:
        """Near(target, tolerance) or Within(low, high). Both ends count."""
        if not all(isinstance(v, float) for v in (value, first, second)):
            raise LangError(f"line {ref.line}: {ref.action} takes numbers")
        if ref.action == "Near":
            return abs(value - first) <= second
        if first > second:
            raise LangError(f"line {ref.line}: {LOW_FIRST}")
        return first <= value <= second

    @staticmethod
    def exact(ref: Any, *values: Value) -> None:
        def inexact(value: Value) -> bool:
            inside = value if isinstance(value, list) else value.values() if isinstance(value, Record) else ()
            return type(value) is float or any(inexact(v) for v in inside)

        if any(isinstance(value, Map) for value in values):
            raise LangError(f"line {ref.line}: compare the values of a map one by one")

        def lists(value: Value) -> bool:
            inside = value if isinstance(value, list) else value.values() if isinstance(value, Record) else ()
            return any(isinstance(v, (list, Map)) or lists(v) for v in inside)

        if ref.action in ("Equals", "Not") and any(map(lists, values)):
            raise LangError(f"line {ref.line}: this holds a list or a map, so compare its fields one by one")
        if ref.action in ("Equals", "Not") and any(map(inexact, values)):
            raise LangError(f"line {ref.line}: a double is rarely exact, so use Near(value, 0.001), Over or Under")

    def scoped(self, statements: Block, this: Any) -> None:
        self.scopes.append({})
        try:
            self.run(statements, this)
        finally:
            self.scopes.pop()

    def conditional(self, node: Node, this: Any) -> None:
        _, branches, otherwise = node
        for ref, args, body in branches:
            try:
                holds_now = self.test(ref, args, this)
            except LangError as error:
                raise located(error, ("print", None, ref.line)) from None
            if holds_now:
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
        for i in self.indexes(ref, items, args[1:], this):
            self.scopes.append({item.key: own(items[i])})
            try:
                self.run(block, item)
            finally:
                self.scopes.pop()

    def fit(self, value: Value, kind: str) -> Value:
        if not holds(value, kind):
            raise LangError(f"expected a {kind}, got {display(value)}")
        return own(value)

    def indexes(self, ref: Ref, items: list[Any], span: list[Node] | None, this: Any) -> list[int]:
        """The positions a loop visits. end and -1 are the last one."""
        if not span:
            return list(range(len(items)))
        first, final, step = (-1 if n == ("end",) else self.number(n, this) for n in span)
        if step == 0:
            raise LangError(f"line {ref.line}: the step cannot be 0")
        last = len(items) - 1
        first, final = last if first == -1 else first, last if final == -1 else final
        out = list(range(first, final + (1 if step > 0 else -1), step)) if items else []
        if any(i < 0 or i > last for i in out):
            raise LangError(f"line {ref.line}: range goes outside {'the list' if ref.key[0] == '_' else ref.key}")
        return out

    def user_call(self, ref: Ref, args: list[Node], this: Any) -> None:
        _, destination = bind_arguments(ref, self.functions[ref.action][0], args)
        answer = self.user_answer(ref, args[:-1], this)
        if destination != ("nothing",):
            target = self.target(destination, ref.line)
            if self.functions[ref.action][0][-1].nullable and not target.nullable:
                raise no_room(target)
            self.put(target, answer)

    def user_answer(self, ref: Ref, args: list[Node], this: Any) -> Value:
        params, body = self.functions[ref.action]
        if body is None:
            method = ref.action.split(".")[1]
            ref = copy.copy(ref)
            ref.type = self.get(ref).model
            ref.action = f"{ref.type}.{method}"
            params, body = self.functions[ref.action]
        *inputs, result = params
        nodes = bind_inputs(ref, params, args)
        inner = Interpreter([], self.functions)     # sees only its parameters
        missing = set()
        for p, node in zip(inputs, nodes):
            if node is None:
                value = None
            else:
                if p.optional and is_empty_name(node) and node[1].type != p.type:
                    raise LangError(f"line {ref.line}: {p.key} needs a {p.type}")
                value = self.loose(node, p.type, p.optional, this)
            if value is None:
                missing.add(p.key)
                value = p.argument_default
            inner.put(p, value)
        silent = result.type == NOTHING
        if not silent:
            inner.put(result, result.default())
        inner.self_ref, inner.result_ref = inputs[0], result
        original: dict[str, Any] = {}

        def validate(p: Ref) -> None:
            value = inner.get(p, allow_null=True)
            for check in p.checks if value is not None else ():
                bound = original[check.bound] if isinstance(check.bound, str) else check.bound
                if COMPARISONS[check.op](value, bound):
                    continue
                if p.invalid_default is None:
                    raise ContractError(f"line {p.line}: {check.message(p)}")
                inner.put(p, p.invalid_default)
                return  # The fallback is final, even when it fails another comparison.

        for p in inputs:
            if p.key not in missing:
                validate(p)
            if p.type in NUMBERS:
                original[p.key] = inner.get(p, allow_null=True)
        try:
            inner.run(body, inputs[0] if inputs[0].type in NUMBERS and not inputs[0].nullable else None)
        except FunctionReturn as returned:
            if not silent:
                inner.put(result, returned.args[0])
        if silent:
            return None
        validate(result)
        return inner.get(result, allow_null=True)

    def answer(self, ref: Ref, args: list[Node], this: Any) -> Value:
        """What a function, or an action with one answer, gives back."""
        a = ref.action
        if a in self.functions:
            return self.user_answer(ref, args, this)
        if a in ITEM_TESTS:
            _, item, tested, values = args[0]

            def passes(value: Value) -> bool:
                self.scopes.append({item.key: own(value)})
                try:
                    return self.test(tested, values, item)
                finally:
                    self.scopes.pop()

            found = self.get(ref)
            return own([v for v in found if passes(v)]) if a == "Where" else \
                all(map(passes, found)) if a == "Every" else any(map(passes, found))
        if a in TEXT_ACTIONS or a == "Has" and ref.type == "string":
            return self.worded(ref, [self.fit(self.wanted(n, "string", this), "string") for n in args])
        if a == "ToJson":
            return write_json(self.get(ref))
        if a in ("Has", "Keys", "Values") or a == "At" and is_map(ref.type):
            found = self.get(ref)
            if a in ("Keys", "Values"):
                return list(found) if a == "Keys" else own(list(found.values()))
            key = self.fit(self.wanted(args[0], "string", this), "string")
            if a == "At" and key not in found:
                raise ContractError(f"line {ref.line}: {no_key(key)}")
            return own(found[key]) if a == "At" else key in found
        if a == "At":
            found = self.get(ref)
            at = len(found) - 1 if args[0] == ("end",) else self.number(args[0], this)
            if not 0 <= at < len(found):
                raise LangError(f"line {ref.line}: {no_item(at, len(found))}")
            return own(found[at])
        if a == "Split":
            by = args[0] if args[0][0] in ("newline", "letters") else self.wanted(args[0], "string", this)
            if not isinstance(by, (str, tuple)):
                raise LangError(f"line {ref.line}: Split needs text to split on, not {display(by)}")
            texts = self.get(ref)
            return [piece for text in ([texts] if isinstance(texts, str) else texts) for piece in
                    (text_lines(text) if by == ("newline",) else list(text) if by == ("letters",) else text_split(text, str(by)))]
        if a in ONLY_ON:
            return checked(self.maths(ref, [self.wanted(n, ref.type, this) for n in args]))
        if a == "Or":
            value = self.get(ref, allow_null=True)
            return self.fit(self.wanted(args[0], ref.type, this), ref.type) if value is None else value
        items = self.get(ref)
        if a == "Length":
            return len(items)
        if a == "Max" and not items:
            raise LangError(f"line {ref.line}: Max of an empty list")
        return max(items) if a == "Max" else widened(checked(functools.reduce(operator.add, items, 0)), element(ref.type))

    def worded(self, ref: Ref, args: list[str]) -> str | bool:
        """The text actions with one answer."""
        a, text = ref.action, self.get(ref)
        if a in ("Before", "After"):
            before, found, after = text.partition(args[0]) if args[0] else ("", True, text)
            if not found:
                raise ContractError(f"line {ref.line}: {no_text(args[0])}")
            return before if a == "Before" else after
        plain: dict[str, Any] = {"Trim": str.strip, "Upper": text_upper, "Lower": text_lower, "Has": str.__contains__,
                                 "RemoveStart": str.removeprefix, "RemoveEnd": str.removesuffix,
                                 "StartsWith": str.startswith, "EndsWith": str.endswith}
        return plain[a](text, *args)

    def maths(self, ref: Ref, args: list[Any]) -> int | float:
        """The number actions with one answer."""
        a, x = ref.action, self.get(ref)
        if a == "RoundTo":
            return round_to(x, int(args[0]))
        if not all(type(v) is type(x) for v in args):
            raise LangError(f"line {ref.line}: {a} needs a {ref.type}")
        if a == "Sqrt" and x < 0:
            raise LangError("cannot take the square root of a negative number")
        if a in ("AtLeast", "AtMost"):
            return max(x, *args) if a == "AtLeast" else min(x, *args)
        if a == "Round":                    # halves go up
            return math.floor(x) + (x - math.floor(x) >= 0.5)
        plain: dict[str, Any] = {"Abs": abs, "Floor": math.floor, "Ceiling": math.ceil, "Atan2": math.atan2,
                 "Sqrt": math.sqrt, "Sin": math.sin, "Cos": math.cos, "Tan": math.tan}
        return plain[a](x, *args)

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
        elif a == "ToDouble":
            out = self.target(args[0], line)
            if out.type != "double" or not out.nullable:
                raise LangError(f"line {line}: text may not be a number, so use double?")
            text = self.get(ref).strip()
            found = float(text) if re.fullmatch(DOUBLE_TEXT, text) else None
            self.put(out, found if found is not None and math.isfinite(found) else None)
        elif a == "FromJson":
            out = self.target(args[0], line)
            self.put(out, read_json(self.get(ref), out.type, ref.models))
        elif a == "DivMod":
            outs = [self.target(node, line) for node in args[1:]]
            if outs[0].path == outs[1].path:
                raise LangError(f"line {line}: DivMod needs two different variables for its answers")
            number, by = self.get(ref), self.number(args[0], this)
            if by == 0:
                raise LangError(BY_ZERO["/"])
            for out, answer in zip(outs, divmod(number, by)):
                self.put(out, checked(answer))
        elif a in ANSWERS:
            self.put(self.target(args[-1], line), self.answer(ref, args[:-1], this))
        elif a == "Remove":
            self.get(ref).pop(self.fit(self.wanted(args[0], "string", this), "string"), None)
        elif a == "Add":
            added = self.fit(checked(self.wanted(args[0], element(ref.type), this)), element(ref.type))
            if ref.lazy and self.get(ref, allow_null=True) is None:
                self.put(ref, ref.default())
            if self.find(ref.key) is None:
                self.put(ref, [])
            self.get(ref).append(added)

    def mapped(self, node: Node, this: Any) -> None:
        """Each(function or lambda, where the answers go)."""
        _, ref, item, value, out, span, _ = node
        items = self.get(ref)
        printed = out is not None and out[0] == "print"
        kind = element((ref if out is None or printed else out[1]).type)
        results = [] if out is not None else own(items)
        for i in self.indexes(ref, items, span, this):
            self.scopes.append({item.key: own(items[i])})
            try:
                answer = self.eval(value, item)
                if not printed and isinstance(answer, list) and out is not None:
                    results.extend(self.fit(answer, out[1].type))       # lists are joined
                    continue
                if not printed:
                    answer = self.fit(checked(widened(answer, kind)), kind)
            finally:
                self.scopes.pop()
            if printed:
                print(display(answer), end="\n" if out[1] else "")
            elif out is None:
                results[i] = answer
            else:
                results.append(answer)
        if not printed:
            self.put(ref if out is None else out[1], results)
