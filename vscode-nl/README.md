# NL syntax highlighting

Colours each part of a name separately, in `.nl` files:

| Part | Example |
| --- | --- |
| Container | `list` in `listIntPrices` |
| Primitive | `int`, `string` |
| Your own type | `counter` in `counterDesk`, `priority` in `priority.Rush` |
| Variable | `Prices` |
| Nullable variable | `?Age` in `int?Age` (orange, italic) |
| Action | `Print`, `Each`, or your own function: `Estimate` in `intPartsEstimate(...)` |

Conditions are split too: `ifIntPriceOver` is `if`, `Int`, `Price`, `Over`.

From this directory, run `code --install-extension nl-syntax-0.5.0.vsix`, then
reload VS Code.

## How it works

`syntaxes/nl.tmLanguage.json` colours what can be recognized by shape.
`extension.js` finds your functions, including those from imported `.nl` files,
and colours them where they are used as actions. Imported files are read from
disk, so save them to see new names.

The actions in the grammar must match `ACTIONS` in `namelang.py`. Lists, strings
and user types leave out `Over` and `Under`, which need an int. After a change,
raise the version in `package.json` and rebuild with
`npx @vscode/vsce package --allow-missing-repository --skip-license`.
