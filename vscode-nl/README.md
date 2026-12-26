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
| A model's own function | `older` in `petRex.older(2)` |

Tests are split the same way: `intPriceOver` is `int`, `Price`, `Over`.

From this directory, run `code --install-extension nl-syntax-0.22.0.vsix`, then
reload VS Code.

## Choosing names instead of typing them

Leave the type out. Type the part that means something, then choose with the arrow
keys and `Enter`. `Ctrl+Space` opens the list again.

| You type | You can choose |
| --- | --- |
| `Names` | `listStringNames`, then what it can do: `listStringNamesEach`, `listStringNamesAdd` |
| `NamesE` | `listStringNamesEach` |
| `Scores` (a new name) | `listStringScores`, `listIntScores`, `stringScores`, and the other types |
| `if(Wallet` | `intWallet`, and its tests: `intWalletOver`, `intWalletEquals` |
| `if(Shirt` | `sizeShirtEquals(size.Small)`, `sizeShirtEquals(size.Large)`: every choice of the enum |
| `Shirt` on a new line | `sizeShirt: if for every choice`, which writes a block for each one |
| `sizeShirt = Lar` | `size.Large` |
| `petRex.` | its fields and functions |
| `intPrice / 2 \|` | `Round`, `Floor`, `Ceiling` and what else fits a double |
| `listStringNamesEach(` | `printLine`, `print`, `stringName => ...`, your functions that take a string |
| `intWalletWithdraw(3, Left` | `intLeft`, because the answer is an int |

A new name ending in `s` offers lists first. The list only shows what fits the type and
the place: `Sum` needs a list of numbers, and tests only show where a test can go.
Each action comes with an explanation. Window words such as `dropdown`, and Python libraries,
are not completed yet.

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

`completion.js` decides what to offer. `node vscode-nl/test.js` checks it, and
compiles every offer to make sure the language accepts it.

The actions in the grammar and in `completion.js` must match `ACTIONS` in `core/names.py`. Lists, strings
and user types leave out `Over` and `Under`, which need an int. After a change,
raise the version in `package.json` and rebuild with
`npx @vscode/vsce package --allow-missing-repository --skip-license`.
