"""Writes Python. The rules are checked in compiler.py."""

from typing import Any
from core.values import is_list
from core.types import Functions, Value

DEFAULT = {"int": "0", "string": '""'}
null = "None"

HELPERS = '''import re
from dataclasses import dataclass, replace


def i32(n):
    if not -2**31 <= n < 2**31:
        raise OverflowError("int overflow")
    return n


def remainder(a, b):
    if b == 0:
        raise ZeroDivisionError("cannot take a remainder by 0")
    return a % b


def divide(a, b):
    if b == 0:
        raise ZeroDivisionError("cannot divide by 0")
    return i32(a // b)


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
    if type(value) is not kind:
        raise TypeError(f"the library gave {value!r}, not {kind.__name__}")
    return value


def show_list(items):
    return "[" + ", ".join(map(str, items)) + "]"


def indexes(count, bounds):
    start, end, step = bounds
    if count == 0:
        return []
    start = count - 1 if start == -1 else start
    end = count - 1 if end == -1 else end
    result = list(range(start, end + (1 if step > 0 else -1), step))
    if any(i < 0 or i >= count for i in result):
        raise IndexError("range goes outside the list")
    return result
'''

depth, pass_line = 1, ["pass"]
close: list[str] = []
read_line = "read_line()"


def cls(kind: str) -> str: return "M_" + kind
def default(kind: str) -> str: return "[]" if is_list(kind) else DEFAULT.get(kind, f"{cls(kind)}()")
def prop(key: str) -> str: return "f_" + key.replace("?", "OrNull")
def field(name: str, key: str) -> str: return f"{name}.{prop(key)}"
def declare(name: str, kind: str, nullable: bool) -> str:
    return f"{name} = {'None' if nullable else default(kind)}"


def create(model: str, values: list[Any]) -> str:
    return f"{cls(model)}({', '.join(f'{prop(k)}={v}' for k, v in values)})"


def enum_value(name: str, member: str) -> str:
    return f"{cls(name)}.{member}"


def enum_type(name: str, members: tuple[str, ...]) -> list[str]:
    return ["from enum import Enum", f"class {cls(name)}(Enum):",
            *[f"    {m} = {i}" for i, m in enumerate(members)],
            "    def __str__(self): return self.name", ""]


def interface(name: str, methods: Any) -> list[str]:
    return ["from typing import Protocol", f"class {cls(name)}(Protocol):",
            *[f"    def {m}(self{''.join(', ' + p.key for p in ps[:-1])}): ..."
              for m, ps in methods.items()], ""]


def model(name: str, fields: Any, api: Any, library: bool) -> list[str]:
    lines, shown = [], []
    for key, (default, _) in fields.items():
        kind = "int" if key.startswith("int") else "str"
        lines.append(f"    {prop(key)}: {kind} = {default!r}")
        label = key.split("?")[-1] if "?" in key else key[3 if kind == "int" else 6:]
        shown.append(f"{label}={{'null' if self.{prop(key)} is None else self.{prop(key)}}}")
    title = name[0].upper() + name[1:]
    if api:
        for method, params in api.methods.items():
            args = "".join(", " + p.key for p in params[:-1])
            lines.append(f"    def {method}(self{args}):")
            lines.append(f"        return fn_{name}_{method}(replace(self){args})")
    return ["@dataclass", f"class {cls(name)}:", *lines, "",
            "    def __str__(self):", f'        return f"{title}({", ".join(shown)})"', "", ""]
def prompt(code: str) -> str: return f'print({code}, end="", flush=True)'
def handler(name: str) -> str: return f"def {name}(*_):"
def shared(names: list[str]) -> str: return "nonlocal " + ", ".join(names)
def from_library(code: str, kind: str) -> Value: return f"from_library({code}, {'int' if kind == 'int' else 'str'})"
def declare_range(name: str) -> str: return f"{name}_range = (0, -1, 1)"
def local(name: str, code: str) -> str: return f"{name} = {code}"
def assign(name: str, code: str) -> str: return f"{name} = {code}"
def initialize(name: str, kind: str) -> str:
    return f"if {name} is None: {name} = {default(kind)}"
def append(name: str, code: str) -> str: return f"{name}.append({code})"
def open(header: str) -> list[str]: return [header]
def if_(test: str) -> str: return f"if {test}:"
def else_if(test: str) -> str: return f"elif {test}:"
else_ = "else:"
def until_header(n: str, count: str, test: str) -> str: return f"for tries{n} in range({count}):"
def until_check(test: str) -> list[str]: return [f"if {test}:", "    break"]
def loop(i: str, items: str) -> str: return f"for {i} in indexes(len({items}), {items}_range):"
def count(n: str, first: str, last: str) -> str: return f"for i{n} in range({first}, {last} + 1):"
def count_item(n: str) -> str: return f"i{n}"
def value(name: str, kind: str) -> str: return name
def copy(code: str, kind: str) -> str: return f"list({code})" if is_list(kind) else f"replace({code})"
def list_of(items: str, kind: str) -> str: return "[" + ", ".join(items) + "]"
def math(op: str, a: str, b: str, kind: str) -> str:
    if op in ("/", "%"):
        return f"{'divide' if op == '/' else 'remainder'}({a}, {b})"
    return f"i32({a} {op} {b})" if kind == "int" else f"({a} {op} {b})"
def text(code: str) -> str: return f"str({code})"
def has_value(name: str) -> str: return f"{name} is not None"
def equals(a: str, b: str, kind: str) -> str: return f"{a} == {b}"
def show(code: str, kind: str) -> str: return f"print(show_list({code}))" if is_list(kind) else f"print({code})"
def to_int(code: str) -> str: return f"to_int({code})"
def or_(name: str, fallback: str) -> str: return f"({fallback} if {name} is None else {name})"
def length(code: str, kind: str) -> str: return f"len({code})"
def total(action: str, code: str) -> str: return f"i32(sum({code}))" if action == "Sum" else f"max({code})"
def give_back(name: str) -> str: return f"return {name}"
def contract_error(message: str) -> str: return f"raise ValueError({string(message)})"
def joined(word: str, tests: list[str]) -> str: return f" {word} ".join(tests)
def any_failed(tests: list[str]) -> str: return " or ".join(tests)


def function(name: str, params: list[tuple[str, str, bool]], result: Any, lines: list[str]) -> list[str]:
    return [f"def {name}({', '.join(p for p, _, _ in params)}):", *lines, ""]
def string(text: str) -> str: return repr(text)


def wrap(lines: list[str], functions: Functions, types: list[str], libs: dict[str, Any]) -> str:
    imports = []
    for local, (module, member) in libs.items():
        if member:
            imports.append(f"from {module} import {member} as {local}")
        else:
            imports.append(f"import {module} as {local}")
    return "\n".join(["# Generated from a .nl file. Edit that instead.", HELPERS, *imports, "",
                      *[line for t in types for line in t],
                      *[line for f in functions for line in f],
                      "def main():", *(lines or ["    pass"]), "", "",
                      'if __name__ == "__main__":', "    main()", ""])
