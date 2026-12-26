"""Writes C#. The rules are checked in compiler.py."""

from typing import Any
from core.values import element, is_list
from core.types import Functions

CS_TYPE = {"int": "int", "string": "string"}
null = "null"
DEFAULT = {"int": "0", "string": '""'}

HELPERS = r'''
static class Rt
{
    public static List<int> Indexes(int count, (int Start, int End, int Step) r)
    {
        var result = new List<int>();
        if (count == 0) return result;
        long start = r.Start == -1 ? count - 1 : r.Start;
        long end = r.End == -1 ? count - 1 : r.End;
        if (r.Step == 0) throw new Exception("step must not be 0");
        for (long i = start; r.Step > 0 ? i <= end : i >= end; i += r.Step)
        {
            if (i < 0 || i >= count) throw new Exception("range goes outside the list");
            result.Add((int)i);
        }
        return result;
    }
    public static int Divide(int a, int b)
    {
        if (b == 0) throw new DivideByZeroException("cannot divide by 0");
        return checked((int)(((long)a - Remainder(a, b)) / b));
    }
    public static int Remainder(int a, int b)
    {
        if (b == 0) throw new DivideByZeroException("cannot take a remainder by 0");
        long r = (long)a % b;
        return (int)(r != 0 && r < 0 != b < 0 ? r + b : r);
    }
    public static int? ToInt(string text) =>
        System.Text.RegularExpressions.Regex.IsMatch(text.Trim(), @"^[+-]?[0-9]+\z")
        && int.TryParse(text.Trim(), out var n) ? n : null;
    public static string Show<T>(List<T> list) => "[" + string.Join(", ", list) + "]";
    public static int Length(string s) => s.EnumerateRunes().Count();
}
'''


depth, close = 2, ["}"]
pass_line: list[str] = []
read_line = 'Console.ReadLine() ?? ""'


def cs_type(kind: str) -> str:
    if is_list(kind):
        return f"List<{cs_type(element(kind))}>"
    return CS_TYPE.get(kind, "M_" + kind)
def prop(key: str) -> str: return "f_" + key.replace("?", "OrNull")
def field(name: str, key: str) -> str: return f"{name}.{prop(key)}"


def declare(name: str, kind: str, nullable: bool) -> str:
    if nullable:
        return f"{cs_type(kind)}? {name} = null;"
    return f"{cs_type(kind)} {name} = {DEFAULT.get(kind, f'new {cs_type(kind)}()')};"


def create(model: str, values: list[Any]) -> str:
    inside = ", ".join(f"{prop(k)} = {v}" for k, v in values)
    return f"new {cs_type(model)} {{ {inside} }}"


def enum_value(name: str, member: str) -> str:
    return f"{cs_type(name)}.{member}"


def check_enum(name: str, kind: str) -> str:
    return (f"if (!Enum.IsDefined(typeof({cs_type(kind)}), {name})) "
            f"throw new ArgumentOutOfRangeException(nameof({name}));")


def enum_type(name: str, members: tuple[str, ...]) -> list[str]:
    return [f"enum {cs_type(name)} {{ {', '.join(members)} }}"]


def method_header(method: str, params: list[Any]) -> str:
    args = ", ".join(f"{cs_type(p.type)}{'?' if p.argument_default is not None else ''} {p.key}"
                     for p in params[:-1])
    return f"{cs_type(params[-1].type)} {method}({args})"


def interface(name: str, methods: Any) -> list[str]:
    return [f"interface {cs_type(name)}", "{",
            *[f"    {method_header(m, ps)};" for m, ps in methods.items()], "}"]


def model(name: str, fields: Any, api: Any, library: bool) -> list[str]:
    lines, shown = [], []
    for key, (default, _) in fields.items():
        kind = "int" if key.startswith("int") else "string"
        value = "null" if default is None else string(default) if kind == "string" else str(default)
        q = "?" if "?" in key else ""
        lines.append(f"    public {kind}{q} {prop(key)} {{ get; set; }} = {value};")
        label = key.split("?")[-1] if q else key[len(kind):]
        part = f'(({prop(key)}){".ToString()" if q and kind == "int" else ""} ?? "null")'
        if q and kind == "int":
            part = f'({prop(key)}?.ToString() ?? "null")'
        elif not q:
            part = prop(key)
        shown.append(f'"{label}=" + {part}')
    title = name[0].upper() + name[1:]
    text = ' + ", " + '.join(shown)
    parent = ""
    if api:
        parent = " : " + cs_type(fields.implements)
        host = "NameLangApi" if library else "Program"
        for method, params in api.methods.items():
            args = ", ".join(["this with { }", *[p.key for p in params[:-1]]])
            lines.append(f"    public {method_header(method, params)} => {host}.fn_{name}_{method}({args});")
    return [f"record {cs_type(name)}{parent}", "{", *lines,
            f'    public override string ToString() => "{title}(" + {text} + ")";', "}"]


def prompt(code: str) -> str: return f"Console.Write({code});"
def declare_range(name: str) -> str: return f"(int Start, int End, int Step) {name}_range = (0, -1, 1);"
def local(name: str, code: str) -> str: return f"var {name} = {code};"
def assign(name: str, code: str) -> str: return f"{name} = {code};"
def initialize(name: str, kind: str) -> str:
    return f"{name} ??= {DEFAULT.get(kind, f'new {cs_type(kind)}()')};"
def append(name: str, code: str) -> str: return f"{name}.Add({code});"
def open(header: str) -> list[str]: return [header, "{"]
def if_(test: str) -> str: return f"if ({test})"
def else_if(test: str) -> str: return f"else if ({test})"
else_ = "else"
def until_header(n: str, count: str, test: str) -> str:
    return f"for (int tries{n} = 0, max{n} = {count}; tries{n} < max{n} && !({test}); tries{n}++)"
def until_check(test: str) -> list[str]: return []
def loop(i: str, items: str) -> str: return f"foreach (var {i} in Rt.Indexes({items}.Count, {items}_range))"
def count(n: str, first: str, last: str) -> str:
    return f"for (long i{n} = {first}, last{n} = {last}; i{n} <= last{n}; i{n}++)"
def count_item(n: str) -> str: return f"(int)i{n}"
def value(name: str, kind: str) -> str: return name + (".Value" if kind == "int" else "!")
def copy(code: str, kind: str) -> str: return f"new {cs_type(kind)}({code})" if is_list(kind) else f"({code} with {{ }})"
def list_of(items: str, kind: str) -> str: return f"new {cs_type(kind)} {{ " + ", ".join(items) + " }"
def math(op: str, a: str, b: str, kind: str) -> str:
    if op in ("/", "%"):
        return f"Rt.{'Divide' if op == '/' else 'Remainder'}({a}, {b})"
    return f"({a} {op} {b})"
def text(code: str) -> str: return f"({code}).ToString()"
def has_value(name: str) -> str: return f"{name} != null"
def equals(a: str, b: str, kind: str) -> str: return f"{a}.SequenceEqual({b})" if is_list(kind) else f"{a} == {b}"
def show(code: str, kind: str) -> str: return f"Console.WriteLine({f'Rt.Show({code})' if is_list(kind) else code});"
def to_int(code: str) -> str: return f"Rt.ToInt({code})"
def or_(name: str, fallback: str) -> str: return f"{name} ?? {fallback}"
def length(code: str, kind: str) -> str: return f"{code}.Count" if is_list(kind) else f"Rt.Length({code})"
def total(action: str, code: str) -> str: return f"{code}.{action}()"
def give_back(name: str) -> str: return f"return {name};"
def contract_error(message: str) -> str: return f"throw new ArgumentException({string(message)});"
def joined(word: str, tests: list[str]) -> str: return {"and": " && ", "or": " || "}[word].join(tests)
def any_failed(tests: list[str]) -> str: return " || ".join(tests)


def function(name: str, params: list[tuple[str, str, bool]], result: Any, lines: list[str]) -> list[str]:
    head = ", ".join(f"{cs_type(kind)}{'?' if optional else ''} {p}"
                     for p, kind, optional in params)
    return [f"    internal static {cs_type(result)} {name}({head})", "    {",
            "        checked", "        {", *["    " + line for line in lines],
            "        }", "    }"]


def string(text: str) -> str:
    return '"' + "".join(
        "\\" + c if c in '\\"' else c if 32 <= ord(c) < 127 else f"\\U{ord(c):08x}"
        for c in text) + '"'


def wrap(lines: list[str], functions: Functions, types: list[str], library: bool = False) -> str:
    entry = ["internal static class NameLangApi", "{"] if library else [
        "class Program", "{", "    static void Main()", "    {",
        "        checked", "        {", *["    " + line for line in lines], "        }", "    }"]
    return "\n".join([
        "// Generated from a .nl file. Edit that instead.",
        "#nullable enable",
        "using System;", "using System.Collections.Generic;",
        "using System.Linq;", "using System.Text;", "",
        *entry,
        *[line for f in functions for line in f],
        "}", *[line for t in types for line in t], HELPERS])
