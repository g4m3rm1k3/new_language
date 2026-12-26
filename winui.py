"""WinUI declarations, event type checking and generation for the C# target."""
from dataclasses import dataclass
from pathlib import Path
import re
from xml.sax.saxutils import escape

import csharp
import pathlib
from typing import Any, NoReturn
from compiler import Compiler, compile_program
from core.checks import audit, check_failures
from core.names import Ref
from core.parser import Parser
from core.source import LangError, tokenize
from core.values import EnumDef
from core.types import Block, Node


@dataclass
class Control:
    kind: str
    ref: Ref
    label: Any = ""
    default: object = None
    unit: Any = ""

    @property
    def key(self) -> str:
        return self.ref.key


class WindowParser(Parser):
    def error(self, message: str, token: int | None = None) -> NoReturn:
        at = token if token is not None else self.t[self.i][2]
        raise LangError(f"line {at}: {message}", code="NL201", token=at)

    def identifier(self) -> str:
        kind, word, at = self.next()
        if kind != "word" or not re.fullmatch("[a-z][a-zA-Z0-9_]*", word):
            self.error("expected a name starting with a lowercase letter", at)
        return word

    def literal(self, kind: str) -> int | str:
        if kind == "string":
            token, text, at = self.next()
            if token != "str":
                self.error("expected quoted text", at)
            return text[1:-1]
        if kind == "int":
            return self.parameter_value([])
        at = self.t[self.i][2]
        value = self.atom()
        if value[0] != "enum" or value[1].type != kind:
            self.error(f"expected a {kind} member", at)
        return value[1].name

    def property(self, name: str, kind: str) -> int | str:
        self.expect(name)
        self.expect("=")
        value = self.literal(kind)
        self.expect(";")
        return value

    def event(self) -> Block:
        self.expect("(")
        self.expect(")")
        return self.braces(self.t[self.i][2])

    def button(self) -> None:
        name = self.identifier()
        if name in self.buttons:
            self.error(f"duplicate button {name}")
        self.expect("{")
        label = self.property("stringLabel", "string")
        self.expect("onClick")
        if [t[1] for t in self.t[self.i:self.i+4]] == ["(", ")", "{", "reset"]:
            for token in ("(", ")", "{", "reset", "(", ")", ";", "}"):
                self.expect(token)
            body = None
        else:
            body = self.event()
        self.expect("}")
        self.buttons[name] = (label, body)

    def control(self, kind: str) -> None:
        _, name, at = self.next()
        ref = Ref(name, at, self.actions, self.models, self.functions)
        if ref.action or ref.field or ref.glob or ref.nullable or name in self.controls:
            self.error(f"expected a unique plain binding for {kind}", at)
        expected = {"numberbox":"int", "bar":"int", "text":"string", "headline":"string"}
        if kind == "dropdown":
            if not isinstance(ref.fields, EnumDef):
                self.error("dropdown needs an enum variable", at)
        elif ref.type != expected[kind]:
            self.error(f"{kind} needs a {expected[kind]} variable", at)
        control = self.controls[name] = Control(kind, ref)
        if kind in ("dropdown", "numberbox"):
            self.expect("{")
            control.label = self.property("stringLabel", "string")
            control.default = self.property(ref.type + "Default", ref.type)
            self.expect("}")
            self.inputs.append(control)
        else:
            if kind == "bar":
                self.expect("(")
                control.label = self.literal("string")
                self.expect(",")
                control.unit = self.literal("string")
                self.expect(")")
                self.bars.append(control)
            self.expect(";")
            self.outputs.append(control)

    def window(self) -> None:
        for token in ("target", "csharp", ";", "using", "winui", ";"):
            self.expect(token)
        self.targets = ["csharp"]
        while self.peek() in ("using", "from"):
            self.using()
        if self.spaces or self.picked_types:
            self.error("a window cannot use the names of .NET yet")
        if self.libs or "String" in self.actions:
            self.error("WinUI requires local NL modules and reserves the String action")
        self.actions.append("String")
        self.expect("window")
        name = self.identifier()
        self.name = name[0].upper() + name[1:]
        self.controls: dict[str, Control] = {}
        self.buttons: dict[str, tuple[Any, Any]] = {}
        self.settings: dict[str, Any] = {}
        self.inputs: list[Control] = []
        self.outputs: list[Control] = []
        self.bars: list[Control] = []
        self.change: Block | None = None
        self.expect("{")
        while self.peek() != "}":
            key = self.peek()
            if key in ("stringTitle", "stringBrand", "stringHeading", "stringSubtitle",
                       "stringHint", "stringFooter", "intWidth", "intHeight"):
                if key in self.settings:
                    self.error(f"duplicate property {key}")
                self.settings[key] = self.property(key, "int" if key.startswith("int") else "string")
            elif key in ("dropdown", "numberbox", "bar", "headline", "text"):
                self.next()
                self.control(key)
            elif key == "button":
                self.next()
                self.button()
            elif key == "onChange" and self.change is None:
                self.next()
                self.change = self.event()
            else:
                self.error(f"unexpected window declaration '{key}'")
        self.expect("}")
        if self.t[self.i][0] != "eof" or self.globals:
            self.error("use one window without globals")
        if self.change is None and not any(body for _, body in self.buttons.values()):
            self.error("provide onChange or a button that computes the outputs")
        for key in ("intWidth", "intHeight"):
            if self.settings.get(key, 1) <= 0:
                self.error(f"{key} must be positive")


class EventCompiler(Compiler):
    """Reuse ordinary NL scope, call and expression rules inside UI handlers."""
    def __init__(self, window: WindowParser) -> None:
        super().__init__([], csharp, window.functions, window.models)
        self.depth = 3
        for c in window.inputs:
            self.scopes[0][c.key] = self.fresh(c.key)
        for c in window.outputs:
            self.declare(c.ref)

    def show(self, node: Node, this: Any) -> None:
        raise LangError(f"line {node[2]}: use window bindings instead of console I/O", token=node[2])

    def call(self, ref: Ref, args: list[Node], this: Any) -> None:
        if ref.action == "Read":
            self.fail(ref, "use window bindings instead of console I/O")
        if ref.action != "String":
            return super().call(ref, args, this)
        if len(args) != 1 or not (ref.type == "int" or isinstance(ref.fields, EnumDef)):
            self.fail(ref, "String needs an int or enum receiver and a string destination")
        self.store(self.target(args[0], ref.line), self.read(ref) + ".ToString()", "string")


def xml(value: Any) -> str:
    # Prevent a literal label from being interpreted as a XAML markup extension.
    return ("{}" if value.startswith("{") else "") + escape(value, {'"': "&quot;"})


def layout(w: WindowParser) -> str:
    settings = {k: xml(v) for k, v in w.settings.items() if k.startswith("string")}
    title = settings.get("stringTitle", w.name)
    heading = settings.get("stringHeading", title)
    lines = [f'''<Window x:Class="{w.name}.MainWindow"
    xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
    Title="{title}">
  <ScrollViewer Background="#101A25" RequestedTheme="Dark" VerticalScrollBarVisibility="Auto">
    <StackPanel Padding="32,28" Spacing="20" MaxWidth="850">
      <Grid>
        <Grid.ColumnDefinitions><ColumnDefinition Width="*"/><ColumnDefinition Width="Auto"/></Grid.ColumnDefinitions>
        <StackPanel Spacing="6">''']
    if "stringBrand" in settings:
        lines.append(f'          <TextBlock Text="{settings["stringBrand"]}" CharacterSpacing="160" Foreground="#65E1C5" FontSize="12" FontWeight="SemiBold"/>')
    lines.append(f'          <TextBlock Text="{heading}" FontSize="32" FontWeight="SemiBold" TextWrapping="Wrap"/>')
    if "stringSubtitle" in settings:
        lines.append(f'          <TextBlock Text="{settings["stringSubtitle"]}" Foreground="#B2C2D2" TextWrapping="Wrap"/>')
    lines.extend(['        </StackPanel>', '        <StackPanel Grid.Column="1" Spacing="6">'])
    for name, (label, _) in w.buttons.items():
        lines.append(f'          <Button Content="{xml(label)}" Click="Click_{name}"/>')
    lines.extend(['        </StackPanel>', '      </Grid>'])
    for i in range(0, len(w.inputs), 2):
        pair = w.inputs[i:i+2]
        lines.append('      <Grid ColumnSpacing="16"><Grid.ColumnDefinitions>' +
                     '<ColumnDefinition Width="*"/>' * len(pair) + '</Grid.ColumnDefinitions>')
        for col, c in enumerate(pair):
            props = f'Grid.Column="{col}" x:Name="ui_{c.key}" Header="{xml(c.label)}" HorizontalAlignment="Stretch"'
            if c.kind == "dropdown":
                lines.append(f'        <ComboBox {props}/>')
            else:
                lines.append(f'        <NumberBox {props} SpinButtonPlacementMode="Inline" ValidationMode="Disabled" LargeChange="10"/>')
        lines.append('      </Grid>')
    lines.append('      <TextBlock x:Name="Error" Foreground="#FFB69F" TextWrapping="Wrap" Visibility="Collapsed" AutomationProperties.LiveSetting="Assertive"/>')
    lines.append('      <StackPanel x:Name="Results" Spacing="14" Visibility="Collapsed">')
    labels = [c for c in w.outputs if c.kind != "bar"]
    if labels:
        lines.append('        <Border CornerRadius="12" Background="#183B40" Padding="22,18"><StackPanel Spacing="4">')
        for c in labels:
            style = ('FontSize="23" FontWeight="SemiBold" Foreground="#88F1D8" AutomationProperties.LiveSetting="Polite"'
                     if c.kind == "headline" else 'Foreground="#D0E8E8"')
            lines.append(f'          <TextBlock x:Name="ui_{c.key}" TextWrapping="Wrap" {style}/>')
        lines.append('        </StackPanel></Border>')
    if w.bars:
        lines.append('        <Border CornerRadius="12" Background="#1C2A39" Padding="22,20"><StackPanel Spacing="12">')
        for i, c in enumerate(w.bars):
            color = ("#98B8FF", "#65E1C5", "#FFCC88")[i % 3]
            lines.append(f'''          <Grid>
            <TextBlock Text="{xml(c.label)}" FontWeight="SemiBold"/>
            <TextBlock x:Name="value_{c.key}" HorizontalAlignment="Right"/>
          </Grid>
          <ProgressBar x:Name="ui_{c.key}" Foreground="{color}" Background="#304457" Height="10" AutomationProperties.Name="{xml(c.label)}"/>''')
        if "stringHint" in settings:
            lines.append(f'          <TextBlock Text="{settings["stringHint"]}" FontSize="12" Foreground="#AEC1D4" TextWrapping="Wrap"/>')
        lines.append('        </StackPanel></Border>')
    lines.append('      </StackPanel>')
    if "stringFooter" in settings:
        lines.append(f'      <TextBlock Text="{settings["stringFooter"]}" FontSize="12" Foreground="#9BB0C4" TextWrapping="Wrap"/>')
    return "\n".join(lines + ["    </StackPanel>", "  </ScrollViewer>", "</Window>", ""])


def handler(w: WindowParser, name: str, body: Block) -> str:
    compiler = EventCompiler(w)
    compiler.block(body)
    check_failures(w.functions, body)
    audit({}, body, [c.key for c in w.outputs])
    lines = [f"    private void {name}()", "    {", "        try", "        {", "            checked", "            {"]
    for c in w.inputs:
        if c.kind == "dropdown":
            lines.append(f"                var {c.key} = Enum.Parse<{csharp.cs_type(c.ref.type)}>((string)ui_{c.key}.SelectedItem);")
        else:
            message = csharp.string(c.label + " requires a whole number.")
            lines.extend([f"                if (!int.TryParse(ui_{c.key}.Text, out int {c.key}))",
                          f"                    throw new ArgumentException({message});"])
    lines.extend("    " + line for line in compiler.lines)
    if w.bars:
        lines.append("                int scale = 1;")
        for c in w.bars:
            lines.append(f"                scale = Math.Max(scale, {c.key});")
    for c in w.outputs:
        if c.kind == "bar":
            suffix = csharp.string(" " + c.unit if c.unit else "")
            lines.extend([f"                ui_{c.key}.Maximum = scale;",
                          f"                ui_{c.key}.Value = {c.key};",
                          f"                value_{c.key}.Text = {c.key}.ToString() + {suffix};"])
        else:
            lines.append(f"                ui_{c.key}.Text = {c.key};")
    lines.append('''                Error.Visibility = Visibility.Collapsed;
                Results.Visibility = Visibility.Visible;
            }
        }
        catch (Exception ex) when (ex is ArgumentException or ArithmeticException or InvalidOperationException or IndexOutOfRangeException)
        {
            Results.Visibility = Visibility.Collapsed;
            Error.Text = ex.Message;
            Error.Visibility = Visibility.Visible;
        }
    }''')
    return "\n".join(lines)


def codebehind(w: WindowParser) -> str:
    width, height = w.settings.get("intWidth", 760), w.settings.get("intHeight", 700)
    lines = [f'''// Generated from a NameLang window.
using System;
using Microsoft.UI.Xaml;
using Windows.Graphics;
using System.Collections.Generic;
using System.Linq;
using static NameLangApi;

namespace {w.name};

public sealed partial class MainWindow : Window
{{
    private bool resetting;
    public MainWindow()
    {{
        InitializeComponent();
        AppWindow.Resize(new SizeInt32({width}, {height}));''']
    for c in w.inputs:
        if c.kind == "dropdown":
            lines.append(f"        ui_{c.key}.ItemsSource = Enum.GetNames<{csharp.cs_type(c.ref.type)}>();")
            lines.append(f"        ui_{c.key}.SelectionChanged += (_, _) => Changed();")
        else:
            lines.append(f"        ui_{c.key}.ValueChanged += (_, _) => Changed();")
            lines.append(f"        ui_{c.key}.LostFocus += (_, _) => Changed();")
    lines.extend(["        ResetInputs();", "    }", "", "    private void ResetInputs()", "    {", "        resetting = true;"])
    for c in w.inputs:
        if c.kind == "dropdown":
            lines.append(f"        ui_{c.key}.SelectedIndex = {c.ref.fields.members.index(c.default)};")
        else:
            lines.append(f"        ui_{c.key}.Value = {c.default};")
            lines.append(f'        ui_{c.key}.Text = "{c.default}";')
    lines.extend(["        resetting = false;", "        Error.Visibility = Results.Visibility = Visibility.Collapsed;"])
    if w.change is not None:
        lines.append("        Refresh();")
    lines.extend(["    }", "", "    private void Changed()", "    {", "        if (resetting) return;"])
    if w.change is not None:
        lines.append("        DispatcherQueue.TryEnqueue(Refresh);")
    else:
        lines.append("        Error.Visibility = Results.Visibility = Visibility.Collapsed;")
    lines.append("    }")
    if w.change is not None:
        lines.append(handler(w, "Refresh", w.change))
    for name, (_, body) in w.buttons.items():
        action = "ResetInputs" if body is None else "Run_" + name
        lines.append(f"    private void Click_{name}(object sender, RoutedEventArgs args) => {action}();")
        if body is not None:
            lines.append(handler(w, action, body))
    return "\n".join(lines + ["}", ""])


def render(path: pathlib.Path, source: str | None = None) -> tuple[Any, ...]:
    path = Path(path)
    window = WindowParser(tokenize(path.read_text(encoding="utf-8") if source is None else source, path), path.parent)
    window.window()
    window_code = ""

    def beside() -> str:        # written once the domain is known, and it shares the domain's helpers
        nonlocal window_code
        window_code = codebehind(window)
        return window_code
    domain = compile_program(window, [], "csharp", library=True, beside=beside)
    files = {"Logic.g.cs": domain, "MainWindow.xaml": layout(window), "MainWindow.xaml.cs": window_code}
    templates = Path(__file__).with_name("winui_templates")
    for filename in ("App.xaml", "App.xaml.cs", "app.manifest", "Window.csproj"):
        template = (templates / (filename + ".in")).read_text(encoding="utf-8")
        key = window.name + ".csproj" if filename == "Window.csproj" else filename
        files[key] = template.replace("__APP__", window.name)
    return window.name, files
