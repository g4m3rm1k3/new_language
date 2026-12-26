"""Build and run a program that uses .NET. A program that has not changed is not built again."""
import hashlib
import pathlib
import re
import subprocess
import sys

from compiler import compile_program
from core import dotnet
from core.parser import Parser
from core.source import LangError
from core.types import Block

# Runs the program, and tells what stopped it with the line of the .nl file.
START = r"""using System;
using System.Diagnostics;
using System.Linq;
static class Start
{
    static int Main()
    {
        Console.OutputEncoding = new System.Text.UTF8Encoding(false);
        try { Program.Main(); return 0; }
        catch (Exception stop)
        {
            Console.Out.Flush();
            var line = new StackTrace(stop, true).GetFrames().FirstOrDefault(f => f.GetFileName()?.EndsWith(".nl") == true)?.GetFileLineNumber();
            Console.Error.WriteLine($"error: {(line is null ? "" : $"line {line}: ")}{stop.Message}");
            return 1;
        }
    }
}
"""


def run_csharp(parser: Parser, program: Block, name: str) -> None:
    """Run the program as C#. name is the .nl file."""
    code = compile_program(parser, program, "csharp", trace=name.replace("\\", "/"))
    code = code.replace("    static void Main()", "    internal static void Main()", 1)
    folder = dotnet.HOME / "run" / hashlib.sha256(name.encode()).hexdigest()[:16]
    project = dotnet.PROJECT.format(version=dotnet.version(), implicit="disable").replace(
        "</OutputType>", "</OutputType>\n    <StartupObject>Start</StartupObject>")
    files = {"app.csproj": project, "Start.cs": START, "Program.cs": code}
    built = folder / "out" / "app.dll"
    if not built.is_file() or any(not (folder / file).is_file() or (folder / file).read_text(encoding="utf-8") != text
                                  for file, text in files.items()):
        built.unlink(missing_ok=True)
        folder.mkdir(parents=True, exist_ok=True)
        for file, text in files.items():
            (folder / file).write_text(text, encoding="utf-8")
        done = subprocess.run(["dotnet", "build", str(folder / "app.csproj"), "-o", str(folder / "out"), "--nologo", "-v", "q"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode:
            found = re.search(r"\((\d+),\d+\): error \w+: (.*?)(?: \[|$)", done.stdout, re.M)
            raise LangError(f"line {found[1]}: C# says: {found[2]}" if found else f"C# could not build this: {done.stdout[-500:]}")
    sys.stdout.flush()
    result = subprocess.run(["dotnet", str(built)]).returncode
    if result:
        sys.exit(result)
