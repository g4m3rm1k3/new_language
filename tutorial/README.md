# Build a WinUI job planner with NameLang

You will compare two ways to run a batch. A single setup is quicker to prepare.
A fixture takes longer to set up but saves time on each part. At what quantity
does the fixture start to pay off?

The times are fictional. This application plans a batch and never connects to
a machine or generates machine instructions.

## 1. Run before editing

From the repository root on Windows x64, run the following commands in PowerShell.
Use Python 3.10 or later and a .NET SDK that targets .NET 10. The Windows project
references the Windows App SDK and Windows SDK BuildTools through NuGet.

```powershell
python namelang.py tutorial/example.nl
dotnet run --project tutorial/JobPlanner
```

If Python is outside your PATH, set its location for the current PowerShell
session. Replace the example path with your Python executable.

```powershell
$env:NameLangPython = "C:\path\to\python.exe"
& $env:NameLangPython namelang.py tutorial/example.nl
dotnet run --project tutorial/JobPlanner
```

The console prints `Pocket`, `62`, `50`. The app starts with **Pocket** and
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

## 2. Give the operation a type

Open [planning.nl](planning.nl). An enum defines a closed set of named values.

```nl
enum operation { Profile, Pocket, Drill }
```

The lowercase name becomes a type prefix. In [example.nl](example.nl),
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

## 6. Follow the same call into WinUI

1. [JobPlanner.csproj](JobPlanner/JobPlanner.csproj) runs the NameLang compiler
   before building when the source or generator changes. You can override the
   interpreter with `-p:NameLangPython=C:\path\to\python.exe`.
2. [Planning.g.cs](JobPlanner/Planning.g.cs) contains a native enum, interface,
   records and the generated static entry point. Treat it as build output.
3. [App.xaml.cs](JobPlanner/App.xaml.cs) creates the window.
   [MainWindow.xaml](JobPlanner/MainWindow.xaml) declares the operation picker,
   quantity input, result text and two time bars.
4. [MainWindow.xaml.cs](JobPlanner/MainWindow.xaml.cs) populates the picker
   with `Enum.GetNames<M_operation>()` and calls the generated API twice.

```csharp
int single = NameLangApi.fn_Estimate(count, kind, new M_single());
int fixture = NameLangApi.fn_Estimate(count, kind, new M_fixture());
```

The generated library has no `Main`. WinUI owns startup and rendering.
The library is compiled into the same assembly and uses internal C# types.
Python is needed to regenerate the library, never to run the built app.

**Try a change.** Close the window. Change the fixture setup from 18 to 15
in `planning.nl` and rerun the project. For Pocket × 8, fixture time drops
to 47 minutes. Restore 18 and rebuild before running the tests.

## 7. Check changes independently

```powershell
python compiler.py --check tutorial/example.nl --json
python compiler.py --check tutorial/planning.nl --target csharp --json
python compiler.py --library tutorial/planning.nl tutorial/JobPlanner/Planning.g.cs
python test.py
```

The first command checks both declared targets. The second checks the C# target
for the definitions module. Both run without writing output. The third shows
the generation step normally run by MSBuild. The suite also needs a
.NET 8 runtime and targeting pack. It compares the interpreter and generated
programs against expected results. The window itself is a separate manual check.

If the normal restore cannot reach NuGet and the packages are already cached,
run `dotnet restore tutorial/JobPlanner --source "$HOME\.nuget\packages"`
followed by `dotnet run --project tutorial/JobPlanner --no-restore`.
