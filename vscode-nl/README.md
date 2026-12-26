# NL language

Colours each part of a name separately, in `.nl` files:

| Part | Example |
| --- | --- |
| Container | `list` in `listIntPrices` |
| Primitive | `int`, `string` |
| Your own type | `counter` in `counterDesk`, `priority` in `priority.Rush` |
| Variable | `Prices` |
| Nullable variable | `?Age` in `int?Age` (orange, italic) |
| Action | `Add`, `Each`, or your own function: `Estimate` in `intPartsEstimate(...)` |

Conditions are split too: `ifIntPriceOver` is `if`, `Int`, `Price`, `Over`.

From this directory, run `code --install-extension nl-syntax-0.8.0.vsix`, then
reload VS Code.

## Running programs

| Do this | To |
| --- | --- |
| Click ▶, or press `F5` | Save and run the open file. Window files are built and opened |
| Click the beaker, or press `Shift+F5` | Run the file's `example` lines |

The extension uses the nearest `namelang.py` in the file's folder or above it. Set
`nl.python` if your Python command is not `python`.

## How it works

`syntaxes/nl.tmLanguage.json` colours what can be recognized by shape.
`extension.js` finds your functions, including those from imported `.nl` files,
and colours them where they are used as actions. Imported files are read from
disk, so save them to see new names.

The actions in the grammar must match `ACTIONS` in `core/names.py`. Lists, strings
and user types leave out `Over` and `Under`, which need an int. After a change,
raise the version in `package.json` and rebuild with
`npx @vscode/vsce package --allow-missing-repository --skip-license`.
