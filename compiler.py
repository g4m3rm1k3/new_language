#!/usr/bin/env python3
"""Check a .nl program and write it in the languages on its `target` line.
Usage: python compiler.py program.nl

C# goes to Program.cs, Python goes to <name>_out.py.
Run a file's examples with: python compiler.py --examples program.nl
"""
import argparse
import json
import pathlib
import sys

import csharp
import python_target
from namelang import NUMBER_IN_TEXT, Calculation, EnumDef, Fields, Interface, LangError, Parser, audit, bind_arguments, shown, tokenize

TARGETS = {"csharp": csharp, "python": python_target}


class Compiler:
    def __init__(self, global_refs, to, functions, models):
        self.to, self.functions, self.models = to, functions, models
        self.lines, self.depth, self.temp = [], to.depth, 0
        self.scopes = [{}]          # NL key -> generated name
        self.used = set()
        self.checked_keys = []      # nullables proven by HasValue
        self.handlers = {}
        self.global_keys = {r.key for r in global_refs}
        self.in_handler = False
        for r in global_refs:
            if r.key not in self.scopes[0]:
                self.declare(r)

    def emit(self, text):
        self.lines.append("    " * self.depth + text)

    def open(self, header):
        for line in self.to.open(header):
            self.emit(line)
        self.depth += 1

    def close(self):
        for line in self.to.pass_line:
            self.emit(line)
        self.depth -= 1
        for line in self.to.close:
            self.emit(line)

    def fail(self, ref, message):
        raise LangError(f"line {ref.line}: {message}", token=ref.line)

    def fresh(self, base):
        name, n = base, 1
        while name in self.used:
            n += 1
            name = f"{base}_{n}"
        self.used.add(name)
        return name

    def find(self, key):
        for scope in reversed(self.scopes):
            if key in scope:
                return scope[key]
        return None

    def declare(self, ref):
        name = self.fresh(ref.key.replace("?", "OrNull"))
        self.scopes[-1][ref.key] = name
        definition = self.models.get(ref.base_type)
        if isinstance(definition, Interface):
            self.fail(ref, "interfaces are input parameters only")
        if isinstance(definition, EnumDef) and not ref.lazy:
            self.emit(self.to.local(name, self.to.enum_value(ref.type, definition.members[0])))
        else:
            self.emit(self.to.declare(name, ref.base_type, ref.base_nullable or ref.lazy))
        if ref.base_type == "listInt":
            self.emit(self.to.declare_range(name))
        return name

    def place(self, ref):
        """The variable or field a ref points at, or None if not declared."""
        if ref.lazy_field and ref.key not in self.checked_keys:
            self.fail(ref, f"check HasValue before accessing {ref.path}")
        name = self.find(ref.key)
        if name is not None and ref.field:
            return self.to.field(name, ref.field)
        return name

    def read(self, ref):
        """Read a variable that must exist and be non-null."""
        name = self.place(ref)
        if name is None:
            self.fail(ref, f"{ref.key} does not exist here")
        if ref.lazy:
            if ref.key not in self.checked_keys:
                self.fail(ref, f"{ref.path} may be uninitialized; check HasValue or use Or")
            return self.to.value(name, "int") if ref.type == "int" else name
        if not ref.nullable:
            return name
        if ref.path not in self.checked_keys:
            self.fail(ref, f"{ref.path} may be null; check HasValue or use Or")
        return self.to.value(name, ref.type)

    def store(self, ref, code, kind, maybe_null=False):
        if kind != ref.type or (maybe_null and not ref.nullable):
            self.fail(ref, f"{ref.key} cannot hold a {kind}{'?' if maybe_null else ''}")
        name = self.place(ref)
        if name is None:
            if ref.field:
                self.fail(ref, f"{ref.key} does not exist here")
            name = self.declare(ref)
        if ref.type == "listInt" or isinstance(self.models.get(ref.type), Fields):
            code = self.to.copy(code, ref.type)
        if maybe_null:
            self.forget(ref.path)
        elif ref.type in self.models and not ref.field:
            self.forget(ref.key)
        self.emit(self.to.assign(name, code))
        if ref.lazy and ref.key not in self.checked_keys:
            self.checked_keys.append(ref.key)

    def target(self, node, line):
        if node[0] != "ref" or node[1].action:
            raise LangError(f"line {line}: expected a variable to put the answer in")
        return node[1]

    def expr(self, node, this=None):
        """Return (target expression, NL type)."""
        kind = node[0]
        if kind == "enum":
            value = node[1]
            return self.to.enum_value(value.type, value.name), value.type
        if kind == "lit":
            if isinstance(node[1], str):
                return self.to.string(node[1]), "string"
            return str(node[1]), "int"
        if kind == "ref":
            if node[1].action:
                raise LangError(f"line {node[1].line}: an action cannot be used as a value")
            return self.read(node[1]), node[1].type
        if kind == "this":
            if this is None:
                raise LangError("'this' only works inside For")
            return this, "int"
        if kind == "ext":
            return self.external(node, this), "py"
        if kind == "handlerref":
            return self.handlers[node[1]], "py"
        if kind == "math":
            _, op, a, b = node
            (a, ta), (b, tb) = self.expr(a, this), self.expr(b, this)
            if op == "join" and (tb in ("int", "string") or isinstance(self.models.get(tb), EnumDef)):
                return self.to.math("+", a, b if tb == "string" else self.to.text(b), "string"), "string"
            if op == "+" and {ta, tb} == {"int", "string"}:
                raise LangError(NUMBER_IN_TEXT)
            if op == "join":
                raise LangError(f"cannot add a {tb} to text")
            if ta != tb or ta not in ("int", "string") or (ta == "string" and op != "+"):
                raise LangError(f"cannot use {op} on {ta} and {tb}")
            return self.to.math(op, a, b, ta), ta
        raise LangError(f"'{kind}' cannot be used as a value")

    def number(self, node, this=None):
        code, kind = self.expr(node, this)
        if kind != "int":
            raise LangError(f"expected an int, got a {kind}")
        return code

    def external(self, node, this):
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

    def copied(self, code, kind):
        return self.to.copy(code, kind) if kind == "listInt" else code

    def py_set(self, s, this):
        _, name, node, line = s
        code, _ = self.expr(node, this)
        found = self.find(name)
        if found is None:
            if len(self.scopes) != (2 if self.in_handler else 1):
                raise LangError(f"line {line}: create {name} outside of blocks first")
            found = self.scopes[-1][name] = self.fresh(name)
        self.emit(self.to.assign(found, code))

    def handler(self, s):
        _, name, body = s
        if len(self.scopes) != 1 or self.in_handler:
            raise LangError(f"'{name}' must be at the top level of the program")
        fn = self.handlers[name] = self.fresh(name)
        visible = {k: v for k, v in self.scopes[0].items()
                   if k in self.global_keys or k.startswith("py")}
        saved = self.scopes, self.checked_keys
        self.scopes, self.checked_keys, self.in_handler = [visible, {}], [], True
        shared = [n for k, v in visible.items()
                  for n in ([v, f"{v}_range"] if k.startswith("listInt") else [v])]
        self.open(self.to.handler(fn))
        if shared:
            self.emit(self.to.shared(shared))
        self.block(body)
        self.close()
        (self.scopes, self.checked_keys), self.in_handler = saved, False

    def block(self, statements, this=None):
        for s in statements:
            if s[0] == "return":
                result, bounds = self.return_context
                self.store(result, *self.expr(s[1], this))
                self.validate(result, bounds)
                self.emit(self.to.give_back(self.find(result.key)))
            elif s[0] == "lazy":
                self.declare(s[1])
            elif s[0] == "setthis":
                if this is None:
                    raise LangError("'this' only works inside For")
                self.emit(self.to.assign(this, self.number(s[1], this)))
            elif s[0] == "stmt":
                self.statement(s, this)
            elif s[0] == "if":
                self.conditional(s, this)
            elif s[0] == "count":
                self.count(s, this)
            elif s[0] == "change":
                self.change(s, this)
            elif s[0] == "handler":
                self.handler(s)
            elif s[0] == "pycall":
                self.emit(self.external(s[1], this))
            elif s[0] == "pyset":
                self.py_set(s, this)
            else:
                raise LangError("this line does nothing")

    def statement(self, s, this):
        _, ref, args, value, limit, body = s
        if ref.action:
            if body is not None and ref.action == "Each":
                return self.each(ref, args, limit, body, this)
            if body is not None:
                return self.branch(ref, args, limit, body, this)
            return self.call(ref, args, this)
        if value is not None:
            code, kind = self.expr(value, this)
            if kind == "py" and ref.type in ("int", "string"):
                code, kind = self.to.from_library(code, ref.type), ref.type
            return self.store(ref, code, kind)
        if args is not None:
            values = [self.expr(a, this) for a in args]
            if ref.fields is not None and not ref.field:
                return self.store(ref, self.create(ref, values), ref.type)
            if any(kind != "int" for _, kind in values):
                self.fail(ref, f"{ref.key} only holds ints")
            return self.store(ref, self.to.list_of([c for c, _ in values]), "listInt")
        if ref.lazy:
            self.initialize(ref)
        elif self.find(ref.key) is None:
            self.declare(ref)

    def change(self, node, this):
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

    def initialize(self, ref):
        name = self.place(ref)
        self.emit(self.to.initialize(name, ref.type))
        if ref.key not in self.checked_keys:
            self.checked_keys.append(ref.key)

    def create(self, ref, values):
        keys = list(ref.fields)
        required = max((i + 1 for i, k in enumerate(keys) if not ref.fields[k][1]), default=0)
        if not required <= len(values) <= len(keys):
            self.fail(ref, f"{ref.type} takes {', '.join(keys)}")
        for key, (_, kind) in zip(keys, values):
            if kind != ("int" if key.startswith("int") else "string"):
                self.fail(ref, f"{key} cannot hold a {kind}")
        return self.to.create(ref.type, list(zip(keys, (code for code, _ in values))))

    def condition(self, ref, args, this):
        """Return (test code, nullable paths the test proves)."""
        if isinstance(ref, Calculation):
            (left, kind), (right, other) = (self.expr(a, this) for a in args)
            if kind != other:
                self.fail(ref, f"cannot compare {kind} with {other}")
            if ref.action == "Equals":
                return self.to.equals(left, right, kind), []
            if kind != "int":
                self.fail(ref, f"{ref.action} only works on int")
            return f"{left} {'>' if ref.action == 'Over' else '<'} {right}", []
        if ref.action == "HasValue":
            name = self.place(ref)
            if name is None or not (ref.nullable or ref.lazy):
                self.fail(ref, "HasValue needs an existing nullable variable")
            return self.to.has_value(name), [ref.key if ref.lazy else ref.path]
        if len(args) != 1:
            self.fail(ref, f"{ref.action} takes one value")
        left, (right, kind) = self.read(ref), self.expr(args[0], this)
        if kind != ref.type:
            self.fail(ref, f"cannot compare {ref.type} with {kind}")
        if ref.action == "Equals":
            return self.to.equals(left, right, kind), []
        if ref.type != "int":
            self.fail(ref, f"{ref.action} only works on int")
        return f"{left} {'>' if ref.action == 'Over' else '<'} {right}", []

    def forget(self, path):
        """A path (or a whole model) may be null again: it needs a new check."""
        self.checked_keys = [k for k in self.checked_keys
                             if k != path and not k.startswith(path + ".")]

    def spoiled(self, node):
        """Every path that running this code could make null."""
        found = set()
        if isinstance(node, list):
            for item in node:
                found |= self.spoiled(item)
        elif isinstance(node, tuple):
            if node[0] in ("stmt", "call"):
                ref, args = node[1], node[2] or []
                if ref.fields is not None and not ref.field and not ref.action:
                    found.add(ref.key)
                if ref.action and args and args[-1][0] == "ref":
                    out = args[-1][1]
                    if ref.action == "Int" or out.fields is not None and not out.field:
                        found.add(out.path)
            for item in node[1:]:
                if isinstance(item, (list, tuple)):
                    found |= self.spoiled(item)
        return found

    def scoped(self, statements, this, proven=()):
        """Compile a block; what it proves ends with it, what it spoils does not."""
        saved = list(self.checked_keys)
        self.checked_keys = saved + list(proven)
        self.scopes.append({})
        self.block(statements, this)
        self.scopes.pop()
        self.checked_keys = saved
        for path in self.spoiled(statements):
            self.forget(path)

    def conditional(self, node, this):
        _, branches, otherwise = node
        before = list(self.checked_keys)
        for number, (ref, args, body) in enumerate(branches):
            test, proven = self.condition(ref, args, this)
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

    def branch(self, ref, args, limit, body, this):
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

    def each(self, ref, args, limit, body, this):
        if ref.type != "listInt" or limit is not None or len(args) != 1 or args[0][0] != "ref":
            self.fail(ref, "use listIntNameEach(intItem) { ... }")
        item = args[0][1]
        if item.type != "int" or item.nullable or item.action:
            self.fail(ref, "the item must be a plain int")
        items = self.read(ref)
        for path in self.spoiled(body):
            self.forget(path)
        self.temp += 1
        i = f"i{self.temp}"
        self.open(self.to.loop(i, items))
        self.item_block(item, f"{items}[{i}]", body)

    def count(self, node, this):
        """loop(first, last) { }"""
        _, item, first, last, body = node
        first, last = self.number(first, this), self.number(last, this)
        for path in self.spoiled(body):
            self.forget(path)
        self.temp += 1
        self.open(self.to.count(self.temp, first, last))
        self.item_block(item, self.to.count_item(self.temp), body)

    def item_block(self, item, code, body):
        """The inside of an opened loop, with a fresh local for its item."""
        self.scopes.append({})
        name = self.fresh(item.key)
        self.scopes[-1][item.key] = name
        self.emit(self.to.local(name, code))
        self.scoped(body, name)
        self.scopes.pop()
        self.close()

    def user_call(self, ref, args, this):
        params, body = self.functions[ref.action]
        *inputs, result = params
        nodes, destination = bind_arguments(ref, params, args)
        codes = []
        for p, node in zip(inputs, nodes):
            if node is None:
                codes.append(self.to.null)
                continue
            if p.argument_default is not None and node[0] == "ref" and node[1].nullable:
                arg = node[1]
                name = self.place(arg)
                if name is None or arg.action:
                    self.fail(arg, f"expected an existing nullable value for {p.key}")
                code, kind = name, arg.type
            else:
                code, kind = self.expr(node, this)
            if isinstance(p.fields, Interface) and kind in p.fields.implementations:
                codes.append(self.to.copy(code, kind))
                continue
            if kind != p.type:
                self.fail(ref, f"{p.key} needs a {p.type}, got a {kind}")
            mutable = kind == "listInt" or isinstance(self.models.get(kind), Fields)
            codes.append(self.to.copy(code, kind) if mutable else code)
        if body is None:
            callee = f"{codes.pop(0)}.{ref.action.split('.')[1]}"
        else:
            callee = "fn_" + ref.action.replace(".", "_")
        self.store(self.target(destination, ref.line), f"{callee}({', '.join(codes)})", result.type)

    def validate(self, param, bounds):
        inverse = {">": "<=", "<": ">=", "==": "!=", "!=": "==", ">=": "<", "<=": ">"}
        name = self.find(param.key)
        failures = []
        for check in param.checks:
            bound = bounds.get(check.bound, check.bound)
            failures.append((f"{name} {inverse[check.op]} {bound}", check.message(param)))
        if failures and param.invalid_default is not None:
            self.open(self.to.if_(self.to.any_failed([test for test, _ in failures])))
            self.emit(self.to.assign(name, str(param.invalid_default)))
            self.close()
            return  # A fallback can be a sentinel outside the accepted range.
        for test, message in failures:
            self.open(self.to.if_(test))
            self.emit(self.to.contract_error(message))
            self.close()

    def function(self, word):
        """Compile one function; it starts with only its parameters in scope."""
        params, body = self.functions[word]
        *inputs, result = params
        signature = []
        for p in inputs:
            self.scopes[0][p.key] = self.fresh(p.key)
            if isinstance(p.fields, EnumDef) and self.to is csharp:
                self.emit(csharp.check_enum(p.key, p.type))
            optional = p.argument_default is not None
            raw = f"_given_{p.key}" if optional else p.key
            signature.append((raw, p.type, optional))
            if optional:
                fallback, _ = self.expr(("lit", p.argument_default))
                self.emit(self.to.local(p.key, self.to.or_(raw, fallback)))
            if p.type == "listInt":
                self.emit(self.to.declare_range(p.key))
        bounds = {p.key: self.find(p.key) for p in inputs}
        for p, (raw, _, optional) in zip(inputs, signature):
            if optional and p.checks:
                self.open(self.to.if_(self.to.has_value(raw)))
            self.validate(p, bounds)
            if optional and p.checks:
                self.close()
        # Result requirements refer to the accepted inputs, even if the body reassigns them.
        for key in dict.fromkeys(c.bound for c in result.checks if isinstance(c.bound, str)):
            bounds[key] = self.fresh(f"original_{key}")
            self.emit(self.to.local(bounds[key], self.find(key)))
        out = self.declare(result)
        self.return_context = result, bounds
        self.block(body, inputs[0].key if inputs[0].type == "int" else None)
        if not body or body[-1][0] != "return":
            self.validate(result, bounds)
            self.emit(self.to.give_back(out))
        return self.to.function(f"fn_{word.replace('.', '_')}", signature, result.type, self.lines)

    def call(self, ref, args, this):
        a = ref.action
        if a in self.functions:
            return self.user_call(ref, args, this)
        allowed = {"Read": ["string"], "Int": ["string"], "Length": ["string", "listInt"],
                   "Add": ["listInt"], "Sum": ["listInt"], "Max": ["listInt"],
                   "For": ["listInt"], "ForUpdate": ["listInt"]}
        counts = {"Read": [0, 1], "Print": [0], "Int": [1], "Length": [1], "Add": [1],
                  "Sum": [1], "Max": [1], "Or": [2],
                  "For": [1, 2, 3], "ForUpdate": [1]}
        if a in allowed and ref.type not in allowed[a]:
            self.fail(ref, f"{a} does not work on {ref.type}")
        if a not in counts:
            self.fail(ref, f"{a} needs a block")
        if len(args) not in counts[a]:
            self.fail(ref, f"wrong number of values for {a}")

        if a == "Read":
            if args:        # the message to show before waiting
                message, kind = self.expr(args[0], this)
                if kind != "string":
                    self.fail(ref, "the message for Read must be a string")
                self.emit(self.to.prompt(message))
            self.store(ref, self.to.read_line, "string")
        elif a == "Print":
            code = self.read(ref)
            self.emit(self.to.show(code, ref.type))
        elif a == "Int":
            out = self.target(args[0], ref.line)
            if out.type != "int" or not out.nullable:
                self.fail(ref, "text may not be a number, so use int?")
            self.store(out, self.to.to_int(self.read(ref)), "int", maybe_null=True)
        elif a == "Or":
            name = self.place(ref)
            if name is None or not (ref.nullable or ref.lazy):
                self.fail(ref, "Or needs an existing nullable variable")
            fallback, kind = self.expr(args[0], this)
            if kind != ref.type:
                self.fail(ref, f"the fallback must be a {ref.type}")
            self.store(self.target(args[1], ref.line), self.to.or_(name, fallback), ref.type)
        elif a == "Length":
            code = self.read(ref)
            size = self.to.length(code, ref.type)
            self.store(self.target(args[0], ref.line), size, "int")
        elif a == "Add":
            amount = self.number(args[0], this)
            if ref.lazy:
                self.initialize(ref)
            name = self.place(ref) or self.declare(ref)
            self.emit(self.to.append(name, amount))
        elif a in ("Sum", "Max"):
            self.store(self.target(args[0], ref.line), self.to.total(a, self.read(ref)), "int")
        else:
            self.loop(ref, args)

    def loop(self, ref, args):
        items = self.read(ref)
        if ref.action == "For" and len(args) == 3:
            bounds = ["-1" if n == ("end",) else self.number(n) for n in args]
            if bounds[2] == "0":
                self.fail(ref, "step must not be 0")
            self.emit(self.to.assign(f"{items}_range", f"({', '.join(bounds)})"))
            return

        body, out = args[0], None
        for path in self.spoiled([body]):
            self.forget(path)
        if len(args) == 2:
            out = self.target(args[1], ref.line)
            if body[0] != "lambda" or out.type != "listInt":
                self.fail(ref, "use For(lambda, listIntResult)")
        elif body[0] == "lambda" and ref.action != "ForUpdate":
            self.fail(ref, "name a result list, or use ForUpdate")

        # A value first created inside the loop must outlive the loop.
        if body[0] == "change" and not body[1].lazy and not body[1].field \
                and self.find(body[1].key) is None:
            self.declare(body[1])
        if body[0] == "call" and body[1].action == "Add" and body[1].type == "listInt":
            if self.find(body[1].key) is None:
                self.declare(body[1])

        self.temp += 1
        i, cur, results = f"i{self.temp}", f"item{self.temp}", f"results{self.temp}"
        if out:
            self.emit(self.to.local(results, self.to.list_of([])))
        self.open(self.to.loop(i, items))
        self.scopes.append({})
        self.emit(self.to.local(cur, f"{items}[{i}]"))
        if body[0] == "lambda":
            _, param, expr = body
            if param.type != "int" or param.nullable or param.action:
                self.fail(ref, "the lambda's input must be a plain int")
            name = self.fresh(param.key)
            self.scopes[-1][param.key] = name
            self.emit(self.to.local(name, cur))
            result = self.number(expr)
            self.emit(self.to.append(results, result) if out else self.to.assign(cur, result))
        elif body[0] == "thisprint":
            self.emit(self.to.show(cur, "int"))
        elif body[0] == "setthis":
            self.emit(self.to.assign(cur, self.number(body[1], cur)))
        elif body[0] == "call":
            self.call(body[1], body[2], cur)
        elif body[0] == "change":
            self.change(body, cur)
        elif body[0] == "ref" and body[1].action == "Print":
            self.emit(self.to.show(cur, "int"))
        else:
            self.fail(ref, "For does not know what to do with that")
        self.emit(self.to.assign(f"{items}[{i}]", cur))
        self.scopes.pop()
        self.close()
        if out:
            self.store(out, results, "listInt")


def compile_source(source, target, folder=".", *, library=False):
    parser = Parser(tokenize(source), folder)
    program = parser.program()
    return compile_program(parser, program, target, library=library)


def compile_program(parser, program, target, *, library=False):
    """Emit a parsed program, including any imported definitions."""
    if library and (target != "csharp" or program or parser.globals):
        raise LangError("a C# library needs definitions only, without executable statements")
    to = TARGETS[target]
    if target != "python" and (parser.libs or parser.handlers
                               or any(t[1].startswith("py") and t[1][2:3].isupper()
                                      for t in parser.t)):
        raise LangError("Python libraries and py variables need 'target python;' only")
    # Globals used by the main program; functions never see them.
    compiler = Compiler(parser.globals, to, parser.functions, parser.models)
    compiler.block(program)
    functions = [Compiler([], to, parser.functions, parser.models).function(w)
                 for w, (_, body) in parser.functions.items() if body is not None]
    audit(parser.functions, program)        # last, so type errors are reported first
    types = []
    for name, definition in parser.models.items():
        if isinstance(definition, EnumDef):
            types.append(to.enum_type(name, definition.members))
        elif isinstance(definition, Interface):
            types.append(to.interface(name, definition.methods))
        else:
            api = parser.models.get(definition.implements)
            types.append(to.model(name, definition, api, library))
    if target == "python":
        return to.wrap(compiler.lines, functions, types, parser.libs)
    return to.wrap(compiler.lines, functions, types, library)


def is_window(source):
    tokens = tokenize(source)
    return any(a[1] == "using" and b[:2] == ("word", "winui") for a, b in zip(tokens, tokens[1:]))


def report_examples(path):
    """Print every example of one file. Imported files check their own when loaded."""
    parser = Parser(tokenize(path.read_text(encoding="utf-8"), path), path.parent)
    parser.check_examples = False
    parser.program()
    failed = 0
    for example in parser.examples:
        problem = parser.run_example(example)
        failed += problem is not None
        wanted = "fails" if example.expected is None else f"= {shown(example.expected)}"
        print(f"FAIL line {example.line}: {example} {problem}" if problem else f"ok   {example} {wanted}")
    print(f"{len(parser.examples)} examples, {failed} failed")
    return failed


def main(path):
    source = path.read_text(encoding="utf-8")
    parser = Parser(tokenize(source), path.parent)
    parser.program()
    if not parser.targets:
        raise LangError("add a first line such as: target csharp;")
    # Compile every target before writing, so an error leaves no half result.
    outputs = [(path.with_name("Program.cs") if t == "csharp"
                else path.with_name(path.stem + "_out.py"),
                compile_source(source, t, path.parent)) for t in parser.targets]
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
            options = cli.parse_args()
            path = options.check
            source = path.read_text(encoding="utf-8")
            if is_window(source):
                from winui import render
                if options.target == "python":
                    raise LangError("WinUI windows require the C# target")
                render(path)
            elif options.target:
                compile_source(source, options.target, path.parent)
            else:
                parser = Parser(tokenize(source), path.parent)
                parser.program()
                for target in parser.targets or ["python"]:
                    compile_source(source, target, path.parent)
            print(json.dumps({"ok": True, "diagnostics": []}) if "--json" in sys.argv else "ok")
        elif len(sys.argv) == 3 and sys.argv[1] == "--examples":
            sys.exit(1 if report_examples(pathlib.Path(sys.argv[2])) else 0)
        elif len(sys.argv) == 4 and sys.argv[1] == "--library":
            path, output = map(pathlib.Path, sys.argv[2:])
            if output.suffix != ".cs":
                raise LangError("choose a .cs file for the library output")
            code = compile_source(path.read_text(encoding="utf-8"), "csharp", path.parent, library=True)
            output.write_text(code, encoding="utf-8")
            print("wrote", output)
        elif len(sys.argv) == 2:
            main(pathlib.Path(sys.argv[1]))
        else:
            sys.exit(__doc__ + "\npython compiler.py --library definitions.nl Logic.g.cs")
    except (LangError, OSError) as e:
        if "--json" in sys.argv and sys.argv[1] == "--check":
            error = e if isinstance(e, LangError) else LangError(str(e), code="NL001")
            print(json.dumps({"ok": False, "diagnostics": [error.diagnostic(path)]}))
            sys.exit(1)
        sys.exit(f"error: {e}")
