#!/usr/bin/env python3
"""A tiny interpreter where the name does the work.
Usage: python namelang.py program.nl
"""
import copy
import difflib
import importlib
import importlib.util
import operator
import pathlib
import re
import sys
from dataclasses import dataclass

# Order is irrelevant. Reject competing suffixes instead of guessing.
ACTIONS = ["ForUpdate", "HasValue", "Equals", "Length", "Print", "Under",
           "Read", "Over", "Each", "For", "Int", "Add", "Sum", "Max", "Or"]
BLOCK_ACTIONS = ("Equals", "HasValue", "Over", "Under", "Each")
BUILTIN_TYPES = ("listInt", "string", "int")
NUMBER_IN_TEXT = 'to put a number in text, write it as a step: stringName("Total: ", +intTotal);'
STEPS = ("+", "-", "*", "/", "%")
BY_ZERO = {"/": "cannot divide by 0", "%": "cannot take a remainder by 0"}
# comparison -> how many values it takes
CONDITIONS = {"Equals": 1, "Over": 1, "Under": 1, "HasValue": 0}


def name_pattern(models=()):
    types = "|".join(f"[{t[0].upper()}{t[0]}]{t[1:]}" for t in (*BUILTIN_TYPES, *models))
    return re.compile(rf"^(global(?=[A-Z]))?({types})(\??)([A-Z]\w*)$")
TOKEN = re.compile(r"""
    (?P<skip>[ \t\r]+|//[^\n]*) | (?P<nl>\n) | (?P<num>\d+) |
    (?P<str>"[^"\n]*") | (?P<word>(?:[A-Za-z_]\w*::)?[A-Za-z_]\w*(?:\?[A-Z]\w*)?(?:\.[A-Za-z_]\w*(?:\?[A-Z]\w*)?)*) |
    (?P<sym>=>|<=|>=|==|!=|\?{1,3}|[-+*/%(){},;=:<>]) | (?P<bad>.)""", re.X)


class LangError(Exception):
    def __init__(self, message, *, code="NL100", token=None, file=None):
        super().__init__(message)
        self.code = code
        self.token = token
        self.file = file or getattr(token, "file", None)

    def diagnostic(self, path):
        match = re.search(r"line (\d+):", str(self))
        return {"file": str(self.file or path), "code": self.code, "message": str(self),
                "line": int(self.token) if self.token is not None else int(match[1]) if match else None,
                "column": getattr(self.token, "column", None),
                "length": getattr(self.token, "length", None)}


class SourceLine(int):
    """A one-based line number retaining the original token's location."""
    def __new__(cls, line, column, length, file=None):
        value = super().__new__(cls, line)
        value.column, value.length = column, length
        value.file = file
        return value


@dataclass(frozen=True)
class Calculation:
    """The test in ifIntA(+1, %3)Equals(0): both values are in the arguments."""
    action: str
    line: int


class ContractError(LangError):
    """A requirement rejected a value and there was no fallback."""


@dataclass(frozen=True)
class Example:
    """example price(200, 3) = 600;   or   example pay(100, 500) fails;"""
    name: str
    values: tuple
    expected: object    # None means the contract must reject the call
    line: int

    def __str__(self):
        return f"{self.name}({', '.join(map(shown, self.values))})"


def shown(value):
    if isinstance(value, EnumValue):
        return f"{value.type}.{value.name}"
    return f'"{value}"' if isinstance(value, str) else str(value)


class FunctionReturn(Exception):
    """Unwind nested blocks to the current function's result check."""


COMPARISONS = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
               ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


@dataclass(frozen=True)
class Check:
    op: str
    bound: int | str  # literal or input name

    def message(self, param):
        return f"line {param.line}: contract failed: {param.key} {self.op} {self.bound}"


def tokenize(src, file=None):
    tokens, line, start = [], 1, 0
    for m in TOKEN.finditer(src):
        kind, text = m.lastgroup, m.group()
        if kind == "nl":
            line += 1
            start = m.end()
        elif kind == "bad":
            raise LangError(f"line {line}: unexpected character {text!r}",
                            token=SourceLine(line, m.start() - start + 1, len(text), file))
        elif kind != "skip":
            tokens.append((kind, text, SourceLine(line, m.start() - start + 1, len(text), file)))
    tokens.append(("eof", "", line))
    return tokens


def checked(value):
    """Ints are 32-bit, the same as in the compiled C#."""
    for v in value if isinstance(value, list) else [value]:
        if isinstance(v, int) and not -2**31 <= v < 2**31:
            raise LangError(f"int overflow: {v}")
    return value


@dataclass(frozen=True)
class EnumValue:
    type: str
    name: str

    def __str__(self):
        return self.name


@dataclass
class EnumDef:
    members: tuple


class Interface:
    def __init__(self):
        self.methods = {}
        self.implementations = set()


class Fields(dict):
    implements = None


class Record(dict):
    """A model value: field name -> value."""
    def __init__(self, model, fields):
        super().__init__(fields)
        self.model = model

    def copy(self):
        return Record(self.model, {k: list(v) if isinstance(v, list) else v
                                   for k, v in self.items()})

    def __str__(self):
        parts = ", ".join(f"{NAME_LABEL.sub('', k)}={'null' if v is None else v}"
                          for k, v in self.items())
        return f"{self.model[0].upper()}{self.model[1:]}({parts})"


NAME_LABEL = re.compile(r"^(string|int)\??")


class Ref:
    """A name split into scope, type, variable and action."""
    checks = ()
    invalid_default = None
    argument_default = None
    lazy = False
    lazy_field = False
    loop_item = False
    owner = None

    def __init__(self, word, line, actions=ACTIONS, models=None, functions=()):
        models = models or {}
        word, dot, member = word.partition(".")
        m = name_pattern(models).match(word)
        if not m:
            raise LangError(f"line {line}: '{word}' needs a type and a Capitalized name")
        scope, self.type, q, rest = m.groups()
        # globalIntAge declares intAge; a type is capitalized only after global.
        if bool(scope) != self.type[0].isupper():
            raise LangError(f"line {line}: bad type in '{word}'")
        self.type = self.type[0].lower() + self.type[1:]
        self.glob, self.nullable, self.action = bool(scope), bool(q), None
        if dot and self.type in BUILTIN_TYPES and member in actions:
            self.action = member
            dot = ""
        else:
            candidates = [a for a in actions if rest.endswith(a) and len(rest) > len(a)]
            # Over/Under require an integer. A list's KeepOver cannot mean Keep.Over.
            if self.type != "int" and len(candidates) > 1:
                candidates = [a for a in candidates if a not in ("Over", "Under")]
            if len(candidates) > 1:
                choices = " or ".join(f"{word[:-len(a)]}(+...)" if a == "Add" and self.type != "listInt"
                                      else f"{word[:-len(a)]}.{a}" for a in sorted(candidates))
                raise LangError(f"line {line}: NL101 ambiguous name '{word}': {choices}",
                                code="NL101", token=line)
            if candidates:
                self.action = candidates[0]
                rest = rest[:-len(self.action)]
        if self.nullable and self.type == "listInt":
            raise LangError(f"line {line}: lists cannot be nullable")
        self.key = self.type + q + rest
        self.line = line
        self.field = None
        self.base_type, self.base_nullable = self.type, self.nullable
        self.fields = models.get(self.type)         # set for model variables
        if self.fields is not None and self.nullable:
            raise LangError(f"line {line}: a model cannot be nullable")
        if dot:
            self.member(member, actions, models, functions)
        self.path = self.key + (f".{self.field}" if self.field else "")

    def member(self, member, actions, models, functions):
        """The part after the dot: a field (with any action) or a method."""
        line = self.line
        if self.fields is None or isinstance(self.fields, EnumDef) or self.action:
            raise LangError(f"line {line}: only a model variable can be followed by '.'")
        method = f"{self.type}.{member[:1].upper()}{member[1:]}"
        if method in functions:
            self.action = method
            return
        if isinstance(self.fields, Interface):
            raise LangError(f"line {line}: unknown interface method {member}")
        if not name_pattern().match(member):
            raise LangError(f"line {line}: {self.type} has no field or method '{member}'")
        inner = Ref(member, line, actions)
        if inner.glob or inner.key not in self.fields and not inner.action:
            raise LangError(f"line {line}: {self.type} has no field or method '{member}'")
        if inner.key not in self.fields:
            raise LangError(f"line {line}: {self.type} has no field '{inner.key}'")
        self.field, self.action = inner.key, inner.action
        self.type, self.nullable = inner.type, inner.nullable

    def base_default(self):
        if isinstance(self.fields, EnumDef):
            return EnumValue(self.type, self.fields.members[0])
        if isinstance(self.fields, Interface):
            raise LangError(f"line {self.line}: interfaces are input parameters only")
        if self.fields is not None:
            return Record(self.base_type, {k: f[0] for k, f in self.fields.items()})
        if self.base_nullable:
            return None
        return {"int": 0, "string": "", "listInt": []}[self.base_type]

    def default(self):
        return self.base_default()


# ---------- parser ----------
class Parser:
    def __init__(self, tokens, folder=".", loading=()):
        self.t, self.i = tokens, 0
        self.folder, self.loading = pathlib.Path(folder), loading
        self.libs = {}       # local name -> (Python module, member or None)
        self.handlers = []
        self.origin = {}     # imported definition -> the file it came from
        self.globals = []
        self.targets = []
        self.examples = []
        self.check_examples = True      # off when a caller reports them itself
        self.functions = {}          # Word -> (parameters, body)
        self.owners = []
        self.each_items = []
        self.receiver = None
        self.has_return = False
        self.serial = 0
        self.actions = list(ACTIONS)
        self.models = {}             # name -> {field: (default,)}
        depth = 0
        for (_, a, _), (_, name, line) in zip(tokens, tokens[1:]):
            depth += (a == "{") - (a == "}")
            if a == "function" and depth == 0:
                word = name[:1].upper() + name[1:]
                if word in self.actions:
                    raise LangError(f"line {line}: '{name}' is already an action")
                self.actions.append(word)

    def peek(self, ahead=0):
        return self.t[self.i + ahead][1]

    def next(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def expect(self, text):
        kind, got, line = self.next()
        if got != text:
            raise LangError(f"line {line}: expected '{text}' but found '{got or 'end of file'}'", token=line)

    def program(self):
        out = []
        if self.peek() == "target":          # e.g. target csharp, python;
            self.next()
            while True:
                _, name, line = self.next()
                if name not in ("csharp", "python"):
                    raise LangError(f"line {line}: target must be csharp or python")
                self.targets.append(name)
                if self.peek() != ",":
                    break
                self.next()
            self.expect(";")
        while self.peek() in ("using", "from"):
            self.using()
        while self.t[self.i][0] != "eof":
            if self.peek() in ("using", "from"):
                raise LangError(f"line {self.t[self.i][2]}: put using lines at the top")
            if self.peek() == "handler":
                out.append(self.handler())
            elif self.peek() == "function":
                self.function()
            elif self.peek() == "example" and self.t[self.i + 1][0] == "word":
                self.example()
            elif self.peek() == "model":
                self.model()
            elif self.peek() in ("enum", "interface"):
                self.named_type()
            else:
                out.append(self.statement())
        if self.check_examples:
            for example in self.examples:
                problem = self.run_example(example)
                if problem:
                    raise LangError(f"line {example.line}: example {example} {problem}",
                                    code="NL105", token=example.line)
        return out

    def example_value(self):
        kind, text, line = self.t[self.i]
        if kind == "num" or text == "-":
            return self.parameter_value([])
        self.next()
        if kind == "str":
            return text[1:-1]
        name, _, member = text.partition(".")
        definition = self.models.get(name)
        if isinstance(definition, EnumDef) and member in definition.members:
            return EnumValue(name, member)
        raise LangError(f"line {line}: an example takes numbers, text and enum members, "
                        f"not '{text}'", token=line)

    def example(self):
        line = self.next()[2]
        name = self.next()[1]
        self.expect("(")
        values = []
        while self.peek() != ")":
            values.append(self.example_value())
            if self.peek() != ")":
                self.expect(",")
        self.next()
        expected = None
        if self.peek() == "fails":
            self.next()
        else:
            self.expect("=")
            expected = self.example_value()
        self.expect(";")
        self.examples.append(Example(name, tuple(values), expected, line))

    def run_example(self, example):
        """Call the function for real. Return what went wrong, or None."""
        def wrong(message):
            raise LangError(f"line {example.line}: {message}", token=example.line)

        def fits(param, value):
            kind = value.type if isinstance(value, EnumValue) else \
                "string" if isinstance(value, str) else "int"
            if param.type != kind:
                wrong(f"{param.key if param.key[0] != '_' else 'the result'} in example "
                      f"{example.name} is a {param.type}, not {shown(value)}")

        word = example.name[:1].upper() + example.name[1:]
        if "." in word or word not in self.functions:
            wrong(f"there is no function '{example.name}' for this example")
        *inputs, result = self.functions[word][0]
        needed = max((i + 1 for i, p in enumerate(inputs) if p.argument_default is None), default=0)
        if not needed <= len(example.values) <= len(inputs):
            wrong(f"example {example.name} takes {', '.join(p.key for p in inputs)}")
        for p, value in zip(inputs, example.values):
            fits(p, value)
        if example.expected is not None:
            fits(result, example.expected)

        receiver, answer = copy.copy(inputs[0]), copy.copy(result)
        receiver.line, receiver.nullable = example.line, not example.values
        answer.key = "_exampleResult"
        scope = Interpreter([], self.functions)
        scope.put(receiver, example.values[0] if example.values else None)
        receiver.action = word
        nodes = [("lit", v) for v in example.values[1:]]
        try:
            scope.user_call(receiver, [*nodes, ("ref", answer)], None)
        except ContractError as e:
            if example.expected is None:
                return None
            return "was rejected: " + re.sub(r"^line \d+: contract failed: ", "", str(e))
        except LangError as e:
            return "could not run: " + re.sub(r"^line \d+: ", "", str(e))
        actual = scope.get(answer)
        if example.expected is None:
            return f"gave {shown(actual)}, but should fail"
        if actual != example.expected:
            return f"gave {shown(actual)}, expected {shown(example.expected)}"
        return None

    def using(self):
        """using x [as y];   or   from x using y [as z];"""
        _, first, line = self.next()
        source = self.next()[1]
        member = None
        if first == "from":
            self.expect("using")
            member = self.next()[1]
        alias = None
        if self.peek() == "as":
            self.next()
            alias = self.next()[1]
        self.expect(";")
        path = self.folder / f"{source}.nl"
        if path.is_file():
            return self.load(source, path, member, alias, line)
        if importlib.util.find_spec(source.partition(".")[0]) is None:
            raise LangError(f"line {line}: there is no {source}.nl or Python library '{source}'")
        if member is None and alias is None and "." in source:
            raise LangError(f"line {line}: give {source} a short name with 'as'")
        local = alias or member or source
        if local in self.libs or re.match(r"(py|this)([A-Z]|$)", local) \
                or name_pattern().match(local):
            raise LangError(f"line {line}: '{local}' cannot be used as a library name")
        self.libs[local] = (source, member)

    def load(self, source, path, member, alias, line):
        """Bring models and functions in from another .nl file."""
        if source in self.loading:
            raise LangError(f"line {line}: {' -> '.join((*self.loading, source))} is a circle")
        try:
            other = Parser(tokenize(path.read_text(encoding="utf-8"), path), self.folder,
                           (*self.loading, source))
            statements = other.program()
        except LangError as e:
            raise LangError(f"{path.name}: {e}", code=e.code, token=e.token, file=e.file or path) from e
        if statements or other.globals or other.targets:
            raise LangError(f"{path.name}: a module may only hold imports and definitions")

        names = {w[:1].upper() + w[1:]: w for w in other.functions}
        functions, models = set(other.functions), set(other.models)
        word = None
        if member is not None:
            word = member[:1].upper() + member[1:]
            functions, models = set(), set()
            if member in other.models:
                if alias:
                    raise LangError(f"line {line}: a model cannot be renamed yet")
                models = {member}
                functions = {f for f in other.functions if f.startswith(member + ".")}
            elif word in names:
                functions = {word}
            else:
                raise LangError(f"line {line}: {source}.nl has no '{member}'")
            todo = list(functions)          # plus whatever those need
            visited = set()
            while todo or models - visited:
                if models - visited:
                    model = next(iter(models - visited))
                    visited.add(model)
                    definition = other.models[model]
                    if isinstance(definition, Fields) and definition.implements:
                        models.add(definition.implements)
                    for method in other.functions:
                        if method.startswith(model + ".") and method not in functions:
                            functions.add(method)
                            todo.append(method)
                    continue
                params, body = other.functions[todo.pop()]
                models |= {p.type for p in params if p.type in other.models}
                for ref in refs_in(body):
                    models |= {ref.base_type} & set(other.models)
                    if ref.action in other.functions and ref.action not in functions:
                        functions.add(ref.action)
                        todo.append(ref.action)

        renamed = None
        if alias and member:
            renamed = alias[:1].upper() + alias[1:]
            if renamed in ACTIONS:
                raise LangError(f"line {line}: '{alias}' is already an action")
            for f in functions:
                for ref in refs_in(other.functions[f][1]):
                    if ref.action == word:
                        ref.action = renamed
        elif alias:
            raise LangError(f"line {line}: use 'from {source} using name as {alias}'")

        for table, mine, chosen in ((other.models, self.models, models),
                                    (other.functions, self.functions, functions)):
            for name in [n for n in table if n in chosen]:      # keep their order
                new = renamed if renamed and name == word else name
                came_from = other.origin.get(name, (source, name))
                if new in mine and self.origin.get(new) != came_from:
                    raise LangError(f"line {line}: '{new}' is already defined; "
                                    "rename one with 'as'")
                mine[new] = table[name]
                self.origin[new] = came_from
                if mine is self.functions and "." not in new and new not in self.actions:
                    self.actions.append(new)

    def handler(self):
        """handler name() { ... }: code a library can call, such as a button press."""
        line = self.next()[2]
        name = self.next()[1]
        if not re.fullmatch(r"on[A-Z]\w*", name) or name in self.handlers:
            raise LangError(f"line {line}: name a handler like onClick, and only once")
        self.expect("(")
        self.expect(")")
        self.handlers.append(name)
        return ("handler", name, self.braces(line))

    def external(self, word, line):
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

    def value(self):
        if self.peek() in self.handlers:
            return ("handlerref", self.next()[1])
        return self.expr()

    def type_header(self):
        line = self.next()[2]
        _, name, _ = self.next()
        if (not re.fullmatch(r"[a-z]+", name) or name in self.models
                or name in (*BUILTIN_TYPES, "this", "end", "global", "if", "else", "loop",
                            "function", "return", "enum", "interface", "implements", "model")):
            raise LangError(f"line {line}: a type name must be one new lowercase word")
        return name, line

    def named_type(self):
        kind = self.peek()
        name, line = self.type_header()
        self.expect("{")
        if kind == "enum":
            members = []
            while self.peek() != "}":
                _, member, at = self.next()
                if not re.fullmatch(r"[A-Z]\w*", member) or member in members:
                    raise LangError(f"line {at}: expected a unique capitalized enum member")
                members.append(member)
                if self.peek() != "}":
                    self.expect(",")
            if not members:
                raise LangError(f"line {line}: an enum needs a member")
            self.models[name] = EnumDef(tuple(members))
        else:
            api = self.models[name] = Interface()
            while self.peek() == "function":
                self.function(owner=name, signature=True)
            if not api.methods:
                raise LangError(f"line {line}: an interface needs a method")
        self.expect("}")

    def model(self):
        """model user { stringName; intAge = 18; function ... }"""
        name, line = self.type_header()
        fields = Fields()
        if self.peek() == "implements":
            self.next()
            fields.implements = self.next()[1]
            api = self.models.get(fields.implements)
            if not isinstance(api, Interface):
                raise LangError(f"line {line}: unknown interface {fields.implements}")
        self.expect("{")
        while self.peek() not in ("}", "function"):
            _, text, at = self.next()
            f = Ref(text, at, self.actions)
            if f.glob or f.action or f.type == "listInt" or f.key in fields:
                raise LangError(f"line {at}: '{text}' cannot be a field "
                                "(fields are int or string, not ending in an action)")
            default, optional = f.base_default(), f.nullable
            if self.peek() == "=":
                self.next()
                kind, value, _ = self.next()
                wanted = "num" if f.type == "int" else "str"
                if kind != wanted:
                    raise LangError(f"line {at}: wrong default for {text}")
                default = checked(int(value)) if kind == "num" else value[1:-1]
                optional = True
            self.expect(";")
            fields[f.key] = (default, optional)
        if not fields and not fields.implements:
            raise LangError(f"line {line}: a model needs at least one field")
        self.models[name] = fields
        while self.peek() == "function":
            self.function(owner=name)
        self.expect("}")
        if fields.implements:
            for method, required in api.methods.items():
                actual = self.functions.get(f"{name}.{method}")
                if not actual or not matching_signature(required, actual[0][1:]):
                    raise LangError(f"line {line}: {name} must implement {fields.implements}.{method} "
                                    "with matching parameter types and requirements", code="NL104", token=line)
            api.implementations.add(name)

    def parameter_value(self, earlier, allow_string=False):
        negative = self.peek() == "-"
        if negative:
            self.next()
        kind, value, line = self.next()
        if allow_string:
            if negative or kind != "str":
                raise LangError(f"line {line}: expected a quoted string default")
            return value[1:-1]
        if kind == "num":
            number = int(value) * (-1 if negative else 1)
            if not -2**31 <= number < 2**31:
                raise LangError(f"line {line}: value is outside the int range")
            return number
        if not negative and any(p.key == value and p.type == "int" for p in earlier):
            return value
        expected = "an integer or an earlier int parameter" if earlier else "an integer"
        raise LangError(f"line {line}: expected {expected}")

    def contract(self, param, earlier):
        """Each comparison applies to the parameter on its left."""
        checks = []
        if self.peek() == ":":
            self.next()
            if self.peek() not in COMPARISONS:
                raise LangError(f"line {param.line}: expected a comparison after ':'")
        elif self.peek() in COMPARISONS:
            raise LangError(f"line {param.line}: put ':' before a requirement")
        while self.peek() in COMPARISONS:
            if param.type != "int":
                raise LangError(f"line {param.line}: inline checks need an int parameter")
            op = self.next()[1]
            checks.append(Check(op, self.parameter_value(earlier)))
        param.checks = tuple(checks)
        if self.peek() == "???":
            self.next()
            if not checks:
                raise LangError(f"line {param.line}: '???' needs a requirement first")
            param.invalid_default = param.argument_default = self.parameter_value([])
            return
        if self.peek() == "?":
            self.next()
            if not checks:
                raise LangError(f"line {param.line}: '?' needs a requirement first")
            param.invalid_default = self.parameter_value([])
        if self.peek() == "??":
            self.next()
            if param.type not in ("int", "string"):
                raise LangError(f"line {param.line}: only int and string inputs have defaults")
            param.argument_default = self.parameter_value([], param.type == "string")

    def start_owner(self, name, reserved):
        self.serial += 1
        self.owners.append((name, reserved, {}, self.serial))

    def finish_owner(self, body):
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

    def function(self, owner=None, signature=False):
        """function keepOver(receiver, inputs..., result) { ... }"""
        line = self.next()[2]
        _, name, _ = self.next()
        word = name[:1].upper() + name[1:]
        params = []
        if owner:           # a method always sees its own model as xxxSelf
            if word in ACTIONS or f"{owner}.{word}" in self.functions:
                raise LangError(f"line {line}: '{name}' is already used in {owner}")
            word = f"{owner}.{word}"
            params.append(Ref(f"{owner}Self", line, self.actions, self.models))
        self.expect("(")
        while self.peek() != ")":
            _, text, at = self.next()
            p = Ref(text, at, self.actions, self.models)
            if p.glob or p.nullable or p.action or p.field or p.key in [q.key for q in params]:
                raise LangError(f"line {at}: '{text}' cannot be a parameter here")
            self.contract(p, params)
            params.append(p)
            if self.peek() != ")":
                self.expect(",")
        self.next()
        implicit_result = len(params) == 1 and not owner
        if implicit_result:
            result = Ref("intResult", line)
            result.key = "_returnValue"
            params.append(result)
        if len(params) < 2:
            raise LangError(f"line {line}: {name} needs a receiver and a result")
        if params[-1].argument_default is not None:
            raise LangError(f"line {line}: the result is never null, use '?' after a requirement")
        if isinstance(params[-1].fields, Interface):
            raise LangError(f"line {line}: interfaces are input parameters only")
        optional = False
        for p in params[1:-1]:
            if p.argument_default is not None:
                optional = True
            elif optional:
                raise LangError(f"line {p.line}: required inputs must precede optional inputs")
        if signature:
            self.expect(";")
            self.models[owner].methods[word.split(".")[1]] = params[1:]
            self.functions[word] = (params, None)
            return
        self.expect("{")
        body = []
        self.start_owner(name, {p.key for p in params})
        self.receiver = params[0]
        self.has_return = False
        start = self.i
        while self.peek() != "}":
            if self.t[self.i][0] == "eof":
                raise LangError(f"line {line}: missing '}}'")
            body.append(self.statement())
        # Pure: nothing from outside, nothing to the outside.
        for _, text, at in self.t[start:self.i]:
            text = text.split("::")[-1]
            head = text.split(".")[0]
            if head in self.libs or re.fullmatch(r"py[A-Z]\w*", head):
                raise LangError(f"line {at}: '{text}' is not allowed in a function")
            if name_pattern(self.models).match(text.partition(".")[0]):
                r = Ref(text, at, self.actions, self.models, self.functions)
                if r.glob or r.action in ("Read", "Print"):
                    raise LangError(f"line {at}: '{text}' is not allowed in a function")
                if r.action == word:
                    raise LangError(f"line {at}: a function cannot call itself")
                if r.action in self.actions and r.action not in ACTIONS \
                        and r.action not in self.functions:
                    raise LangError(f"line {at}: define {r.action} before using it here")
            elif text.endswith("Print"):
                raise LangError(f"line {at}: a function cannot print")
        self.next()
        self.finish_owner(body)
        self.receiver = None
        if implicit_result and not self.has_return:
            raise LangError(f"line {line}: {name} needs a result parameter or return expression")
        self.functions[word] = (params, body)

    def return_statement(self):
        line = self.next()[2]
        if self.receiver is None:
            raise LangError(f"line {line}: return only works inside a function")
        self.has_return = True
        return ("return", self.expr(), line)

    def statement(self):
        kind, word, line = self.t[self.i]
        if word == "return":
            node = self.return_statement()
            if self.peek() != "}":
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
            node = self.external(word, line)
            if node[3] is None:
                raise LangError(f"line {line}: this line does nothing")
            self.expect(";")
            return ("pycall", node)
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
        args = self.args() if self.peek() == "(" else None
        if not ref.action and isinstance(ref.fields, Interface):
            raise LangError(f"line {line}: interfaces are input parameters only")
        if not ref.action and isinstance(ref.fields, EnumDef) and args is not None:
            raise LangError(f"line {line}: assign an enum member with '='")
        value = None
        if args is None and self.peek() == "=":
            self.next()
            value = self.expr()
        limit, block = None, None
        if self.peek() == "untilMax":
            self.next()
            limit = self.args()
            if len(limit) != 1:
                raise LangError(f"line {line}: untilMax takes one number")
            limit = limit[0]
        if self.peek() == "{":
            if ref.action not in BLOCK_ACTIONS:
                raise LangError(f"line {line}: '{word}' does not take a block")
            if ref.action == "Each":
                if args == []:
                    hidden = Ref("intItem", line)
                    hidden.key = f"_each{self.serial + 1}"
                    args = [("ref", hidden)]
                if not args or len(args) != 1 or args[0][0] != "ref":
                    raise LangError(f"line {line}: use Each() or Each(intItem)")
                block = self.item_block(args[0][1], line)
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

    def item_block(self, item, line):
        """The body of a loop; its current item is 'this' and owns scoped values."""
        if item.type != "int" or item.nullable or item.action or item.glob or item.field or item.owner:
            raise LangError(f"line {line}: the item must be a plain int")
        item.loop_item = True
        self.each_items.append(item.key)
        self.start_owner(item.key, {item.key})
        block = self.braces(line)
        self.finish_owner(block)
        self.each_items.pop()
        return block

    def count(self):
        """loop(first, last) { } or loop(first, last, intName) { }"""
        line = self.next()[2]
        args = self.args()
        if len(args) == 2:
            hidden = Ref("intItem", line)
            hidden.key = f"_each{self.serial + 1}"
            args.append(("ref", hidden))
        if len(args) != 3 or args[2][0] != "ref":
            raise LangError(f"line {line}: use loop(1, 15) or loop(1, 15, intRow)", token=line)
        first, last, (_, item) = args
        return ("count", item, first, last, self.item_block(item, line))

    def changes(self, ref):
        """Numbers and text take steps in parentheses. Lists and models take contents."""
        return not ref.action and ref.type in ("int", "string") and self.peek() == "("

    def changed(self, ref, word):
        """stringLine("Total: ", +intTotal) starts fresh; intTotal(+5, *2) changes it."""
        first = self.peek(1)
        if first in STEPS:
            return ("change", ref, self.steps(("ref", ref), word, ref.type == "string"), first)
        if first == ")":
            raise LangError(f"line {ref.line}: {word}() needs a value, as in {word}(...)", token=ref.line)
        self.expect("(")
        start = self.atom()
        if ref.type == "string" and not (start[0] == "lit" and isinstance(start[1], str)):
            start = ("math", "join", ("lit", ""), start)
        if self.peek() != ")":
            self.expect(",")
        return ("change", ref, self.steps(start, word, ref.type == "string", opened=True), None)

    def steps(self, left, word, text=False, opened=False):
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
            left = ("math", "join" if text and op == "+" else op, left, right)
            if self.peek() != ")":
                self.expect(",")
        self.next()
        return left

    def test_steps(self, word, name, line):
        """ifIntA(+2, *3, %5)Equals(0): the variable itself does not change."""
        subject = None if name == "this" else self.ref(name, line)
        left = self.steps(("ref", subject) if subject else ("this",), word,
                          subject is not None and subject.type == "string")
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
        if self.peek() != "{":
            raise LangError(f"line {line}: a test with steps needs a {{ }} block", token=line)
        return Calculation(action, line), [left, *args], self.braces(line)

    def chain(self):
        """if... / elseIf... / else, either all blocks or all one-liners."""
        branches, otherwise, style = [], None, None
        while True:
            _, word, line = self.next()
            if word != "else":
                name = word[2:] if word.startswith("if") else word[6:]
                name = name[:1].lower() + name[1:]
                if self.peek() == "(" and self.peek(1) in (*STEPS, ")") and (
                        name == "this" or not self.ref(name, line).action):
                    if style:
                        raise LangError(f"line {line}: do not mix one-line and {{ }} forms in a chain")
                    style = False
                    branches.append(self.test_steps(word, name, line))
                    if not (self.peek() == "else" or self.peek().startswith("elseIf")):
                        self.check_enum_cases(branches, otherwise)
                        return ("if", branches, otherwise)
                    continue
                ref = self.ref(name, line)
                if ref.action not in CONDITIONS:
                    raise LangError(f"line {line}: '{word}' needs to end in "
                                    "Over, Under, Equals or HasValue")
                args = self.args(allow_return=True)
                count = CONDITIONS[ref.action]
                if len(args) not in (count, count + 1):
                    raise LangError(f"line {line}: wrong number of values for {word}")
                one_line = len(args) > count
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
                    raise LangError(f"line {line}: do not mix one-line and {{ }} forms in a chain")
                if one_line:
                    args = self.args(allow_return=True)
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
    def check_enum_cases(branches, otherwise):
        """Only literal comparisons prove coverage. An explicit else covers the rest."""
        groups = {}
        for ref, args, _ in branches:
            if isinstance(ref, Calculation) or not isinstance(ref.fields, EnumDef) or ref.action != "Equals" or args[0][0] != "enum":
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

    def braces(self, line):
        self.expect("{")
        body = []
        while self.peek() != "}":
            if self.t[self.i][0] == "eof":
                raise LangError(f"line {line}: missing '}}'")
            body.append(self.statement())
        self.next()
        return body

    def one_liner(self, node, subject, line):
        """Turn the thing to run into an ordinary statement; 'this' is the tested value."""
        def swap(n):
            if isinstance(n, list):
                return [swap(x) for x in n]
            if not isinstance(n, tuple):
                return n
            if n[0] in ("this", "setthis", "thisprint") and subject is None:
                raise LangError(f"line {line}: 'this' is unclear here, because the "
                                "conditions test different things")
            if n == ("this",):
                return ("ref", subject)
            return tuple(swap(x) for x in n)

        node = swap(node) if node[0] != "setthis" else ("setthis", swap(node[1]))
        if node[0] == "setthis" and subject is None:
            raise LangError(f"line {line}: 'this' is unclear here, because the "
                            "conditions test different things")
        if node[0] == "setthis":
            return ("stmt", subject, None, node[1], None, None)
        if node[0] == "thisprint":
            if subject is None:
                raise LangError(f"line {line}: 'this' is unclear here")
            shown = copy.copy(subject)
            shown.action = "Print"
            return ("stmt", shown, [], None, None, None)
        if node[0] in ("return", "change"):
            return node
        if node[0] == "call":
            return ("stmt", node[1], node[2], None, None, None)
        raise LangError(f"line {line}: run a call such as thisPrint(), or this = ...")

    def ref(self, word, line):
        owner = None
        if "::" in word:
            owner, word = word.split("::")
        if self.receiver and not self.each_items and re.match(r"this[A-Z]", word):
            word = self.receiver.key + word[4:]
        if self.each_items and re.match(r"this[A-Z]", word):
            ref = Ref("intItem" + word[4:], line, self.actions)
            if ref.key != "intItem" or not ref.action or owner:
                raise LangError(f"line {line}: expected an action on this")
            ref.key = self.each_items[-1]
        else:
            ref = Ref(word, line, self.actions, self.models, self.functions)
        ref.loop_item = not owner and ref.key in self.each_items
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
        if ref.action == "Add" and ref.type != "listInt":
            raise LangError(f"line {line}: write {re.sub(r'[.]?Add$', '', word)}(+...); "
                            "Add is for lists", token=line)
        if ref.glob:
            self.globals.append(ref)
        return ref

    def args(self, allow_return=False):
        self.expect("(")
        out = []
        while self.peek() != ")":
            if allow_return and self.peek() == "return":
                out.append(self.return_statement())
                if self.peek() != ")":
                    raise LangError("return must end a one-line condition")
            else:
                out.append(self.expr())
            if self.peek() != ")":
                self.expect(",")
        self.next()
        return out

    def expr(self):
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

    def sum(self):
        left = self.term()
        while self.peek() in ("+", "-"):
            op = self.next()[1]
            left = ("math", op, left, self.term())
        return left

    def term(self):
        left = self.atom()
        while self.peek() in ("*", "/", "%"):
            _, op, line = self.next()
            right = self.atom()
            if op in BY_ZERO and right == ("lit", 0):
                raise LangError(f"line {line}: {BY_ZERO[op]}", token=line)
            left = ("math", op, left, right)
        return left

    def atom(self):
        kind, text, line = self.next()
        if kind == "num":
            return ("lit", checked(int(text)))
        if kind == "str":
            return ("lit", text[1:-1])
        if text == "-":
            return ("math", "-", ("lit", 0), self.atom())
        if text == "(":
            inner = self.expr()
            self.expect(")")
            return inner
        if text == "this":
            return ("this",)
        if text == "thisPrint":
            if self.peek() == "(" and self.args():
                raise LangError(f"line {line}: thisPrint takes no values")
            return ("thisprint",)
        if text == "end":
            return ("end",)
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


# ---------- interpreter ----------
def refs_in(node):
    """Every Ref anywhere inside a piece of the program."""
    if isinstance(node, Ref):
        yield node
    elif isinstance(node, (list, tuple)):
        for item in node:
            yield from refs_in(item)


def destination(ref, args):
    """The variable a call writes its answer to, if it has one."""
    gives = ref.action in ("Int", "Length", "Sum", "Max", "Or", "String") \
        or ref.action == "For" and len(args) == 2 or ref.action not in (*ACTIONS, "String")
    return args[-1][1] if gives and args and args[-1][0] == "ref" else None


def uses(node, read, written):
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
                elif destination(ref, args):
                    args = args[:-1]        # an answer may be ignored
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


def always_sets(statements, key):
    """Whether every path through the statements sets the result or returns."""
    for s in statements:
        if s[0] == "return" or s[0] == "change" and s[1].key == key and not s[1].field:
            return True
        if s[0] == "stmt":
            _, ref, args, value, _, block = s
            if ref.action:
                out = destination(ref, args) if block is None else None
                if out and out.key == key and not out.field:
                    return True
            elif ref.key == key and not ref.field and (args is not None or value is not None):
                return True
        elif s[0] == "if":
            _, branches, otherwise = s
            subjects = {None if isinstance(ref, Calculation) or not isinstance(ref.fields, EnumDef)
                        or ref.action != "Equals" or args[0][0] != "enum" else ref.path
                        for ref, args, _ in branches}
            # Without an else, a chain over one enum was already checked to cover every member.
            complete = otherwise is not None or len(subjects) == 1 and None not in subjects
            bodies = [body for _, _, body in branches] + ([otherwise] if otherwise is not None else [])
            if complete and all(always_sets(body, key) for body in bodies):
                return True
    return False


def audit(functions, program, published=()):
    """Reject variables that are set but never used, and results that may be forgotten."""
    def plain(key):
        return re.sub(r"^_scope\d+_", "", key)

    def unused(body, known):
        read, written = set(known), []
        uses(body, read, written)
        for ref in written:
            if ref.key in read or ref.loop_item:
                continue
            name = plain(ref.key)
            label = re.compile(r"^(listInt|string|int)\??")      # compare names, not their types
            others = {label.sub("", plain(k)): plain(k) for k in sorted(read) if k[0] != "_" or plain(k) != k}
            close = difflib.get_close_matches(label.sub("", name), others, 1, 0.75)
            hint = f"; did you mean {others[close[0]]}?" if close else ""
            raise LangError(f"line {ref.line}: {name} is set but never used{hint}", code="NL106", token=ref.line)

    for params, body in functions.values():
        if body is None:
            continue
        unused(body, [p.key for p in params])
        result = params[-1]
        pieces = result.type == "listInt" or isinstance(result.fields, Fields)
        # A list or model may be built up piece by piece, and an empty list is a real answer.
        if not (any(ref.key == result.key for ref in refs_in(body)) if pieces
                else always_sets(body, result.key)):
            message = "not every path returns a value" if result.key == "_returnValue" else \
                f"{result.key} is never set" if pieces else \
                f"not every path sets {result.key}; start the function with {result.key} = ...;"
            raise LangError(f"line {result.line}: {message}", code="NL107", token=result.line)
    unused(program, published)


def from_library(value, kind, line):
    if type(value) is not {"int": int, "string": str}.get(kind):
        raise LangError(f"line {line}: the library gave {value!r}, not a {kind}")
    return value


def matching_signature(required, actual):
    def shape(p):
        return p.type, p.checks, p.invalid_default, p.argument_default
    return list(map(shape, required)) == list(map(shape, actual))


def bind_arguments(ref, params, args):
    """Normalize a call to one expression per input, keeping the output last."""
    receiver, *inputs, _ = params
    minimum = 1 + sum(p.argument_default is None for p in inputs)
    maximum = len(inputs) + 1
    if ref.type != receiver.type or not minimum <= len(args) <= maximum:
        count = str(maximum) if minimum == maximum else f"{minimum} to {maximum}"
        raise LangError(f"line {ref.line}: {ref.action} works on {receiver.type} "
                        f"and takes {count} values including the result")
    subject = copy.copy(ref)
    subject.action = None
    nodes = [("ref", subject), *args[:-1]]
    nodes.extend([None] * (maximum - len(args)))
    return nodes, args[-1]


class Interpreter:
    def __init__(self, global_refs, functions=None, libs=None):
        self.functions = functions or {}
        self.libs, self.handlers = {}, {}
        for local, (module, member) in (libs or {}).items():
            found = importlib.import_module(module)
            if member:
                found = getattr(found, member, None) or importlib.import_module(f"{module}.{member}")
            self.libs[local] = found
        # globals and top-level py variables, which handlers can see; then the program
        self.scopes = [{r.key: r.base_default() for r in global_refs}, {}]
        self.global_keys = set(self.scopes[0])
        self.ranges = {}

    def find(self, key):
        for scope in reversed(self.scopes):
            if key in scope:
                return scope
        return None

    def get(self, ref, allow_null=False):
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

    def put(self, ref, value):
        """Set a variable, creating it in this block on first use."""
        wanted = {"int": int, "string": str, "listInt": list}.get(ref.type, Record)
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
        scope = self.find(ref.key)
        checked(value)
        if isinstance(value, (list, Record)):
            value = value.copy()
        if ref.field:
            if scope is None:
                raise LangError(f"line {ref.line}: {ref.key} does not exist here")
            if scope[ref.key] is None:
                raise LangError(f"line {ref.line}: check HasValue before accessing {ref.path}")
            scope[ref.key][ref.field] = value
        else:
            (self.scopes[-1] if scope is None else scope)[ref.key] = value

    def target(self, node, line):
        if node[0] != "ref":
            raise LangError(f"line {line}: expected a variable to put the answer in")
        return node[1]

    def number(self, node, this=None):
        value = self.eval(node, this)
        if not isinstance(value, int):
            raise LangError(f"expected an int, got {value!r}")
        return value

    def eval(self, node, this=None):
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
            if op == "join" and isinstance(b, (int, str, EnumValue)):
                return a + str(b)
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

    def external(self, node, this):
        _, (kind, name, line), attrs, args, named = node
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

    def make_handler(self, name, body):
        def call(*_):
            saved, self.scopes = self.scopes, [self.scopes[0], {}]
            try:
                self.run(body)
            finally:
                self.scopes = saved
        self.handlers[name] = call

    def run(self, statements, this=None):
        for s in statements:
            if s[0] == "return":
                raise FunctionReturn(self.eval(s[1], this))
            elif s[0] == "lazy":
                self.scopes[-1][s[1].key] = None
            elif s[0] == "setthis":
                if this is None:
                    raise LangError("'this' only works inside For")
                value = checked(self.number(s[1], this))
                if isinstance(this, Ref):
                    self.put(this, value)
                else:
                    this[0] = value
            elif s[0] == "stmt":
                self.statement(s, this)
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

    def statement(self, s, this):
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
            if not all(isinstance(v, int) for v in values):
                raise LangError(f"line {ref.line}: {ref.key} only holds ints")
            self.put(ref, values)
        elif ref.lazy and self.get(ref, allow_null=True) is None:
            self.put(ref, ref.default())
        elif self.find(ref.key) is None:
            self.scopes[-1][ref.key] = ref.default()

    def create(self, ref, values):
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

    def change(self, node, this):
        _, ref, value, first = node
        missing = self.get(ref, allow_null=True) is None if ref.lazy else self.find(ref.key) is None
        if missing and first is not None:       # a new value starts from nothing
            if ref.field or first not in ("+", "-"):
                raise LangError(f"line {ref.line}: {ref.path} has no value for {first} yet")
            self.put(ref, ref.default())
        self.put(ref, self.eval(value, this))

    def count(self, node, this):
        _, item, first, last, body = node
        first, last = self.number(first, this), self.number(last, this)
        for i in range(first, last + 1):
            self.scopes.append({item.key: i})
            try:
                self.run(body, item)
            finally:
                self.scopes.pop()

    def test(self, ref, args, this):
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

    def scoped(self, statements, this):
        self.scopes.append({})
        try:
            self.run(statements, this)
        finally:
            self.scopes.pop()

    def conditional(self, node, this):
        _, branches, otherwise = node
        for ref, args, body in branches:
            if self.test(ref, args, this):
                return self.scoped(body, this)
        if otherwise is not None:
            self.scoped(otherwise, this)

    def branch(self, ref, args, limit, block, this):
        """condition untilMax(n) { }: repeat until true, at most n times."""
        for _ in range(self.number(limit, this)):
            if self.test(ref, args, this):
                break
            self.scoped(block, this)

    def each(self, ref, args, limit, block, this):
        if ref.type != "listInt" or limit is not None or len(args) != 1 or args[0][0] != "ref":
            raise LangError(f"line {ref.line}: use listIntNameEach(intItem) {{ ... }}")
        item = args[0][1]
        if item.type != "int" or item.nullable or item.action:
            raise LangError(f"line {ref.line}: the item must be a plain int")
        items = self.get(ref)
        for i in self.indexes(ref, items):
            self.scopes.append({item.key: items[i]})
            try:
                self.run(block, item)
            finally:
                self.scopes.pop()

    def indexes(self, ref, items):
        scope_id = (id(self.find(ref.key)), ref.key)
        start, stop, step = self.ranges.get(scope_id, [0, None, 1])
        last = len(items) - 1
        start = last if start in (None, -1) else start
        stop = last if stop in (None, -1) else stop
        out = list(range(start, stop + (1 if step > 0 else -1), step)) if items else []
        if any(i < 0 or i > last for i in out):
            raise LangError(f"line {ref.line}: range goes outside {ref.key}")
        return out

    def user_call(self, ref, args, this):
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
        original = {}

        def validate(p):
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

    def call(self, ref, args, this):
        a, line = ref.action, ref.line
        if a in self.functions:
            return self.user_call(ref, args, this)
        allowed = {"Read": ["string"], "Int": ["string"], "Length": ["string", "listInt"],
                   "Add": ["listInt"], "Sum": ["listInt"], "Max": ["listInt"],
                   "For": ["listInt"], "ForUpdate": ["listInt"]}
        if a in allowed and ref.type not in allowed[a]:
            raise LangError(f"line {line}: {a} does not work on {ref.type}")
        counts = {"Read": [0, 1], "Print": [0], "Int": [1], "Length": [1], "Add": [1],
                  "Sum": [1], "Max": [1], "Or": [2],
                  "For": [1, 2, 3], "ForUpdate": [1]}
        if a not in counts:
            raise LangError(f"line {line}: {a} needs a block")
        if len(args) not in counts[a]:
            raise LangError(f"line {line}: wrong number of values for {a}")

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
        elif a == "Print":
            print(self.get(ref))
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
            amount = self.number(args[0], this)
            if ref.lazy and self.get(ref, allow_null=True) is None:
                self.put(ref, ref.default())
            if self.find(ref.key) is None:
                self.put(ref, [])
            self.get(ref).append(checked(amount))
        elif a in ("Sum", "Max"):
            items = self.get(ref)
            if a == "Max" and not items:
                raise LangError(f"line {line}: Max of an empty list")
            self.put(self.target(args[0], line), checked(sum(items)) if a == "Sum" else max(items))
        else:
            self.loop(ref, args, this)

    def loop(self, ref, args, this):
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
            if body[0] != "lambda" or out.type != "listInt":
                raise LangError(f"line {line}: use For(lambda, listIntResult)")
        elif body[0] == "lambda" and ref.action != "ForUpdate":
            raise LangError(f"line {line}: name a result list, or use ForUpdate")
        results = []

        for i in indexes:
            current = [items[i]]
            if body[0] == "lambda":
                _, param, expr = body
                self.scopes.append({param.key: current[0]})
                try:
                    results.append(checked(self.number(expr)))
                finally:
                    self.scopes.pop()
                if out is None:
                    current[0] = results[-1]
            elif body[0] == "thisprint":
                print(current[0])
            elif body[0] == "setthis":
                current[0] = checked(self.number(body[1], current))
            elif body[0] == "call":
                self.call(body[1], body[2], current)
            elif body[0] == "change":
                self.change(body, current)
            elif body[0] == "ref" and body[1].action == "Print":
                print(current[0])
            else:
                raise LangError(f"line {line}: For does not know what to do with that")
            items[i] = current[0]
        if out is not None:
            self.put(out, results)


def run(source, folder="."):
    parser = Parser(tokenize(source), folder)
    program = parser.program()
    audit(parser.functions, program)
    Interpreter(parser.globals, parser.functions, parser.libs).run(program)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            run(f.read(), pathlib.Path(sys.argv[1]).parent)
    except (LangError, OSError) as e:
        sys.exit(f"error: {e}")
