"""Turning a whole file into a program: imports, definitions and examples."""
import importlib.util
import re
import pathlib
from dataclasses import replace
from typing import Any

from core import dotnet
from core.checks import matching_signature
from core.names import ACTIONS, AFTER_CALL, BUILTIN_TYPES, name_pattern, Ref
from core.nodes import broken_rule, Check, COMPARISONS, Example, refs_in
from core.rows import RowTypes
from core.source import LangError, tokenize
from core.statements import number, PRINTS, StatementParser, WORDS
from core.sql import bare, check_query, check_tables, first_line, SqlFile
from core.values import element, EnumDef, EnumValue, Fields, holds, Interface, is_group, is_list, NUMBERS, own, widened, NOTHING
from core.types import Block, Value, Node


ACCESS_WORDS = ("private", "public", "protected")


class Parser(StatementParser):
    """A whole file: imports, definitions, examples and statements."""

    def program(self) -> Block:
        try:
            return self.whole_program()
        except LangError as error:
            if re.search(r"line \d+:", str(error)):
                raise
            line = self.t[max(self.i - 1, 0)][2]        # where reading stopped
            raise type(error)(f"line {line}: {error}", code=error.code, token=line, file=error.file) from None

    def whole_program(self) -> Block:
        out: Block = []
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
        self.row_types = RowTypes(self.t, self.models, check_tables, self.actions) if any(text == "database" for _, text, _ in self.t) else None
        while self.t[self.i][0] != "eof":
            if self.peek() in ("using", "from"):
                raise LangError(f"line {self.t[self.i][2]}: put using lines at the top")
            if self.peek() == "handler":
                out.append(self.handler())
            elif self.function_next():
                self.function(private=self.access())
            elif self.peek() == "example" and self.t[self.i + 1][0] == "word":
                self.example()
            elif self.peek() == "model":
                self.model()
            elif self.peek() == "database" and self.peek(2) == "{":
                self.database()
            elif self.peek() in ("enum", "interface"):
                self.named_type()
            else:
                out.append(self.statement())
        if self.check_examples:
            from core.examples import run_example       # it needs the interpreter
            for example in self.examples:
                problem = run_example(self.functions, example)
                if problem:
                    raise LangError(f"line {example.line}: example {example} {problem}",
                                    code="NL105", token=example.line)
        return out

    def example_value(self) -> Value:
        kind, text, line = self.t[self.i]
        if kind in ("num", "str") or text == "-" or text in WORDS:
            return self.plain_value()
        self.next()
        if text == NOTHING:
            return None
        name, _, member = text.partition(".")
        definition = self.models.get(name)
        if isinstance(definition, EnumDef) and member in definition.members:
            return EnumValue(name, member)
        raise LangError(f"line {line}: an example takes numbers, text and enum members, "
                        f"not '{text}'", token=line)

    def example(self) -> None:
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
        fails = self.peek() == "fails"
        if fails:
            self.next()
        else:
            self.expect("=")
            expected = self.example_value()
        self.expect(";")
        self.examples.append(Example(name, tuple(values), expected, line, fails))

    def using(self) -> None:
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
        if source[:1].isupper():
            return self.use_dotnet(source, member, alias, line)
        own = self.folder.joinpath(*source.split("."))      # your own Python, beside the .nl file
        if not own.with_suffix(".py").is_file() and not own.is_dir() and importlib.util.find_spec(source.partition(".")[0]) is None:
            raise LangError(f"line {line}: there is no {source}.nl, {source}.py or Python library '{source}'")
        if member is None and alias is None and "." in source:
            raise LangError(f"line {line}: give {source} a short name with 'as'")
        local = alias or member or source
        if local in self.libs or local in (*PRINTS, "and", "or", "fail") \
                or re.match(r"(py|this)([A-Z]|$)", local) \
                or name_pattern().match(local):
            raise LangError(f"line {line}: '{local}' cannot be used as a library name")
        self.libs[local] = (source, member)

    def use_dotnet(self, space: str, member: str | None, alias: str | None, line: int) -> None:
        """using System.IO;   from System.IO using File;   from System.IO using File as Disk;"""
        if self.targets != ["csharp"]:
            raise LangError(f"line {line}: {space} is part of .NET, so start the file with target csharp;", token=line)
        found = dotnet.names(space)
        if found is None:
            known = [path.stem for path in dotnet.folder().glob("System*.json")]
            raise LangError(f"line {line}: there is no {space}.nl, and .NET has no {space}{dotnet.close(space, known)}", token=line)
        if member is None:
            if alias:
                raise LangError(f"line {line}: leave out 'as {alias}'; its names are used as they are, such as {next(iter(found))}",
                                token=line)
            self.spaces.append(space)
            return
        if member not in found:
            raise LangError(f"line {line}: {space} has no {member}{dotnet.close(member, found)}", token=line)
        name = alias or member
        if not re.fullmatch(r"[A-Z]\w*", name) or name in self.picked_types:
            raise LangError(f"line {line}: give {member} a new name with a capital, as in as My{member}", token=line)
        self.picked_types[name] = found[member]["name"]

    def load(self, source: str, path: pathlib.Path, member: str | None, alias: str | None, line: int) -> None:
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
            if word in other.private:
                raise LangError(f"line {line}: {member} is private to {source}.nl", token=line)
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
            visited: set[str] = set()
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
                models |= {base for p in params if (base := element(p.type) if is_group(p.type) else p.type) in other.models}
                for ref in refs_in(body):
                    models |= {element(ref.base_type) if is_group(ref.base_type) else ref.base_type} & set(other.models)
                    if ref.action in other.functions and ref.action not in functions:
                        functions.add(ref.action)
                        todo.append(ref.action)

        renamed = None
        if alias and member:
            renamed = alias[:1].upper() + alias[1:]
            if renamed in (*ACTIONS, *AFTER_CALL):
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
                if name in other.private and mine is self.functions:
                    self.private[new] = other.private[name] or source
                if mine is self.functions and "." not in new and new not in self.actions:
                    self.actions.append(new)

    def handler(self) -> Node:
        """handler name() { ... }: code a library can call, such as a button press."""
        line = self.next()[2]
        name = self.next()[1]
        if not re.fullmatch(r"on[A-Z]\w*", name) or name in self.handlers:
            raise LangError(f"line {line}: name a handler like onClick, and only once")
        self.expect("(")
        self.expect(")")
        self.handlers.append(name)
        return ("handler", name, self.braces(line))

    def type_header(self) -> tuple[str, int]:
        line = self.next()[2]
        _, name, _ = self.next()
        if (not re.fullmatch(r"[a-z]+", name) or name in self.models
                or name in (*BUILTIN_TYPES, "list", "map", "this", "self", "new", "end", "global", "if", "else", "loop",
                            "function", "return", "fail", "null", "enum", "interface", "implements", "model",
                            *PRINTS, "and", "or", *WORDS)):
            raise LangError(f"line {line}: a type name must be one new lowercase word")
        return name, line

    def named_type(self) -> None:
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

    def model(self) -> None:
        """model user { stringName; intAge = 18; function ... }"""
        name, line = self.type_header()
        fields = Fields()
        if self.peek() == "implements":
            self.next()
            fields.implements = self.next()[1]
            api: Any = self.models.get(fields.implements)
            if not isinstance(api, Interface):
                raise LangError(f"line {line}: unknown interface {fields.implements}")
        self.expect("{")
        while self.peek() != "}" and not self.function_next():
            if self.peek() in ACCESS_WORDS and self.t[self.i + 1][0] == "word":
                at = self.next()[2]
                raise LangError(f"line {at}: only a function can be {self.t[self.i - 1][1]}", token=at)
            _, text, at = self.next()
            f = Ref(text, at, self.actions, self.models)
            if f.nullable and isinstance(f.fields, Fields):
                raise LangError(f"line {at}: a field cannot hold a model that may be missing", token=at)
            if f.glob or f.action or f.field or f.key in fields or isinstance(f.fields, Interface):
                raise LangError(f"line {at}: '{text}' cannot be a field "
                                "(a new name of any type except an interface, not ending in an action)")
            default, optional = f.base_default(), f.nullable or is_group(f.type)
            if self.peek() == "=":
                self.next()
                if is_group(f.type) or isinstance(f.fields, Fields):
                    raise LangError(f"line {at}: {text} cannot have a default here; it starts empty or with its own defaults")
                default = self.example_value() if isinstance(f.fields, EnumDef) else widened(self.plain_value(), f.type)
                if not holds(default, f.type):
                    raise LangError(f"line {at}: wrong default for {text}")
                optional = True
            if self.peek() == ":" or self.peek() in COMPARISONS:
                self.contract(f, [], field=True)
                fields.rules[f.key] = f.checks
                broken = broken_rule(f.checks, f.key, default)
                if broken and optional:
                    raise LangError(f"line {at}: the default of {text} breaks its own rule ({broken})", token=at)
                if broken and not fields.needs:
                    fields.needs = next(f"{f.key} {c.op} {c.bound}" for c in f.checks if not c.allows(default))
            if isinstance(f.fields, Fields) and f.fields.needs and not fields.needs:
                fields.needs = f"{f.key}.{f.fields.needs}"
            self.expect(";")
            fields[f.key] = (default, optional)
            fields.types[f.key] = f.type
        if not fields and not fields.implements:
            raise LangError(f"line {line}: a model needs at least one field")
        self.models[name] = fields
        while self.function_next():
            self.function(owner=name, private=self.access())
        self.expect("}")
        if fields.implements:
            for method, required in api.methods.items():
                actual = self.functions.get(f"{name}.{method}")
                if f"{name}.{method}" in self.private:
                    raise LangError(f"line {line}: {fields.implements} needs {method[0].lower()}{method[1:]}, so it cannot be private", code="NL104", token=line)
                if not actual or not matching_signature(required, actual[0][1:]):
                    raise LangError(f"line {line}: {name} must implement {fields.implements}.{method} "
                                    "with matching parameter types and requirements", code="NL104", token=line)
            api.implementations.add(name)

    def function_next(self) -> bool:
        return self.peek() == "function" or self.peek() in ACCESS_WORDS and self.peek(1) == "function"

    def access(self) -> bool:
        """Whether a function starts with private."""
        if self.peek() == "function":
            return False
        _, word, line = self.next()
        if word == "public":
            raise LangError(f"line {line}: leave out public; a function is public unless it says private", token=line)
        if word == "protected":
            raise LangError(f"line {line}: write private; protected is for models that build on another, and NL has none", token=line)
        return True

    def database(self) -> None:
        """database book { CREATE TABLE ...; function pagesOf(stringTitle, listPageAll) { SELECT ... } }"""
        name, line = self.type_header()
        self.expect("{")
        place = self.i
        self.next()
        fields = Fields()
        fields["stringFile"], fields.types["stringFile"], fields.needs = ("", False), "string", "it needs a file"
        assert self.row_types is not None
        fields.sql, fields.models = self.row_types.books[place], self.models
        self.models[name] = fields
        while self.function_next():
            self.function(owner=name, book=fields.sql, private=self.access())
            _, more, at = self.next()
            if bare(more):
                raise LangError(f"line {first_line(more, at)}: put the tables above the first function", token=first_line(more, at))
        self.expect("}")
        fields.sql.test.close()

    def name_self(self, owner: str) -> None:
        """Give every self in a method its type, so it splits like any other name."""
        depth, i = 1, self.i
        while depth and self.t[i][0] != "eof":
            kind, text, line = self.t[i]
            if text == f"{owner}Self" or text.startswith(f"{owner}Self."):
                raise LangError(f"line {line}: write self{text[len(owner) + 4:]} instead of {text}", token=line)
            if kind == "word" and re.match(r"self(?![a-z0-9_])", text):
                self.t[i] = (kind, f"{owner}Self{text[4:]}", line)
            depth += {"{": 1, "}": -1}.get(text, 0)
            i += 1

    def plain_value(self) -> Value:
        """A number, text, true or false."""
        negative = self.peek() == "-"
        if negative:
            self.next()
        kind, text, line = self.next()
        if kind == "num":
            return -number(text) if negative else number(text)
        if not negative and kind == "str":
            return text[1:-1]
        if not negative and text in WORDS:
            return WORDS[text]
        raise LangError(f"line {line}: expected a value such as 5, 0.5, true or \"text\"", token=line)

    def parameter_value(self, earlier: list[Ref], kind_wanted: str = "int") -> Value:
        """A default or a bound: a literal of the wanted type, or for a bound an earlier number."""
        kind, value, line = self.t[self.i]
        if any(p.key == value and p.nullable for p in earlier):
            raise LangError(f"line {line}: {value} may be missing, so nothing can be compared with it here", token=line)
        if kind_wanted != "int":
            if any(p.key == value and p.type in NUMBERS for p in earlier):
                return self.next()[1]
            found = widened(self.plain_value(), kind_wanted)
            if not holds(found, kind_wanted):
                raise LangError(f"line {line}: expected a {'quoted ' if kind_wanted == 'string' else ''}{kind_wanted}"
                                f"{' default' if kind_wanted in ('string', 'bool') else ''}")
            return found
        negative = self.peek() == "-"
        if negative:
            self.next()
        kind, value, line = self.next()
        if kind == "num" and value.isdigit():
            whole = int(value) * (-1 if negative else 1)
            if not -2**31 <= whole < 2**31:
                raise LangError(f"line {line}: value is outside the int range")
            return whole
        if not negative and any(p.key == value and p.type == "int" for p in earlier):
            return value
        expected = "an integer or an earlier int parameter" if earlier else "an integer"
        raise LangError(f"line {line}: expected {expected}")

    def contract(self, param: Ref, earlier: list[Ref], field: bool = False) -> None:
        """Each comparison applies to the parameter, or the model's field, on its left."""
        self.requirement(param, earlier, field)
        if param.nullable and param.argument_default is not None:
            raise LangError(f"line {param.line}: {param.key} stays empty when it is missing; leave out the ? in its name, "
                            "or the default", token=param.line)

    def requirement(self, param: Ref, earlier: list[Ref], field: bool) -> None:
        checks = []
        if self.peek() == ":":
            self.next()
            if self.peek() not in COMPARISONS:
                raise LangError(f"line {param.line}: expected a comparison after ':'")
        elif self.peek() in COMPARISONS:
            raise LangError(f"line {param.line}: put ':' before a requirement")
        while self.peek() in COMPARISONS:
            if param.type not in NUMBERS and field:
                raise LangError(f"line {param.line}: a rule compares a number, so {param.key} cannot have one", token=param.line)
            if param.type not in NUMBERS:
                raise LangError(f"line {param.line}: inline checks need an int parameter or a double")
            op = self.next()[1]
            if param.type == "double" and op in ("==", "!="):
                raise LangError(f"line {param.line}: a double is rarely exact, so use < <= > or >=")
            if field and self.t[self.i][0] == "word":
                raise LangError(f"line {param.line}: a field's rule compares with a number, not with {self.peek()}", token=param.line)
            checks.append(Check(op, self.parameter_value(earlier, param.type)))
            if self.peek() == "?" and self.peek(1) == "fail":       # the reason for the comparisons before it
                self.next()
                self.next()
                kind, text, at = self.next()
                if kind != "str":
                    raise LangError(f"line {at}: say why, as in ? fail \"Not enough money\"", token=at)
                checks = [check if check.why is not None else replace(check, why=text[1:-1]) for check in checks]
        param.checks = tuple(checks)
        if field and self.peek() == "=":
            raise LangError(f"line {param.line}: put the default first, as in {param.key} = ... : {checks[0].op} {checks[0].bound}", token=param.line)
        if field and self.peek() in ("?", "??", "???") and self.peek(1) != "fail":
            raise LangError(f"line {param.line}: a bad {param.key} always fails; give a default with = before the rule", token=param.line)
        if self.peek() in ("?", "??", "???") and self.peek(1) == "fail":
            at = self.t[self.i + 1][2]
            raise LangError(f"line {at}: fail goes after a requirement and one ?, as in "
                            "intAmount : > 0 ? fail \"Nothing to take\"", token=at)
        if self.peek() in ("?", "???") and any(check.why is not None for check in checks):
            at = self.t[self.i][2]
            raise LangError(f"line {at}: a bad {param.key} either fails or gets another value, not both", token=at)
        if self.peek() == "???":
            self.next()
            if not checks:
                raise LangError(f"line {param.line}: '???' needs a requirement first")
            param.invalid_default = param.argument_default = self.parameter_value([], param.type)
            return
        if self.peek() == "?":
            self.next()
            if not checks:
                raise LangError(f"line {param.line}: '?' needs a requirement first")
            param.invalid_default = self.parameter_value([], param.type)
        if self.peek() == "??":
            self.next()
            if param.type not in BUILTIN_TYPES:
                raise LangError(f"line {param.line}: only int, double, bool and string inputs have defaults")
            param.argument_default = self.parameter_value([], param.type)

    def function(self, owner: str | None = None, signature: bool = False, book: SqlFile | None = None,
                 private: bool = False) -> None:
        """function keepOver(receiver, inputs..., result) { ... }"""
        line = self.next()[2]
        _, name, _ = self.next()
        word = name[:1].upper() + name[1:]
        params = []
        if owner:           # a method always sees its own model as self
            if word in ACTIONS and not book or f"{owner}.{word}" in self.functions:
                raise LangError(f"line {line}: '{name}' is already used in {owner}")
            word = f"{owner}.{word}"
            params.append(Ref(f"{owner}Self", line, self.actions, self.models))
            params[0].key = params[0].path = "self"
        if private:
            self.private[word] = ""
        self.expect("(")
        while self.peek() != ")":
            _, text, at = self.next()
            if text == NOTHING:         # in place of the answer
                if self.peek() != ")":
                    raise LangError(f"line {at}: null goes last, where the answer would be", token=at)
                nothing = Ref("intNothing", at)
                nothing.key, nothing.type = "_nothing", NOTHING
                params.append(nothing)
                break
            p = Ref(text, at, self.actions, self.models)
            if p.glob or p.action or p.field or p.key in [q.key for q in params]:
                raise LangError(f"line {at}: '{text}' cannot be a parameter here")
            self.contract(p, params)
            params.append(p)
            if self.peek() != ")":
                self.expect(",")
        self.next()
        if not owner and [p.type for p in params] == [NOTHING]:
            raise LangError(f"line {line}: {name} needs something to work on, as in {name}(intAmount, null)", token=line)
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
            elif optional and not p.nullable:
                raise LangError(f"line {p.line}: required inputs must precede optional inputs")
        if signature:
            self.expect(";")
            self.models[str(owner)].methods[word.split(".")[1]] = params[1:]
            self.functions[word] = (params, None)
            return
        self.expect("{")
        if book and name in ("close", "together", "copy", "sql"):
            raise LangError(f"line {line}: every database has its own {name}", token=line)
        if book and self.t[self.i][0] == "sql":
            if any(p.checks or p.argument_default is not None for p in params):
                raise LangError(f"line {line}: check the values before they go to the database", token=line)
            _, sql, at = self.next()
            self.functions[word] = (params, [check_query(book, name, params, sql, at, self.models, self.actions)])
            self.expect("}")
            return
        body = []
        self.start_owner(name, {p.key for p in params})
        self.receiver, self.self_type = params[0], owner
        if owner:
            self.name_self(owner)
        self.has_return = False
        self.gives_nothing = params[-1].type == NOTHING
        start = self.i
        while self.peek() != "}":
            if self.t[self.i][0] == "eof":
                raise LangError(f"line {line}: missing '}}'")
            body.append(self.statement())
        # Pure: nothing from outside, nothing to the outside.
        for kind, text, at in self.t[start:self.i]:
            if kind == "sql" or text == f"{owner}Self.sql":
                continue
            text = text.split("::")[-1]
            head = text.split(".")[0]
            if head in self.libs or re.fullmatch(r"py[A-Z]\w*", head) or self.is_net(text):
                raise LangError(f"line {at}: '{text}' is not allowed in a function")
            if name_pattern(self.models).match(text.partition(".")[0]):
                r = Ref(text, at, self.actions, self.models, self.functions)
                if r.glob or r.action == "Read":
                    raise LangError(f"line {at}: '{text}' is not allowed in a function")
                if r.action == word:
                    raise LangError(f"line {at}: a function cannot call itself")
                if r.action in self.actions and r.action not in ACTIONS \
                        and r.action not in self.functions:
                    raise LangError(f"line {at}: define {r.action} before using it here")
            elif text in PRINTS:
                raise LangError(f"line {at}: a function cannot print")
        self.next()
        self.finish_owner(body)
        self.receiver = self.self_type = None
        if implicit_result and not self.has_return:
            raise LangError(f"line {line}: {name} needs a result parameter or return expression, or null last if it gives nothing back")
        self.functions[word] = (params, body)
