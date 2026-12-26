"""Generate, check, build or run a NameLang WinUI application, or build a folder with a project.nl."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from core.source import LangError
from winui import render
import pathlib
from typing import Any


def generate(source: pathlib.Path, destination: pathlib.Path | None = None) -> Any:
    name, files = render(source)
    folder = destination or source.parent / "bin" / "nl" / name
    marker = folder / ".nl-generated"
    if folder.exists() and (folder.is_symlink() or not folder.is_dir() or
                            (any(folder.iterdir()) and
                             (not marker.is_file() or marker.read_text(encoding="utf-8") != name))):
        raise LangError(f"choose an empty output directory, {folder} is not generated for {name}")
    folder.mkdir(parents=True, exist_ok=True)
    for key in [marker.name, *files]:
        if (folder / key).is_symlink():
            raise LangError(f"refusing to overwrite link {folder / key}")
    marker.write_text(name, encoding="utf-8")
    for key, content in files.items():
        out = folder / key
        if not out.exists() or out.read_text(encoding="utf-8") != content:
            out.write_text(content, encoding="utf-8")
    return folder / (name + ".csproj")


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=["check", "generate", "build", "run"])
    cli.add_argument("source", type=Path)
    cli.add_argument("-o", "--output", type=Path, help="dedicated generated project folder")
    cli.add_argument("--source", dest="feed", help="optional NuGet package source")
    cli.add_argument("--json", action="store_true", help="machine-readable check result")
    args = cli.parse_args()
    if args.json and args.command != "check":
        cli.error("--json is available with check")
    try:
        if args.source.is_dir():
            import project as folders
            if args.command == "check":
                folders.contents(args.source.resolve())
                print(json.dumps({"ok": True, "diagnostics": []}) if args.json else "ok")
                return 0
            if args.command == "run":
                raise LangError("build the project, then start its own program, such as python app.py")
            place, kept = folders.build(args.source, args.output)
            print("Built", place)
            for name in kept:
                print(f"Kept {name}, because it changed since the last build")
            return 0
        if args.command == "check":
            render(args.source)
            print(json.dumps({"ok": True, "diagnostics": []}) if args.json else "ok")
            return 0
        project = generate(args.source, args.output)
        print("Generated", project, flush=True)
        if args.command == "generate":
            return 0
        command = ["dotnet", "build", str(project), "--configuration", "Debug", "--nologo"]
        if args.feed:
            command.extend(["--source", args.feed])
        result = subprocess.run(command)
        if result.returncode:
            return result.returncode
        exe = project.parent / "bin/Debug/net10.0-windows10.0.19041.0/win-x64" / (project.stem + ".exe")
        if not exe.is_file():
            raise LangError(f"build did not produce {exe}")
        print("Built", exe, flush=True)
        if args.command == "run":
            return subprocess.run([str(exe.resolve())], cwd=exe.parent).returncode
        return 0
    except (LangError, OSError) as error:
        if args.json:
            diagnostic = error if isinstance(error, LangError) else LangError(str(error), code="NL001")
            print(json.dumps({"ok": False, "diagnostics": [diagnostic.diagnostic(args.source)]}))
        else:
            print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
