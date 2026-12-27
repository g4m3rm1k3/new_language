# Working on NameLang

Read [the portable semantics](specification/semantics.md) and
[the grammar](specification/grammar.ebnf) before proposing syntax. The
[WinUI tutorial](tutorial/README.md) is the reference application.

- Edit `tutorial/planning.nl` for domain behavior and `tutorial/window.nl` for UI.
  Keep the handwritten `tutorial/JobPlanner` reference independent of the window generator.
  Regenerate `Planning.g.cs`, `Program.cs` and `*_out.py` with the compiler.
- Run `python compiler.py --check tutorial/example.nl --json` for fast feedback.
  For the definitions-only library, run
  `python compiler.py --check tutorial/planning.nl --target csharp --json`.
  An empty diagnostics list
  is a static check, not evidence that the generated app built or ran.
- Every feature and every case has a program in `docs/guide.md`. When behavior changes, change
  the guide in the same commit. `python -m tests.guide` runs its programs in all three ways.
  `--fill` first writes the output of new programs. It never replaces output, so a changed
  result fails: check it before removing the old output.
- `core/dotnet_names.cs` lists the names of .NET, `core/dotnet.py` picks from them, and
  `dotnet_run.py` builds and runs a program that uses them. The list is kept in `~/.namelang`.
  A guide program that uses .NET starts with ```` ```nl csharp ````.
- `project.py` builds a folder with a `project.nl`, and `python_module.py` gives its Python
  normal Python names. Its files share `nl_helpers.py`, which every build writes.
- `core/rows.py` works out what a row of SQL holds, and makes the types nobody writes.
- `core/sql.py` checks the SQL of a `database` and runs it. Generated Python gets a copy of its functions, and the SQL goes in a `.sql` file.
- `core/reading.py` reads JSON. The interpreter uses it, and generated Python gets a copy of its functions.
- Look for an existing function before writing one, and put what repeats in one place. Keep functions that work on a model or a database inside it,
  and mark the ones only it uses `private`.
- When changing semantics, update the interpreter and both targets. Add expected
  output and rejection cases to `test.py`. Run `python test.py`. Preserve tests
  for invalid versus missing defaults, aliases, scoped values and ambiguous names.
- When an action or a rule about where it can stand changes, update `vscode-nl/completion.js`
  and run `node vscode-nl/test.js`. It compiles every autocomplete offer.
- After changing the extension, raise its version and rebuild `vscode-nl/nl-syntax.vsix` with the command in
  `vscode-nl/README.md`. That file is in the repository, so anyone can install the newest one.
- For tutorial updates, run `python nl.py build tutorial/window.nl` and verify
  the reference jobs in the walkthrough. Keep example data explicitly fictional.
- Document unsupported features and proposed syntax separately from working code.
  The implemented generation targets are C# and Python.
