# WinUI extension · draft 1

The [portable grammar](grammar.ebnf) supplies expressions, references and
statements. Window files use the C# target. The generator produces one
unpackaged Windows x64 application. The portable interpreter does not run UI
declarations. Use `python nl.py check file.nl --json` or
`python compiler.py --check file.nl --target csharp --json` to check them.

```ebnf
application = "target", "csharp", ";", "using", "winui", ";",
              { import }, "window", name, "{", { declaration }, "}" ;
name        = lower, { lower | upper | digit | "_" } ;
declaration = setting | dropdown | numberbox | label | bar | button | change ;
setting     = ( "stringTitle" | "stringBrand" | "stringHeading" |
                "stringSubtitle" | "stringHint" | "stringFooter" ), "=", string, ";"
            | ( "intWidth" | "intHeight" ), "=", integer, ";" ;
caption     = "stringLabel", "=", string, ";" ;
dropdown    = "dropdown", typedName, "{", caption,
              enumDefault, "=", enumValue, ";", "}" ;
enumDefault = ? bound enum type name immediately followed by Default ? ;
numberbox   = "numberbox", typedName, "{", caption,
              "intDefault", "=", signed, ";", "}" ;
label       = ( "headline" | "text" ), typedName, ";" ;
bar         = "bar", typedName, "(", string, ",", string, ")", ";" ;
button      = "button", name, "{", caption, "onClick", "(", ")",
              ( block | "{", "reset", "(", ")", ";", "}" ), "}" ;
change      = "onChange", "(", ")", block ;
```

## Bindings

Import local NL definitions after `using winui;`. Use plain, non-nullable
variables. Each binding name, setting and button name is unique within its
category. Defaults are literals. Window dimensions default to 760 × 700.

| Declaration | Meaning |
| --- | --- |
| `dropdown operationKind` | Enum input. Use `operationDefault = operation.Pocket;` |
| `numberbox intCount` | Signed integer input. Non-integer text produces an error |
| `headline stringSummary;` | Emphasized output |
| `text stringDescription;` | Regular output |
| `bar intMinutes("Time", "min");` | Integer output with caption and unit. Use nonnegative values in a common unit |
| `button calculate` | Invoke its own `onClick()` handler |

Layout follows a fixed template. Buttons appear beside the heading, inputs in
rows of two, text outputs in one group and bars in a second group. Each group
preserves declaration order. The common bar maximum is at least 1. The hint
appears below the bars when present. Labels are escaped as XAML text.

## Events

Provide one `onChange()`, a calculation button, or both. At startup the
window restores the declared input defaults. With `onChange()`, it then
computes the results and recomputes on selection changes and committed number
edits. Without it, results stay hidden until a calculation button is pressed.

Each invocation reads all controls into typed locals. String outputs start
empty and integer outputs start at zero. Use ordinary NL calculations,
conditions and function calls. The window-only `String` action accepts
an integer or enum and writes a string destination, for example
`intMinutesString(stringTime);`. Handlers may use local models and imported
functions. Globals, console I/O, Python interop and persistent event variables
are outside this extension. Assigning an input local does not modify its control.

After a successful invocation the window publishes all output values together.
Invalid numbers, contract errors and arithmetic overflow hide the previous
results and display an error. The special button body `onClick() { reset(); }`
restores defaults without first parsing the old values, then runs the change
handler if present.

## Build commands

From the repository root, use `.\nl.cmd` in PowerShell or `python nl.py`.
The first argument is `check`, `generate`, `build` or `run`, followed by the
window source path. `check` supports `--json`. Use `-o` to select an empty
project directory and `--source` to select a NuGet feed. The default output
directory is `bin/nl/<WindowName>` beside the source. Generated projects have
a `.nl-generated` marker. Build again from NL after edits. A direct .NET build
only compiles the last generated snapshot.

This first version supports one window and the controls above. It does not
provide arbitrary XAML, custom layouts, navigation or a 3D viewport.
