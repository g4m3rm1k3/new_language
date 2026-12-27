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

From this directory, run `code --install-extension nl-syntax.vsix`, then reload VS Code. After a
`git pull`, run it again to get the newest one.

To make the file yourself after changing the extension:
`npx @vscode/vsce package --allow-missing-repository --skip-license --out nl-syntax.vsix`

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
| `toolOne.` or `row?Last.` | the columns its SQL asks for |
| `intPrice / 2 \|` | `Round`, `Floor`, `Ceiling` and what else fits a double |
| `listIntPricesWhere(` | the tests that fit an item: `Over`, `Within`, your functions that give a bool, or `this` |
| `listStringNamesEach(` | `printLine`, `print`, `stringName => ...`, your functions that take a string |
| `File.` with `using System.IO;` | the real names of .NET: `ReadAllText`, `Exists`, and what goes into them |
| `netFile.` | what that .NET object has: `Name`, `Length` |
| after a call that can fail | `Failed` on its own line, `Or` inside another line |
| `intWalletWithdraw(3, Left` | `intLeft`, because the answer is an int |

A new name ending in `s` offers lists first. The list only shows what fits the type and
the place: `Sum` needs a list of numbers, and tests only show where a test can go.
Each action comes with an explanation. Window words such as `dropdown`, and Python libraries,
are not completed yet.

## What is this name?

Hold the mouse over any part of a name:

| Over | You see |
| --- | --- |
| Your function, such as `Same` in `intOldSame(...)` | Its first line, the comment above it, and its file and line |
| A built-in action, such as `At` | "Built in", what it does and an example |
| A variable | Its type, and the line that made it |
| Your own type | The whole model or enum |

`Ctrl+click` (or `F12`) jumps there, also when it is in another `.nl` file or in your own `.py` file.

## Mistakes are underlined while you type

About half a second after you stop typing, the checker reads the program as it is on
screen, saved or not. Hover over the underline to see what to write instead.

| Colour | Means |
| --- | --- |
| Red | This is wrong, for example `intHalf = 7 / 2;` without rounding |
| Yellow | Not finished: a variable is set but not used yet. The program won't run until it is |

Only the first mistake shows. When you fix it, the next one appears. A mistake in an
imported file is shown on the `using` line. The checker is a program in your folder, so
it only runs in a folder you trust.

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

`completion.js` decides what to offer, `where.js` finds what a name is, and `problems.js` asks
`compiler.py --check --json --stdin` what to underline. `node vscode-nl/test.js` checks them, and
compiles every offer to make sure the language accepts it.

The actions in the grammar and in `completion.js` must match `ACTIONS` in `core/names.py`. Lists, strings
and user types leave out `Over` and `Under`, which need an int. After a change,
raise the version in `package.json` and rebuild with
`npx @vscode/vsce package --allow-missing-repository --skip-license`.
