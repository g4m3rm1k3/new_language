#!/usr/bin/env python3
"""Run a program where the name does the work.
Usage: python namelang.py program.nl

The language itself lives in the core folder.
"""
import pathlib
import sys

from core.checks import audit
from core.interpreter import Interpreter
from core.parser import Parser
from core.source import LangError, tokenize


def run(source: str, folder: str | pathlib.Path = ".", name: str = "program.nl") -> None:
    parser = Parser(tokenize(source), folder)
    program = parser.program()
    if parser.spaces or parser.picked_types:       # the names of .NET only exist in C#
        from dotnet_run import run_csharp
        return run_csharp(parser, program, name)
    audit(parser.functions, program)
    if parser.libs:         # your own Python beside the file comes first, as it does for python itself
        sys.path.insert(0, str(pathlib.Path(folder).resolve()))
    Interpreter(parser.globals, parser.functions, parser.libs).run(program)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        path = pathlib.Path(sys.argv[1])
        run(path.read_text(encoding="utf-8"), path.parent, str(path.resolve()))
    except (LangError, OSError) as e:
        sys.exit(f"error: {e}")
