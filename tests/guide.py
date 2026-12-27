"""Run every program in docs/guide.md in all three ways and compare it with the output printed there."""
import builtins, contextlib, io, pathlib, re, subprocess, sys, tempfile
from compiler import compile_source, sql_files
from core.interpreter import Interpreter
from core.parser import Parser
from core.source import LangError, tokenize

BLOCK = re.compile(r"```nl([^\n]*)\n(.*?)```\n(?:\n```text\n(.*?)```\n)?", re.S)
PROJECT = ("<Project Sdk=\"Microsoft.NET.Sdk\"><PropertyGroup><OutputType>Exe</OutputType>"
           "<TargetFramework>net8.0</TargetFramework><StartupObject>Guide</StartupObject></PropertyGroup></Project>")


def plain(text):
    """A generated program must stop at the same place, but .NET and Python word some stops themselves."""
    return re.sub(r"^stops: .*", "stops", text.rstrip("\n"), flags=re.M)


def captured(run, typed, errors):
    out, waiting, old = io.StringIO(), iter(typed), builtins.input
    builtins.input = lambda *_: next(waiting)
    try:
        with contextlib.redirect_stdout(out):
            run()
    except errors as error:
        out.write(f"stops: {error}\n")
    finally:
        builtins.input = old
    return out.getvalue().rstrip("\n")


def interpret(source, folder):
    parser = Parser(tokenize(source), folder)
    program = parser.program()
    Interpreter(parser.globals, parser.functions, parser.libs).run(program)


def run(folder):
    """Return (how many programs, what went wrong)."""
    text = (folder / "docs/guide.md").read_text(encoding="utf-8")
    wrong, csharp = [], []
    blocks = list(BLOCK.finditer(text))
    for number, block in enumerate(blocks):
        tag, source, wanted = block[1].strip(), block[2], block[3]
        line = text.count("\n", 0, block.start()) + 1
        if wanted is None:
            wrong.append(f"guide line {line}: no output is shown")
            continue
        wanted = wanted.rstrip("\n")
        typed = tag[6:].split(",") if tag.startswith("input=") else []
        try:
            if tag == "csharp":         # .NET names only exist there
                csharp.append((line, number, compile_source(source, "csharp", folder), [], plain(wanted)))
                continue
            code = compile_source(source, "python", folder)
            sharp = None if tag == "python" else compile_source(source, "csharp", folder)
        except LangError as error:
            if wanted != f"error: {error}":
                wrong.append(f"guide line {line}: {error}")
            continue
        direct = captured(lambda: interpret(source, folder), typed, LangError)
        with tempfile.TemporaryDirectory() as d:        # where the SQL of a database goes
            beside = pathlib.Path(d) / "guide.py"
            if "database " in source:
                parser = Parser(tokenize(source), folder)
                parser.program()
                for name, sql in sql_files(parser, "guide.nl").items():
                    beside.with_name(name).write_text(sql, encoding="utf-8")
            generated = captured(lambda: exec(compile(code, "guide", "exec"), {"__name__": "__main__", "__file__": str(beside)}), typed, Exception)
        if direct != wanted:
            wrong.append(f"guide line {line}: interpreter gave {direct!r}")
        if plain(generated) != plain(wanted):
            wrong.append(f"guide line {line}: Python gave {generated!r}")
        if sharp:
            csharp.append((line, number, sharp, typed, plain(wanted)))
    with tempfile.TemporaryDirectory() as d:        # one build for every program
        d = pathlib.Path(d)
        (d / "guide.csproj").write_text(PROJECT)
        calls = []
        for line, number, sharp, typed, _ in csharp:
            sharp = sharp.replace("static void Main()", "public static void Main()")
            head, body = re.split(r"(?m)^(?=class Program)", sharp, maxsplit=1)
            (d / f"P{number}.cs").write_text(f"{head}\nnamespace P{number} {{\n{body}\n}}\n", encoding="utf-8")
            feed = "".join(t + "\\n" for t in typed)
            calls.append(f'Run({line}, "{feed}", P{number}.Program.Main);')
        (d / "Guide.cs").write_text("using System; using System.IO; static class Guide {\n"
            "static void Run(int line, string typed, Action main) { Console.WriteLine($\"\\u0001{line}\"); "
            "Console.SetIn(new StringReader(typed)); try { main(); } "
            "catch (Exception e) { Console.WriteLine(\"stops: \" + e.Message); } Console.WriteLine(); }\n"
            "static void Main() {\n" + "\n".join(calls) + "\n} }", encoding="utf-8")
        build = subprocess.run(["dotnet", "build", str(d / "guide.csproj"), "-o", str(d / "out"), "--nologo"],
                               capture_output=True, text=True)
        if build.returncode:
            return len(blocks), wrong + [build.stdout[-1500:]]
        shown = subprocess.run(["dotnet", str(d / "out/guide.dll")], capture_output=True, text=True, cwd=folder).stdout
        answers = dict(part.split("\n", 1) for part in shown.split("\x01")[1:])
        for line, _, _, _, wanted in csharp:
            if plain(answers.get(str(line), "nothing")) != wanted:
                wrong.append(f"guide line {line}: C# gave {answers.get(str(line))!r}")
    return len(blocks), wrong


def fill(folder):
    """Write the output under programs that have none yet. Existing output is never replaced."""
    path = folder / "docs/guide.md"

    def output(block):
        if block[3] is not None:
            return block[0]
        tag, source = block[1].strip(), block[2]
        typed = tag[6:].split(",") if tag.startswith("input=") else []
        try:
            compile_source(source, "python" if tag == "python" else "csharp", folder)
            if tag == "csharp":
                with tempfile.TemporaryDirectory() as d:
                    (pathlib.Path(d) / "p.nl").write_text(source, encoding="utf-8")
                    done = subprocess.run([sys.executable, str(folder / "namelang.py"), str(pathlib.Path(d) / "p.nl")],
                                          capture_output=True, text=True, encoding="utf-8", cwd=folder)
                    shown = done.stdout + re.sub("^error:", "stops:", done.stderr)
                return f"{block[0]}\n```text\n{shown.rstrip()}\n```\n"
            shown = captured(lambda: interpret(source, folder), typed, LangError)
        except LangError as error:
            shown = f"error: {error}"
        return f"{block[0]}\n```text\n{shown}\n```\n"

    path.write_text(BLOCK.sub(output, path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if "--fill" in sys.argv:
        fill(pathlib.Path(__file__).resolve().parent.parent)
    count, wrong = run(pathlib.Path(__file__).resolve().parent.parent)
    print("\n".join(wrong) or f"all {count} programs in the guide match")
    sys.exit(bool(wrong))
