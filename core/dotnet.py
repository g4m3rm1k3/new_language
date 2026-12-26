"""The names of .NET, read from the .NET that is installed.

They are read once and kept in the .namelang folder of the user's home folder.
"""
import difflib
import functools
import json
import pathlib
import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterable
from typing import Any

from core.source import LangError
from core.values import element, is_list

HOME = pathlib.Path.home() / ".namelang"
READER = pathlib.Path(__file__).with_name("dotnet_names.cs")
PROJECT = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net{version}</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>{implicit}</ImplicitUsings>
    <SatelliteResourceLanguages>en</SatelliteResourceLanguages>
  </PropertyGroup>
</Project>
"""
# What a .NET answer becomes: the NL type, and the C# that turns one into the other.
ANSWERS = {**{kind: (kind, "{}") for kind in ("string", "int", "double", "bool")},
           **dict.fromkeys(("long", "short", "byte", "sbyte", "uint", "ulong", "ushort"), ("int", "(int){}")),
           **dict.fromkeys(("float", "decimal"), ("double", "(double){}")), "char": ("string", "{}.ToString()")}
LISTS = r"System\.Collections\.Generic\.(?:List|IEnumerable|IList|ICollection|IReadOnlyList|IReadOnlyCollection)"
WAITS = re.compile(r"System\.Threading\.Tasks\.(?:Value)?Task(?:<(.*)>)?")
FULL = {"string": "System.String", "int": "System.Int32", "double": "System.Double", "bool": "System.Boolean",
        "long": "System.Int64", "char": "System.Char", "decimal": "System.Decimal", "float": "System.Single",
        "byte": "System.Byte"}


class Net(str):
    """The type of a .NET object. It reads as its short name, such as FileInfo."""
    code: str       # as C# writes it, such as System.IO.FileInfo

    def __new__(cls, code: str) -> "Net":
        value = super().__new__(cls, re.sub(r"\b[A-Z]\w*\.(?=\w)", "", code))
        value.code = code
        return value


def run(*command: str) -> str:
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise LangError("a program that uses .NET needs the .NET SDK, from https://dot.net") from None
    if done.returncode:
        raise LangError(f"could not read the names of .NET: {(done.stdout + done.stderr).strip()[-500:]}")
    return done.stdout


@functools.cache
def folder() -> pathlib.Path:
    """Where the names are, reading them first when this is the first time."""
    stamp = f"{READER.stat().st_size}"      # a changed reader reads them again
    kept = HOME / "names"
    if (kept / "stamp").is_file() and (kept / "stamp").read_text().split("\n")[0] == stamp:
        return kept
    version = ".".join(run("dotnet", "--version").split(".")[:2])
    HOME.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=HOME) as made:
        at = pathlib.Path(made)
        (at / "reader").mkdir()
        (at / "names").mkdir()
        shutil.copy(READER, at / "reader" / "Program.cs")
        (at / "reader/reader.csproj").write_text(PROJECT.format(version=version, implicit="enable"))
        run("dotnet", "build", str(at / "reader/reader.csproj"), "-o", str(at / "out"), "--nologo", "-v", "q")
        run("dotnet", str(at / "out/reader.dll"), str(at / "names"))
        (at / "names/stamp").write_text(f"{stamp}\n{version}")
        try:
            if kept.exists():
                shutil.rmtree(kept)
            (at / "names").rename(kept)
        except OSError:                     # another check finished first
            if not (kept / "stamp").is_file():
                raise
    return kept


def version() -> str:
    return (folder() / "stamp").read_text().split("\n")[1]


@functools.cache
def names(space: str) -> dict[str, Any] | None:
    """Everything in one namespace, or None when there is no such namespace."""
    path = folder() / f"{space}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def spaces(word: str) -> list[str]:
    """The namespaces that have this name, the shortest first."""
    return sorted(json.loads((folder() / "names.json").read_text(encoding="utf-8")).get(word, []), key=len)


def described(code: str) -> dict[str, Any] | None:
    """What .NET says about a type, given as C# writes it."""
    code = FULL.get(code, code)
    space = code
    while "." in space:
        space = space.rpartition(".")[0]
        found = names(space)
        if found is not None:
            return found.get(code[len(space) + 1:])
    return None


def close(word: str, known: Iterable[str]) -> str:
    """; did you mean ReadAllText?"""
    lower = {k.lower(): k for k in known}
    found = difflib.get_close_matches(word.lower(), lower, 1, 0.7)
    return f"; did you mean {lower[found[0]]}?" if found else ""


def waited(code: str) -> tuple[str, str]:
    """A Task is waited for, so the next line always has its answer."""
    m = WAITS.fullmatch(code)
    return (m[1] or "void", "{}.GetAwaiter().GetResult()") if m else (code, "{}")


def answer(code: str) -> tuple[str, str, bool]:
    """The NL type of a .NET answer, the C# that turns it into that, and whether its type allows null."""
    empty = code.endswith("?")
    code = code.removesuffix("?")
    if code in ANSWERS:
        kind, how = ANSWERS[code]
        if empty and how != "{}":
            how = how.replace(f"({kind})", f"({kind}?)").replace("}.", "}?.")
        return kind, how, empty
    inside = re.fullmatch(rf"(\w+)\[\]|{LISTS}<(\w+)>", code)
    kind = (inside[1] or inside[2]) if inside else ""
    if kind in ("string", "int", "double", "bool"):
        return f"list{kind[0].upper()}{kind[1:]}", "{}.ToList()", empty
    return Net(code), "{}", empty


def fits(kind: str, literal: Any, code: str) -> tuple[int, str] | None:
    """How well a value goes into an input of this C# type (0 is exactly), and the C# that puts it there."""
    if code.endswith("?"):
        inner = fits(kind, literal, code[:-1])
        return inner and (inner[0] + 1, inner[1])
    if code == "object":
        return 9, "{}"
    if isinstance(kind, Net):
        if kind.code == code:
            return 0, "{}"
        about = described(kind.code)
        return (1, "{}") if about and code in about["bases"] else None
    if is_list(kind):
        inside = re.fullmatch(rf"(\w+)(\[\])|{LISTS}<(\w+)>", code)
        if not inside or (inside[1] or inside[3]) != element(kind):
            return None
        return (1, "{}.ToArray()") if inside[2] else (0, "{}")
    if kind == code:
        return 0, "{}"
    if kind == "int" and code in ("long", "double", "float", "decimal"):
        return ("long", "double", "float", "decimal").index(code) + 1, "{}"
    if kind == "string" and code == "char" and isinstance(literal, str) and len(literal) == 1:
        return 5, "char"
    return None


def choose(forms: list[Any], given: list[tuple[str, Any]]) -> tuple[Any, list[str]] | None:
    """The form of a method that these values fit best, and the C# that passes each one."""
    best: tuple[int, Any, list[str]] | None = None
    for form in forms:
        inputs = form["in"] if isinstance(form, dict) else form
        ways = [inputs]
        if inputs and inputs[-1][3] and inputs[-1][0].endswith("[]"):       # params: any number of values
            last = inputs[-1]
            ways.append([*inputs[:-1], *[[last[0][:-2], last[1], False, False]] * max(len(given) - len(inputs) + 1, 0)])
        for spread, way in enumerate(ways):
            if len(given) > len(way) or any(not p[2] for p in way[len(given):]):
                continue
            found = [fits(kind, literal, p[0]) for (kind, literal), p in zip(given, way)]
            if None in found:
                continue
            score = sum(f[0] for f in found if f) * 10 + spread * 5 + len(way) - len(given)
            if best is None or score < best[0]:
                best = score, form, [f[1] for f in found if f]
    return best and best[1:]


def inputs_text(form: Any) -> str:
    """(string path, Encoding encoding)"""
    inputs = form["in"] if isinstance(form, dict) else form
    return "(" + ", ".join(f"{Net(p[0])} {p[1]}" for p in inputs) + ")"
