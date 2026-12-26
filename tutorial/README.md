# Build a WinUI job planner with NameLang

You will compare two ways to run a batch. A single setup is quicker to prepare.
A fixture takes longer to set up but saves time on each part. At what quantity
does the fixture start to pay off?

The times are fictional. This application plans a batch and never connects to
a machine or generates machine instructions.

## 1. Run before editing

The entire application has two source files. [window.nl](window.nl) declares
the interface and handles input. [planning.nl](planning.nl) defines the estimates.
You can copy just these two files into a new folder and build with the NameLang
toolchain. The older handwritten [JobPlanner](JobPlanner) is a reference only.

From the repository root on Windows x64, run this command in PowerShell.
Use Python 3.10 or later and a .NET SDK that targets .NET 10. The Windows project
references the Windows App SDK and Windows SDK BuildTools through NuGet.

```powershell
.\nl.cmd run tutorial\window.nl
```

If Python is outside your PATH, set its location for the current PowerShell
session. Replace the example path with your Python executable.

```powershell
$env:NameLangPython = "C:\path\to\python.exe"
.\nl.cmd run tutorial\window.nl
```

The app starts with **Pocket** and
**8 parts**. The single setup takes 6 + 7 × 8 = 62 minutes. The fixture takes
18 + 4 × 8 = 50 minutes. The headline shows a 12-minute saving.

Try these values and press Enter after typing. Reset restores the original job.

| Operation | Parts | Single | Fixture | Expected outcome |
| --- | ---: | ---: | ---: | --- |
| Pocket | 1 | 13 | 22 | Single saves 9 min |
| Pocket | 4 | 34 | 34 | Tie |
| Pocket | 9 | 69 | 54 | Fixture saves 15 min |
| Profile | 6 | 30 | 30 | Tie |
| Drill | 12 | 30 | 30 | Tie |
| Drill | 0 | — | — | Input requirement fails |

For a smaller first exercise, run `.\nl.cmd run tutorial\double.nl`.
This [single-file app](double.nl) has one number box and one Calculate button.
The button's `onClick()` doubles 21 and displays “Answer = 42”. Change the
multiplier or the label and run it again. Close a running app before rebuilding it.

## 2. Give the operation a type

Open [planning.nl](planning.nl). An enum defines a closed set of named values.

```nl
enum operation { Profile, Pocket, Drill }
```

The lowercase name becomes a type prefix. Run the optional console example
with `python namelang.py tutorial/example.nl`. It prints `Pocket`, `62`, `50`.
In [example.nl](example.nl),
`operationKind` is a variable and `operation.Pocket` is a constant.

```nl
operationKind = operation.Pocket;
operationKindPrint();
```

Try changing `Pocket` to `Drill` in the example. The totals for eight parts
become 22 and 26. Try `operation.Bore` to see a diagnostic for a missing
member. Restore `Pocket` before running the regression suite.

Now add `Grind` to the **declaration** in `planning.nl`. Run
`python compiler.py --check tutorial/planning.nl --target csharp --json`.
Expect `NL102` naming `operation.Grind`. Each model uses one exhaustive
`if` / `elseIf` chain. Add a case for Grind to the single setup and check again.
The checker now points to the fixture. Add its own case there too. The picker
will include Grind after rebuilding. Restore the original three operations
and both chains before continuing.

An explicit `else` permits a shared fallback for every remaining member, including
future ones. This planner deliberately requires a decision for each new operation.

## 3. Describe what every plan must do

```nl
interface timing {
    function minutes(operationKind, intParts : > 0 <= 1000, intResult : > 0);
}
```

The semicolon ends a signature. A timing plan must accept an operation and a
part count from 1 to 1000 and produce a positive integer. The last parameter is the destination.
The object providing the method is implicit. No setup formula belongs here.

## 4. Supply a strategy

Read the two `implements timing` models in [planning.nl](planning.nl).
Here is a third model you can insert **above** `function estimate`.

```nl
model prototype implements timing {
    intSetup = 1;

    function minutes(operationKind, intParts : > 0 <= 1000, intResult : > 0) {
        intResult = prototypeSelf.intSetup + 9 * intParts;
    }
}
```

Append these lines to `example.nl` and run it again.

```nl
prototypeQuick;
intPartsEstimate(operationKind, prototypeQuick, intTime);
intTimePrint();       // 73
```

The existing estimator accepts the third plan unchanged. Change its method
by removing the upper count bound to see a signature mismatch (`NL104`).
Undo those edits when done.
The window deliberately compares the two original plans. A third visual row
would also need a corresponding control and a call in the window.

## 5. Follow one call across the interface

```nl
function estimate(intParts : > 0 <= 1000, operationKind, timingPlan, intResult : > 0) {
    timingPlan.Minutes(operationKind, intParts, intResult);
}
```

In `intPartsEstimate(operationKind, fixtureBatch, intTime)`, the receiver
supplies the count. The checker verifies that `fixtureBatch` implements
`timing`. The concrete object selects the `minutes` method at runtime.
The destination receives a value only after the result passes its check.
The declaration `minutes` becomes `.Minutes` at the call site. The compiler
checks each implementation against the interface contract. Calling
`new M_single().Minutes(M_operation.Pocket, -10)` directly from C# also
throws an argument exception, even though it skips `estimate`.

## 6. Build the window in NameLang

Open [window.nl](window.nl). The first three lines select C#, enable WinUI,
and load the sibling planning module. The window name becomes the project name.
Inside the window, a control name is a typed binding.

```nl
dropdown operationKind {
    stringLabel = "Operation";
    operationDefault = operation.Pocket;
}
numberbox intParts {
    stringLabel = "Parts in batch";
    intDefault = 8;
}
bar intFixtureTime("Batch fixture", "min");
```

The dropdown gets all members from the enum. The number box supplies an integer.
The bar displays the value written to `intFixtureTime`. Every bar in a window
uses the same scale. An `onChange()` handler runs once on startup and again when
the user commits an edit or changes the selection.

```nl
fixtureBatch;
intPartsEstimate(operationKind, fixtureBatch, intFixtureTime);
```

Read the rest of the handler to see the tie and savings calculations. The
`String` action converts an integer or enum into a label. A failed requirement
hides the previous results and shows the error. Reset restores the declared
defaults, even if the current input cannot be parsed.

```nl
button reset {
    stringLabel = "Reset";
    onClick() { reset(); }
}
```

**Add a row.** With the prototype model from step 4, add
`bar intPrototypeTime("Prototype", "min");` next to the other bars.
Inside `onChange()`, add `prototypeQuick;` followed by
`intPartsEstimate(operationKind, prototypeQuick, intPrototypeTime);`.
Run the window again. The third bar reads 73 min. The headline still compares
the original two plans until you change its logic.

**Try a change.** Close the window. Change the fixture setup from 18 to 15
in `planning.nl` and rerun the project. For Pocket × 8, fixture time drops
to 47 minutes. Restore 18 and rebuild before running the tests.

## 7. Check, generate and build separately

```powershell
.\nl.cmd check tutorial\window.nl --json
.\nl.cmd generate tutorial\window.nl
.\nl.cmd build tutorial\window.nl
python test.py
```

`check` validates in memory. `generate` writes the project under
`tutorial/bin/nl/JobPlanner`. `build` does both steps and invokes .NET.
`run` also opens the result. Each command starts from the NL source.
The Python equivalent is `python nl.py build tutorial/window.nl`.

Read the generated `MainWindow.xaml` for layout, `MainWindow.xaml.cs` for
events, and `Logic.g.cs` for the models and contracts. The generator also
writes the project, application startup and manifest. Edit the NL inputs.
Regeneration replaces generated files. Pass `-o path` for a separate empty
output folder. The executable needs its adjacent runtime files and .NET 10.
It does not need Python.

For offline builds with an existing NuGet cache, use
`.\nl.cmd build tutorial\window.nl --source "$HOME\.nuget\packages"`.
The test suite additionally needs a .NET 8 runtime and targeting pack.
It tests the generated event code using stand-in controls. Check the real
window with the table in step 1.
