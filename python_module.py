"""Write a file of NameLang definitions as a Python module, with the names Python people use.

diffLines becomes diff_lines, the model line becomes Line, its field int?OldNo becomes old_no,
and the enum member kind.Add becomes Kind.ADD.
"""
import builtins
import io
import keyword
import re
import tokenize
from collections.abc import Callable
from typing import Any

import python_target
from compiler import compile_program
from core.parser import Parser
from core.source import LangError
from core.values import EnumDef, Fields, is_group, label, snake

HELPERS = "nl_helpers"
IN_FIELDS = {"field", "copy", "str", "int", "float", "bool", "list", "dict", "json_names"}
IN_MODULE = {*dir(builtins), *python_target.FUNCTIONS, *python_target.LIBRARIES, "field", "dataclass", "replace", "Enum", "Protocol", "Failure"}


def free(name: str, taken: set[str]) -> str:
    return name + "_" if keyword.iskeyword(name) or name in taken else name


def new_names(parser: Parser, given: dict[str, str] | None = None) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """The generated names and their Python ones, and those of each enum's members.
    given holds the names of definitions from other files, which stay as they are there."""
    given = given or {}
    names: dict[str, str] = {}
    members: dict[str, dict[str, str]] = {}
    fields: dict[str, tuple[str, str]] = {}
    for kind, definition in parser.models.items():
        names[f"M_{kind}"] = free(getattr(definition, "title", "") or kind[0].upper() + kind[1:], IN_MODULE | {*names.values()})
        if isinstance(definition, EnumDef):
            members[f"M_{kind}"] = {m: free(snake(m).upper(), {"NAME", "VALUE"}) for m in definition.members}
        elif isinstance(definition, Fields):
            own = [snake(label(key)) for key in definition]
            for key, short in zip(definition, own):
                long = snake(key.replace("?", ""))      # when two fields would share the short name
                fields[f"{kind}.{key}"] = (python_target.prop(key), free(short if own.count(short) == 1 else long, IN_FIELDS))
    # A field is written the same everywhere, so two models that share a field name share its Python name.
    for made, short in fields.values():
        if made in given:
            names[made] = given[made]
            continue
        if names.get(made, short) != short:
            short = free(snake(made[2:]), IN_FIELDS)
        names[made] = short
    for word in parser.functions:
        if "." not in word:
            names[f"fn_{word}"] = "_" + snake(word) if word in parser.private else free(snake(word), IN_MODULE)
    inputs = [p for params, _ in parser.functions.values() for p in params[:-1] if p.argument_default is not None]
    for p in inputs:        # a default that breaks its own rule is allowed, so there the given value stays apart
        if not any(q.checks for q in inputs if q.key == p.key):
            names[f"_given_{p.key}"] = p.key
    for method in dict.fromkeys(word.split(".")[1] for word in parser.functions if "." in word):
        hidden = {word in parser.private for word in parser.functions if word.endswith("." + method)}
        if len(hidden) > 1:
            raise LangError(f"{method[0].lower()}{method[1:]} is private in one model and not in another, and Python needs one name; rename one")
        kept = {names[python_target.prop(key)] for kind, definition in parser.models.items()
                if isinstance(definition, Fields) and f"{kind}.{method}" in parser.functions for key in definition}
        names["." + method] = "_" + snake(method) if True in hidden else free(snake(method), kept | IN_FIELDS)
    names |= {made: name for made, name in given.items() if made in names}
    for kind, definition in parser.models.items():
        own = [names[python_target.prop(key)] for key in definition] if isinstance(definition, Fields) else []
        if len(set(own)) < len(own):
            raise LangError(f"two fields of {kind} would have one name in Python, because another file here uses the same names; rename one")
    found = [name for made, name in names.items() if not made.startswith(("f_", "_given_", "."))]
    twice = next((name for name in found if found.count(name) > 1), None)
    if twice:
        raise LangError(f"two definitions would both be called {twice} in Python; rename one")
    return names, members


def names_of(parser: Parser, load: Callable[[str], Parser]) -> dict[str, str]:
    """The Python names in a file that may use others itself."""
    return new_names(parser, names_from(parser, load))[0]


def names_from(parser: Parser, load: Callable[[str], Parser]) -> dict[str, str]:
    """The Python names of what a file uses from other files."""
    given: dict[str, str] = {}
    for new, (source, old) in parser.origin.items():
        theirs = names_of(load(source), load)
        definition = parser.models.get(new)
        made = [python_target.prop(key) for key in definition] if isinstance(definition, Fields) else \
            ["." + new.split(".")[1]] if "." in new else []
        for one in made:
            if given.setdefault(one, theirs[one]) != theirs[one]:
                raise LangError(f"{new} in {source}.nl has a field that another model here has too, "
                                f"and Python would call it {theirs[one]} and {given[one]}; rename one")
        if new == old and "." not in new:
            given[generated(parser, new)] = theirs[generated(parser, new)]
    return given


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
        elif part.type == tokenize.STRING and before == ["name", "=="]:     # a field's rule, in __setattr__
            changes.append((row, at, len(part.string), f'"{names.get(part.string[1:-1], part.string[1:-1])}"'))
        elif part.type == tokenize.STRING and part.string[0] == "f":        # before Python 3.12 an f-string is one piece
            new = re.sub(r"(?<=self\.)\w+", lambda m: names.get(m[0], m[0]), part.string)
            changes.append((row, at, len(part.string), new))
        before = [before[1], part.string]
    for row, at, size, new in reversed(changes):
        line = lines[row - 1]
        lines[row - 1] = line[:at] + new + line[at + size:]
    return "".join(lines)


def generated(parser: Parser, name: str) -> str:
    """What a definition is called before it gets its Python name."""
    return f"M_{name}" if name in parser.models else f"fn_{name.replace('.', '_')}"


def write_module(parser: Parser, name: str, dot: str, load: Callable[[str], Parser]) -> str:
    """The Python of a parsed file of definitions. name is the .nl file. Imports from the same folder start with dot,
    and load parses another .nl file there."""
    code: Any = compile_program(parser, [], "python", library=True, outside=parser.origin, shared=dot + HELPERS)
    names, members = new_names(parser, names_from(parser, load))
    taken: dict[str, list[str]] = {}        # the file, and what comes from it
    for new, (source, old) in parser.origin.items():
        if "." not in new and re.search(rf"\b{generated(parser, new)}\b", code):
            other = load(source)
            there, here = names_of(other, load)[generated(other, old)], names[generated(parser, new)]
            taken.setdefault(source, []).append(there if here == there else f"{there} as {here}")
    if taken:
        top, _, rest = code.partition("\n\n\n")
        lines = [f"from {dot}{snake(source)} import {', '.join(sorted(found))}" for source, found in sorted(taken.items())]
        code = "\n".join([top, *lines]) + "\n\n\n" + rest
    for kind, own in members.items():       # where the members are defined
        head, there, rest = code.partition(f"class {kind}(str, Enum):\n")
        if not there:                       # another file has it
            continue
        body, end, rest = rest.partition("    def __str__")
        for member, new in own.items():
            body = re.sub(rf"(?m)^    {member} = ", f"    {new} = ", body)
        code = f"{head}class {kind}(str, Enum):\n{body}{end}{rest}"
    code = renamed(code, names, members)
    for kind, definition in parser.models.items():       # most classes say it themselves
        if isinstance(definition, Fields) and not definition.sql:
            plain = [snake(label(key)) for key in definition]
            told = [names[python_target.prop(key)] for key in definition] == plain and all(
                optional == ("?" in key or is_group(definition.types[key])) for key, (_, optional) in definition.items()) and all(
                "".join(part[:1].upper() + part[1:] for part in name.split("_")) == label(key) for name, key in zip(plain, definition))
            if told:
                head, here, rest = code.partition(f"\nclass {names[f'M_{kind}']}:\n")
                code = head + here + re.sub(r'    json_names = "[^"]*"\n', "", rest, count=1) if here else code
    lines = code.split("\n")
    code = "\n".join(line for above, line in zip(["", *lines], lines)       # only an empty block needs pass
                     if line.strip() != "pass" or above.endswith(":"))
    code = code.replace("# Generated from a .nl file.", f"# Generated from {name}.", 1)
    return re.sub(r"\n{4,}", "\n\n\n", code).rstrip() + "\n"
