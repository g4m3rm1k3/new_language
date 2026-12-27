"""Turning tokens into statements and expressions.

Each is a tuple whose first item is its kind, such as ("num", 5) or ("stmt", ref, args).
"""
import copy
import math
import pathlib
import re
from typing import Any, NoReturn

from core import dotnet
from core.checks import ACTION_RULES, answer_type, decimals_wanted, check_answer, check_reachable, constant, has_library, may_give_nothing, needed, nothing_here, type_of, uses
from core.names import ACTIONS, AFTER_CALL, ANSWERS, BLOCK_ACTIONS, CONDITIONS, ITEM_TESTS, misplaced, Ref, works_on
from core.nodes import BY_ZERO, Calculation, Example, Joined, LOW_FIRST, refs_in, STEPS
from core.reading import json_models
from core.source import LangError
from core.sql import inline_query
from core.values import checked, display, element, EnumDef, EnumValue, Fields, Interface, is_group, is_list, is_map, NOTHING, shown
from core.types import Block, Functions, Models, Node, Token


PRINTS = ("print", "printLine")        # printLine ends the line, print stays on it
WORDS = {"true": True, "false": False, "pi": math.pi}


FAILED_PLACE = "Failed goes after a call on its own line, as in intWalletWithdraw(500, intLeft)Failed(stringWhy) { ... }"


def number(text: str) -> int | float:
    """2 is an int; 2.0 and 2e3 are doubles."""
    return checked(int(text) if text.isdigit() else float(text))


def kind_list(kind: str) -> str:
    return f"list{kind[0].upper()}{kind[1:]}"


class StatementParser:
    def __init__(self, tokens: list[Token], folder: str | pathlib.Path = ".", loading: tuple[Any, ...] = ()) -> None:
        self.t, self.i = tokens, 0
        self.folder, self.loading = pathlib.Path(folder), loading
        self.libs: dict[str, tuple[str, str | None]] = {}       # local name -> (Python module, member or None)
        self.spaces: list[str] = []             # .NET namespaces
        self.picked_types: dict[str, str] = {}  # one .NET type by itself: its name here -> its C# name
        self.nets: dict[str, dotnet.Net] = {}   # netWatch -> Stopwatch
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
        self.self_type: str | None = None     # the model whose function is being read
        self.has_return = False
        self.gives_nothing = False
        self.private: dict[str, str] = {}     # Word -> the file it came from, "" for this one
        self.serial = 0
        self.each_inside = False        # reading an Each in the brackets of another
        self.links = 0                  # numbers the hidden values between chained calls
        self.actions = list(ACTIONS)
        self.models: Models = {}             # name -> {field: (default,)}
        depth = 0
        for (_, a, _), (_, name, line) in zip(tokens, tokens[1:]):
            depth += (a == "{") - (a == "}")
            if a == "function" and depth == 0:
                word = name[:1].upper() + name[1:]
                if word in ("If", "ElseIf", "Else", *AFTER_CALL):
                    raise LangError(f"line {line}: a function cannot be called '{name}'", token=line)
                if word in self.actions:
                    raise LangError(f"line {line}: '{name}' is already an action")
                self.actions.append(word)

    def peek(self, ahead: int = 0) -> str:
        return self.t[min(self.i + ahead, len(self.t) - 1)][1]

    def next(self) -> Token:
        tok = self.t[min(self.i, len(self.t) - 1)]      # the end of the file stays the end
        self.i = min(self.i + 1, len(self.t) - 1)
        return tok

    def expect(self, text: str) -> None:
        before = self.t[self.i - 1][2] if self.i else 0
        kind, got, line = self.next()
        if got != text:
            if text == ";" and got in AFTER_CALL:
                raise LangError(f"line {line}: {FAILED_PLACE}", token=line)
            if text == ";" and before and (line > before or kind == "eof"):
                raise LangError(f"line {before}: end this line with ;", token=before)
            raise LangError(f"line {line}: expected '{text}' but found '{got or 'end of file'}'", token=line)

    def is_net(self, word: str) -> bool:
        """Whether a name comes from .NET: File.Exists, netWatch.Start or, on text, stringName.Trim."""
        if not self.spaces and not self.picked_types:
            return False
        head, _, rest = word.partition(".")
        text = re.match(r"string[A-Z]\w*$", head) or head == "this" and self.each_items and self.each_items[-1].type == "string"
        return re.match(r"[A-Z]|net[A-Z]", head) is not None or \
            bool(text) and rest[:1].isupper() and rest.split(".")[0] not in self.actions

    def net_type(self, name: str, line: int) -> tuple[str, Any]:
        """A .NET type by its short name: its C# name, and what .NET says about it."""
        if f"{name[0].lower()}{name[1:]}" in self.models:
            raise LangError(f"line {line}: your {name[0].lower()}{name[1:]} and .NET's {name} would have the same name in C#; "
                            "give yours another name", token=line)
        code = self.picked_types.get(name)
        if code is None:
            found = [space for space in self.spaces if name in (dotnet.names(space) or {})]
            if len(found) > 1:
                raise LangError(f"line {line}: {name} is in both {found[0]} and {found[1]}; choose one, as in "
                                f"from {found[0]} using {name};", token=line)
            if not found:
                known = [n for space in self.spaces for n in dotnet.names(space) or {} if "." not in n]
                others = dotnet.spaces(name)
                hint = f"; add using {others[0]}; at the top" if others else dotnet.close(name, known)
                raise LangError(f"line {line}: there is no {name} in {' or '.join(self.spaces) or 'what this file uses'}{hint}",
                                token=line)
            code = f"{found[0]}.{name}"
        return code, dotnet.described(code)

    def net_values(self, what: str, forms: list[Any], line: int) -> tuple[Any, list[Any]]:
        """The values in the brackets, and the form of the method they fit."""
        values = self.args()
        within = self.each_items[-1].type if self.each_items else "int"
        for value in values:
            if value[0] in ("setthis", "lambda", "change", "end"):
                raise LangError(f"line {line}: {what} takes values", token=line)
        given = [(type_of(value, self.functions, within), value[1] if value[0] == "lit" else None) for value in values]
        chosen = dotnet.choose(forms, given)
        if chosen is None:
            if not forms:
                raise LangError(f"line {line}: {what} needs something NameLang does not have yet, such as a type in < >", token=line)
            shown = sorted({dotnet.inputs_text(f) for f in forms}, key=len)
            raise LangError(f"line {line}: {what} takes {' or '.join(shown[:3])}{' and more' if len(shown) > 3 else ''}, "
                            f"not ({', '.join(kind for kind, _ in given)})", token=line)
        form, ways = chosen
        pieces: list[Any] = ["("]
        for i, (value, way) in enumerate(zip(values, ways)):
            pieces += [", "] * (i > 0) + [("put", value, way)]
        return form, [*pieces, ")"]

    def net(self, word: str, line: int) -> Node:
        """A .NET name and everything after it, such as DateTime.Now.AddDays(1).Year"""
        head, *rest = word.split(".")
        pieces: list[Any]
        empty = settable = called = False
        what = head
        about: Any = None
        more: list[Any]
        on_type = False             # File, and not an object made from it
        if head[0].isupper():
            code, about = self.net_type(head, line)
            while rest and "type" in about["members"].get(rest[0], {}):     # Environment.SpecialFolder
                code = about["members"][rest[0]]["type"]
                about = dotnet.described(code)
                what += "." + rest.pop(0)
            if not rest:
                if self.peek() != "(":
                    raise LangError(f"line {line}: {what} is a type; make one with {what}(...) or use something in it, "
                                    f"as in {what}.{next(iter(about['members']), 'Name')}", token=line)
                if not about["make"]:
                    raise LangError(f"line {line}: {what} cannot be made; use something in it, as in "
                                    f"{what}.{next(iter(about['members']), 'Name')}", token=line)
                pieces = ["new " + what, *self.net_values(what, about["make"], line)[1]]
                called = True
            else:
                pieces, on_type = [what], True
        elif head.startswith("net"):
            if head not in self.nets:
                raise LangError(f"line {line}: {head} does not exist here; make it first, as in {head} = ...;", token=line)
            code, pieces = self.nets[head].code, [("pyvar", head, line)]
        else:
            code, pieces = "string", [("put", ("this",) if head == "this" else ("ref", self.ref(head, line)), "{}")]
        while True:
            if not rest:
                if re.fullmatch(r"\.[A-Z]\w*", self.peek()):
                    rest = [self.next()[1][1:]]
                else:
                    break
            name = rest.pop(0)
            if empty:
                pieces = ["(", *pieces, f' ?? throw new Failure("{what} gave nothing"))']
                empty = False
            settable, about = False, dotnet.described(code)
            if about is None:
                raise LangError(f"line {line}: NameLang cannot look inside a {dotnet.Net(code)} yet", token=line)
            member = about["members"].get(name)
            if member is None and self.peek() == "(":       # netFile.LengthOver(10) tests netFile.Length
                action = next((a for a in sorted((*CONDITIONS, *ANSWERS), key=len, reverse=True)
                               if name.endswith(a) and "out" in about["members"].get(name[:-len(a)], {})), None)
                if action:
                    self.t.insert(self.i, ("word", action, line))
                    name = name[:-len(action)]
                    member = about["members"][name]
            owner = what if on_type else dotnet.Net(code)
            if member is None or "type" in member:
                raise LangError(f"line {line}: {owner} has no {name}{dotnet.close(name, about['members'])}", token=line)
            if "event" in member:
                raise LangError(f"line {line}: {name} is an event, and NameLang cannot use those yet", token=line)
            instead = {"WriteLine": "printLine", "Write": "print", "ReadLine": 'stringNameRead("Name? ");'}.get(name)
            if code == "System.Console" and instead:
                raise LangError(f"line {line}: use {instead} instead of Console.{name}", token=line)
            what += "." + name
            wants = "forms" in member
            called = not rest and self.peek() == "("
            if wants != called:
                raise LangError(f"line {line}: {what} needs ( )" if wants else f"line {line}: {what} is a value, so leave out ( )",
                                token=line)
            entry, more = member, []
            if wants:
                forms = [f for f in member["forms"] if f["static"] == on_type]
                if member["forms"] and not forms:
                    self.net_owner(owner, name, on_type, line)
                entry, more = self.net_values(what, forms, line)
            elif member["static"] != on_type:
                self.net_owner(owner, name, on_type, line)
            pieces += ["." + name, *more]
            settable, on_type, empty = entry.get("set", False), False, entry["null"]
            code, how = dotnet.waited(entry["out"])
            if how != "{}":
                pieces.append(how[2:])
            if code.endswith("?") and re.fullmatch(r"\.[A-Z]\w*", self.peek()):
                empty, code = True, code[:-1]
        kind, how, maybe = dotnet.answer(code)
        empty = empty or maybe
        if empty and (isinstance(kind, dotnet.Net) or is_list(kind)):
            pieces = ["(", *pieces, f' ?? throw new Failure("{what} gave nothing"))']
            empty = False
        if self.peek() == "=" and settable:
            return ("netplace", pieces, code, line, what)
        front, _, back = how.partition("{}")
        return ("net", [front, *pieces, back], kind, empty, line, what, called)

    def net_owner(self, owner: str, name: str, on_type: bool, line: int) -> NoReturn:
        if on_type:
            raise LangError(f"line {line}: {name} belongs to one {owner}, so make it first, as in "
                            f"net{owner.split('.')[-1]} = {owner}(...);", token=line)
        raise LangError(f"line {line}: {name} belongs to {owner} itself, so write {owner}.{name}", token=line)

    def net_line(self, word: str, line: int) -> Node:
        """A line that starts with a .NET name: netWatch = Stopwatch();   netWatch.Start();   netMail.Subject = "Hi";"""
        if re.fullmatch(r"net[A-Z]\w*", word) and self.peek(1) == "=":
            self.i += 2
            value = self.expr()
            kind = type_of(value, self.functions, "int")
            if not isinstance(kind, dotnet.Net):
                raise LangError(f"line {line}: this gives {'nothing' if kind == 'void' else 'a ' + kind}, so "
                                + ("leave out the name and =" if kind == "void" else f"name it like {kind}{word[3:]}"), token=line)
            before = self.nets.get(word)
            if before and dotnet.fits(kind, None, before.code) is None:
                raise LangError(f"line {line}: {word} holds a {before}, not a {kind}", token=line)
            self.nets.setdefault(word, kind)
            return self.call_end(("pyset", word, value, line), line)
        self.next()
        node = self.net(word, line)
        if node[0] == "netplace":
            self.next()
            value = self.expr()
            fit = dotnet.fits(type_of(value, self.functions, self.each_items[-1].type if self.each_items else "int"),
                              value[1] if value[0] == "lit" else None, node[2])
            if fit is None:
                raise LangError(f"line {line}: {node[4]} takes a {dotnet.Net(node[2])}", token=line)
            return self.call_end(("netset", node[1], ("put", value, fit[1]), line), line)
        if self.peek() == "=":
            raise LangError(f"line {line}: {node[5]} cannot be changed", token=line)
        if not node[6]:
            raise LangError(f"line {line}: this line does nothing", token=line)
        return self.call_end(("pycall", node), line)

    def library_or(self, node: Node) -> Node:
        """What follows a library call: Or(value) when it fails or gives nothing, or an action on its answer."""
        if self.peek() == "Or":
            line = self.next()[2]
            args = self.args()
            kind = node[2] if node[0] == "net" else type_of(args[0], self.functions, "int") if args else ""
            if len(args) != 1 or kind in ("py", "void") or isinstance(kind, dotnet.Net):
                raise LangError(f"line {line}: Or takes one value to use instead, such as text or a number", token=line)
            ref = self.hidden_ref(kind, line)
            ref.action = "Or"
            return self.chained(("answer", ref, args, node))
        if node[0] == "net" and self.linked() and self.peek() not in (*CONDITIONS, *AFTER_CALL, "Each"):
            if isinstance(node[2], dotnet.Net) or node[2] == "void":
                raise LangError(f"line {node[4]}: write .{self.peek()} with a dot, because it is from .NET", token=node[4])
            _, word, line = self.next()
            if word not in self.actions and word in (dotnet.described(node[2]) or {"members": {}})["members"]:
                raise LangError(f"line {line}: write .{word} with a dot, because it is from .NET", token=line)
            ref = self.link(node[2], word, line)
            return self.chained(("answer", ref, self.call_args(ref), node))
        return node

    def external(self, word: str, line: int) -> Node | None:
        """A library call or a py variable. Returns None for ordinary names."""
        if self.is_net(word):
            node = self.net(word, line)
            if node[0] == "netplace":
                raise LangError(f"line {line}: a value cannot be changed here", token=line)
            return self.library_or(node)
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
        node = ("ext", root, attrs, args, named)
        return self.library_or(node) if args is not None else node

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
        if self.gives_nothing:
            raise LangError(f"line {line}: this function gives nothing back; put the answer's name last instead of null", token=line)
        return ("return", self.expr(), line)

    def fail_statement(self) -> Node:
        """fail "Not enough money"; stops this function and says why"""
        line = self.next()[2]
        if self.receiver is None:
            raise LangError(f"line {line}: fail only works inside a function", token=line)
        if self.peek() == ";":
            raise LangError(f"line {line}: say why, as in fail \"Not enough money\";", token=line)
        node = self.expr()
        self.expect(";")
        if self.peek() != "}":
            raise LangError(f"line {self.t[self.i][2]}: this never runs, because fail stops the function",
                            token=self.t[self.i][2])
        return ("fail", node, line)

    def call_end(self, call: Node, line: int) -> Node:
        """The end of a call on its own line: ; or Failed(stringWhy) { }"""
        if self.peek() not in AFTER_CALL:
            self.expect(";")
            return call
        at = self.next()[2]
        self.expect("(")
        why: Ref | None = None
        if self.peek() != ")":
            _, name, named = self.next()
            why = Ref(name, named, self.actions, self.models)
            if why.type != "string" or why.nullable or why.action or why.glob or why.field:
                raise LangError(f"line {named}: Failed gives the reason as text, so name it like stringWhy", token=named)
            why.loop_item = True
        self.expect(")")
        if self.peek() != "{":
            raise LangError(f"line {at}: say what to do when it fails, as in Failed(stringWhy) {{ ... }}", token=at)
        block = self.braces(at)
        if not block:
            raise LangError(f"line {at}: say what to do when it fails; an empty block would hide the failure", token=at)
        return ("failed", call, why, block, at)

    def print_statement(self) -> Node:
        """printLine "Fizz"; or print intTotal; or printLine; to only end the line"""
        word, line = self.next()[1:]
        ends = word == "printLine"
        if self.peek() in (";", ")"):
            if ends:
                return ("print", ("lit", ""), line, ends)
            raise LangError(f"line {line}: print needs a value, as in print \"hello\";", token=line)
        node = self.expr()
        if node[0] in ("setthis", "lambda", "change", "end"):
            raise LangError(f"line {line}: {word} shows one value", token=line)
        return ("print", node, line, ends)

    def statement(self) -> Node:
        kind, word, line = self.t[self.i]
        if word == "return":
            node = self.return_statement()
            if self.peek() != "}":
                self.expect(";")
            return node
        if word == "fail":
            return self.fail_statement()
        if word in PRINTS:
            node = self.print_statement()
            self.expect(";")
            return node
        if word == "if":
            return self.chain()
        if re.match(r"(if|elseIf)[A-Z]", word):
            self.old_if()
        if word in ("else", "elseIf"):
            raise LangError(f"line {line}: '{word}' must come straight after an if")
        if re.fullmatch(r"py[A-Z]\w*", word) and self.peek(1) == "=":
            self.i += 2
            return self.call_end(("pyset", word, self.value(), line), line)
        if self.is_net(word):
            return self.net_line(word, line)
        head = word.split(".")[0]
        if head in self.libs or re.fullmatch(r"py[A-Z]\w*", head):
            self.next()
            call = self.external(word, line)
            if call is None or call[0] != "ext" or call[3] is None:
                raise LangError(f"line {line}: this line does nothing")
            return self.call_end(("pycall", call), line)
        if word == "this":
            node = self.expr()
            self.expect(";")
            return node
        if self.self_type and word == f"{self.self_type}Self.sql" and self.peek(1) == "(":
            return self.inline_sql()
        if word.endswith("Together") and self.peek(1) == "{":
            return self.together(word, line)
        if word == "loop" and self.peek(1) == "(":
            return self.count()
        self.next()
        if kind != "word":
            raise LangError(f"line {line}: a statement must start with a name, not '{word}'")
        ref = self.ref(word, line)
        if self.changes(ref):
            node = self.changed(ref, word)
            return self.call_end(node, line)
        if ref.action == "Each" and self.peek() == "(":
            return self.each(ref, line)
        args = self.call_args(ref) if self.peek() == "(" else None
        if ref.action and args is not None and self.linked():
            earlier: list[Node] = []
            node = self.call_line(self.chained(("answer", ref, args, None), True, earlier), line, earlier)
            for step in reversed(earlier):
                node = ("failed", ("then", step, node[1]), *node[2:]) if node[0] == "failed" else ("then", step, node)
            return node
        if not ref.action and isinstance(ref.fields, Interface):
            raise LangError(f"line {line}: interfaces are input parameters only")
        if not ref.action and isinstance(ref.fields, EnumDef) and args is not None:
            raise LangError(f"line {line}: assign an enum member with '='")
        value = None
        if args is None and self.peek() == "=":
            self.next()
            value = self.truth() if ref.type == "bool" and not ref.action else self.expr()
            alone = value[2][0] if value[0] == "is" and getattr(value[1], "action", "") == "True" else value
            first = alone
            while first[0] == "answer" and first[3] is not None:
                first = first[3]
            if alone[0] == "answer" and first[0] == "answer" and not alone[1].piped and not ref.action:
                used = alone[1].action.split(".")[-1]
                inputs = "..., " if alone[2] else ""
                raise LangError(f"line {line}: put the name last instead of using =, as in "
                                f"{used}({inputs}{word});", token=line)
        if value is not None and value[0] == "null" and not ref.nullable:
            raise LangError(f"line {line}: {ref.path} always has a value; write " +
                            (f"{word}() to make it empty" if is_group(ref.type) else f"{ref.type}?{(ref.field or ref.key).split('.')[-1][len(ref.type):]} if it may be missing"), token=line)
        if is_map(ref.type) and not ref.action and args is not None and len(args) % 2:
            raise LangError(f"line {line}: a map takes a text and its value, as in {word}(\"Ann\", ...)", token=line)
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
            block = self.braces(line)
        elif self.peek() in AFTER_CALL and (value is not None and (ref.field or has_library(value))
                                            or args is not None and isinstance(ref.fields, Fields) and not ref.action):
            return self.call_end(("stmt", ref, args, value, None, None), line)
        else:
            self.expect(";")
        if not ref.action and args is None and value is None and isinstance(ref.fields, Fields) and ref.fields.needs:
            raise LangError(f"line {line}: a {ref.type} cannot start empty, because {ref.fields.needs}; "
                            f"give its values, as in {word}(...)", token=line)
        if ref.action and args is None:
            raise LangError(f"line {line}: '{word}' ends in the action word "
                            f"'{ref.action}', so it needs () or a different name")
        if block is not None and limit is None and ref.action in CONDITIONS:
            raise LangError(f"line {line}: start a condition with if, "
                            f"as in if({word}(...)) {{ }}")
        if limit is not None and block is None:
            raise LangError(f"line {line}: untilMax needs a block")
        if ref.field and not ref.action and args is None and value is None:
            raise LangError(f"line {line}: this line does nothing with {ref.path}")
        if ref.action and block is None:
            return self.finish_call(("answer", ref, args, None))
        return ("stmt", ref, args, value, limit, block)

    def together(self, word: str, line: int) -> Node:
        """bookMainTogether { }: all of its changes are kept, or none when something fails."""
        self.next()
        ref = self.ref(word[:-8].rstrip("."), line)
        if ref.action or not isinstance(ref.fields, Fields) or ref.fields.sql is None:
            raise LangError(f"line {line}: Together is for a database, as in bookMainTogether {{ ... }}", token=line)
        block = self.braces(line)
        if not block:
            raise LangError(f"line {line}: put the changes that belong together in the block", token=line)
        node = ("together", ref, block, line)
        return self.call_end(node, line) if self.peek() in AFTER_CALL else node

    def inline_sql(self) -> Node:
        """self.sql(listToolAll) { SELECT ... }   or, without an answer,   self.sql() { INSERT ... }"""
        line = self.next()[2]
        me = self.receiver
        if me is None or me.key != "self" or not isinstance(me.fields, Fields) or me.fields.sql is None:
            raise LangError(f"line {line}: self.sql is for the functions of a database", token=line)
        self.expect("(")
        out = None
        if self.peek() != ")":
            _, word, at = self.next()
            out = self.ref(word, at)
            if out.action:
                raise LangError(f"line {at}: self.sql puts its answer in a plain name, as in self.sql(listToolAll) {{ ... }}", token=at)
        self.expect(")")
        self.expect("{")
        _, text, at = self.next()
        value = inline_query(me.fields.sql, self.owners[0][0], self.ref, out, text, at, line, self.models, me)
        self.expect("}")
        node = ("stmt", out, None, value, None, None) if out else ("run", value)
        return self.call_end(node, line) if self.peek() in AFTER_CALL else node

    def visible(self, word: str, line: int) -> None:
        """Whether a function may be used here, when it is private."""
        if word not in self.private:
            return
        owner, dot, name = word.partition(".")
        if dot and self.self_type != owner:
            raise LangError(f"line {line}: {name[0].lower()}{name[1:]} is private, so only the functions of {owner} can use it", token=line)
        if not dot and self.private[word]:
            raise LangError(f"line {line}: {word[0].lower()}{word[1:]} is private to {self.private[word]}.nl", token=line)

    def linked(self) -> bool:
        """Whether another call follows directly, as in intWalletWithdraw(30)Withdraw(20)
        or, for a model's own function, petRex.older(2).label()."""
        kind, word, line = self.t[self.i]
        if kind == "word" and word[0] == "." and self.peek(1) != "(":
            raise LangError(f"line {line}: name the answer first, then use {word} on it", token=line)
        return kind == "word" and (word[0].isupper() or word[0] == ".") and self.peek(1) == "("

    def hidden_ref(self, kind: str, line: int, word: str = "") -> Ref:
        """A value with no name in the program, optionally with an action on it."""
        self.links += 1
        ref = Ref(f"{kind}Answer{'.' if word and word != 'ToJson' else ''}{word}", line, self.actions, self.models, self.functions)
        ref.key = ref.path = f"_chain{self.links}"
        ref.loop_item = True            # never reported as unused
        return ref

    def link(self, kind: str, word: str, line: int, last: bool = False, first: bool = False,
             named: bool = False) -> Ref:
        """An action or function used on a value with no name, by its word alone: a capital for an
        action or function, and a small letter for a model's own function."""
        if word == "Or":                # after a call: the value to use when it fails
            ref = self.hidden_ref(kind, line)
            ref.action = "Or"
            return ref
        dot, name = word[0] == ".", word.lstrip(".")
        small, word = name[0].lower() + name[1:], name[0].upper() + name[1:]
        own = f"{kind}.{word}" in self.functions
        method = own and name == small
        if own and not method and word not in self.functions:
            raise LangError(f"line {line}: write {'' if first else '.'}{small} with a small letter, "
                            f"because it is {kind}'s own function", token=line)
        if dot and not method and word in self.actions:
            raise LangError(f"line {line}: write {word} without a dot, because it is not {kind}'s own function", token=line)
        if not method and (kind in self.models and word != "ToJson" or word not in self.actions
                           or not works_on(word, kind)):
            raise LangError(f"line {line}: {'an' if kind[0] in 'aeiou' else 'a'} {kind} has no {name}", token=line)
        if not method and word not in ACTIONS and word not in self.functions:
            raise LangError(f"line {line}: define {word} above this line before using it here", token=line)
        self.visible(f"{kind}.{word}" if method else word, line)
        effect = last and word in ("DivMod", "Int", "ToDouble", "FromJson") or named and word in ("Add", "Remove")
        if not effect and word not in ANSWERS and word not in self.functions and not method:
            raise LangError(f"line {line}: {word} does not work on an answer; name the answer first", token=line)
        return self.hidden_ref(kind, line, small if method else word)

    def chained(self, node: Node, last: bool = False, earlier: list[Node] | None = None) -> Node:
        """The calls after a call: each works on the answer before it. The last may be an effect.
        On a line of its own a call may also name its answer; those calls go into earlier."""
        while self.linked() and self.peek() not in (*CONDITIONS, *AFTER_CALL):
            if self.peek() == "Each":
                if last:
                    break
                raise LangError(f"line {self.t[self.i][2]}: Each needs its own line", token=self.t[self.i][2])
            _, ref, args, _ = node
            _, word, line = self.next()
            if ref.action in self.actions and ref.action not in ACTIONS and ref.action not in self.functions:
                raise LangError(f"line {line}: define {ref.action} above this line before chaining it", token=line)
            named = self.named_answer(node) if earlier is not None else None
            if named and earlier is not None:
                earlier.append(self.finish_call(node))
                following = copy.copy(named)
                following.action, following.line = self.link(named.type, word, line, last, named=True).action, line
                following.models = self.models
                node = ("answer", following, self.call_args(following), None)
                continue
            check_answer(ref, args, self.functions)
            kind = answer_type(ref, self.functions)
            following = self.link(kind, word, line, last)
            node = ("answer", following, self.call_args(following), node)
        return node

    def call_line(self, node: Node, line: int, earlier: list[Node]) -> Node:
        """The end of a line that is a chain of calls. Each may come last."""
        if self.peek() != "Each":
            if earlier and node[2][-1:] == [("this",)]:
                raise LangError(f"line {line}: name where the last answer goes, as the others on this line do", token=line)
            return self.call_end(self.finish_call(node), line)
        at = self.next()[2]
        named = self.named_answer(node)
        if named:
            earlier.append(self.finish_call(node))
            each = copy.copy(named)
            each.action, each.line = "Each", at
            return self.each(each, at)
        check_answer(node[1], node[2], self.functions)
        first = node
        while first[3] is not None:
            first = first[3]
        return self.each_on(node, answer_type(node[1], self.functions), at, copy.copy(first[1]))

    def each_on(self, start: Node, kind: str, line: int, subject: Ref) -> Node:
        """Each on a list without a name, such as listIntAWhere(Over(1))Each(Twice, listIntB);"""
        hidden = self.hidden_ref(kind, line)
        ref = copy.copy(hidden)
        ref.action = "Each"
        node = self.each(ref, line)
        if node[0] == "map" and node[4] is None:        # this is the list the line starts with
            if not is_list(subject.type):
                raise LangError(f"line {line}: 'this' is unclear here; name the list the answers go to", token=line)
            subject.action = None
            node = (*node[:4], ("ref", subject), *node[5:])
        return ("bind", hidden, start, node)

    def call_args(self, ref: Ref) -> list[Node]:
        """What goes into a call. Where, Every and Any start with a test for every item."""
        if ref.action == "Split":
            return self.split_args()
        if ref.action not in ITEM_TESTS:
            args = self.args()
            if ref.action == "Round" and args and args[0][0] == "lit":
                if type(args[0][1]) is not int or not 1 <= args[0][1] <= 10:
                    raise decimals_wanted(ref)
                ref.action = "RoundTo"
            return args
        self.expect("(")
        out = [self.item_test(ref)]
        while self.peek() != ")":
            self.expect(",")
            if self.peek() != ")":
                out.append(self.expr())
        self.next()
        return out

    def split_args(self) -> list[Node]:
        """Split(newLine, listStringRows), Split(" ", listStringWords) or Split(, listStringLetters)"""
        if self.peek() != "(":
            return [("letters",)]
        self.next()
        line = self.t[self.i][2]
        if self.peek() in (",", ")"):
            out: list[Node] = [("letters",)]
        elif self.peek() == "newLine":
            self.next()
            out = [("newline",)]
        else:
            out = [self.expr()]
            if out[0] == ("lit", ""):
                raise LangError(f"line {line}: to get the letters leave the separator out, as in Split(, listStringLetters)", token=line)
            if out[0][0] == "ref" and is_list(out[0][1].type):
                raise LangError(f"line {line}: say what to split on first: Split(newLine, {out[0][1].path}) for lines, "
                                f"Split(\" \", {out[0][1].path}) for words, or Split(, {out[0][1].path}) for letters", token=line)
        while self.peek() != ")":
            self.expect(",")
            if self.peek() != ")":
                out.append(self.expr())
        self.next()
        return out

    def link_args(self, ref: Ref) -> list[Node]:
        """What goes into an action used by its word alone. Without inputs it needs no brackets."""
        return self.call_args(ref) if self.peek() == "(" or ref.action == "Split" else []

    def named_answer(self, node: Node) -> Ref | None:
        """Where a call in the middle of a line puts its answer, when it says so."""
        _, ref, args, _ = node
        if self.silent(ref):
            return None
        takes = len(self.functions[ref.action][0]) - 2 if ref.action in self.functions else \
            ACTION_RULES[ref.action].counts[0] - 1 if ref.action in ANSWERS else len(args)
        plain = args[-1:] and args[-1][0] == "ref" and not args[-1][1].action
        if ref.action in self.functions and plain and len(args) <= takes:       # with an input left out it may be either
            *inputs, answer = self.functions[ref.action][0][1:]
            word, name = ref.action.split(".")[-1], args[-1][1]
            if name.type != answer.type or needed(inputs) >= len(args):
                return None
            if name.type == inputs[len(args) - 1].type:
                raise LangError(f"line {ref.line}: {name.path} could be {inputs[len(args) - 1].key} or the answer; "
                                f"give {word} all its values here{', with null for one that is missing' if inputs[len(args) - 1].nullable else ''}", token=ref.line)
            return name
        if len(args) != takes + 1:
            return None
        if args[-1] == ("this",):
            raise LangError(f"line {ref.line}: 'this' can only be the last place of a line; name this answer", token=ref.line)
        return args[-1][1] if plain else None

    def item_test(self, ref: Ref) -> Node:
        """Where(Over(10)), or Where(intPrice => intPriceOver(10) and intPriceUnder(50))"""
        kind = element(ref.type)
        _, word, line = self.t[self.i]
        start = self.i
        self.links += 1
        item = Ref(f"{kind}Item", line, (), self.models)
        item.key = item.path = f"_test{self.links}"
        own = f"{kind}.{word[:1].upper()}{word[1:]}" in self.functions and self.peek(1) in ("(", ")", ",")
        if self.peek(1) == "=>":
            item = Ref(word, line, self.actions, self.models)
            if item.type != kind or item.nullable or item.action or item.glob or item.field:
                raise LangError(f"line {line}: the lambda's input must be a plain {kind}", token=line)
            self.next()
            self.next()
            test = self.whole_test()
            self.without_this(start, line, f"use {item.key}, the lambda's own name")
        elif re.match(r"this(?![a-z])", word) or word not in self.actions and self.is_net(word):
            self.each_items.append(item)
            self.next()
            test = self.exact_test(word, line)
            if self.peek() in ("and", "or"):
                test = self.joined(*test)
            self.each_items.pop()
        elif word[:1].isupper() or own:
            self.next()
            if word in CONDITIONS:
                if word == "HasValue":
                    raise LangError(f"line {line}: an item always has a value", token=line)
                tested = copy.copy(item)
                tested.action = word
                test = self.right_values(tested, self.args(), word, line)
            else:
                first = self.link(kind, word, line, first=True)
                first.key = first.path = item.key
                node = self.chained(("answer", first, self.link_args(first), None))
                test = self.answer_tested(node, word, line)
            self.without_this(start, line, "name the item, and use that name")
            if self.peek() in ("and", "or"):
                raise LangError(f"line {line}: to join tests, start each with this, as in {ref.action}(this"
                                f"{'.' * own}{word}(...) {self.peek()} this...)", token=line)
        else:
            raise LangError(f"line {line}: {ref.action} takes a test, as in {ref.action}(Equals(...)) or "
                            f"{ref.action}(thisEquals(...))", token=line)
        item.loop_item = True
        return ("check", item, *test)

    def silent(self, ref: Ref) -> bool:
        """Whether this calls a function that gives nothing back."""
        return ref.action in self.functions and self.functions[ref.action][0][-1].type == NOTHING

    def finish_call(self, node: Node) -> Node:
        """A call on its own: its last place says where the answer goes.
        That is a variable, 'this' for the one the line starts with, or a lambda that uses it."""
        _, ref, args, start = node
        first = node
        while first[3] is not None:
            first = first[3]
        subject = copy.copy(first[1])
        subject.action = None
        args = list(args)
        silent = self.silent(ref)
        gives = not silent and (ref.action in ANSWERS or ref.action not in ACTIONS)
        places = range(1, len(args)) if ref.action == "DivMod" else \
            range(len(args))[-1:] if gives or ref.action in ("Int", "ToDouble", "FromJson") else ()
        for i in places:
            if args[i] == ("this",):
                item = self.each_items[-1].key if self.each_items else self.receiver.key if self.receiver else None
                if subject.key != item and self.mentions_this(args[:i]) or self.mentions_this(start):
                    raise LangError(f"line {ref.line}: 'this' would mean two things here; give the item a name, "
                                    "as in loop(1, 3, intRow)", token=ref.line)
                args[i] = ("ref", copy.copy(subject))
        if args and gives and args[-1][0] == "lambda":
            _, param, effect = args[-1]
            if param.nullable or param.action or param.glob or param.field or param.owner:
                raise LangError(f"line {ref.line}: the lambda's input must be a plain name", token=ref.line)
            check_answer(ref, args[:-1], self.functions)
            hidden = self.hidden_ref(param.type, ref.line)
            for used in refs_in(effect):
                if used.key == param.key and not used.glob and not used.owner:
                    used.key = hidden.key
                    used.path = used.key + (f".{used.field}" if used.field else "")
            if effect[0] == "answer" and not effect[1].piped:
                effect = self.finish_call(effect)
            if effect[0] not in ("print", "change", "stmt", "bind"):
                raise LangError(f"line {ref.line}: after => put something to run, such as "
                                f"printLine {param.key}", token=ref.line)
            return ("bind", hidden, ("answer", ref, args[:-1], start), effect)
        if ref.action == "FromJson" and args and args[-1][0] == "ref" and not args[-1][1].action:
            ref.models = self.models
            json_models(args[-1][1].type, self.models, ref.line)
        if silent:
            args.append(("nothing",))
        call: Node = ("stmt", ref, args, None, None, None)
        if start is None:
            return call
        if ref.action == "Or":          # Or(0, intLeft) sets intLeft to one or the other
            if len(args) != 2 or args[1][0] != "ref" or args[1][1].action:
                raise LangError(f"line {ref.line}: on its own line Or takes the other value and where the answer goes, "
                                "as in Or(0, intLeft)", token=ref.line)
            return ("stmt", args[-1][1], None, ("answer", ref, args[:-1], start), None, None)
        value = copy.copy(ref)
        value.action, value.type = None, answer_type(start[1], self.functions)
        return ("bind", value, start, call)

    def mentions_this(self, node: Any) -> bool:
        return node == ("this",) or isinstance(node, (list, tuple)) and any(map(self.mentions_this, node))

    def each(self, ref: Ref, line: int) -> Node:
        """What to do with every item of a list, optionally after a range:
        Each() { }   Each(intPrice) { }   Each(printLine this + 1);
        Each(Twice, listIntNew);   Each(intP => intP * 2, this);   Each(end, 0, -1) { }"""
        if is_map(ref.type):
            return self.each_entry(ref, line)
        kind = element(ref.type) if is_list(ref.type) else ""
        if not kind:
            raise LangError(f"line {line}: Each works on lists, not on {ref.type}")
        ref = copy.copy(ref)
        self.expect("(")
        span: list[Node] = []
        while True:
            start, word = self.i, self.peek()
            if word == ")":
                return self.each_block(ref, self.hidden_item(kind, line), span, line)
            if word in PRINTS:
                return self.each_printed(ref, kind, span, line)
            if word[:1].isupper() and (word in self.actions or not self.is_net(word)):
                return self.each_called(ref, kind, span, line)
            capital = word[:1].upper() + word[1:]
            if f"{kind}.{capital}" in self.functions and self.peek(1) in (",", ")", "("):
                return self.each_called(ref, kind, span, line)      # the item's own function
            if capital in self.functions and self.peek(1) in (",", ")", "("):
                raise LangError(f"line {line}: write {capital} with a capital here, as in Each({capital}, printLine)",
                                token=line)
            starts, uses, places = self.first_place()
            if starts and (span or places < 3) or uses and places == 2:
                return self.each_this(ref, kind, span, word, line)
            value = self.expr()
            if value[0] == "lambda":
                return self.each_lambda(ref, kind, span, value, start, line)
            if self.peek() == ")" and value[0] == "ref":
                return self.each_block(ref, value[1], span, line)
            if span or self.peek() != ",":
                raise LangError(f"line {line}: Each takes a name and a block, printLine, a function or a lambda, as in "
                                f"Each({kind}One => {kind}One, {kind_list(kind)}New)", token=line)
            self.next()
            span = [value, self.expr()]
            if self.peek() != ",":
                raise LangError(f"line {line}: a range is first, last and step, as in Each(end, 0, -1)", token=line)
            self.next()
            span.append(self.expr())
            if span[2] == ("lit", 0):
                raise LangError(f"line {line}: the step cannot be 0", token=line)
            if self.peek() != ")":
                self.expect(",")

    def each_entry(self, ref: Ref, line: int) -> Node:
        """mapIntAgesEach(stringName, intAge) { }"""
        kind = element(ref.type)
        args = self.args() if self.peek(1) in (")",) or self.t[self.i + 1][1][:6] == "string" else []
        names = [arg[1] for arg in args if arg[0] == "ref"]
        if len(args) != 2 or len(names) != 2 or self.peek() != "{":
            raise LangError(f"line {line}: Each on a map takes two names and a block, as in Each(stringKey, {kind}Value) {{ ... }}; "
                            "for one of them use Keys() or Values()", token=line)
        key, item = names
        if key.type != "string" or key.nullable or key.action or key.glob or key.field or key.owner or key.key == item.key:
            raise LangError(f"line {line}: the first name must be a plain string of its own", token=line)
        key.loop_item = True
        ref = copy.copy(ref)
        ref.action = None
        return ("entries", ref, key, item, self.item_block(item, kind, line, {key.key}), line)

    def each_block(self, ref: Ref, item: Ref, span: list[Node], line: int) -> Node:
        self.expect(")")
        if self.peek() == "untilMax":
            raise LangError(f"line {line}: Each does not take untilMax", token=line)
        if self.each_inside:
            raise LangError(f"line {line}: an Each inside another takes no block; give the outer one the block", token=line)
        if self.peek() != "{":
            raise LangError(f"line {line}: say what to do with each item, as in Each() {{ ... }} or Each(printLine);",
                            token=line)
        return ("stmt", ref, [("ref", item), *span], None, None, self.item_block(item, element(ref.type), line))

    def each_printed(self, ref: Ref, kind: str, span: list[Node], line: int) -> Node:
        """Each(printLine this + "!"); without a value, as in Each(printLine), it prints the item."""
        item = self.hidden_item(kind, line)
        item.loop_item = True
        if self.peek(1) == ")":
            shown: Node = ("print", ("this",), line, self.next()[1] == "printLine")
        else:
            self.each_items.append(item)
            shown = self.print_statement()
            self.each_items.pop()
        self.expect(")")
        self.each_end()
        return ("stmt", ref, [("ref", item), *span], None, None, [shown])

    def first_place(self) -> tuple[bool, bool, int]:
        """Whether the next value starts with this or uses it, and how many values the brackets hold."""
        depth, count, uses, i = 0, 1, False, self.i
        if self.peek(1) == "=>":
            return False, False, 0
        while depth >= 0 and self.t[i][0] != "eof":
            text = self.t[i][1] if self.t[i][0] != "str" else ""
            depth += (text in ("(", "{")) - (text in (")", "}"))
            uses = uses or count == 1 and re.match(r"this(?![a-z])", text) is not None
            count += depth == 0 and text == ","
            i += 1
        return re.match(r"this(?![a-z])", self.peek()) is not None, uses, count

    def each_end(self) -> None:
        if not self.each_inside:
            self.expect(";")

    def each_this(self, ref: Ref, kind: str, span: list[Node], word: str, line: int) -> Node:
        """Each(this.stringName, listStringNames); or Each(this.listStringPlayersEach(printLine));"""
        item = self.hidden_item(kind, line)
        item.loop_item = True
        self.each_items.append(item)
        inner = self.ref(word, line) if re.match(r"this(?![a-z])", word) and word != "this" and not self.is_net(word) else None
        if inner and inner.action == "Each":
            self.next()
            before, self.each_inside = self.each_inside, True
            node = self.each(inner, line)
            self.each_inside = before
            self.each_items.pop()
            if node[0] == "map" and (node[4] is None or node[4][0] != "print"):
                raise LangError(f"line {line}: each pass would replace the answers of the one before; join the lists "
                                f"first, as in Each({word.removesuffix('Each')}, {inner.type}All)", token=line)
            self.expect(")")
            self.each_end()
            return ("stmt", ref, [("ref", item), *span], None, None, [node])
        value = self.expr()
        self.each_items.pop()
        if value[0] in ("setthis", "lambda", "change", "end"):
            raise LangError(f"line {line}: Each takes a value here; to do something, use a {{ }} block", token=line)
        return self.each_answers(ref, item, value, span, word, line)

    def each_called(self, ref: Ref, kind: str, span: list[Node], line: int) -> Node:
        """Each(Shout, listStringLoud); each item goes to Shout."""
        word, at = self.next()[1:]
        item = self.hidden_item(kind, line)
        item.loop_item = True
        first = self.link(kind, word, at, first=True)
        first.key = first.path = item.key
        start = self.i
        node = self.chained(("answer", first, self.link_args(first), None))
        self.without_this(start, line, "name the item in a lambda or the loop outside, and use that name")
        if self.silent(node[1]):
            self.expect(")")
            self.each_end()
            return ("stmt", ref, [("ref", item), *span], None, None, [self.finish_call(node)])
        check_answer(node[1], node[2], self.functions)
        return self.each_answers(ref, item, node, span, word, line)

    def each_lambda(self, ref: Ref, kind: str, span: list[Node], node: Node, start: int, line: int) -> Node:
        """Each(intP => intP * 2, listIntNew); or, to do something: Each(intP => printLine intP);"""
        _, item, body = node
        if item.type != kind or item.nullable or item.action or item.glob or item.field or item.owner:
            raise LangError(f"line {line}: the lambda's input must be a plain {kind}", token=line)
        self.without_this(start, line, f"use {item.key}, the lambda's own name")
        item.loop_item = True
        if self.peek() != ")":
            if body[0] in ("print", "change", "setthis", "lambda"):
                raise LangError(f"line {line}: after => give a value, or leave out where the answers go", token=line)
            return self.each_answers(ref, item, body, span, f"{item.key} => ...", line)
        if body[0] == "answer" and not body[1].piped:
            body = self.finish_call(body)
        if body[0] not in ("print", "change", "stmt", "bind"):
            self.each_answers(ref, item, body, span, f"{item.key} => ...", line)
        self.expect(")")
        self.each_end()
        return ("stmt", ref, [("ref", item), *span], None, None, [body])

    def each_answers(self, ref: Ref, item: Ref, value: Node, span: list[Node], what: str, line: int) -> Node:
        """The last place takes the answers: a list, this for the same list, print or printLine."""
        if self.peek() == ")":
            raise LangError(f"line {line}: say where the answers go, as in Each({what}, printLine) or "
                            f"Each({what}, {kind_list(element(ref.type))}New)", token=line)
        self.expect(",")
        out: Node | None
        if self.peek() in PRINTS:
            out = ("print", self.next()[1] == "printLine")
        else:
            out = self.expr()
            if out == ("this",):
                out = None
            elif out[0] != "ref" or out[1].action or not is_list(out[1].type):
                raise LangError(f"line {line}: the answers go to a list, this, print or printLine", token=line)
        self.expect(")")
        self.each_end()
        source = copy.copy(ref)
        source.action = None
        return ("map", source, item, value, out, span or None, line)

    def without_this(self, start: int, line: int, advice: str) -> None:
        if any(re.match(r"this(?![a-z])", text) for _, text, _ in self.t[start:self.i]):
            raise LangError(f"line {line}: 'this' is unclear here; {advice}", token=line)

    def hidden_item(self, kind: str, line: int) -> Ref:
        item = Ref(f"{kind}Item", line, (), self.models)
        self.links += 1
        item.key = item.path = f"_each{self.links}"
        return item

    def item_block(self, item: Ref, kind: str, line: int, names: set[str] | None = None) -> Block:
        """The body of a loop; its current item is 'this' and owns scoped values."""
        if item.type != kind or item.nullable or item.action or item.glob or item.field or item.owner:
            raise LangError(f"line {line}: the item must be a plain {kind}")
        item.loop_item = True
        self.each_items.append(item)
        self.start_owner(item.key, {item.key, *(names or ())})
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

    def not_misplaced(self, ref: Ref) -> None:
        """Reject intATrim(...), where Trim is only for text."""
        why = misplaced(ref.type, ref.path.split(".")[-1])
        if why:
            raise LangError(f"line {ref.line}: {why}", token=ref.line)

    def changed(self, ref: Ref, word: str) -> Node:
        """stringLine("Total: ", +intTotal) starts fresh; intTotal(+5, *2) changes it."""
        first = self.peek(1)
        if first in STEPS:
            return ("change", ref, self.whole_steps(self.steps(("ref", ref), word), ref.type, word, ref.line), first)
        if first == ")":
            self.not_misplaced(ref)
            raise LangError(f"line {ref.line}: {word}() needs a value, as in {word}(...)", token=ref.line)
        self.expect("(")
        start = self.atom()
        if ref.type == "string" and not (start[0] == "lit" and isinstance(start[1], str)):
            start = ("math", "join", ("lit", ""), start)
        if self.peek() != ")":
            self.expect(",")
        return ("change", ref, self.whole_steps(self.steps(start, word, opened=True), ref.type, word, ref.line), None)

    def whole_steps(self, node: Node, kind: str, word: str, line: int) -> Node:
        """An int cannot be divided in place, because the answer may have a fraction."""
        step = node
        while kind == "int" and step[0] == "math":
            if step[1] == "/":
                raise LangError(f"line {line}: / can give a fraction, so say how to round: "
                                f"{word} = {word} / ... | Round;", token=line)
            step = step[2]
        return node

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
        if kind != "word" or word in WORDS or word == "if" or self.peek(1) == ";" or word.split(".")[0] in self.libs:
            return self.expr()
        self.next()
        ref, args = self.exact_test(word, line)
        if self.peek() in ("and", "or"):
            ref, args = self.joined(ref, args)
        return ("is", ref, args)

    def exact_test(self, word: str, line: int) -> tuple[Any, list[Node]]:
        ref, args = self.test(word, word, line)
        if self.peek() == "|":
            raise LangError(f"line {line}: write 'or' between two tests, not '|'", token=line)
        return self.right_values(ref, args, word, line)

    def right_values(self, ref: Any, args: list[Node], word: str, line: int) -> tuple[Any, list[Node]]:
        if not isinstance(ref, Calculation) and ref.action and len(args) != CONDITIONS[ref.action]:
            raise LangError(f"line {line}: wrong number of values for {word}", token=line)
        if ref.action == "Within":
            low, high = map(constant, args[-2:])
            if low is not None and high is not None and low > high:
                raise LangError(f"line {line}: {LOW_FIRST}, as in Within({display(high)}, {display(low)})", token=line)
        return ref, args

    def test(self, word: str, name: str, line: int) -> tuple[Any, list[Node]]:
        """One test, such as thisOver(3) or intAOver(3)."""
        if name != "this" and self.is_net(name):
            found = self.external(name, line)
            assert found is not None
            return self.tested(found, type_of(found, self.functions, "int"), word, line)
        if self.peek() == "(" and self.peek(1) in (*STEPS, ")") and (
                name == "this" or not self.ref(name, line).action):
            return self.test_steps(word, name, line)
        ref = self.ref(name, line)
        if ref.action and ref.action not in CONDITIONS and self.peek() == "(":
            return self.answer_test(word, ref, line)
        if ref.type == "bool" and not ref.action and self.peek() != "(":
            return ref, []              # a bool is a test by itself
        if ref.action not in CONDITIONS:
            raise LangError(f"line {line}: '{word}' needs to end in "
                            "Over, Under, Equals, Not or HasValue")
        args = self.args()
        for arg in args:
            if arg[0] == "null":
                raise nothing_here(arg, self.functions)
        if ref.type == "bool" and ref.action == "Not" and args and args[0][0] == "lit":
            name = word[:-3].rstrip(".")
            raise LangError(f"line {line}: a bool is already a test, so write {name + 'Equals(false)' if args[0][1] else name}", token=line)
        if ref.type == "bool" and ref.action == "Equals" and args[:1] == [("lit", True)]:
            raise LangError(f"line {line}: a bool is already a test, so write {word[:-6].rstrip('.')}", token=line)
        return ref, args

    def answer_test(self, word: str, ref: Ref, line: int) -> tuple[Calculation, list[Node]]:
        """if(intWalletWithdraw(30)Over(50)): a test on an answer. A bool answer is a test by itself."""
        return self.answer_tested(self.chained(("answer", ref, self.call_args(ref), None)), word, line)

    def answer_tested(self, node: Node, word: str, line: int) -> tuple[Calculation, list[Node]]:
        last = node[1]
        if last.action in self.actions and last.action not in ACTIONS and last.action not in self.functions:
            raise LangError(f"line {line}: define {last.action} above this line before testing its answer", token=line)
        if last.action not in ANSWERS and last.action not in self.functions:
            raise LangError(f"line {line}: '{word}' needs to end in Over, Under, Equals, Not or HasValue", token=line)
        return self.tested(node, answer_type(last, self.functions), word, line)

    def tested(self, node: Node, kind: str, word: str, line: int) -> tuple[Calculation, list[Node]]:
        """The test after an answer of this type. A bool is a test by itself."""
        if not self.linked():
            if is_list(kind):
                raise LangError(f"line {line}: test a list with Any, Every or Length", token=line)
            if is_map(kind):
                raise LangError(f"line {line}: test a map with Has or Length", token=line)
            if kind != "bool":
                raise LangError(f"line {line}: follow the answer with a test, as in {word}(...)Equals(...)", token=line)
            return Calculation("True", line), [node]
        _, action, at = self.next()
        if action in AFTER_CALL:
            raise LangError(f"line {at}: {FAILED_PLACE}", token=at)
        args = self.args()
        if action == "HasValue" and may_give_nothing(node, self.functions):
            if args:
                raise LangError(f"line {at}: HasValue takes nothing", token=at)
            return Calculation(action, line), [node]
        if action not in ("Equals", "Not", "Over", "Under", "Near", "Within"):
            raise LangError(f"line {at}: an answer always has a value, so test it with Equals, Over or Under", token=at)
        if len(args) != CONDITIONS[action]:
            raise LangError(f"line {at}: wrong number of values for {action}", token=at)
        if action == "Not" and kind == "bool" and args[0][0] == "lit":
            raise LangError(f"line {at}: a bool is already a test, so {'write Equals(false)' if args[0][1] else 'leave out Not(false)'}", token=at)
        if action == "Equals" and kind == "bool" and args == [("lit", True)]:
            raise LangError(f"line {at}: a bool is already a test, so leave out Equals(true)", token=at)
        return Calculation(action, line), [node, *args]

    def test_steps(self, word: str, name: str, line: int) -> tuple[Calculation, list[Node]]:
        """if(intA(+2, *3, %5)Equals(0)): the variable itself does not change."""
        subject = None if name == "this" else self.ref(name, line)
        left = self.steps(("ref", subject) if subject else ("this",), word)
        action = self.next()[1]
        if action not in ("Equals", "Not", "Over", "Under", "Near", "Within"):
            raise LangError(f"line {line}: follow the steps with Equals, Over or Under, "
                            f"as in {word}(%3)Equals(0)", token=line)
        if left[0] != "math":
            raise LangError(f"line {line}: there are no steps, so write {word}{action}(...)", token=line)
        args = self.args()
        if len(args) != CONDITIONS[action]:
            raise LangError(f"line {line}: {action} takes {'one value' if CONDITIONS[action] == 1 else 'two values'} "
                            "after steps, then a { } block", token=line)
        return Calculation(action, line), [left, *args]

    def joined(self, ref: Any, args: list[Node]) -> tuple[Joined, list[Node]]:
        """The rest of: if(this(%3)Equals(0) and this(%5)Equals(0)) { }"""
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
            if plain[0].isupper() and not self.is_net(word):
                raise LangError(f"line {at}: write {plain[0].lower()}{plain[1:]} after '{got}', "
                                f"not {word}", token=at)
            tests.append(("test", *self.exact_test(word, at)))
        return Joined(joiner, first), tests

    def whole_test(self) -> tuple[Any, list[Node]]:
        """What stands in the brackets of an if: one test, or several joined with and / or."""
        kind, word, line = self.next()
        if kind != "word" or word in WORDS or word in PRINTS:
            raise LangError(f"line {line}: an if needs a test, such as if(intAgeOver(17))", token=line)
        if word[0].isupper() and not self.is_net(word):
            raise LangError(f"line {line}: write {word[0].lower()}{word[1:]} inside if( )", token=line)
        ref, args = self.exact_test(word, line)
        return self.joined(ref, args) if self.peek() in ("and", "or") else (ref, args)

    def chain(self) -> Node:
        """if(test) { } elseIf(test) { } else { }"""
        branches: list[Any] = []
        otherwise: Block | None = None
        while True:
            _, word, line = self.next()
            if word == "else":
                if self.peek() == "(":
                    raise LangError(f"line {line}: write else {{ ... }} here", token=line)
                otherwise = self.braces(line)
            else:
                self.expect("(")
                ref, args = self.whole_test()
                if self.peek() == ",":
                    raise LangError(f"line {line}: to do something, write if(...) {{ ... }}; an if with a comma "
                                    "picks a value, so it goes after = or print", token=line)
                self.expect(")")
                if self.peek() != "{":
                    raise LangError(f"line {line}: follow the test with a {{ }} block", token=line)
                branches.append((ref, args, self.braces(line)))
            following = self.peek()
            if re.match(r"elseIf[A-Z]", following):
                self.old_if()
            if following in ("Else", "ElseIf"):
                raise LangError(f"line {line}: after a }} write {following[0].lower()}{following[1:]}", token=line)
            if word == "else" or following not in ("else", "elseIf"):
                self.check_enum_cases(branches, otherwise)
                check_reachable(branches)
                return ("if", branches, otherwise)

    def pick(self) -> Node:
        """if(test, value)ElseIf(test, value)Else(value): the value of the first test that holds."""
        branches: list[Any] = []
        while True:
            line = self.t[self.i][2]
            self.expect("(")
            ref, args = self.whole_test()
            if self.peek() != ",":
                raise LangError(f"line {line}: put the value after the test, as in if(..., 1)Else(2)", token=line)
            self.next()
            branches.append((ref, args, self.picked(line)))
            _, word, at = self.next()
            if word == "Else":
                self.expect("(")
                otherwise = self.picked(at)
                break
            if word in ("else", "elseIf"):
                raise LangError(f"line {at}: after a ) write {word[0].upper()}{word[1:]}", token=at)
            if word != "ElseIf":
                raise LangError(f"line {at}: end with Else(...), so there is always a value", token=at)
        self.check_enum_cases(branches, [])
        check_reachable(branches)
        return ("pick", branches, otherwise)

    def picked(self, line: int) -> Node:
        value = self.expr()
        if value[0] == "null":
            raise LangError(f"line {line}: an if with a comma always gives a value; to leave a name empty, use a {{ }} block", token=line)
        if value[0] in ("setthis", "lambda", "change", "end"):
            raise LangError(f"line {line}: an if with a comma picks a value; to do something, use a {{ }} block", token=line)

        def nested(node: Any) -> bool:
            return isinstance(node, (list, tuple)) and (node[:1] == ("pick",) or any(map(nested, node)))

        if nested(value):
            raise LangError(f"line {line}: one value if cannot hold another; use ElseIf, or give the inner one a name",
                            token=line)
        self.expect(")")
        return value

    def old_if(self) -> NoReturn:
        _, word, line = self.t[self.i]
        head = "elseIf" if word.startswith("else") else "if"
        name = word[len(head)].lower() + word[len(head) + 1:]
        inside = name + ("(...)" if self.peek(1) == "(" else "")
        raise LangError(f"line {line}: put the test in brackets: {head}({inside})", token=line)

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

    def ref(self, word: str, line: int) -> Ref:
        if word.endswith("Print") and self.peek() == "(" and not any(
                name.endswith("Print") for name in (*self.actions, *self.functions)):
            raise LangError(f"line {line}: write printLine {word[:-5].rstrip('.')};", token=line)
        old = re.match(r"(?:global)?[lL]ist[A-Z]\w*?\.?(For|ForUpdate)$", word)
        if old and self.peek() == "(" and not any(word.endswith(name) for name in self.actions if name.endswith(old[1])):
            raise LangError(f"line {line}: write {word[:-len(old[1])].rstrip('.')}Each(...) instead of {old[1]}", token=line)
        owner: str | None = None
        if "::" in word:
            owner, word = word.split("::")
        if re.match(r"self(?![a-z0-9_])", word):
            raise LangError(f"line {line}: self only works in a function of a model", token=line)
        if self.self_type and not self.each_items and re.match(r"this[A-Z.]", word):
            raise LangError(f"line {line}: write self{word[4:]}; this is the item of a loop", token=line)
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
        if self.self_type and ref.key == f"{self.self_type}Self":
            ref.key = "self"
            ref.path = ref.key + (f".{ref.field}" if ref.field else "")
        if ref.action:
            self.visible(ref.action, line)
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
                and ref.action not in ACTIONS and not (isinstance(ref.fields, Fields) and ref.fields.sql):
            raise LangError(f"line {line}: put {ref.action} inside model {ref.type} "
                            "and call it with '.'")
        if ref.action == "Add" and not is_list(ref.type):
            raise LangError(f"line {line}: write {re.sub(r'[.]?Add$', '', word)}"
                            f"{'(key, value)' if is_map(ref.type) else '(+...)'}; Add is for lists", token=line)
        if ref.glob:
            self.globals.append(ref)
        return ref

    def args(self) -> list[Node]:
        self.expect("(")
        out = []
        while self.peek() != ")":
            out.append(self.expr())
            if self.peek() != ")":
                self.expect(",")
        self.next()
        return out

    def expr(self) -> Node:
        left = self.sum()
        while self.peek() == "|":
            left = self.piped(left)
        if self.peek() in ("=", "=>"):
            op = self.next()[1]
            right = self.print_statement() if op == "=>" and self.peek() in PRINTS else self.expr()
            if op == "=":
                if left != ("this",):
                    raise LangError("inside (), only 'this' can be assigned with '='")
                return ("setthis", right)
            if left[0] != "ref" or left[1].action:
                raise LangError("a lambda starts with a name, like intPrice => ...")
            return ("lambda", left[1], right)
        return left

    def piped(self, left: Node) -> Node:
        """intPrice * 90 / 100 | Round: the whole calculation on the left goes into the action on the right."""
        self.next()
        _, word, line = self.next()
        if left[0] not in ("math", "lit", "pick", "answer", "ref", "this", "net"):
            raise LangError(f"line {line}: | works on a calculation", token=line)
        if word in CONDITIONS or not re.fullmatch(r"[A-Za-z]\w*", word):
            raise LangError(f"line {line}: put an action after |, as in | Round", token=line)
        if word[0].islower() and re.match(r"(this|[a-z]+\??)[A-Z]", word):
            raise LangError(f"line {line}: write 'or' between two tests, not '|'", token=line)
        if word[0].islower():
            raise LangError(f"line {line}: write {word[0].upper()}{word[1:]} after |, with a capital", token=line)
        if left[0] == "net":
            raise LangError(f"line {line}: | is for calculations; an answer can use {word} directly, as in {left[5]}{word}()", token=line)
        if left[0] in ("ref", "this") or left[0] == "answer" and not left[1].piped:
            name = "the answer" if left[0] == "answer" else "this" if left[0] == "this" else left[1].path
            inputs = "" if word in ANSWERS and word not in ("AtLeast", "AtMost", "Atan2", "Or") else "..."
            direct = "without |" if left[0] == "answer" else f"as in {name}{word}({inputs})"
            raise LangError(f"line {line}: | is for calculations; {name} can use {word} directly, {direct}", token=line)
        within = self.each_items[-1].type if self.each_items else self.receiver.type if self.receiver else "int"
        ref = self.link(type_of(left, self.functions, within), word, line)
        ref.piped = True
        brackets = self.peek() == "("
        args = self.link_args(ref)
        if brackets:
            if args in ([], [("letters",)]):
                raise LangError(f"line {line}: write | {word} without brackets when nothing goes in", token=line)
        check_answer(ref, args, self.functions)
        if self.peek() in STEPS:
            raise LangError(f"line {line}: | takes everything on its left; to go on calculating, put brackets around it, "
                            f"as in (... | {word}) {self.peek()} ...", token=line)
        if self.peek() in AFTER_CALL:
            self.expect(";")
        if self.linked():
            raise LangError(f"line {line}: put | before {self.peek()} too", token=line)
        return ("answer", ref, args, left)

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
            if self.linked():
                raise LangError(f"line {line}: write | {self.peek().lstrip('.')} after a calculation, as in "
                                "intPrice / 2 | Round", token=line)
            return inner
        if text == "this":
            if self.receiver and self.receiver.nullable and not self.each_items:
                raise LangError(f"line {line}: {self.receiver.key} may be missing, so write its name instead of this, and check it first", token=line)
            if self.peek() != "(":
                return ("this",)
            if self.peek(1) not in STEPS:
                raise LangError(f"line {line}: write this = ...; or start with a step, as in this(+...)",
                                token=line)
            kind = self.each_items[-1].type if self.each_items else "int"
            return ("setthis", self.whole_steps(self.steps(("this",), "this"), kind, "this", line))
        if text == "end":
            return ("end",)
        if text == "newLine":
            raise LangError(f"line {line}: newLine only goes in Split, as in stringPageSplit(newLine, listStringRows)", token=line)
        if text == "if":
            return self.pick()
        if re.fullmatch(r"if[A-Z]\w*", text):
            self.i -= 1
            self.old_if()
        if text in WORDS:
            return ("lit", WORDS[text])
        if text == NOTHING:
            return ("null", line)
        if text in (*PRINTS, "fail"):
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
            if not ref.action and self.peek() == "(" and self.peek(1) not in STEPS:
                self.not_misplaced(ref)
            if self.changes(ref):
                return self.changed(ref, text)
            args = self.call_args(ref) if self.peek() == "(" else None
            if ref.action and args is not None:
                return self.chained(("answer", ref, args, None))
            if args is not None and not ref.action:
                raise LangError(f"line {line}: " + (f"to take one value out write {text}At(...)" if is_list(ref.type) or is_map(ref.type)
                                else f"{text}(...) needs its own line, above this one"), token=line)
            return ("ref", ref)
        raise LangError(f"line {line}: unexpected '{text or 'end of file'}'")
