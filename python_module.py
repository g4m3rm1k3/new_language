"""Write a file of NameLang definitions as a Python module, with the names Python people use.

diffLines becomes diff_lines, the model line becomes Line, its field int?OldNo becomes old_no,
and the enum member kind.Add becomes Kind.ADD.
"""
import builtins
import io
import keyword
import re
import tokenize
from typing import Any

import python_target
from compiler import compile_program
from core.parser import Parser
from core.source import LangError
from core.values import EnumDef, Fields, label

IN_FIELDS = {"field", "copy", "str", "int", "float", "bool", "list"}
IN_MODULE = {*dir(builtins), *python_target.FUNCTIONS, "json", "math", "re", "field", "dataclass", "replace", "Enum", "Protocol", "Failure"}


def snake(name: str) -> str:
    """diffLines is diff_lines, and OldNo is old_no."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).lower()


def free(name: str, taken: set[str]) -> str:
    return name + "_" if keyword.iskeyword(name) or name in taken else name


def new_names(parser: Parser) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """The generated names and their Python ones, and those of each enum's members."""
    names: dict[str, str] = {}
    members: dict[str, dict[str, str]] = {}
    fields: dict[str, tuple[str, str]] = {}
    for kind, definition in parser.models.items():
        names[f"M_{kind}"] = free(kind[0].upper() + kind[1:], IN_MODULE)
        names[f"read_M_{kind}"] = f"_read_{kind}"
        if isinstance(definition, EnumDef):
            members[f"M_{kind}"] = {m: free(snake(m).upper(), {"NAME", "VALUE"}) for m in definition.members}
        elif isinstance(definition, Fields):
            own = [snake(label(key)) for key in definition]
            for key, short in zip(definition, own):
                long = snake(key.replace("?", ""))      # when two fields would share the short name
                fields[f"{kind}.{key}"] = (python_target.prop(key), free(short if own.count(short) == 1 else long, IN_FIELDS))
    # A field is written the same everywhere, so two models that share a field name share its Python name.
    for made, short in fields.values():
        if names.get(made, short) != short:
            short = free(snake(made[2:]), IN_FIELDS)
        names[made] = short
    for word in parser.functions:
        names[f"fn_{word.replace('.', '_')}"] = "_" + snake(word.replace(".", "_")) if "." in word else free(snake(word), IN_MODULE)
    inputs = [p for params, _ in parser.functions.values() for p in params[:-1] if p.argument_default is not None]
    for p in inputs:        # a default that breaks its own rule is allowed, so there the given value stays apart
        if not any(q.checks for q in inputs if q.key == p.key):
            names[f"_given_{p.key}"] = p.key
    kept = {name for made, name in names.items() if made.startswith("f_")}
    for method in {word.split(".")[1] for word in parser.functions if "." in word}:
        names["." + method] = free(snake(method), kept | {"copy"})
    found = [name for made, name in names.items() if not made.startswith(("f_", "_given_", "."))]
    twice = next((name for name in found if found.count(name) > 1), None)
    if twice:
        raise LangError(f"two definitions would both be called {twice} in Python; rename one")
    return names, members


def renamed(code: str, names: dict[str, str], members: dict[str, dict[str, str]]) -> str:
    """Change names in code, but not in text."""
    lines = code.splitlines(keepends=True)
    changes: list[tuple[int, int, int, str]] = []
    before = [""] * 2
    for part in tokenize.generate_tokens(io.StringIO(code).readline):
        row, at = part.start
        if part.type == tokenize.NAME:
            new = members[before[0]].get(part.string) if before[1] == "." and before[0] in members else \
                names.get(part.string) or before[1] in (".", "def") and names.get("." + part.string)
            if new:
                changes.append((row, at, len(part.string), new))
        elif part.type == tokenize.STRING and part.string[0] == "f":        # before Python 3.12 an f-string is one piece
            new = re.sub(r"(?<=self\.)\w+", lambda m: names.get(m[0], m[0]), part.string)
            changes.append((row, at, len(part.string), new))
        before = [before[1], part.string]
    for row, at, size, new in reversed(changes):
        line = lines[row - 1]
        lines[row - 1] = line[:at] + new + line[at + size:]
    return "".join(lines)


def write_module(parser: Parser, name: str) -> str:
    """The Python of a parsed file of definitions. name is the .nl file."""
    code: Any = compile_program(parser, [], "python", library=True)
    names, members = new_names(parser)
    for kind, own in members.items():       # where the members are defined
        head, _, rest = code.partition(f"class {kind}(str, Enum):\n")
        body, end, rest = rest.partition("    def __str__")
        for member, new in own.items():
            body = re.sub(rf"(?m)^    {member} = ", f"    {new} = ", body)
        code = f"{head}class {kind}(str, Enum):\n{body}{end}{rest}"
    code = renamed(code, names, members)
    lines = code.split("\n")
    code = "\n".join(line for above, line in zip(["", *lines], lines)       # only an empty block needs pass
                     if line.strip() != "pass" or above.endswith(":"))
    code = code.replace("# Generated from a .nl file.", f"# Generated from {name}.", 1)
    return re.sub(r"\n{4,}", "\n\n\n", code).rstrip() + "\n"
