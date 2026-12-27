"""Build a folder as a real project: every .nl file becomes a file of the target language, and the rest is copied.

The folder has a project.nl that says what it is: target python;
"""
import functools
import hashlib
import json
import pathlib
import re

import python_target
from compiler import sql_files
from core.parser import Parser
from core.source import LangError, tokenize
from python_module import HELPERS, snake, write_module

SETTINGS = "project.nl"
SKIPPED = {"bin", "obj", "node_modules", "__pycache__"}
RECORD = ".nl-project.json"


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def target_of(folder: pathlib.Path) -> str:
    """The language on the target line of project.nl."""
    path = folder / SETTINGS
    if not path.is_file():
        raise LangError(f"{folder} needs a {SETTINGS} with one line, such as: target python;")
    parser = Parser(tokenize(path.read_text(encoding="utf-8"), path), folder)
    if parser.program() or parser.functions or parser.models or parser.libs or len(parser.targets) != 1:
        raise LangError(f"{SETTINGS} holds one line, such as: target python;", file=path)
    if parser.targets != ["python"]:
        raise LangError("a project can only be Python for now; C# is next", file=path)
    return parser.targets[0]


def sources(folder: pathlib.Path) -> list[pathlib.Path]:
    """Every file of the project, without what a build or a tool made."""
    return [path for path in sorted(folder.rglob("*")) if path.is_file() and path != folder / SETTINGS
            and not any(part in SKIPPED or part.startswith(".") for part in path.relative_to(folder).parts[:-1])
            and path.suffix != ".pyc" and path.name not in (".git", RECORD)]


def translated(path: pathlib.Path, dot: str) -> tuple[str, dict[str, str]]:
    """The Python of one .nl file, and the .sql files that go with it. An error says which file it is in."""
    @functools.cache
    def load(source: str) -> Parser:
        other = path.with_name(source + ".nl")
        found = Parser(tokenize(other.read_text(encoding="utf-8"), other), path.parent)
        found.program()
        return found

    try:
        parser = Parser(tokenize(path.read_text(encoding="utf-8"), path), path.parent)
        program = parser.program()
        if program or parser.globals:
            raise LangError("a .nl file in a project holds definitions, which your Python uses; it cannot run by itself yet")
        return write_module(parser, path.name, dot, load), sql_files(parser, path.name, imported=False)
    except LangError as error:
        raise LangError(f"{path.name}: {error}", code=error.code, token=error.token, file=error.file or path) from None


def contents(folder: pathlib.Path) -> dict[str, bytes]:
    """What goes in the project: its path, and what it holds. Nothing is written."""
    target_of(folder)
    files: dict[str, bytes] = {}
    helpers: dict[pathlib.Path, set[str]] = {}       # what the .nl files of each folder use
    for path in sources(folder):
        at = path.relative_to(folder)
        content = path.read_bytes()
        if path.suffix == ".nl":
            code, queries = translated(path, "." if at.parent.name else "")      # a folder in the project is a Python package
            for name, sql in queries.items():
                beside = at.with_name(name)
                if beside.as_posix() in files or (folder / beside).exists():
                    raise LangError(f"the database in {path.name} would become {beside.as_posix()}, which is already there", file=path)
                files[beside.as_posix()] = sql.encode("utf-8")
            at, content = at.with_name(snake(path.stem) + ".py"), code.encode("utf-8")
            used = re.search(rf"(?m)^from \.?{HELPERS} import (.*)", code)
            if used:
                helpers.setdefault(at.with_name(HELPERS + ".py"), set()).update(used[1].split(", "))
            if not re.fullmatch(r"[a-z_]\w*\.py", at.name):
                raise LangError(f"{path.name}: use letters and numbers in the name, so Python can import it", file=path)
        if at.as_posix() in files or path.suffix == ".nl" and (folder / at).exists():
            raise LangError(f"{path.name} would become {at.as_posix()}, which is already there", file=path)
        files[at.as_posix()] = content
    for at, names in helpers.items():
        if at.as_posix() in files:
            raise LangError(f"{at.as_posix()} is the name of a file the build writes; rename yours", file=folder / at)
        files[at.as_posix()] = python_target.helper_module(names).encode("utf-8")
    return files


def build(folder: pathlib.Path, destination: pathlib.Path | None = None) -> tuple[pathlib.Path, list[str]]:
    """Write the project. Returns where it is, and the files left alone because something else changed them."""
    folder = folder.resolve()
    files = contents(folder)            # everything is checked before the first file is written
    out = (destination or folder / "bin" / folder.name).resolve()
    if folder.is_relative_to(out):
        raise LangError("the project cannot be written over its own source")
    record = out / RECORD
    if out.exists() and any(out.iterdir()) and not record.is_file():
        raise LangError(f"{out} holds files that are not from a build; choose an empty folder")
    written: dict[str, str] = json.loads(record.read_text(encoding="utf-8")) if record.is_file() else {}
    kept: list[str] = []
    for name in [*files, *(n for n in written if n not in files)]:
        path = out / name
        if path.is_symlink() or not path.resolve().is_relative_to(out):
            raise LangError(f"refusing to write through a link: {path}")
        there = digest(path.read_bytes()) if path.is_file() else None
        if name in files and there == digest(files[name]):
            written[name] = there
        elif there is not None and there != written.get(name):      # such as a database the app has used
            kept.append(name)
        elif name in files:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(files[name])
            written[name] = digest(files[name])
        else:                           # gone from the source, and only ever written by a build
            path.unlink(missing_ok=True)
            del written[name]
    out.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps(written, indent=1), encoding="utf-8")
    return out, kept
