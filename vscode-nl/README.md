# NL syntax highlighting

Colours each part of a name separately: container (`list`), primitive (`int`, `string`), variable, action.
Nullable variables (`int?Age`) are orange and italic, including the `?`.

Version 0.1.2 highlights inline comparisons and the `?`, `??` and `???` fallback operators.

Version 0.1.3 highlights scope owners and `::` in expressions like `intOrder::intTotalAdd(this)`.

Version 0.1.4 highlights `return` statements.

Version 0.1.5 highlights `enum`, `interface` and `implements`.

Version 0.1.6 highlights WinUI window declarations, controls and events.

From this directory, run `code --install-extension nl-syntax-0.1.6.vsix`, then reload VS Code.

The action list in `syntaxes/nl.tmLanguage.json` must match `ACTIONS` in
`namelang.py`. Update both when adding an action, then rebuild with
`npx @vscode/vsce package --allow-missing-repository --skip-license`.
