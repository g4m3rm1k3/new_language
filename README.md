# NameLang

NameLang is a small language for humans and coding agents. A name tells you the
type, the value being used and the action. A function signature tells you which
inputs it accepts, what happens when they are missing or invalid, and what the
result must satisfy.

**Start here** · [Every feature by example](docs/guide.md) · [Build a WinUI job planner](tutorial/README.md) ·
[Portable grammar](specification/grammar.ebnf) · [Semantics and limits](specification/semantics.md)

```nl
function withdraw(intBalance : > 0, intAmount : > 0 <= intBalance, intResult : >= 0) {
    intResult = intBalance - intAmount;
}

intWallet = 100;
intWalletWithdraw(30, intLeft);
printLine intLeft;                // 70
printLine intWallet;              // 100
```

Read the call from left to right. The receiver `intWallet` supplies the first
parameter, `30` supplies the amount, and the last argument names the destination.
Use `this` there to put the answer back: `intWalletWithdraw(30, this);`.

Inside another line you don't name the answer, and calls can follow each other:

```nl
printLine intWalletWithdraw(30);                    // 70
printLine intWalletWithdraw(30)Withdraw(20);        // 50
intWalletWithdraw(30)Withdraw(20, intLeft);         // intLeft is 50
intWalletWithdraw(30, intX => printLine intX);      // 70, without keeping it
if(intWalletWithdraw(30)Over(50)) { printLine "enough left"; }
```

## Run the examples

On Windows x64, build and launch the WinUI planner with Python 3.10+ and a
.NET SDK that targets .NET 10. Run from PowerShell in this folder.

```powershell
.\nl.cmd run tutorial\window.nl
```

The only application inputs are [window.nl](tutorial/window.nl) and
[planning.nl](tutorial/planning.nl). For a single-file introduction to buttons,
try [double.nl](tutorial/double.nl). See the [WinUI syntax](specification/winui.md).

Use Python 3.10 or later from this directory. The core language uses the standard library.

```sh
python namelang.py contracts.nl
python compiler.py contracts.nl
python contracts_out.py
```

The first and last commands print `70 24 16 16 8 8 8 0 1` on separate lines,
then `Ask again`, `Quit` and `Continue`.
The compiler follows the file's `target csharp, python;` directive.
It writes beside the source, replacing `Program.cs` for C# and
`<name>_out.py` for Python. Each C# compilation in the same folder uses the
same filename. Edit the NL source and regenerate the outputs.

## When something fails

```nl
function withdraw(intBalance, intAmount : <= intBalance ? fail "Not enough money", intLeft) {
    intLeft = intBalance - intAmount;
}

intWallet = 100;
intWalletWithdraw(500, intWallet)Failed(stringWhy) {
    printLine "Could not withdraw: " + stringWhy;
}
printLine intWallet;                       // 100, as it was
printLine intWalletWithdraw(500)Or(0);     // 0
```

`? fail` says why when the requirement is broken. Inside a function, `fail "...";` does the same
for anything a requirement can't say. `Failed` handles it on the line that can fail, and `Or` gives another value.
Without either, the program stops.
See [failures](examples/failures.nl) and [the guide](docs/guide.md#17-when-something-fails).
For .NET by its own names, press F5 on [files](examples/files.nl).

## Inline requirements

```nl
function cost(intPrice : >= 0, intQuantity : > 0 <= 100 ? 1 ?? 2, intResult : >= 0) {
    intResult = intPrice * intQuantity;
}
```

**Requirements apply only to supplied values. Defaults bypass the comparisons.**
The colon starts the requirement. A single question
mark supplies a replacement when the requirement is false. Two supply a value
when the input is null or omitted. Three apply one value to both cases.

| Parameter | Given 5 | Given 0 or −1 | Null or omitted |
| --- | ---: | ---: | ---: |
| `intN : > 0` | 5 | Error | Error |
| `intN : > 0 ? 1` | 5 | 1 | Error |
| `intN : > 0 ?? 2` | 5 | Error | 2 |
| `intN : > 0 ?? -1` | 5 | Error | −1 |
| `intN : > 0 ? 1 ?? 2` | 5 | 1 | 2 |
| `intN : > 0 ??? 1` | 5 | 1 | 1 |
| `intN : > 0 ? -1 ?? -2` | 5 | −1 | −2 |
| `intN : > 0 ??? -1` | 5 | −1 | −1 |

The replacement belongs to that parameter. The function then runs with the
accepted value. For example, with a price of 8, passing zero to `cost` gives 8
and omitting the quantity gives 16. Use a strict requirement when silently
changing an input would be surprising, as in `withdraw`.

### Distinguishing invalid and missing input

```nl
function menu(intChoice: > 0 ? -1 ?? -2, stringAction) {
    if(thisEquals(-1)) { return "Quit"; }
    if(thisEquals(-2)) { return "Ask again"; }
    return "Continue";
}
```

A supplied zero or negative number fails the check and becomes `-1`.
Even a caller who supplies `-2` gets “Quit”. Only a missing value reaches
“Ask again”. Positive numbers pass through unchanged. The function decides
what each sentinel means. The defaults must still match the parameter type.

### A null fallback outside the valid range

```nl
function canAfford(intBalance: > 0 ?? -1) {
    if(thisEquals(-1)) { return 0; }
    return 1;
}

int?Balance;
int?BalanceCanAfford(intAnswer);
printLine intAnswer;             // 0
int?Balance = 25;
int?BalanceCanAfford(intAnswer);
printLine intAnswer;             // 1
```

Here `-1` means “no balance provided”. Only the null path can produce it.
Passing `-1` explicitly fails `intBalance > 0` before the body runs, as does
passing zero. This example checks whether a positive balance is available.
It does not compare the balance to a purchase price.

In this single-parameter form, `this` refers to the integer receiver and
`return` supplies an implicit integer result. The caller still names the
destination. Every path must return a value in this form. Specify an explicit result parameter
for other result types or result requirements. Early returns still undergo
the result checks.

### Evaluation order

1. Bind the receiver, positional inputs and destination. Only trailing inputs
   with `??`, `???` or a `?` in the name can be omitted. `null` skips one before the last. Always supply the receiver and destination.
2. Resolve missing or null inputs using their defaults. An input such as `int?Count` stays null instead. These values bypass
   the parameter's comparisons, so a sentinel may lie outside its range. A nullable variable
   such as `int?Count` may be passed directly to a parameter with a null default.
   Otherwise prove it has a value with `HasValue` or use `Or` first.
3. Check supplied, non-null inputs from left to right. Each comparison tests the same parameter.
   For example, `intAmount : > 0 <= intBalance` means the amount must be positive
   and at most the accepted balance. All checks must pass.
4. On the first failed comparison, use the `?` or `???` default as the final
   value for that parameter. Skip all further comparisons on it. If no
   replacement exists, raise an error with the source line and failed comparison.
5. Run the body and check the result before writing the destination. Result
   requirements use the accepted input values from before the body ran.
   A result can have `? value`. The same rule applies to that default.
   The result destination cannot be omitted.

Comparisons support `>`, `>=`, `<`, `<=`, `==` and `!=` on signed 32-bit integers.
Bounds can be integer literals or earlier integer parameters. Fallbacks are
literals. Strings support null defaults such as `stringName ?? "Guest"`.
Use spaces for readability. The compact spelling `intN:>0???1` also works.
The compiler checks signatures and argument types. Value checks run at call time.

## Language guide

[Every feature by example](docs/guide.md) shows each case with its output. The tests run it.

| Example | What to look for |
| --- | --- |
| [tutorial/example.nl](tutorial/example.nl) | Enums, interfaces and the WinUI planning module |
| [tutorial/window.nl](tutorial/window.nl) | A complete WinUI app with generated C# and XAML |
| [contracts.nl](contracts.nl) | Input checks, result checks and fallbacks |
| [scopes.nl](scopes.nl) | Lazy totals and lists owned by a loop iteration or a function call |
| [demo.nl](demo.nl) | Lists, ranges, functions and interactive input |
| [conditions.nl](conditions.nl) | Conditions |
| [tests/rows.nl](tests/rows.nl) | A database whose rows get their fields from the SQL. Python only |
| [tests/missing.nl](tests/missing.nl) | `?` on what goes into a function and on its answer |
| [tests/nothing.nl](tests/nothing.nl) | Functions that give nothing back: they only check |
| [helpers.nl](helpers.nl) | A module with a private function |
| [tests/methods.nl](tests/methods.nl) | A database whose functions hold statements with SQL between them, and private functions. Python only |
| [tests/database.nl](tests/database.nl) | A database: SQL in the program, checked before it runs. Python only |
| [users.nl](users.nl) | Models, field defaults, copies and methods |
| [modules.nl](modules.nl) and [lists.nl](lists.nl) | Importing a function under a local name |
| [window.nl](window.nl) | Python-only Tkinter interface and event handler |
| [program.nl](program.nl) | Combined interactive example |

### Names and values

Write a lowercase type followed by a capitalized name. For example,
`listIntPricesSum(intTotal);` reads as `listInt` + `Prices` + `Sum`.
End statements with a semicolon. Use `//` for comments.

```nl
intCount;                         // 0
stringName = "Ann";
listIntPrices(5, 12, 20);
stringText = "42";
stringTextInt(int?Age);           // null if parsing fails
if(int?AgeHasValue()) {
    printLine int?Age;
}
int?AgeOr(0, intShown);
```

`int`, `string` and lists start at zero, empty text and an empty list. Put `list`
before any type: `listIntPrices`, `listStringNames` or `listCustomerBuyers` for
your own `customer` model. See [orders](examples/orders.nl).
Put `map` before a type to find values by a text (a dictionary in other languages):
`mapIntAges("Ann", 30);` puts one in and `mapIntAgesAt("Ann")` gets it back.
See [maps](docs/guide.md#13-maps).
`int?` and `string?` start at null. The question mark inside a name describes
its type. A question mark after a requirement describes a fallback.
Arithmetic supports `+`, `-`, `*`, `/` (rounds down), `%` (remainder) and parentheses. Use `+` to join strings.
Set a value with `intAge = 5;` or `intAge(5);`. In parentheses, a first value
without a sign starts fresh and each step adds to it, which also puts numbers in
text: `stringLine("Total: ", +intTotal);`. A sign first changes the current value:
`intTotal(+5, *2);` or `stringLine(+" cents");`. A new variable starts from 0 or
empty text. Setting a variable that is never used is an error, so misspelled names
are caught. A function must set its result on every path.
New variables belong to the current block. Use `globalIntCount` to declare
a shared value and `intCount` to access it.

### Named scopes and lazy values

Use `owner::variable` when a value first written inside a nested block should
belong to an enclosing loop iteration or function call. The owner is the
loop's item name or the function's declared name.

```nl
listIntOrders(5, 20, 50);
listIntPrices(10, 15, 30);
listIntOrdersEach(intOrder) {
    listIntPricesEach() {
        if(thisUnder(intOrder)) {
            intOrder::intTotal(+this);
        }
    }
    if(intTotalHasValue()) {
        printLine intTotal;             // 25, then 55
    }
}
```

The first order has no matching prices and prints nothing. Each later order
starts fresh. `Each()` exposes the current item as `this`. Use `printLine this;`
to print it. In nested loops, `this` refers to the innermost item. Give the
outer loop an explicit item name to use it as an owner.

```nl
function calculate(listIntPrices, intResult) {
    listIntPricesEach() {
        if(thisOver(10)) {
            calculate::intTotal(+this);
        }
    }
    intTotalOr(0, intResult);
}
```

- One qualified use establishes the binding throughout its owner. Plain
  references use the nearest binding, leaving an outer variable of the same
  name untouched. The binding expires when the iteration or call ends.
- A slot starts empty. Assignment stores the supplied value. The first
  A step such as `(+5)` starts from zero, and `Add` creates an empty list before appending.
  If that path never runs, no list is created. Tracking absence still has a
  storage cost.
- After conditional writes, use `HasValue()` before reading or `Or` to supply
  a fallback. A stored zero counts as present.
- An owner must lexically enclose the use. A function cannot reach into its
  caller. Parameters, the result and the owner's loop item are already bound.
  Use a plain type for owned values. The empty state is automatic.

**Ambiguous names fail with NL101.** With a visible function named
`priceAdd`, write `intUnitPrice(+intAmount);` to add to the price or
`intUnit.PriceAdd(intAmount);` to call the function. Run
`python compiler.py --check tutorial/example.nl --json` to check without
writing files. See [resolution rules](specification/semantics.md).

### Actions and control flow

| Actions | Use |
| --- | --- |
| `Read` | Read text with an optional prompt |
| `Int`, `ToDouble`, `HasValue`, `Or` | Parse text, test for a value or choose a fallback |
| `FromJson` | Fill a model, a list or a map from JSON, and say what is wrong with it |
| `ToJson` | Write a model, a list or a map as JSON |
| `Equals`, `Not`, `Over`, `Under` | Compare for equality, not equal, greater than or less than |
| `Within` | Test from a low value up to a high one, both included |
| `Add` | Append an item to a list |
| `At` | One item of a list by its place, or one value of a map by its text |
| `Has`, `Keys`, `Values`, `Remove` | Look in a map, list what it holds, take a value out |
| `Trim`, `Upper`, `Lower`, `RemoveStart`, `RemoveEnd`, `Before`, `After` | Tidy text, or take a part of it |
| `StartsWith`, `EndsWith`, `Has` | Test what is in text |
| `Split` | Cut text into a list: lines, words or letters |
| `Length`, `Sum`, `Max` | Measure text or a list, total a list or find its maximum |
| `DivMod`, `Abs`, `AtLeast`, `AtMost` | Divide with a remainder, drop the sign, keep within a limit |
| `Sqrt`, `Round`, `Floor`, `Ceiling`, `Sin`, `Cos`, `Tan`, `Atan2`, `Near` | Work with doubles. `Round(2)` keeps two decimals |
| `Each` | Do something with every item, or make a new list |
| `Where` | Keep the items that pass a test |
| `Any`, `Every` | Test whether at least one item passes, or all of them |

```nl
listIntPrices(5, 12, 20);
listIntPricesEach(intPrice) {
    if(intPriceOver(10)) {
        printLine intPrice;
    }
}
listIntPricesEach(printLine);                      // print every item
listIntPricesEach(this * 2, listIntCopy);          // a new list
listIntPricesEach(this + 1, this);                 // change the same list
listIntPricesWhere(Over(10), listIntHigh);         // only some of them
if(listIntPricesAny(Over(15))) { printLine "yes"; }
if(listIntPricesEvery(Over(15))) { printLine "all"; }
listIntPricesEach(end, 0, -1, printLine);          // backwards: first, last and step
```

Use `loop` to count. Both ends are included, and `this` is the current number:

```nl
loop(1, 15) {
    if(this(%5)Equals(0)) { printLine this; }      // 5, 10, 15
}
```

Put steps in parentheses to test a calculation. They run left to right, so
`if(intAge(+2, *3, %5)Equals(0))` adds 2, multiplies by 3, takes the remainder by 5
and then compares. `intAge` itself does not change. Without steps, write
`if(intAgeEquals(5))`. See [FizzBuzz](examples/fizzbuzz.nl).

In an `Each` block, `this` is the current item. A range counts from 0 and includes both
ends. It applies to that line only.
`stringAnswerEquals("quit") untilMax(3) { ... }` checks before each iteration
and runs the body at most three times.

### Functions, models and modules

Functions work on local copies. The last parameter holds the result unless
the single-parameter integer shorthand is used. Functions cannot
print, read input, use globals or call a library. Define helpers before
functions that call them. A model method receives an implicit copy
called `self`. Call it with `userBuyer.birthday(userOlder);`.
Model field defaults use `=`, as in `intVisits = 1;`. A number field can have a rule, as in
`intFlutes : > 0 ? fail "A tool needs flutes";`. It is checked whenever a `tool` is made or changed.

Keep reusable definitions in sibling NL files without a target or executable
statements. Import all definitions with `using lists;` or one with
`from lists using keepOver as keepBig;`. Python imports, `py` variables and
event handlers require the Python target. Run only trusted code with Python imports.
Your own `.py` file beside the program works the same way. To put `.nl` files in an existing
Python app, see [projects](docs/guide.md#26-projects): `python nl.py build folder`.
With `target csharp;`, `using System.IO;` brings in .NET, with
[its own names](docs/guide.md#24-net) and `net` variables. `python namelang.py` builds and runs
such a program. The first time, it reads the names of the installed .NET into `~/.namelang`.

## Enums, interfaces and C# applications

```nl
enum operation { Profile, Pocket, Drill }

interface timing {
    function minutes(operationKind, intParts, intResult);
}

model quick implements timing {
    intSetup = 5;
    function minutes(operationKind, intParts, intResult) {
        intResult = self.intSetup + intParts * 2;
    }
}
```

Use `operationKind = operation.Pocket;` to select a member. A parameter named
`timingPlan` accepts models that explicitly implement `timing`. See the
[walkthrough](tutorial/README.md) for two interchangeable implementations,
the C# library generator and the WinUI window.

## Numbers with a fraction, and true or false

```nl
doubleSide = 3; doubleSide(*1.5);          // 4.5
doubleSideSqrt(doubleRoot);
doubleSideRound(intWhole);                 // 5: a double never becomes an int by itself
boolBig = doubleSideOver(4) and intWholeUnder(10);
if(boolBig) { printLine doubleRoot; }
intSeconds = 3725;
intSecondsDivMod(60, intMinutes, intLeft); // 62 and 5
if(doubleSideNear(4.5, 0.001)) { printLine "close enough"; }
```

`/` keeps the fraction: `5 / 2` is 2.5. For an int, say how to round:
`intHalf = 5 / 2 | Round;`, or use `Floor` or `Ceiling`. `|` sends a calculation into any
action or function. Doubles are compared with `Near`, `Within`, `Over` and `Under`, never `Equals`.

## Models inside models

```nl
model point { doubleX; doubleY = 0; }
model move { pointFrom; pointTo; listPointPath; }
pointStart(1, 2);
moveFirst(pointStart, pointStart);
moveFirst.pointTo.doubleX(+5);
moveFirst.listPointPathAdd(moveFirst.pointTo);
printLine moveFirst.pointTo.doubleX;           // 6, and pointStart is unchanged
```

`python compiler.py --library moves.nl Moves.g.cs --namespace Shop.Logic` writes C#
that other C# can call, with plain names such as `Move.To.X`.

## Printing and joined tests

`printLine` shows one value and ends the line. `print` stays on the same line, so you
choose what comes between values. `printLine;` only ends the line:

```nl
loop(1, 3) { print this; print " "; }
printLine;                         // 1 2 3
```

`and` and `or` join whole tests, each starting from the
original value:

```nl
loop(1, 15) {
    if(this(%3)Equals(0) and this(%5)Equals(0)) { printLine "FizzBuzz"; }
    elseIf(this(%3)Equals(0)) { printLine "Fizz"; }
    elseIf(this(%5)Equals(0)) { printLine "Buzz"; }
    else { printLine this; }
}
```

Use one joining word per condition. To combine both, put one `if` inside another.

## if, for doing and for choosing

```nl
if(intAgeOver(17)) { printLine "adult"; } else { printLine "child"; }
stringGroup = if(intAgeOver(21), "old timer")ElseIf(intAgeOver(17), "adult")Else("child");
```

With a block it does something. With a comma it picks a value. A test that can never be
reached, such as over 21 after over 17, is an error.

## Comments

```nl
// to the end of the line
/* over
   several lines */
```

## Examples that are checked

Write what a function should give next to the function:

```nl
example bulkPrice(200, 3) = 600;
example pay(100, 500) fails;        // the contract must reject this
```

A wrong example stops the program from compiling or running. To see every
result, run `python compiler.py --examples examples/bakery.nl`.

## Development

Run `python test.py` with a .NET SDK that can build and run .NET 8 projects.
The suite uses temporary directories, compares the interpreter with generated
Python and C#, and checks invalid programs and expected contract failures.

| File | Responsibility |
| --- | --- |
| [namelang.py](namelang.py) | Runs a program directly |
| [compiler.py](compiler.py) | Compiler commands, scope, type and null checks, shared code generation |
| [core/source.py](core/source.py) | Errors, source positions and tokens |
| [core/values.py](core/values.py), [core/types.py](core/types.py) | Runtime values, and names for type hints |
| [core/names.py](core/names.py) | Splitting a name into type, variable and action |
| [core/nodes.py](core/nodes.py) | Pieces of a parsed program |
| [core/parser.py](core/parser.py) | Imports, definitions and examples |
| [core/statements.py](core/statements.py) | Statements and expressions |
| [core/checks.py](core/checks.py) | Rules shared by the interpreter and compiler, including what each action accepts |
| [core/interpreter.py](core/interpreter.py), [core/examples.py](core/examples.py) | Running programs and `example` lines |
| [nl.py](nl.py), [winui.py](winui.py) | Window CLI, bindings, events and WinUI project generation |
| [python_target.py](python_target.py), [csharp.py](csharp.py) | Target syntax and runtime helpers |
| [core/helpers.py](core/helpers.py) | Keeping only the runtime helpers a program uses |
| [test.py](test.py) | Cross-target and diagnostic tests |
| [vscode-nl](vscode-nl/README.md) | VS Code colours, autocomplete, underlined mistakes and running programs |
| [examples](examples) | Small runnable programs |
| [specification/proposals.md](specification/proposals.md) | Ideas that are not implemented yet |
