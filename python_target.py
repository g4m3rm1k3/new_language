"""Writes Python. The rules are checked in compiler.py."""

import inspect
import re
from typing import Any
from core import reading, sql as database
from core.helpers import only_used
from core.nodes import INVERSE
from core.values import element, EnumDef, EnumValue, Fields, is_group, is_list, is_map, KINDS, label, number_text, Record, round_to as round_to_source, snake, NOTHING
from core.types import Functions, Models, Value

DEFAULT = {"int": "0", "string": '""', "double": "0.0", "bool": "False"}
null = "None"

# Only the ones a program uses are written.
HELPERS = '''def item_at(items, at):
    if not 0 <= at < len(items):
        raise IndexError(f"there is no item {at} in a list of {len(items)}; the first is 0")
    return items[at]


def map_at(items, key):
    if key not in items:
        raise Failure(f'there is no "{key}" in the map')
    return items[key]


def text_upper(text):
    return text.upper() if text.isascii() else "".join(c.upper() if len(c.upper()) == 1 else c for c in text)


def text_lower(text):
    return text.lower() if text.isascii() else "".join(c.lower() if len(c.lower()) == 1 else c for c in text)


def text_before(text, part):
    if part not in text:
        raise Failure(f'there is no "{part}" in the text')
    return text[:text.index(part)]


def text_after(text, part):
    if part not in text:
        raise Failure(f'there is no "{part}" in the text')
    return text[text.index(part) + len(part):]


def show_map(items):
    return "{" + ", ".join(f"{key}: {text(item)}" for key, item in items.items()) + "}"


def text_split(text, by):
    if by == "":
        raise ValueError("cannot split on an empty text; leave it out to get the letters")
    return text.split(by) if text else []


def text_lines(text):
    found = re.split("\\r\\n|\\n|\\r", text)
    return found[:-1] if found[-1] == "" else found


def or_any(call, fallback):
    try:
        return call()
    except Exception:
        return fallback()


def or_value(value, fallback):
    return fallback() if value is None else value


def copy_or_null(value):
    return None if value is None else value.copy()


def or_else(call, fallback):
    try:
        return call()
    except Failure:
        return fallback()


def int32(n):
    if not -2**31 <= n < 2**31:
        raise OverflowError("int overflow")
    return n


def remainder(a, b):
    if b == 0:
        raise ZeroDivisionError("cannot take a remainder by 0")
    return a % b


def quotient(a, b):
    if b == 0:
        raise ZeroDivisionError("cannot divide by 0")
    return int32(a // b)


def fin(x):
    if not math.isfinite(x):
        raise OverflowError("double overflow")
    return x


def divide(a, b):
    if b == 0:
        raise ZeroDivisionError("cannot divide by 0")
    return fin(a / b)


def within(value, low, high):
    if low > high:
        raise ValueError("Within takes the lower value first")
    return low <= value <= high


def square_root(x):
    if x < 0:
        raise ValueError("cannot take the square root of a negative number")
    return math.sqrt(x)


def round_half_up(x):
    return int32(math.floor(x) + (x - math.floor(x) >= 0.5))


ROUND_TO


def total(items):
    result = 0.0
    for item in items:
        result += item
    return fin(result)


def to_double(text):
    text = text.strip()
    if not re.fullmatch(r"[+-]?([0-9]+(\\.[0-9]*)?|\\.[0-9]+)([eE][+-]?[0-9]+)?", text):
        return None
    x = float(text)
    return x if math.isfinite(x) else None


NUMBER_TEXT


def text(value):
    if isinstance(value, float):
        return number_text(value)
    return "null" if value is None else str(value).lower() if isinstance(value, bool) else str(value)


def read_line():
    try:
        return input()
    except EOFError:
        return ""


def to_int(text):
    text = text.strip()
    if not re.fullmatch(r"[+-]?[0-9]+", text):
        return None
    n = int(text)
    return n if -2**31 <= n < 2**31 else None


def from_library(value, kind):
    if kind is float and type(value) is int:
        value = float(value)
    if type(value) is not kind:
        raise TypeError(f"the library gave {value!r}, not {kind.__name__}")
    return value


def show_list(items):
    return "[" + ", ".join(text(item) for item in items) + "]"


def indexes(count, bounds):
    start, end, step = bounds
    if step == 0:
        raise ValueError("the step cannot be 0")
    if count == 0:
        return []
    start = count - 1 if start == -1 else start
    end = count - 1 if end == -1 else end
    result = list(range(start, end + (1 if step > 0 else -1), step))
    if any(i < 0 or i >= count for i in result):
        raise IndexError("range goes outside the list")
    return result
'''

HELPERS = HELPERS.replace("ROUND_TO", inspect.getsource(round_to_source).strip())
HELPERS = HELPERS.replace("NUMBER_TEXT", inspect.getsource(number_text).strip())
HELPERS += "\n\n".join("\n" + inspect.getsource(helper) for helper in (*reading.SHARED, *reading.FUNCTIONS))
HELPERS += '''


def sql_text(file):
    return pathlib.Path(__file__).with_name(file).read_text(encoding="utf-8")


''' + "\n\n".join("\n" + inspect.getsource(helper) for helper in database.FUNCTIONS)
LIBRARIES = ("contextlib", "dataclasses", "decimal", "json", "math", "pathlib", "re", "sqlite3", "threading", "typing")
FUNCTIONS = {part[4:part.index("(")]: part.strip() + "\n\n\n" for part in re.split(r"\n+(?=def )", HELPERS)}

depth, pass_line = 1, ["pass"]
close: list[str] = []
read_line = "read_line()"


def cls(kind: str) -> str: return "M_" + kind
def default(kind: str) -> str: return "[]" if is_list(kind) else "{}" if is_map(kind) else DEFAULT.get(kind, f"{cls(kind)}()")
def prop(key: str) -> str: return "f_" + key.replace("?", "OrNull")
def property_names(model: str, fields: Fields, methods: list[str]) -> dict[str, str]:
    return {key: prop(key) for key in fields}
def declare(name: str, kind: str, nullable: bool) -> str:
    return f"{name} = {'None' if nullable else default(kind)}"


def start(name: str, kind: str, nullable: bool, code: str) -> str: return f"{name} = {bare(code)}"


def create(model: str, values: list[Any]) -> str:
    return f"{cls(model)}({', '.join(f'{k}={v}' for k, v in values)})"


def enum_value(name: str, member: str) -> str:
    return f"{cls(name)}.{member}"


def enum_type(name: str, members: tuple[str, ...], library: bool = False) -> list[str]:
    return ["from enum import Enum", f"class {cls(name)}({'str, ' if library else ''}Enum):",
            *[f"    {m} = {string(m) if library else i}" for i, m in enumerate(members)],
            f"    def __str__(self): return self.{'value' if library else 'name'}", ""]


def interface(name: str, methods: Any, library: bool = False) -> list[str]:
    return ["from typing import Protocol", f"class {cls(name)}(Protocol):",
            *[f"    def {m}(self{''.join(', ' + p.code for p in ps[:-1])}): ..."
              for m, ps in methods.items()], ""]


class Joined(str):
    """Text made with +, in brackets. More text may be added inside them."""


def bare(code: str) -> str:
    """Code that stands alone, so text needs no brackets around it."""
    return code[1:-1] if isinstance(code, Joined) else code


def json_names(fields: Fields) -> str:
    return " ".join(label(key) + "?" * optional for key, (_, optional) in fields.items())


def model(name: str, fields: Fields, api: Any, library: bool, methods: dict[str, Any], bodies: list[list[str]]) -> list[str]:
    """bodies holds the functions of the model, when the class has them itself."""
    lines, shown, copies = [], [], []
    for key, (default, _) in fields.items():
        kind, own = fields.types[key], fields.names[key]
        empty = " | None" if "?" in key or default is None else ""
        if is_list(kind):
            lines.append(f"    {own}: {hint(kind) if library else 'list'} = field(default_factory=list)")
        elif is_map(kind):
            lines.append(f"    {own}: {hint(kind) if library else 'dict'} = field(default_factory=dict)")
        elif isinstance(default, Record):
            lines.append(f"    {own}: {cls(kind)}{empty} = field(default_factory={cls(kind)})")
        elif isinstance(default, EnumValue):
            lines.append(f"    {own}: {cls(kind)}{empty} = {enum_value(kind, default.name)}")
        else:
            lines.append(f"    {own}: {hint(kind)}{empty} = {default!r}")
        if is_group(kind) or isinstance(default, Record):
            copies.append(copy("self." + own, kind))
        else:
            copies.append("self." + own)
        shown.append(f"{label(key)}={{{'show_list' if is_list(kind) else 'show_map' if is_map(kind) else 'text'}(self.{own})}}")
    title = "Row" if fields.title else name[0].upper() + name[1:]
    if library and not fields.sql:
        lines.append(f'    json_names = "{json_names(fields)}"')
    if api and not library:
        for method, params in api.methods.items():
            args = "".join(", " + p.code for p in params[:-1])
            lines.append(f"    def {method}(self{args}):")
            lines.append(f"        return fn_{name}_{method}(self.copy(){args})")
    if fields.sql:
        path = f'"{name}.sql", self.{fields.names["stringFile"]}'
        lines += [*([""] if library else []), "    def together(self):", f"        return sql_together({path})", *([""] if library else []),
                  "    def close(self):", f"        sql_book({path}, close=True)"]
    if library:
        lines += [line for body in bodies for line in ("", *("    " + line if line else line for line in body))]
    if fields.rules:
        lines += ["", "    def __setattr__(self, name, value):"]
        for key, rules in fields.rules.items():
            lines.append(f"        if name == {string(fields.names[key])}{' and value is not None' if '?' in key else ''}:")
            for rule in rules:
                lines += [f"            if value {INVERSE[rule.op]} {rule.bound}:", f"                {fail(string(rule.reason(key)))}"]
        lines += ["        super().__setattr__(name, value)"]
    return ["@dataclass", f"class {cls(name)}:", *lines, "",
            "    def copy(self):", f"        return {cls(name)}({', '.join(copies)})", "",
            "    def __str__(self):", f'        return f"{title}({", ".join(shown)})"', "", ""]
def prompt(code: str) -> str: return f'print({code}, end="", flush=True)'
def handler(name: str) -> str: return f"def {name}(*_):"
def shared(names: list[str]) -> str: return "nonlocal " + ", ".join(names)
def from_library(code: str, kind: str) -> Value: return f"from_library({code}, {KINDS[kind].__name__})"
def local(name: str, code: str) -> str: return f"{name} = {bare(code)}"
def run(code: str) -> str: return code
def assign(name: str, code: str) -> str: return f"{name} = {bare(code)}"
def initialize(name: str, kind: str) -> str:
    return f"if {name} is None: {name} = {default(kind)}"
def append(name: str, code: str) -> str: return f"{name}.append({code})"
def extend(name: str, code: str) -> str: return f"{name}.extend({code})"
def open(header: str) -> list[str]: return [header]
def if_(test: str) -> str: return f"if {test}:"
def else_if(test: str) -> str: return f"elif {test}:"
else_ = "else:"
def until_header(n: str, count: str, test: str) -> str: return f"for tries{n} in range({count}):"
def until_check(test: str) -> list[str]: return [f"if {test}:", "    break"]
def loop(i: str, items: str, bounds: str) -> str:
    return f"for {i} in indexes(len({items}), {bounds}):"
def count(n: str, first: str, last: str) -> str: return f"for i{n} in range({first}, {last} + 1):"
def count_item(n: str) -> str: return f"i{n}"
def value(name: str, kind: str) -> str: return name
def where_(items: str, name: str, test: str) -> str: return f"[{name} for {name} in {items} if {test}]"
def every_(items: str, name: str, test: str) -> str: return f"all({test} for {name} in {items})"
def any_(items: str, name: str, test: str) -> str: return f"any({test} for {name} in {items})"
def once(code: str) -> str: return f"({code[1:-1]})"
def each_(items: str, name: str, answer: str, many: bool) -> str:
    """[player for team in teams for player in team.players]"""
    return f"[{name}_one for {name} in {items} for {name}_one in {answer}]" if many else f"[{answer} for {name} in {items}]"
def copy(code: str, kind: str) -> str:
    if code.startswith(("[", "{", "list(")):
        return code         # already a list of its own
    return f"list({code})" if is_list(kind) else f"dict({code})" if is_map(kind) else f"{code}.copy()"
def copy_or_null(code: str) -> str: return f"copy_or_null({code})"
def map_of(pairs: list[tuple[str, str]], kind: str) -> str: return "{" + ", ".join(f"{k}: {v}" for k, v in pairs) + "}"
def map_put(name: str, key: str, code: str) -> str: return f"{name}[{key}] = {code}"
def map_at(items: str, key: str) -> str: return f"map_at({items}, {key})"
def map_or(items: str, key: str, fallback: str) -> str: return f"{items}.get({key}, {fallback})"
def map_has(items: str, key: str) -> str: return f"({key} in {items})"
def map_keys(items: str) -> str: return f"list({items})"
def map_values(items: str) -> str: return f"list({items}.values())"
def map_remove(items: str, key: str) -> str: return f"{items}.pop({key}, None)"
def entries(items: str, key: str, item: str, pair: str) -> tuple[str, str, str]:
    """The loop over a map, and where its two names get their value."""
    return f"for {key}, {item} in list({items}.items()):", key, item
def list_of(items: str, kind: str) -> str: return "[" + ", ".join(items) + "]"
def math(op: str, a: str, b: str, kind: str) -> str:
    if kind == "string":
        return b if a == "''" else Joined(f"({bare(a)} + {b})")
    if op in ("/", "%"):
        return f"{'divide' if op == '/' else 'remainder'}({a}, {b})"
    return f"int32({a} {op} {b})" if kind == "int" else f"fin({a} {op} {b})" if kind == "double" else f"({a} {op} {b})"
def quotient(a: str, b: str) -> str: return f"quotient({a}, {b})"
def widen(code: str) -> str: return f"float({code})"
def truth(value: bool) -> str: return str(value)
def within(value: str, low: str, high: str) -> str: return f"within({value}, {low}, {high})"
def near(value: str, other: str, limit: str) -> str: return f"abs({value} - {other}) <= {limit}"
def maths(action: str, values: list[str], kind: str) -> str:
    inside = ", ".join(values)
    if action in ("AtLeast", "AtMost"):
        return f"{'max' if action == 'AtLeast' else 'min'}({inside})"
    if action == "Abs":
        return f"int32(abs({inside}))" if kind == "int" else f"abs({inside})"
    if action in ("Floor", "Ceiling"):
        return f"int32(math.{'floor' if action == 'Floor' else 'ceil'}({inside}))"
    return f"{ {'Sqrt': 'square_root', 'Round': 'round_half_up'}.get(action, 'math.' + action.lower())}({inside})"
def worded(action: str, code: str, part: str = "") -> str:
    """An action on text. part is what it looks for."""
    if action in ("Upper", "Lower"):
        return f"text_{action.lower()}({code})"
    if action in ("Before", "After"):
        return f"text_{action.lower()}({code}, {part})"
    if action == "Has":
        return f"({part} in {code})"
    names = {"Trim": "strip", "RemoveStart": "removeprefix", "RemoveEnd": "removesuffix"}
    return f"{code}.{names.get(action, action.lower())}({part})"
def item_at(items: str, at: str) -> str: return f"item_at({items}, {at})"
def text_split(code: str, how: str, by: str, many: bool) -> str:
    def split(text: str) -> str:
        return f"text_lines({text})" if how == "newline" else f"list({text})" if how == "letters" else f"text_split({text}, {by})"
    return f"[piece for each in {code} for piece in {split('each')}]" if many else split(code)
def json_read(kind: str, models: Models, value: str) -> str:
    """The call that reads one JSON value. value is the JSON and where it stands."""
    if is_map(kind):
        return f"json_map({json_function(element(kind), models)}, {value})"
    if is_list(kind):
        return f"json_list({json_function(element(kind), models)}, {value})"
    return f"json_enum({cls(kind)}, {value})" if isinstance(models.get(kind), EnumDef) else f"{json_function(kind, models)}({value})"
def json_function(kind: str, models: Models) -> str:
    if is_group(kind) or isinstance(models.get(kind), EnumDef):
        return f"lambda value, at: {json_read(kind, models, 'value, at')}"
    if kind in models and models[kind].whole:
        return f"json_model({cls(kind)})"
    return f"read_{cls(kind)}" if kind in models else f"json_{reading.PLAIN[kind]}"
def from_json(code: str, kind: str, models: Models) -> str: return json_read(kind, models, f'json_value({code}), ""')
def json_plain(code: str, kind: str, models: Models) -> str:
    """The value as dicts and lists."""
    one = element(kind) if is_group(kind) else kind
    if not isinstance(models.get(one), Fields):
        return code
    if models[one].whole:
        return f"json_plain({code})"
    return f"{{key: write_{cls(one)}(item) for key, item in {code}.items()}}" if is_map(kind) else \
        f"[write_{cls(one)}(item) for item in {code}]" if is_list(kind) else f"write_{cls(one)}({code})"
def to_json(code: str, kind: str, models: Models) -> str: return f"json_write({json_plain(code, kind, models)})"
def json_writer(name: str, fields: Fields, models: Models) -> list[str]:
    return [f"def write_{cls(name)}(value):", "    return {",
            *[f"        {string(snake(label(key)))}: {json_plain('value.' + fields.names[key], fields.types[key], models)}," for key in fields],
            "    }", "", ""]
def sql(book: str, path: str, name: str, values: dict[str, str], gives: bool, kind: str, models: Models, empty: bool = False) -> str:
    """The call that runs a query of a database, and reads what it gives."""
    inside = ", ".join(f'"{key}": {value}' for key, value in values.items())
    call = f'("{book}.sql", {path}, "{name}", {{{inside}}}'
    if not gives:
        return f"sql_change{call})"
    found = models[book].sql.names.get(name)
    names = f", {found}" if found else ""
    rows, one = f"sql_rows{call}, {database.special(kind, models)}{names})", element(kind) if is_list(kind) else kind
    if empty:
        return f'json_or_null({json_function(one, models)}, sql_one({rows} or [None]), "")' if isinstance(models.get(one), Fields) else \
            f'json_or_null({json_function(one, models)}, *sql_cell(sql_one({rows} or [(("", None),)])))'
    if isinstance(models.get(one), Fields):
        return f'json_list({json_function(one, models)}, {rows}, "")' if is_list(kind) else f'{json_function(one, models)}(sql_one({rows}), "")'
    return f"[{json_read(one, models, '*sql_cell(row)')} for row in {rows}]" if is_list(kind) else json_read(one, models, f"*sql_cell(sql_one({rows}))")
def together(book: str, owner: str, path: str, library: bool) -> str:
    return f"with {owner}.together():" if library else f'with sql_together("{book}.sql", {owner}.{path}):'
def start_value(fields: Fields, key: str) -> str:
    """What a field that may be left out starts with."""
    first, kind = fields[key][0], fields.types[key]
    return default(kind) if is_group(kind) else enum_value(kind, first.name) if isinstance(first, EnumValue) else repr(first)


def json_reader(name: str, fields: Fields, models: Models) -> list[str]:
    lines = [f"def read_{cls(name)}(value, at):",
             f"    found = json_fields(value, at, {string('row' if fields.title else name)}, {[label(k) for k in fields]}, "
             f"{[label(k) for k, (_, optional) in fields.items() if not optional]})"]
    if fields.needs:        # an empty one would break a rule, so fill it before the rules look
        ready = [f"{fields.names[key]}={start_value(fields, key)}" for key, (_, optional) in fields.items() if optional]
        lines += [f"    made = {cls(name)}.__new__({cls(name)})", *([f"    vars(made).update({', '.join(ready)})"] if ready else [])]
    else:
        lines.append(f"    made = {cls(name)}()")
    for key in fields:
        value, kind = f"*found[{string(label(key))}]", fields.types[key]
        read = f"json_or_null({json_function(kind, models)}, {value})" if "?" in key else json_read(kind, models, value)
        lines.append(f"    if {string(label(key))} in found:")
        if key in fields.rules:
            lines += [f"        value_read = {read}", "        try:", f"            made.{fields.names[key]} = value_read",
                      "        except Failure as why:", f"            raise json_rule(found[{string(label(key))}][1], why) from None"]
        else:
            lines.append(f"        made.{fields.names[key]} = {read}")
    return [*lines, "    return made", "", ""]
def to_double(code: str) -> str: return f"to_double({code})"
def text(code: str, kind: str) -> str:
    return f"text({code})" if kind in ("double", "bool") else f"str({code})"
def pick(tests: list[str], values: list[str]) -> str:
    return "(" + "".join(f"{value} if {test} else " for test, value in zip(tests, values)) + values[-1] + ")"
def has_value(name: str) -> str: return f"{name} is not None"
def differs(a: str, b: str, kind: str) -> str: return f"{a} != {b}"
def round_to(code: str, places: int) -> str: return f"round_to({code}, {places})"
def equals(a: str, b: str, kind: str) -> str: return f"{a} == {b}"
def show(code: str, kind: str, ends: bool) -> str:
    code = f"show_list({code})" if is_list(kind) else f"show_map({code})" if is_map(kind) else f"text({code})" if kind in ("double", "bool") else code
    return f"print({code})" if ends else f'print({code}, end="")'
def to_int(code: str) -> str: return f"to_int({code})"
def or_(name: str, fallback: str) -> str: return f"({fallback} if {name} is None else {name})"
def length(code: str, kind: str) -> str: return f"len({code})"
def total(action: str, code: str, kind: str) -> str:
    return f"max({code})" if action == "Max" else f"total({code})" if kind == "double" else f"int32(sum({code}))"
def give_back(name: str) -> str: return f"return {name}"
try_ = "try:"
def hold(name: str, kind: str) -> str: return ""       # a name needs no declaration
def caught(name: str, anything: bool = False) -> str:
    kind = "Exception" if anything else "Failure"
    return f"except {kind} as {name}:" if name else f"except {kind}:"
def reason(name: str) -> str: return f"str({name})"
def fail(why: str, line: int = 0) -> str: return f"raise Failure({bare(why)})" + (f"  # line {line}" if line else "")
def or_failed(call: str, fallback: str, anything: bool = False) -> str:
    return f"or_{'any' if anything else 'else'}(lambda: {call}, lambda: {fallback})"
def or_empty(call: str, fallback: str, fails: bool) -> str:
    """The value to use when there is no answer, or when the call fails."""
    return f"or_value({or_failed(call, null) if fails else call}, lambda: {fallback})"
def joined(word: str, tests: list[str]) -> str: return f" {word} ".join(tests)
def any_failed(tests: list[str]) -> str: return " or ".join(tests)


def function(name: str, params: list[tuple[str, str, bool]], result: Any, lines: list[str], library: bool = False) -> list[str]:
    if library:         # other Python calls it, so say what goes in and out
        head = ", ".join(p if p == "self" else f"{p}: {hint(kind)}{' | None' if optional else ''}{' = None' if all(later for _, _, later in params[i:]) else ''}"
                         for i, (p, kind, optional) in enumerate(params))
        return [f"def {name}({head}) -> {hint(result.type)}{' | None' if result.nullable else ''}:", *lines, *([] if params and params[0][0] == "self" else ["", ""])]
    return [f"def {name}({', '.join(p for p, _, _ in params)}):", *lines, ""]
def hint(kind: str) -> str:
    if kind == NOTHING:
        return "None"
    return f"dict[str, {hint(element(kind))}]" if is_map(kind) else f"list[{hint(element(kind))}]" if is_list(kind) else KINDS[kind].__name__ if kind in KINDS else cls(kind)
def string(text: str) -> str: return repr(text)


# How a program uses a helper. NAME is where its name goes.
CALLED = r"(?<![\w.])NAME\(|(?<=json_list\()NAME\b|(?<=json_or_null\()NAME\b|(?<=json_map\()NAME\b"
FAILS = re.compile(r"\b(raise|except) Failure\b")
def with_failure(helpers: str, code: str) -> str:
    if not FAILS.search(helpers + code):
        return helpers
    return f'class Failure(ValueError):\n    """What a .nl program can handle with Failed or Or."""\n\n\n{helpers}'
def helper_module(names: set[str]) -> str:
    """The Python file with the helpers that the files of a project share."""
    code = with_failure(only_used(FUNCTIONS, "".join(f"{name}(\n" for name in names), CALLED), "raise Failure" if "Failure" in names else "")
    needed = [f"import {name}\n" for name in LIBRARIES if re.search(rf"(?<![\w.]){name}\.", code)]
    return "# Used by the files made from .nl files here. Written again by every build.\n" + "".join(needed) + "\n\n" + code.rstrip() + "\n"
def wrap(lines: list[str], functions: Functions, types: list[str], libs: dict[str, Any], library: bool = False, shared: str = "") -> str:
    """shared is the module that has the helpers, when they are not written here."""
    imports = []
    for local, (module, member) in libs.items():
        if member:
            imports.append(f"from {module} import {member} as {local}")
        else:
            imports.append(f"import {module} as {local}")
    code = "\n".join([*[line for t in types for line in t],
                      *[line for f in functions for line in f],
                      *([] if library else ["def main():", *(lines or ["    pass"]), "", "",
                                            'if __name__ == "__main__":', "    main()", ""])])
    if shared:
        found = [name for name in FUNCTIONS if re.search(CALLED.replace("NAME", name), code)]
        found += ["Failure"] if FAILS.search(code) else []
        imports += [f"from {shared} import {', '.join(sorted(found))}"] if found else []
        helpers = ""
    else:
        helpers = with_failure(only_used(FUNCTIONS, code, CALLED), code)
    needed = [f"import {name}" for name in LIBRARIES if re.search(rf"(?<![\w.]){name}\.", helpers + code)]
    if "@dataclass" in code:
        used = [name for name in ("dataclass", "field") if re.search(rf"(?<![\w.]){name}\b", code)]
        needed.append(f"from dataclasses import {', '.join(used)}")
    later = ["from __future__ import annotations"] if library and "\n    def " in code else []     # a class may name itself
    top = "\n".join(["# Generated from a .nl file. Edit that instead.", *later, *needed, *imports])
    return top + "\n\n\n" + helpers + code
