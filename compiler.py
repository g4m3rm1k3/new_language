#!/usr/bin/env python3
"""Check a .nl program and write it in the languages on its `target` line.
Usage: python compiler.py program.nl

C# goes to Program.cs, Python goes to <name>_out.py.
Run a file's examples with: python compiler.py --examples program.nl
"""
import argparse
import json
import re
import pathlib
import sys

import csharp
import python_target
from collections.abc import Callable, Collection, Iterable
from types import ModuleType
from typing import Any, NoReturn
from core.checks import always_sets, answer_place, answer_type, audit, bind_arguments, bind_inputs, check_action, check_answer, failing, has_library, is_empty_name, library_read, may_be_null, may_give_nothing, needs_rounding, no_room, nothing_here, one_type, read_before_set, uses
from core.dotnet import Net
from core.examples import run_example
from core.nodes import INVERSE, Calculation, FAIL_TEXT, Joined, line_of, located, NUMBER_IN_TEXT
from core.parser import Parser
from core.reading import json_models
from core.source import LangError, tokenize
from core.values import element, EnumDef, Fields, Interface, is_group, is_list, is_map, shown, KINDS, NUMBERS, NOTHING
from core.types import Block, Functions, Models, Node
from core.names import ANSWERS, ITEM_TESTS, ONLY_ON, Ref, TEXT_ACTIONS

SQL_NOTE = "-- Generated from"
TARGETS = {"csharp": csharp, "python": python_target}


class Item(str):
    """The generated name behind `this`, with its NL type."""
    kind = "int"

    @classmethod
    def of(cls, name: str, kind: str) -> "Item":
        item = cls(name)
        item.kind = kind
        return item


def is_new(code: str) -> bool:
    """Whether code only makes a value or calls a function. Nothing else has that value, so it needs no copy."""
    start = re.match(r"M_[a-z]+\d*\(|json_model\(M_\w+\)\(|json_(?:list|or_null)\(|read_M_\w+\(|new [\w.]+ \{|(NameLangApi\.)?fn_\w+\(", code)
    if not start:
        return False
    depth = 0
    for part in re.finditer(r""""(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|[(){}\[\]]""", code):
        if len(part[0]) == 1:
            depth += 1 if part[0] in "([{" else -1
            if depth == 0:
                return part.end() == len(code)
    return False


class Compiler:
    def __init__(self, global_refs: list[Ref], to: ModuleType, functions: Functions, models: Models) -> None:
        self.to, self.functions, self.models = to, functions, models
        self.lines: list[str] = []
        self.depth: int = to.depth
        self.temp = 0
        self.json: dict[str, None] = {}             # the models read from JSON
        self.json_out: dict[str, None] = {}         # the models written to JSON
        self.scopes: list[dict[str, str]] = [{}]    # NL key -> generated name
        self.used: set[str] = set()
        self.checked_keys: list[str] = []           # nullables proven by HasValue
        self.handlers: dict[str, Any] = {}
        self.global_keys = {r.key for r in global_refs}
        self.in_handler = False
        self.self_type = ""                     # the model whose function is being compiled
        self.library = False                    # other code calls the result
        self.private: Collection[str] = ()      # the functions it should not call
        self.at: int | None = None              # the line being compiled
        self.trace = ""                         # the .nl file, when C# must report its lines
        self.outside: list[tuple[Ref | str, str]] | None = None    # variables that must be made before a try
        for r in global_refs:
            if r.key not in self.scopes[0]:
                self.declare(r)

    def emit(self, text: str) -> None:
        if self.trace and self.at:      # so C# reports the line of the .nl file
            self.lines.append(f'#line {int(self.at)} "{self.trace}"')
        self.lines.append("    " * self.depth + text)

    def open(self, header: str) -> None:
        for line in self.to.open(header):
            self.emit(line)
        self.depth += 1

    def close(self) -> None:
        for line in self.to.pass_line:
            self.emit(line)
        self.depth -= 1
        for line in self.to.close:
            self.emit(line)

    def fail(self, ref: Any, message: str) -> NoReturn:
        message = re.sub(r"\b_(each|test)\d+", "this", message)
        raise LangError(f"line {ref.line}: {message}", token=ref.line)

    def fresh(self, base: str) -> str:
        base = re.sub(r"^((?:list)?[Rr]ow)\d+(?=[A-Z])|^(row)\d+(?=OrNull)", lambda m: m[1] or m[2], base)       # a plain row has a hidden number
        name, n = base, 1
        while name in self.used:
            n += 1
            name = f"{base}_{n}"
        self.used.add(name)
        return name

    def find(self, key: str) -> str | None:
        for scope in reversed(self.scopes):
            if key in scope:
                return scope[key]
        return None

    def declare(self, ref: Ref, first: str | None = None) -> str:
        """Make a variable, with its first value when there is one."""
        name = self.fresh(ref.code)
        self.scopes[-1][ref.key] = name
        definition = self.models.get(ref.base_type)
        if isinstance(definition, Interface):
            self.fail(ref, "interfaces are input parameters only")
        if first is not None:
            code = self.to.start(name, ref.base_type, ref.base_nullable, first)
        elif isinstance(definition, EnumDef) and not (ref.lazy or ref.base_nullable):
            code = self.to.local(name, self.to.enum_value(ref.type, definition.members[0]))
        else:
            waits = self.to is python_target and bool(getattr(definition, "needs", ""))     # its values follow
            code = self.to.declare(name, ref.base_type, ref.base_nullable or ref.lazy or waits)
        if self.outside is None:
            self.emit(code)
        else:
            self.outside.append((ref, code))
        return name

    def place(self, ref: Ref) -> str | None:
        """The variable or field a ref points at, or None if not declared."""
        if ref.field and ref.base_nullable and ref.key not in self.checked_keys:
            self.fail(ref, f"{ref.key} may hold nothing; check {ref.key}HasValue() before using {ref.field}")
        if ref.lazy_field and ref.key not in self.checked_keys:
            self.fail(ref, f"check HasValue before accessing {ref.path}")
        name = self.find(ref.key)
        if name is not None and ref.field:
            fields = ref.base_fields
            if ref.base_nullable:
                name = self.to.value(name, "")
            for key in ref.field.split("."):
                name += "." + fields.names[key]
                fields = self.models.get(fields.types[key])
        return name

    def read(self, ref: Ref) -> str:
        """Read a variable that must exist and be non-null."""
        name = self.place(ref)
        if name is None:
            self.fail(ref, f"{ref.key} does not exist here")
        if ref.lazy:
            if ref.key not in self.checked_keys:
                self.fail(ref, f"{ref.path} may be uninitialized; check HasValue or use Or")
            return self.to.value(name, ref.type) if ref.type in KINDS and ref.type != "string" else name
        if not ref.nullable:
            return name
        if ref.path not in self.checked_keys:
            self.fail(ref, f"{ref.path} may be null; check HasValue or use Or")
        return self.to.value(name, "" if isinstance(ref.fields, Fields) else ref.type)

    def store(self, ref: Ref, code: str, kind: str, maybe_null: bool = False) -> None:
        if ref.type == "double" and kind == "int":
            code, kind = self.to.widen(code), "double"
        if ref.type == "int" and kind == "double":
            raise needs_rounding(ref)
        if kind != ref.type or (maybe_null and not ref.nullable):
            if maybe_null and kind == ref.type:
                raise no_room(ref)
            self.fail(ref, f"{ref.key} cannot hold a {kind}{'?' if maybe_null else ''}")
        name = self.place(ref)
        if name is None:
            if ref.field:
                self.fail(ref, f"{ref.key} does not exist here")
            if self.outside is None and not ref.lazy:
                self.declare(ref, self.copied(code, ref.type, maybe_null))
                if maybe_null or isinstance(ref.fields, Fields):
                    self.forget(ref.path)
                return
            name = self.declare(ref)
        code = self.copied(code, ref.type, maybe_null)
        if maybe_null:
            self.forget(ref.path)
        elif isinstance(ref.fields, Fields):
            self.forget(ref.path)
        self.emit(self.to.assign(name, code))
        if ref.lazy and ref.key not in self.checked_keys:
            self.checked_keys.append(ref.key)

    def target(self, node: Node, line: int) -> Ref:
        if node[0] != "ref" or node[1].action:
            raise answer_place(node, line)
        return node[1]

    def expr(self, node: Node, this: Any = None) -> tuple[str, str]:
        """Return (target expression, NL type)."""
        kind = node[0]
        if kind == "enum":
            value = node[1]
            return self.to.enum_value(value.type, value.name), value.type
        if kind == "lit":
            if isinstance(node[1], str):
                return self.to.string(node[1]), "string"
            if isinstance(node[1], bool):
                return self.to.truth(node[1]), "bool"
            return repr(node[1]), "double" if isinstance(node[1], float) else "int"
        if kind == "ref":
            if node[1].action:
                raise LangError(f"line {node[1].line}: an action cannot be used as a value")
            return self.read(node[1]), node[1].type
        if kind == "this":
            if this is None:
                raise LangError("'this' only works inside a loop")
            return this, getattr(this, "kind", "int")
        if kind == "ext":
            return self.external(node, this), "py"
        if kind == "net":
            if node[3]:
                raise LangError(f"line {node[4]}: {node[5]} may give nothing; put it in a name with ?, such as "
                                f"{node[2]}?Found, or say what to use instead with Or(...)", token=node[4])
            if node[2] == "void":
                raise LangError(f"line {node[4]}: {node[5]} gives nothing back, so it stands on its own line", token=node[4])
            return self.net(node[1], this), node[2]
        if kind == "handlerref":
            return self.handlers[node[1]], "py"
        if kind == "math":
            _, op, a, b = node
            left, right = a, b
            (a, ta), (b, tb) = self.expr(a, this), self.expr(b, this)
            if {ta, tb} == {"int", "double"}:
                a, b = self.widen(left, a, ta, "double")[0], self.widen(right, b, tb, "double")[0]
                ta = tb = "double"
            if op == "join" and ta != "string":
                op = "+"
            if op == "join" and (tb in KINDS or isinstance(self.models.get(tb), EnumDef)):
                return self.to.math("+", a, b if tb == "string" else self.to.text(b, tb), "string"), "string"
            if op == "+" and {ta, tb} in ({"int", "string"}, {"double", "string"}):
                raise LangError(NUMBER_IN_TEXT)
            if op == "join":
                raise LangError(f"cannot add a {tb} to text")
            if ta != tb or ta not in ("int", "double", "string") or (ta == "string" and op != "+"):
                raise LangError(f"cannot use {op} on {ta} and {tb}")
            kind = "double" if op == "/" else ta        # 7 / 2 is 3.5
            return self.to.math(op, a, b, kind), kind
        if kind == "null" or may_give_nothing(node, self.functions):
            raise nothing_here(node, self.functions)
        if kind == "answer":
            return self.answered(node, this)
        if kind == "pick":
            _, branches, otherwise = node
            before, tests, found = self.checked_keys, [], []
            for ref, args, value in branches:
                test, proven = self.condition(ref, args, this)
                self.checked_keys = before + proven
                tests.append(test)
                found.append((value, *self.expr(value, this)))
                self.checked_keys = before
            found.append((otherwise, *self.expr(otherwise, this)))
            wanted = one_type([given for _, _, given in found])
            return self.to.pick(tests, [self.widen(value, code, given, wanted)[0] for value, code, given in found]), wanted
        if kind == "rows":
            return self.rows(node[1:5], node[6], node[5]), node[6]
        if kind == "is":
            return self.condition(node[1], node[2], this)[0], "bool"
        raise LangError(f"'{kind}' cannot be used as a value")

    def answered(self, node: Node, this: Any) -> tuple[str, str]:
        """The code of a call, whose answer may be missing."""
        _, ref, args, start = node
        check_answer(ref, args, self.functions)
        if start is None:
            return self.answer(ref, args, this)
        if ref.action == "Or":
            if start[0] == "answer" and start[1].action == "At" and is_map(start[1].type) and start[3] is None and args[0][0] == "lit":
                key = self.typed(start[2][0], "string", this)
                return self.to.map_or(self.read(start[1]), key, self.typed(args[0], ref.type, this)), ref.type
            if may_give_nothing(start, self.functions):
                code, fallback = self.answered(start, this)[0], self.typed(args[0], ref.type, this)
                return self.to.or_empty(code, fallback, failing(self.functions)(start)), ref.type
            code = self.net(start[1], this) if start[0] == "net" else self.expr(start, this)[0]
            if start[0] == "net" and start[3]:
                code = f"{code} ?? {self.to.nothing(start[5])}"
            elif start[0] == "ext":
                code = self.to.from_library(code, ref.type)
            return self.to.or_failed(code, self.typed(args[0], ref.type, this), has_library(start)), ref.type
        code = self.expr(start, this)[0]
        if ref.action in ("Sum", "Max", *ITEM_TESTS) and start[0] == "answer" and start[1].action == "Where":
            code = self.to.once(code)       # read once, so no list is needed
        self.scopes.append({ref.key: code})     # the call itself stands in for a name
        code, given = self.answer(ref, args, this)
        self.scopes.pop()
        return code, given

    def loose(self, node: Node, kind: str, optional: bool, this: Any) -> tuple[str, str, bool]:
        """A value for a place that may be empty when it is optional: its code, its type, and whether it may be null."""
        if optional and node[0] == "null":
            return self.to.null, kind, True
        if optional and is_empty_name(node) and node[1].path not in self.checked_keys and self.place(node[1]) is not None:
            return str(self.place(node[1])), node[1].type, True
        if optional and may_give_nothing(node, self.functions):
            return *self.answered(node, this), True
        if node[0] == "net" and node[3] and node[2] == kind:
            return self.net(node[1], this), kind, True
        if node[0] == "rows" and node[8]:
            return self.rows(node[1:5], node[6], node[5], True), node[6], True
        return *self.wanted(node, kind, this), False

    def widen(self, node: Node, code: str, kind: str, wanted: str) -> tuple[str, str]:
        """An int becomes a double where a double is wanted."""
        if kind != "int" or wanted != "double":
            return code, kind
        return (f"{node[1]}.0" if node[0] == "lit" else self.to.widen(code)), "double"

    def wanted(self, node: Node, kind: str, this: Any = None) -> tuple[str, str]:
        return self.widen(node, *self.expr(node, this), kind)

    def typed(self, node: Node, wanted: str, this: Any = None) -> str:
        """The code for a value that must have this type, copied if it could be shared."""
        code, kind = self.wanted(node, wanted, this)
        if kind != wanted:
            rounding = "; say how to round, as in ... / 2 | Round" if (wanted, kind) == ("int", "double") else ""
            raise LangError(f"expected {'an' if wanted == 'int' else 'a'} {wanted}, got a {kind}{rounding}")
        return self.copied(code, kind)

    def number(self, node: Node, this: Any = None) -> str:
        code, kind = self.expr(node, this)
        if kind != "int":
            raise LangError(f"expected an int, got a {kind}")
        return code

    def net(self, pieces: list[Any], this: Any) -> str:
        """A .NET name with its values: text as it is, a net variable, or a value going into .NET."""
        code = ""
        for piece in pieces:
            if isinstance(piece, str):
                code += piece
            elif piece[0] == "pyvar":
                found = self.find(piece[1])
                if found is None:
                    raise LangError(f"line {piece[2]}: {piece[1]} does not exist here", token=piece[2])
                code += found
            elif piece[2] == "char":
                code += self.to.letter(piece[1][1])
            else:
                value, kind = self.expr(piece[1], this)
                code += piece[2].replace("{}", self.copied(value, kind) if piece[2] == "{}" else value)
        return code

    def external(self, node: Node, this: Any) -> str:
        _, (kind, name, line), attrs, args, named = node
        if kind == "pyvar":
            found = self.find(name)
            if found is None:
                raise LangError(f"line {line}: {name} does not exist here")
            name = found
        code = ".".join([name, *attrs])
        if args is not None:
            values = [self.copied(*self.expr(a, this)) for a in args]
            values += [f"{k}={self.copied(*self.expr(v, this))}" for k, v in named]
            code += f"({', '.join(values)})"
        return code

    def copied(self, code: str, kind: str, maybe_null: bool = False) -> str:
        shared = is_group(kind) or isinstance(self.models.get(kind), Fields)
        if not shared or is_new(code) or code == self.to.null:
            return code
        return self.to.copy_or_null(code) if maybe_null else self.to.copy(code, kind)

    def py_set(self, s: Node, this: Any) -> None:
        _, name, node, line = s
        code, kind = self.expr(node, this)
        found = self.find(name)
        if found is None:
            if len(self.scopes) != (2 if self.in_handler else 1) and not isinstance(kind, Net):
                raise LangError(f"line {line}: create {name} outside of blocks first")
            found = self.scopes[-1][name] = self.fresh(name)
            if self.outside is not None:        # made before the try
                self.outside.append((name, self.to.hold(found, kind)))
            elif isinstance(kind, Net):
                return self.emit(self.to.local(found, code))
        self.emit(self.to.assign(found, code))

    def handler(self, s: Node) -> None:
        _, name, body = s
        if len(self.scopes) != 1 or self.in_handler:
            raise LangError(f"'{name}' must be at the top level of the program")
        fn = self.handlers[name] = self.fresh(name)
        visible = {k: v for k, v in self.scopes[0].items()
                   if k in self.global_keys or k.startswith("py")}
        saved = self.scopes, self.checked_keys
        self.scopes, self.checked_keys, self.in_handler = [visible, {}], [], True
        shared = list(visible.values())
        self.open(self.to.handler(fn))
        if shared:
            self.emit(self.to.shared(shared))
        self.block(body)
        self.close()
        (self.scopes, self.checked_keys), self.in_handler = saved, False

    def block(self, statements: Block, this: Any = None) -> None:
        for s in statements:
            self.at = line_of(s) or self.at
            try:
                self.step(s, this)
            except LangError as error:
                raise located(error, s) from None

    def step(self, s: Node, this: Any) -> None:
        if s[0] == "return":
            result, bounds = self.return_context
            self.store(result, *self.loose(s[1], result.type, result.nullable, this))
            self.validate(result, bounds)
            self.emit(self.to.give_back(self.find(result.key)))
        elif s[0] == "fail":
            why, kind = self.expr(s[1], this)
            if kind != "string":
                raise LangError(f"line {s[2]}: {FAIL_TEXT}", token=s[2])
            self.emit(self.to.fail(why))
        elif s[0] == "failed":
            self.failed(s, this)
        elif s[0] == "sql":
            result, _ = self.return_context
            if result.type == NOTHING:
                self.emit(self.rows(s[1:5], "int", s[-1]))
                return
            self.store(result, self.rows(s[1:5], result.type, s[-1], result.nullable), result.type, result.nullable)
        elif s[0] == "run":
            self.emit(self.rows(s[1][1:5], s[1][6], s[1][5]))
        elif s[0] == "together":
            _, ref, body, _ = s
            outside, self.outside = self.outside, None
            self.open(self.to.together(ref.type, self.read(ref), ref.fields.names["stringFile"], self.library))
            self.scoped(body, this)
            self.close()
            self.outside = outside
        elif s[0] == "lazy":
            self.declare(s[1])
        elif s[0] == "setthis":
            if this is None:
                raise LangError("'this' only works inside a loop")
            self.emit(self.to.assign(this, self.typed(s[1], getattr(this, "kind", "int"), this)))
        elif s[0] == "stmt":
            self.statement(s, this)
        elif s[0] == "print":
            self.show(s, this)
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
            items = self.read(ref)
            for path in self.spoiled(body):
                self.forget(path)
            self.scopes.append({key.key: self.fresh(key.key), item.key: self.fresh(item.key)})
            names = [self.scopes[-1][name] for name in (key.key, item.key)]
            header, *given = self.to.entries(items, *names, self.fresh("pair"))
            self.open(header)
            for name, code in zip(names, (given[0], self.copied(given[1], item.type))):
                if code != name:
                    self.emit(self.to.local(name, code))
            self.scoped(body, Item.of(names[1], item.type))
            self.close()
            self.scopes.pop()
        elif s[0] == "bind":
            _, ref, node, then = s
            code = self.typed(node, ref.type, this)
            name = self.scopes[-1][ref.key] = self.fresh("answer")
            self.emit(self.to.local(name, code))
            self.block([then], this)
        elif s[0] == "then":        # every call on the line names its answer
            self.block([s[1], s[2]], this)
        elif s[0] == "handler":
            self.handler(s)
        elif s[0] == "pycall":
            self.emit(self.net(s[1][1], this) + ";" if s[1][0] == "net" else self.external(s[1], this))
        elif s[0] == "netset":
            self.emit(self.to.assign(self.net(s[1], this), self.net([s[2]], this)))
        elif s[0] == "pyset":
            self.py_set(s, this)
        else:
            raise LangError("this line does nothing")

    def rows(self, query: Node, kind: str, line: int, empty: bool = False) -> str:
        """The call that runs the SQL of a database."""
        name, gives, keys, nodes = query
        values = {}
        for key, (_, ref) in zip(keys, nodes):
            found = values[key] = self.place(ref)
            if found is None:
                self.fail(ref, f"{ref.key} does not exist here")
        one = element(kind) if is_list(kind) else kind
        if isinstance(self.models.get(one), Fields):
            self.json |= dict.fromkeys(json_models(one, self.models, line))
        own = self.models[self.self_type]
        return str(self.to.sql(self.self_type, f"{self.find('self')}." + own.names["stringFile"], name, values, gives, kind, self.models, empty))

    def failed(self, s: Node, this: Any) -> None:
        """A call, and what to do when it fails."""
        _, call, why, block, line = s
        start, before = len(self.lines), list(self.checked_keys)
        made: list[tuple[Ref | str, str]] = []
        self.outside = made
        self.open(self.to.try_)
        self.block([call], this)
        self.close()
        self.outside = None
        for ref, _ in made:
            key = ref if isinstance(ref, str) else ref.key
            if not always_sets(block, key):
                raise LangError(f"line {line}: {key} has no value when this fails; give it one above this line "
                                "or in the Failed block", token=line)
            early = library_read(block, key) if isinstance(ref, str) else read_before_set(block, key)
            if early is not None:
                raise LangError(f"line {early}: {key} has no value yet, because the call failed", token=early)
        self.lines[start:start] = ["    " * self.depth + code for _, code in made if code]
        self.checked_keys = before
        for path in self.spoiled(call):
            self.forget(path)
        failure = self.fresh("failure") if why else ""
        self.open(self.to.caught(failure, has_library(call)))
        self.scopes.append({})
        if why:
            name = self.scopes[-1][why.key] = self.fresh(why.key)
            self.emit(self.to.local(name, self.to.reason(failure)))
        self.scoped(block, this)
        self.scopes.pop()
        self.close()

    def statement(self, s: Node, this: Any) -> None:
        _, ref, args, value, limit, body = s
        if ref.action:
            if body is not None and ref.action == "Each":
                return self.each(ref, args, limit, body, this)
            if body is not None:
                return self.branch(ref, args, limit, body, this)
            return self.call(ref, args, this)
        if value is not None:
            code, kind, maybe_null = self.loose(value, ref.type, ref.nullable, this)
            if kind == "py" and ref.type in KINDS:
                code, kind = self.to.from_library(code, ref.type), ref.type
            return self.store(ref, code, kind, maybe_null)
        if args is not None:
            if is_map(ref.type):
                return self.put_pairs(ref, args, this)
            if isinstance(ref.fields, Fields):
                into = [(ref.fields.types[key], "?" in key) for key in ref.fields] + [("", False)] * len(args)
                values = [self.loose(a, kind if a[0] == "null" else "", empty, this)[:2]
                          for a, (kind, empty) in zip(args, into)]
                return self.store(ref, self.create(ref, values), ref.type)
            values = [self.wanted(a, element(ref.type) if is_list(ref.type) else "", this) for a in args]
            if element(ref.type) == "int" and any(kind == "double" for _, kind in values):
                raise needs_rounding(ref)
            if any(kind != element(ref.type) for _, kind in values):
                self.fail(ref, f"{ref.key} only holds {element(ref.type)} values")
            return self.store(ref, self.to.list_of([self.copied(*v) for v in values], ref.type), ref.type)
        if ref.lazy:
            self.initialize(ref)
        elif self.find(ref.key) is None:
            self.declare(ref)

    def put_pairs(self, ref: Ref, args: list[Node], this: Any) -> None:
        """mapIntAges("Ann", 30, "Bob", 25); puts each value under its text."""
        pairs = [(self.typed(key, "string", this), self.typed(value, element(ref.type), this))
                 for key, value in zip(args[::2], args[1::2])]
        name = self.place(ref)
        if not pairs or name is None and not ref.lazy and self.outside is None:
            return self.store(ref, self.to.map_of(pairs, ref.type), ref.type)
        if ref.lazy:
            self.initialize(ref)
        name = self.place(ref) or self.declare(ref)
        for key, value in pairs:
            self.emit(self.to.map_put(name, key, value))

    def change(self, node: Node, this: Any) -> None:
        """intTotal(+5, *2); or stringLine("Total: ", +intTotal);"""
        _, ref, value, first = node
        missing = ref.lazy and ref.key not in self.checked_keys or self.find(ref.key) is None
        if missing and first is not None:       # a new value starts from nothing
            if ref.field or first not in ("+", "-"):
                self.fail(ref, f"{ref.path} has no value for {first} yet")
            if ref.lazy:
                self.initialize(ref)
            else:
                self.declare(ref)
        self.store(ref, *self.expr(value, this))

    def initialize(self, ref: Ref) -> None:
        name = self.place(ref)
        self.emit(self.to.initialize(name, ref.type))
        if ref.key not in self.checked_keys:
            self.checked_keys.append(ref.key)

    def create(self, ref: Ref, values: list[Any]) -> str:
        keys = list(ref.fields)
        required = max((i + 1 for i, k in enumerate(keys) if not ref.fields[k][1]), default=0)
        if not required <= len(values) <= len(keys):
            self.fail(ref, f"{ref.type} takes {', '.join(keys)}")
        for i, (key, (code, kind)) in enumerate(zip(keys, values)):
            if kind == "int" and ref.fields.types[key] == "double":
                values[i] = code, kind = self.to.widen(code), "double"
            if kind != ref.fields.types[key]:
                self.fail(ref, f"{key} cannot hold a {kind}")
        return self.to.create(
            ref.type, [(ref.fields.names[key], self.copied(*value)) for key, value in zip(keys, values)])

    def show(self, node: Node, this: Any) -> None:
        self.emit(self.to.show(*self.expr(node[1], this), node[3]))

    def condition(self, ref: Ref | Calculation | Joined, args: list[Node], this: Any) -> tuple[Any, ...]:
        """Return (test code, nullable paths the test proves)."""
        if isinstance(ref, Joined):
            before, tests, proven = self.checked_keys, [], []
            for _, part, values in args:
                test, more = self.condition(part, values, this)
                tests.append(test)
                if ref.word == "and":       # later tests, and the block, may rely on this one
                    proven += more
                    self.checked_keys = before + proven
            self.checked_keys = before
            return self.to.joined(ref.word, tests), proven
        if isinstance(ref, Calculation):
            if ref.action == "True":
                return self.expr(args[0], this)[0], []
            if ref.action == "HasValue":
                return self.to.has_value(self.answered(args[0], this)[0]), []
            if ref.action in ("Near", "Within"):
                return getattr(self.to, ref.action.lower())(*(self.typed(a, "double", this) for a in args)), []
            (left, kind), (right, other) = (self.expr(a, this) for a in args)
            self.comparable(ref, kind, other)
            if ref.action in ("Equals", "Not"):
                return (self.to.equals if ref.action == "Equals" else self.to.differs)(left, right, kind), []
            return f"{left} {'>' if ref.action == 'Over' else '<'} {right}", []
        if ref.action == "HasValue":
            name = self.place(ref)
            if name is None or not (ref.nullable or ref.lazy):
                self.fail(ref, "HasValue needs an existing nullable variable")
            return self.to.has_value(name), [ref.key if ref.lazy else ref.path]
        if ref.type == "bool" and not ref.action:
            return self.read(ref), []
        if ref.action in ("Near", "Within"):
            return getattr(self.to, ref.action.lower())(self.read(ref), *(self.typed(a, "double", this) for a in args)), []
        if len(args) != 1:
            self.fail(ref, f"{ref.action} takes one value")
        left, (right, kind) = self.read(ref), self.expr(args[0], this)
        self.comparable(ref, ref.type, kind)
        if ref.action in ("Equals", "Not"):
            return (self.to.equals if ref.action == "Equals" else self.to.differs)(left, right, kind), []
        return f"{left} {'>' if ref.action == 'Over' else '<'} {right}", []

    def inexact(self, kind: str) -> bool:
        """Whether values of this type hold a double anywhere."""
        kind = element(kind) if is_group(kind) else kind
        fields = self.models.get(kind)
        return kind == "double" or isinstance(fields, Fields) and any(map(self.inexact, fields.types.values()))

    def has_list(self, kind: str) -> bool:
        fields = self.models.get(element(kind) if is_group(kind) else kind)
        return isinstance(fields, Fields) and any(is_group(t) or self.has_list(t) for t in fields.types.values())

    def comparable(self, ref: Any, kind: str, other: str) -> None:
        numbers = kind in NUMBERS and other in NUMBERS
        if kind != other and not numbers:
            self.fail(ref, f"cannot compare {kind} with {other}")
        if ref.action not in ("Equals", "Not") and not numbers:
            self.fail(ref, f"{ref.action} only works on int and double")
        if ref.action in ("Equals", "Not") and is_map(kind):
            self.fail(ref, "compare the values of a map one by one")
        if ref.action in ("Equals", "Not") and self.has_list(kind):
            self.fail(ref, f"a {kind} holds a list or a map, so compare its fields one by one")
        if ref.action in ("Equals", "Not") and (self.inexact(kind) or self.inexact(other)):
            self.fail(ref, "a double is rarely exact, so use Near(value, 0.001), Over or Under")

    def forget(self, path: str) -> None:
        """A path (or a whole model) may be null again: it needs a new check."""
        self.checked_keys = [k for k in self.checked_keys
                             if k != path and not k.startswith(path + ".")]

    def spoiled(self, node: Any) -> set[str]:
        """Every path that running this code could make null."""
        found = set()
        if isinstance(node, list):
            for item in node:
                found |= self.spoiled(item)
        elif isinstance(node, tuple):
            if node[0] in ("stmt", "call"):
                ref, args = node[1], node[2] or []
                if isinstance(ref.fields, Fields) and not ref.action:
                    found.add(ref.path)
                value = node[3] if node[0] == "stmt" else None
                if value and ref.nullable and may_be_null(value, self.functions):
                    found.add(ref.path)
                if ref.action and args and args[-1][0] == "ref":
                    out = args[-1][1]
                    if ref.action in ("Int", "ToDouble", "FromJson") or isinstance(out.fields, Fields) \
                            or ref.action in self.functions and self.functions[ref.action][0][-1].nullable:
                        found.add(out.path)
            for item in node[1:]:
                if isinstance(item, (list, tuple)):
                    found |= self.spoiled(item)
        return found

    def scoped(self, statements: Block, this: Any, proven: Iterable[str] = ()) -> None:
        """Compile a block; what it proves ends with it, what it spoils does not."""
        saved = list(self.checked_keys)
        self.checked_keys = saved + list(proven)
        self.scopes.append({})
        self.block(statements, this)
        self.scopes.pop()
        self.checked_keys = saved
        for path in self.spoiled(statements):
            self.forget(path)

    def conditional(self, node: Node, this: Any) -> None:
        _, branches, otherwise = node
        before = list(self.checked_keys)
        for number, (ref, args, body) in enumerate(branches):
            try:
                test, proven = self.condition(ref, args, this)
            except LangError as error:
                raise located(error, ("print", None, ref.line)) from None
            self.open(self.to.if_(test) if number == 0 else self.to.else_if(test))
            self.checked_keys = list(before)
            self.scoped(body, this, proven)
            self.close()
            self.checked_keys = list(before)
        if otherwise is not None:
            self.open(self.to.else_)
            self.scoped(otherwise, this)
            self.close()
        self.checked_keys = before
        for _, _, body in branches:
            for path in self.spoiled(body):
                self.forget(path)
        for path in self.spoiled(otherwise or []):
            self.forget(path)

    def branch(self, ref: Ref, args: list[Node], limit: Node, body: Block, this: Any) -> None:
        """condition untilMax(n) { }"""
        for path in self.spoiled(body):       # a later pass sees earlier changes
            self.forget(path)
        test, _ = self.condition(ref, args, this)
        self.temp += 1
        count = self.number(limit, this)
        self.open(self.to.until_header(self.temp, count, test))
        for line in self.to.until_check(test):
            self.emit(line)
        self.scoped(body, this)
        self.close()

    def each(self, ref: Ref, args: list[Node], limit: Node | None, body: Block, this: Any) -> None:
        if limit is not None:
            self.fail(ref, "Each does not take untilMax")
        item = args[0][1]
        items, bounds = self.read(ref), self.bounds(ref, args[1:], this)
        for path in self.spoiled(body):
            self.forget(path)
        self.temp += 1
        i = f"i{self.temp}"
        self.open(self.to.loop(i, items, bounds))
        self.item_block(item, self.copied(f"{items}[{i}]", item.type), body)

    def count(self, node: Node, this: Any) -> None:
        """loop(first, last) { }"""
        _, item, first, last, body = node
        first, last = self.number(first, this), self.number(last, this)
        for path in self.spoiled(body):
            self.forget(path)
        self.temp += 1
        self.open(self.to.count(self.temp, first, last))
        self.item_block(item, self.to.count_item(self.temp), body)

    def item_block(self, item: Ref, code: str, body: Block) -> None:
        """The inside of an opened loop, with a fresh local for its item."""
        self.scopes.append({})
        name = self.fresh(item.key)
        self.scopes[-1][item.key] = name
        self.emit(self.to.local(name, code))
        self.scoped(body, Item.of(name, item.type))
        self.scopes.pop()
        self.close()

    def user_call(self, ref: Ref, args: list[Node], this: Any) -> None:
        _, destination = bind_arguments(ref, self.functions[ref.action][0], args)
        code, kind = self.user_answer(ref, args[:-1], this)
        if destination == ("nothing",):
            self.emit(self.to.run(code))
        else:
            self.store(self.target(destination, ref.line), code, kind, self.functions[ref.action][0][-1].nullable)

    def user_answer(self, ref: Ref, args: list[Node], this: Any) -> tuple[str, str]:
        params, body = self.functions[ref.action]
        *inputs, result = params
        nodes = bind_inputs(ref, params, args)
        codes = []
        method = self.library and self.to is python_target and "." in ref.action       # a method of the class itself
        for p, node in zip(inputs, nodes):
            if method and p.key == "self":
                codes.append(self.expr(node, this)[0])
                continue
            if node is None:
                codes.append(self.to.null)
                continue
            code, kind, maybe_null = self.loose(node, p.type if node[0] == "null" else "", p.optional, this)
            if kind == "int" and p.type == "double" and not maybe_null:
                code, kind = self.widen(node, code, kind, "double")
            if isinstance(p.fields, Interface) and kind in p.fields.implementations:
                codes.append(code if is_new(code) else self.to.copy(code, kind))
                continue
            if kind != p.type:
                self.fail(ref, f"{p.key} needs a {p.type}, got a {kind}")
            codes.append(self.copied(code, kind, maybe_null))
        if body is None or method:
            callee = f"{codes.pop(0)}.{ref.action.split('.')[1]}"
        else:
            callee = "fn_" + ref.action.replace(".", "_")
        return f"{callee}({', '.join(codes)})", result.type

    def answer(self, ref: Ref, args: list[Node], this: Any) -> tuple[str, str]:
        """The code and type of what a function, or an action with one answer, gives back."""
        a = ref.action
        if a in self.functions:
            return self.user_answer(ref, args, this)
        if a in ITEM_TESTS:
            _, item, tested, inside = args[0]
            items, each = self.read(ref), self.fresh("item" if item.key[0] == "_" else item.key)
            self.scopes.append({item.key: each})
            test, _ = self.condition(tested, inside, Item.of(each, item.type))
            self.scopes.pop()
            if each == "item":              # it only lives inside this expression
                self.used.discard(each)
            return getattr(self.to, a.lower() + "_")(items, each, test), ref.type if a == "Where" else "bool"
        if a in TEXT_ACTIONS or a == "Has" and ref.type == "string":
            return self.to.worded(a, self.read(ref), *(self.typed(n, "string", this) for n in args)), answer_type(ref, self.functions)
        if a == "ToJson":
            self.json_out |= dict.fromkeys(json_models(ref.type, self.models, ref.line))
            return self.to.to_json(self.read(ref), ref.type, self.models), "string"
        if a in ("Keys", "Values"):
            return getattr(self.to, f"map_{a.lower()}")(self.read(ref)), answer_type(ref, self.functions)
        if a == "Has" or a == "At" and is_map(ref.type):
            key = self.typed(args[0], "string", this)
            return (self.to.map_has(self.read(ref), key), "bool") if a == "Has" else (self.to.map_at(self.read(ref), key), element(ref.type))
        if a == "At":
            items = self.read(ref)
            at = f"{self.to.length(items, ref.type)} - 1" if args[0] == ("end",) else self.number(args[0], this)
            return self.to.item_at(items, at), element(ref.type)
        if a == "Split":
            by = "" if args[0][0] in ("newline", "letters") else self.typed(args[0], "string", this)
            return self.to.text_split(self.read(ref), args[0][0], by, is_list(ref.type)), "listString"
        if a == "RoundTo":
            return self.to.round_to(self.read(ref), args[0][1]), "double"
        if a in ONLY_ON:
            values = [self.read(ref), *(self.typed(n, ref.type, this) for n in args)]
            return self.to.maths(a, values, ref.type), "int" if a in ("Floor", "Ceiling", "Round") else ref.type
        if a == "Or":
            name = self.place(ref)
            if name is None or not (ref.nullable or ref.lazy):
                self.fail(ref, "Or needs an existing nullable variable")
            fallback, kind = self.wanted(args[0], ref.type, this)
            if kind != ref.type:
                self.fail(ref, f"the fallback must be a {ref.type}")
            return f"({self.to.or_(name, fallback)})", ref.type
        if a == "Length":
            return self.to.length(self.read(ref), ref.type), "int"
        return self.to.total(a, self.read(ref), element(ref.type)), element(ref.type)

    def validate(self, param: Ref, bounds: dict[str, Any]) -> None:
        name = str(self.find(param.key))
        if param.checks and param.nullable:
            self.open(self.to.if_(self.to.has_value(name)))
            self.compare(param, name, bounds)
            self.close()
        else:
            self.compare(param, name, bounds)

    def compare(self, param: Ref, name: str, bounds: dict[str, Any]) -> None:
        failures = []
        for check in param.checks:
            bound = bounds.get(check.bound, check.bound)
            failures.append((f"{name} {INVERSE[check.op]} {bound}", check))
        if failures and param.invalid_default is not None:
            self.open(self.to.if_(self.to.any_failed([test for test, _ in failures])))
            self.emit(self.to.assign(name, self.wanted(("lit", param.invalid_default), param.type)[0]))
            self.close()
            return  # A fallback can be a sentinel outside the accepted range.
        for test, check in failures:
            self.open(self.to.if_(test))
            self.emit(self.to.fail(self.to.string(check.message(param)), param.line))
            self.close()

    def function(self, word: str) -> list[str]:
        """Compile one function; it starts with only its parameters in scope."""
        params, body = self.functions[word]
        *inputs, result = params
        self.self_type = word.split(".")[0]
        signature = []
        for p in inputs:
            self.scopes[0][p.key] = self.fresh(p.code)
            if isinstance(p.fields, EnumDef) and self.to is csharp:
                self.emit(csharp.check_enum(p.code, p.type, p.nullable))
            raw = p.code if p.argument_default is None else f"_given_{p.key}"
            signature.append((raw, p.type, p.optional))
            if p.argument_default is not None:
                fallback, _ = self.wanted(("lit", p.argument_default), p.type)
                self.emit(self.to.local(p.key, self.to.or_(raw, fallback)))
        if self.library and self.to is python_target:      # the caller keeps its own lists and models
            changed: list[Ref] = []
            uses(body, set(), changed)
            for key in {ref.key for ref in changed}:
                for p in inputs:
                    if p.key == key and (is_group(p.type) or isinstance(p.fields, Fields)):
                        self.emit(self.to.assign(p.code, self.copied(p.code, p.type, p.nullable)))
        bounds = {p.key: self.find(p.key) for p in inputs}
        for p, (raw, _, optional) in zip(inputs, signature):
            if optional and p.checks and not p.nullable:
                self.open(self.to.if_(self.to.has_value(raw)))
            self.validate(p, bounds)
            if optional and p.checks and not p.nullable:
                self.close()
        # Result requirements refer to the accepted inputs, even if the body reassigns them.
        for key in dict.fromkeys(c.bound for c in result.checks if isinstance(c.bound, str)):
            bounds[key] = self.fresh(f"original_{key}")
            self.emit(self.to.local(bounds[key], self.find(key)))
        silent = result.type == NOTHING
        out = "" if silent else self.declare(result)
        self.return_context = result, bounds
        self.block(body, Item.of(inputs[0].key, inputs[0].type) if inputs[0].type in NUMBERS and not inputs[0].nullable else None)
        if not silent and (not body or body[-1][0] not in ("return", "fail")):
            self.validate(result, bounds)
            self.emit(self.to.give_back(out))
        name = word.split(".")[1] if "." in word and self.library and self.to is python_target else f"fn_{word.replace('.', '_')}"
        return self.to.function(name, signature, result, self.lines, self.library and (self.to is python_target or word not in self.private))

    def call(self, ref: Ref, args: list[Node], this: Any) -> None:
        a = ref.action
        if a in self.functions:
            return self.user_call(ref, args, this)
        check_action(ref, args)
        if a == "Read":
            if args:        # the message to show before waiting
                message, kind = self.expr(args[0], this)
                if kind != "string":
                    self.fail(ref, "the message for Read must be a string")
                self.emit(self.to.prompt(message))
            self.store(ref, self.to.read_line, "string")
        elif a == "Int":
            out = self.target(args[0], ref.line)
            if out.type != "int" or not out.nullable:
                self.fail(ref, "text may not be a number, so use int?")
            self.store(out, self.to.to_int(self.read(ref)), "int", maybe_null=True)
        elif a == "ToDouble":
            out = self.target(args[0], ref.line)
            if out.type != "double" or not out.nullable:
                self.fail(ref, "text may not be a number, so use double?")
            self.store(out, self.to.to_double(self.read(ref)), "double", maybe_null=True)
        elif a == "FromJson":
            out = self.target(args[0], ref.line)
            self.json |= dict.fromkeys(json_models(out.type, self.models, ref.line))
            self.store(out, self.to.from_json(self.read(ref), out.type, self.models), out.type)
        elif a == "DivMod":
            outs = [self.target(node, ref.line) for node in args[1:]]
            if outs[0].path == outs[1].path:
                self.fail(ref, "DivMod needs two different variables for its answers")
            code, by = self.read(ref), self.number(args[0], this)
            answers = [self.fresh("_quotient"), self.fresh("_rest")]     # an answer may replace an input
            for answer, found in zip(answers, (self.to.quotient(code, by), self.to.math("%", code, by, "int"))):
                self.emit(self.to.local(answer, found))
            for out, answer in zip(outs, answers):
                self.store(out, answer, "int")
        elif a in ANSWERS:
            code, kind = self.answer(ref, args[:-1], this)
            self.store(self.target(args[-1], ref.line), code, kind)
        elif a == "Remove":
            self.emit(self.to.map_remove(self.read(ref), self.typed(args[0], "string", this)))
        elif a == "Add":
            added = self.typed(args[0], element(ref.type), this)
            if ref.lazy:
                self.initialize(ref)
            name = self.place(ref) or self.declare(ref)
            self.emit(self.to.append(name, added))

    def bounds(self, ref: Ref, span: list[Node] | None, this: Any) -> str:
        """The first, last and step of a loop over a list; -1 is the last item."""
        if not span:
            return "(0, -1, 1)"
        return f"({', '.join('-1' if n == ('end',) else self.number(n, this) for n in span)})"

    def mapped(self, node: Node, this: Any) -> None:
        """Each(function or lambda, where the answers go)."""
        _, ref, item, value, out, span, line = node
        items = self.read(ref)
        self.temp += 1
        i, results = f"i{self.temp}", f"results{self.temp}"
        printed = out is not None and out[0] == "print"
        target = ref if out is None else out[1]
        if not printed and span is None:        # one expression makes the whole list
            name = self.fresh("item" if item.key[0] == "_" else item.key)
            self.scopes.append({item.key: name})
            inside = Item.of(name, item.type)
            answer, given = self.expr(value, inside)
            many = out is not None and is_list(given)
            if not many or given != target.type:
                answer = self.typed(value, target.type if many else element(target.type), inside)
            self.scopes.pop()
            if name == "item":
                self.used.discard(name)     # it only lives inside this expression
            return self.store(target, self.to.each_(items, name, answer, many), target.type)
        bounds = self.bounds(ref, span, this)
        if not printed:
            self.emit(self.to.local(results, self.to.copy(items, ref.type) if out is None else self.to.list_of([], target.type)))
        self.open(self.to.loop(i, items, bounds))
        name = self.fresh(item.key)
        self.scopes.append({item.key: name})
        self.emit(self.to.local(name, self.copied(f"{items}[{i}]", item.type)))
        inside = Item.of(name, item.type)
        if printed:
            self.show(("print", value, line, out[1]), inside)
        elif out is not None and is_list(self.expr(value, inside)[1]):
            self.emit(self.to.extend(results, self.typed(value, target.type, inside)))
        else:
            answer = self.typed(value, element(target.type), inside)
            self.emit(self.to.assign(f"{results}[{i}]", answer) if out is None else self.to.append(results, answer))
        self.scopes.pop()
        self.close()
        if not printed:
            self.store(target, results, target.type)


def compile_source(source: str, target: str, folder: str | pathlib.Path = ".", *, library: bool = False,
                   space: str = "") -> str:
    parser = Parser(tokenize(source), folder)
    program = parser.program()
    return compile_program(parser, program, target, library=library, space=space)


def compile_program(parser: Parser, program: Block, target: str, *, library: bool = False, space: str = "",
                    beside: Callable[[], str] | None = None, trace: str = "",
                    outside: Collection[str] = (), shared: str = "") -> str:
    """Emit a parsed program, including any imported definitions. beside gives code that uses the same helpers.
    outside names the definitions that another Python module has, and shared the module with the helpers."""
    if library and (program or parser.globals):
        raise LangError("a library needs definitions only, without executable statements")
    to = TARGETS[target]
    if target != "python" and (parser.libs or parser.handlers
                               or any(t[1].startswith("py") and t[1][2:3].isupper()
                                      for t in parser.t)):
        raise LangError("Python libraries and py variables need 'target python;' only")
    dotnet_names = [f"using {space};" for space in getattr(parser, "spaces", [])] + \
        [f"using {name} = {code};" for name, code in getattr(parser, "picked_types", {}).items()]
    if target != "python" and any(isinstance(m, Fields) and m.sql for m in parser.models.values()):
        raise LangError("a database needs 'target python;' only, for now")
    if target != "csharp" and dotnet_names:
        raise LangError("the names of .NET need 'target csharp;' only")
    for name, definition in parser.models.items():
        if isinstance(definition, Fields):
            method_names = [word.split(".")[1] for word in parser.functions if word.startswith(name + ".")]
            definition.names = to.property_names(name, definition, method_names)
            definition.whole = library and to is python_target
    # Globals used by the main program; functions never see them.
    compiler = Compiler(parser.globals, to, parser.functions, parser.models)
    compiler.trace = trace
    compiler.block(program)
    functions = []
    bodies: dict[str, list[list[str]]] = {}         # the functions that go inside a Python class
    for word, (_, body) in parser.functions.items():
        if body is not None and word not in outside:
            inner = Compiler([], to, parser.functions, parser.models)
            inner.library, inner.trace, inner.private = library, trace, parser.private
            lines = inner.function(word)
            if library and to is python_target and "." in word:
                bodies.setdefault(word.split(".")[0], []).append(lines)
            else:
                functions.append(lines)
            compiler.json |= inner.json
            compiler.json_out |= inner.json_out
    audit(parser.functions, program)        # last, so type errors are reported first
    types = []
    for name, definition in sorted(parser.models.items(), key=lambda item: target == "python" and not isinstance(item[1], EnumDef)):     # a field may start with one
        if name in outside:
            continue
        if isinstance(definition, EnumDef):
            types.append(to.enum_type(name, definition.members, library))
        elif isinstance(definition, Interface):
            types.append(to.interface(name, definition.methods, library))
        else:
            api = parser.models.get(definition.implements)
            methods = {word.split(".")[1]: params for word, (params, body) in parser.functions.items()
                       if word.startswith(name + ".") and word not in parser.private}
            types.append(to.model(name, definition, api, library, methods, bodies.get(name, [])) if to is python_target else
                         to.model(name, definition, api, library, methods))
    types += [to.json_reader(name, parser.models[name], parser.models) for name in compiler.json if not parser.models[name].whole]
    types += [to.json_writer(name, parser.models[name], parser.models) for name in compiler.json_out if not parser.models[name].whole]
    if target == "python":
        return to.wrap(compiler.lines, functions, types, parser.libs, library, shared)
    return to.wrap(compiler.lines, functions, types, library, space, beside() if beside else "", dotnet_names)


def sql_files(parser: Parser, source: str, imported: bool = True) -> dict[str, str]:
    """The .sql files that go beside the Python of a program: their name, and what they hold."""
    return {f"{name}.sql": f"{SQL_NOTE} {parser.origin[name][0] + '.nl' if name in parser.origin else source}. "
                           f"Edit that instead.\n\n{definition.sql.text}"
            for name, definition in parser.models.items()
            if isinstance(definition, Fields) and definition.sql and (imported or name not in parser.origin)}


def is_window(source: str) -> bool:
    tokens = tokenize(source)
    return any(a[1] == "using" and b[:2] == ("word", "winui") for a, b in zip(tokens, tokens[1:]))


def check_source(source: str, path: pathlib.Path, target: str | None = None) -> None:
    """Raise the first problem in a program, without writing anything. Its imports are next to path."""
    if is_window(source):
        from winui import render
        if target == "python":
            raise LangError("WinUI windows require the C# target")
        render(path, source)
    elif target:
        compile_source(source, target, path.parent)
    else:
        parser = Parser(tokenize(source), path.parent)
        parser.program()
        for each in parser.targets or ["python"]:
            compile_source(source, each, path.parent)


def report_examples(path: pathlib.Path) -> int:
    """Print every example of one file. Imported files check their own when loaded."""
    parser = Parser(tokenize(path.read_text(encoding="utf-8"), path), path.parent)
    parser.check_examples = False
    parser.program()
    failed = 0
    for example in parser.examples:
        problem = run_example(parser.functions, example)
        failed += problem is not None
        wanted = "fails" if example.fails else f"= {shown(example.expected)}"
        print(f"FAIL line {example.line}: {example} {problem}" if problem else f"ok   {example} {wanted}")
    print(f"{len(parser.examples)} examples, {failed} failed")
    return failed


def main(path: pathlib.Path) -> None:
    source = path.read_text(encoding="utf-8")
    parser = Parser(tokenize(source), path.parent)
    parser.program()
    if not parser.targets:
        raise LangError("add a first line such as: target csharp;")
    # Compile every target before writing, so an error leaves no half result.
    outputs = [(path.with_name("Program.cs") if t == "csharp"
                else path.with_name(path.stem + "_out.py"),
                compile_source(source, t, path.parent)) for t in parser.targets]
    if "python" in parser.targets:
        for name, sql in sql_files(parser, path.name).items():
            out = path.with_name(name)
            if out.exists() and not out.read_text(encoding="utf-8").startswith(SQL_NOTE):
                raise LangError(f"{name} is already there and is not from a build; rename your database or that file")
            outputs.append((out, sql))
    for out, code in outputs:
        out.write_text(code, encoding="utf-8")
        print("wrote", out)


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--check"]:
            cli = argparse.ArgumentParser(description="Check NL without creating output files.")
            cli.add_argument("--check", type=pathlib.Path, required=True, metavar="SOURCE")
            cli.add_argument("--target", choices=TARGETS)
            cli.add_argument("--json", action="store_true")
            cli.add_argument("--stdin", action="store_true", help="read the program from stdin, as if it were SOURCE")
            options = cli.parse_args()
            path = options.check
            source = sys.stdin.buffer.read().decode("utf-8").replace("\r\n", "\n") if options.stdin else \
                path.read_text(encoding="utf-8")
            check_source(source, path, options.target)
            print(json.dumps({"ok": True, "diagnostics": []}) if "--json" in sys.argv else "ok")
        elif len(sys.argv) == 3 and sys.argv[1] == "--examples":
            sys.exit(1 if report_examples(pathlib.Path(sys.argv[2])) else 0)
        elif sys.argv[1:2] == ["--library"] and (len(sys.argv) == 4 or sys.argv[4:5] == ["--namespace"] and len(sys.argv) == 6):
            path, output = map(pathlib.Path, sys.argv[2:4])
            space = sys.argv[5] if len(sys.argv) == 6 else ""
            if space and not re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)*", space):
                raise LangError(f"'{space}' is not a C# namespace")
            if output.suffix != ".cs":
                raise LangError("choose a .cs file for the library output")
            code = compile_source(path.read_text(encoding="utf-8"), "csharp", path.parent, library=True, space=space)
            output.write_text(code, encoding="utf-8")
            print("wrote", output)
        elif len(sys.argv) == 2:
            main(pathlib.Path(sys.argv[1]))
        else:
            sys.exit(__doc__ + "\npython compiler.py --library definitions.nl Logic.g.cs [--namespace Shop.Logic]")
    except (LangError, OSError) as e:
        if "--json" in sys.argv and sys.argv[1] == "--check":
            error = e if isinstance(e, LangError) else LangError(str(e), code="NL001")
            print(json.dumps({"ok": False, "diagnostics": [error.diagnostic(path)]}))
            sys.exit(1)
        sys.exit(f"error: {e}")
