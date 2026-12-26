"""Run each program three ways (interpreter, C#, Python). Needs the .NET SDK."""
import json, pathlib, subprocess, sys, tempfile
from compiler import compile_source
here = pathlib.Path(__file__).resolve().parent
PROJ = ('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
        '<TargetFramework>net8.0</TargetFramework></PropertyGroup></Project>')
def sh(args, data=""):
    return subprocess.run(args, input=data, capture_output=True, text=True)
EXPECTED = {
    "enum else": "fallback\n",
    "explicit actions": "7\n2\n11\n",
    "destination alias": "7\n4\n",
    "tutorial": "Pocket\n62\n50\n",
    "dispatch": "10\n20\n13\n19\n",
    "named scopes": "5\nNo matches\n20\n25\n[10, 15]\n50\n55\n[10, 15, 30]\n999\n45\n",
    "lazy zero and reset": "0\n-1\n0\n",
    "function ownership": "6\n-1\n1\n2\n3\n",
    "nested ownership": "2\n4\n6\n",
    "contracts": "70\n24\n16\n16\n8\n8\n8\n0\n1\nAsk again\nQuit\nContinue\n",
    "invalid sentinel": "-1\n-1\n3\n-1\n-1\n-1\n-1\n",
    "missing sentinel": "-1\n-1\n2\n0\n1\n",
    "fallbacks": "3\n4\n6\n4\n5\nGuest\n",
    "original bound": "5\n",
    "compact checks": "1\n7\n3\n",
}
FAILURES = {
    "strict input": ("intN : > 0", "intOut", "intOut = intN;", "intN > 0"),
    "null only": ("intN : > 0 ?? 2", "intOut", "intOut = intN;", "intN > 0"),
    "early result": ("intN", "intOut : > 0", "ifThisEquals(0, return 0); return 1;", "intOut > 0"),
    "strict result": ("intN", "intOut : >= 0", "intOut = -1;", "intOut >= 0"),
}
CASES = {
 "enum else": ('enum mode { Fast, Slow } modeA = mode.Slow; '
               'ifModeAEquals(mode.Fast) { modeAPrint(); } '
               'else { stringS = "fallback"; stringSPrint(); }', ""),
 "explicit actions": ("""
    function priceAdd(intN,intOut) { intOut = intN + 1; }
    intUnit = 10; intUnitPrice = 5; intAmount = 2;
    intUnitPrice.Add(intAmount); intUnitPricePrint(); intAmountPrint();
    intUnit.PriceAdd(intAmount); intAmountPrint();
 """, ""),
 "destination alias": ("""
    function debit(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
    model wallet { intAmount; }
    intBalance = 10; walletA(3);
    intBalanceDebit(walletA.intAmount,intBalance); intBalancePrint();
    intBalanceDebit(walletA.intAmount,walletA.intAmount); walletA.intAmountPrint();
 """, ""),
 "tutorial": ((here/"tutorial/example.nl").read_text(), ""),
 "dispatch": ("""using planning;
    singleOne; fixtureBatch; intN = 1;
    operationKind;
    intNEstimate(operationKind, singleOne, intT); intTPrint();
    intNEstimate(operation.Profile, fixtureBatch, intT); intTPrint();
    intNEstimate(operation.Pocket, singleOne, intT); intTPrint();
    intNEstimate(operation.Drill, fixtureBatch, intT); intTPrint();
 """, ""),
 "invalid sentinel": ("""
    function choice(intN : > 0 <= 5 ? -1) { return this; }
    function shared(intN : > 0 ??? -1) { return this; }
    function normalize(intN, intOut : > 0 ? -1) { return intN; }
    intA = 0; intAChoice(intD); intDPrint();
    intA = -5; intAChoice(intD); intDPrint();
    intA = 3; intAChoice(intD); intDPrint();
    intA = 6; intAChoice(intD); intDPrint();
    int?B; int?BShared(intD); intDPrint();
    int?B = 0; int?BShared(intD); intDPrint();
    intA = 0; intANormalize(intD); intDPrint();
 """, ""),
 "missing sentinel": ("""
    function checkAmount(intX, intN : > 0 ? 2 ?? -1, intOut) { return intN; }
    function canAfford(intBalance: > 0 ?? -1) {
        ifThisEquals(-1, return 0)
        return 1;
    }
    intA = 10; int?B;
    intACheckAmount(intD); intDPrint();
    intACheckAmount(int?B, intD); intDPrint();
    intACheckAmount(-1, intD); intDPrint();
    int?BCanAfford(intD); intDPrint();
    intACanAfford(intD); intDPrint();
 """, ""),
 "named scopes": ((here/"scopes.nl").read_text(), ""),
 "lazy zero and reset": ("""
    listIntRows(1, 0, 1);
    listIntRowsEach(intRow) {
        ifIntRowOver(0) { intRow::intTotalAdd(0); }
        intTotalOr(-1, intShown);
        intShownPrint();
    }
 """, ""),
 "function ownership": ("""
    function collect(listIntItems, intOut) {
        listIntItemsEach() { collect::intValueAdd(this); }
        intValueOr(-1, intOut);
    }
    listIntA(1,2,3); listIntEmpty;
    listIntACollect(intSum); intSumPrint();
    listIntEmptyCollect(intSum); intSumPrint();
    listIntAEach() { thisPrint(); }
 """, ""),
 "nested ownership": ("""
    function countAll(listIntRows, intOut) {
        listIntRowsEach(intRow) {
            listIntRowsEach(intCol) {
                intRow::intTotalAdd(intRow);
                countAll::intTotalAdd(intCol);
            }
            intTotalOr(0, intPartial);
            listIntPartsAdd(intPartial);
        }
        intTotalOr(0, intOut);
    }
    listIntRows(1,2);
    listIntRowsEach(intRow) {
        listIntRowsEach() { intRow::intTotalAdd(intRow); }
        ifIntTotalHasValue() { intTotalPrint(); }
    }
    listIntRowsCountAll(intN); intNPrint();
 """, ""),
 "compact checks": ("""
    function clip(intX:>0???5, intN:>0<=intX?1??3, intOut) { intOut = intN; }
    function fix(intX, intOut:>=0?7) { intOut = -1; }
    int?A; int?AClip(9, intD); intDPrint();
    intDFix(intD); intDPrint();
    int?AClip(intD); intDPrint();
 """, ""),
 "contracts": ((here/"contracts.nl").read_text(), ""),
 "fallbacks": ("""
    function choose(intX, intN : > 0 ? 3 ?? 4, intOut) { intOut = intN; }
    function safe(intX, intN : > 0 ??? 5, intOut) { intOut = intN; }
    function label(intX, stringName ?? "Guest", stringOut) { stringOut = stringName; }
    intA = 1; int?B;
    intAChoose(-1, intD); intDPrint();
    intAChoose(int?B, intD); intDPrint();
    int?B = 6; intAChoose(int?B, intD); intDPrint();
    intAChoose(intD); intDPrint();
    intASafe(intD); intDPrint();
    intALabel(stringD); stringDPrint();
 """, ""),
 "original bound": ("function copyValue(intX, intOut : <= intX ? 0) { intOut = intX; intX = 0; } "
                    "intA = 5; intACopyValue(intD); intDPrint();", ""),
 **{name: (f"function verify({arg}, {out}) {{ {body} }} intA = 0; intAVerify(intD);", "")
    for name, (arg, out, body, _) in FAILURES.items()},
 "explicit sentinel": ("function canAfford(intBalance: > 0 ?? -1) { ifThisEquals(-1, return 0); return 1; } "
                       "int?A = -1; int?ACanAfford(intD);", ""),
 "demo": ((here/"demo.nl").read_text(), "41\nhello\nquit\n"),
 "demo bad input": ((here/"demo.nl").read_text(), "abc\nquit\n"),
 "scopes": ('stringC; ifStringCEquals("") { intX = 1; intXPrint(); } intX = 2; intXPrint();', ""),
 "global": ('stringC; ifStringCEquals("") { globalIntAge = 7; } intAgePrint();', ""),
 "add in loop": ('listIntA(1,2); listIntAFor(listIntNAdd(this + 1)); listIntNPrint();', ""),
 "update": ('listIntA(1,2,3); listIntAForUpdate(intV => intV * 3); listIntAPrint(); listIntAMax(intM); intMPrint();', ""),
 "empty block": ('stringA; ifStringAEquals("") { } intB(1); intBPrint();', ""),
 "function": ('function doubled(intN, intOut) { intOut = intN + intN; } '
              'function twice(listIntA, intX, listIntB) { intXDoubled(intY); listIntAEach(intI) { listIntBAdd(intI + intY); } listIntAAdd(9); } '
              'listIntP(1,2); listIntPTwice(5, listIntQ); listIntQPrint(); listIntPPrint(); '
              'intZ = 3; ifIntZUnder(4) { intZDoubled(intZ); } intZPrint();', ""),
 "users": ((here/"users.nl").read_text().replace("target csharp, python;", ""), ""),
 "optional string": ('string?A; string?A = "hi"; ifString?AHasValue() { string?APrint(); }', ""),
 "model global and function": ('model pet { stringName; int?Legs; function rename(stringNew, petOut) { petOut = petSelf; petOut.stringName = stringNew; } } '
              'petA; ifPetAEquals(petA) { globalPetB("Rex", 4); } petB.Rename("Max", petC); petCPrint(); petBPrint(); petAPrint();', ""),
 **{f"if chain {n}": ((here/"conditions.nl").read_text().replace("target csharp, python;", ""), f"{n}\n")
    for n in ("41", "7", "3", "abc")},
 "mixed chain": ('intA = 1; stringB = "x"; ifIntAOver(5, thisPrint()); elseIfStringBEquals("x", this = "y"); else(stringBPrint()); stringBPrint();', ""),
 "recheck": ('int?N; stringA = "5"; stringAInt(int?N); ifInt?NHasValue() { int?NPrint(); stringAInt(int?N); ifInt?NHasValue() { int?NPrint(); } }', ""),
 "whole program": ((here/"program.nl").read_text().replace("target csharp, python;", ""), "41\nquit\n7\n"),
 "prompt from variable": ('stringQ = "Name? "; stringN; stringNRead(stringQ); stringNPrint();', "Ann\n"),
 "strings": ('stringA = "a\\b"; stringA = stringA + "é😀"; stringAPrint(); stringALength(intN); intNPrint();', ""),
}
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d); (d/"t.csproj").write_text(PROJ); failed = 0
    (d/"NuGet.config").write_text("<configuration><packageSources><clear /></packageSources></configuration>")
    (d/"planning.nl").write_text((here/"tutorial/planning.nl").read_text())
    for name, (src, data) in CASES.items():
        (d/"t.nl").write_text(src, encoding="utf-8")
        (d/"Program.cs").write_text(compile_source(src, "csharp", d), encoding="utf-8")
        (d/"t.py").write_text(compile_source(src, "python", d), encoding="utf-8")
        b = sh(["dotnet", "build", str(d/"t.csproj"), "-o", str(d/"out"), "--nologo"])
        if b.returncode:
            print("FAIL", name, (b.stdout + b.stderr)[-1500:]); failed += 1; continue
        a = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")], data)
        x = sh(["dotnet", str(d/"out"/"t.dll")], data)
        y = sh([sys.executable, str(d/"t.py")], data)
        if name in FAILURES or name == "explicit sentinel":
            comparison = "intBalance > 0" if name == "explicit sentinel" else FAILURES[name][-1]
            message = "contract failed: " + comparison
            ok = all(proc.returncode and message in proc.stderr for proc in (a, x, y))
        else:
            ok = all(not proc.returncode and proc.stdout == EXPECTED.get(name, a.stdout)
                     for proc in (a, x, y))
        failed += not ok
        print("ok  " if ok else "FAIL", name, "" if ok else (a, x, y))
    for name, src in {"missing": "intAPrint();", "null": "int?A; int?APrint();",
                      "type": 'intA = "x";',
                      "global in function": "function f(intA, intB) { intB = globalIntG; }",
                      "unknown field": 'model u { intA; } uX; uX.intBPrint();',
                      "unknown method": 'model u { intA; } uX; uX.Fly(uY);',
                      "wrong type": 'model u { intA; } uX("a");',
                      "reassigned null": 'stringA = "5"; int?N; stringAInt(int?N); ifInt?NHasValue() { stringAInt(int?N); int?NPrint(); }',
                      "null after inner if": 'stringA; int?N; stringAInt(int?N); ifInt?NHasValue() { ifStringAEquals("") { stringAInt(int?N); } int?NPrint(); }',
                      "null in loop": 'stringA; int?N; listIntL(1); stringAInt(int?N); ifInt?NHasValue() { listIntLEach(intI) { int?NPrint(); stringAInt(int?N); } }',
                      "model replaced": 'model u { string?E; } uA("x"); uB; ifUA.string?EHasValue() { uA = uB; uA.string?EPrint(); }',
                      "bare condition": 'intA; intAOver(1) { }',
                      "lone else": 'else { }',
                      "mixed forms": 'intA; ifIntAOver(1, thisPrint()); else { }',
                      "unclear this": 'intA; intB; ifIntAOver(1, thisPrint()); elseIfIntBOver(1, thisPrint()); else(thisPrint());',
                      "number as message": 'stringN; stringNRead(5);',
                      "print in function": "function f(intA, intB) { intAPrint(); }"}.items():
        (d/"t.nl").write_text("target csharp, python; " + src)
        c = sh([sys.executable, str(here/"compiler.py"), str(d/"t.nl")])
        failed += c.returncode == 0
        print("ok  " if c.returncode else "FAIL", "rejects", name, "-", c.stderr.strip())

# Modules (all three ways) and Python libraries (interpreter and Python).
def check(label, ok, detail=""):
    global failed
    failed += not ok
    print("ok  " if ok else "FAIL", label, "" if ok else detail)

with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    (d/"lists.nl").write_text((here/"lists.nl").read_text())
    (d/"m.nl").write_text("function twice(intA, intB) { intB = intA + intA; } "
                          "function four(intA, intB) { intATwice(intT); intTTwice(intB); } "
                          "model pet { stringName; function hello(stringOut) { stringOut = petSelf.stringName; } }")
    (d/"a.nl").write_text("using b;"); (d/"b.nl").write_text("using a;")
    (d/"run.nl").write_text("print;")
    def both(label, source, want):
        (d/"t.nl").write_text(source)
        x = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")])
        (d/"t.py").write_text(compile_source(source, "python", d))
        y = sh([sys.executable, str(d/"t.py")])
        check(label, x.stdout == want and y.stdout == want and not x.returncode, (x, y))
    def rejects(label, source, target="python"):
        try:
            compile_source(source, target, d)
            check("rejects " + label, False)
        except Exception as e:
            check("rejects " + label, type(e).__name__ == "LangError", e)
    both("using", "using m; intA = 2; intAFour(intB); intBPrint();", "8\n")
    both("from using", "from m using four; intA = 2; intAFour(intB); intBPrint();", "8\n")
    both("as", "from m using twice as double; from lists using keepOver; intA = 2; intADouble(intB); intBPrint();", "4\n")
    both("model import", 'from m using pet; petA("Rex"); petA.Hello(stringS); stringSPrint();', "Rex\n")
    both("library", "using math; from os.path using basename as base; intA = math.factorial(5); intAPrint(); "
         'stringB = base("x/y.txt"); stringBPrint();', "120\ny.txt\n")
    both("handler", "from functools using partial; globalIntCount = 0; handler onTick() { intCountAdd(1); } "
         "pyTick = partial(onTick); pyTick(); pyTick(); intCountPrint();", "2\n")
    rejects("circle", "using a;")
    rejects("duplicate enum branch", "enum a { One, Two } aX; ifAXEquals(a.One) {} elseIfAXEquals(a.One) {} else {}")
    rejects("incomplete inline enum", "enum a { One, Two } aX; ifAXEquals(a.One, thisPrint());")
    rejects("missing interface guard", "interface api { function f(intX : > 0, intY); } "
            "model item implements api { function f(intX, intY) {} }")
    planning = (here/"tutorial/planning.nl").read_text(encoding="utf-8")
    extended = planning.replace("Pocket, Drill", "Pocket, Drill, Grind")
    (d/"planning.nl").write_text(extended)
    (d/"t.nl").write_text("using planning;")
    for target in ("csharp", "python"):
        report = sh([sys.executable, str(here/"compiler.py"), "--check", str(d/"t.nl"),
                     "--target", target, "--json"])
        issue = json.loads(report.stdout)["diagnostics"][0]
        check("missing Grind in " + target, report.returncode == 1 and issue["code"] == "NL102"
              and "operation.Grind" in issue["message"] and pathlib.Path(issue["file"]) == d/"planning.nl"
              and issue["column"] == 9 and issue["length"] == len("ifOperationKindEquals"), issue)
    x = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")])
    check("interpreter rejects missing Grind", x.returncode and "operation.Grind" in x.stderr, x)
    (d/"t.nl").write_text("using math;")
    for target, expected in (("csharp", 1), ("python", 0)):
        report = sh([sys.executable, str(here/"compiler.py"), "--check", str(d/"t.nl"),
                     "--target", target, "--json"])
        check("explicit target " + target, report.returncode == expected and
              json.loads(report.stdout)["ok"] == (expected == 0), report)
    (d/"extras.nl").write_text("function priceAdd(intN,intOut) { intOut = intN + 1; }")
    collision = "using extras;\nintUnitPrice = 5;\n  intUnitPriceAdd(1);"
    rejects("ambiguous imported suffix", collision)
    (d/"t.nl").write_text(collision)
    report = sh([sys.executable, str(here/"compiler.py"), "--check", str(d/"t.nl"), "--json"])
    issue = json.loads(report.stdout)["diagnostics"][0]
    check("ambiguity location", report.returncode == 1 and issue["code"] == "NL101"
          and (issue["line"], issue["column"], issue["length"]) == (3,3,15), issue)
    rejects("unknown enum member", "enum mode { Fast } modeX = mode.Slow;")
    rejects("empty enum", "enum mode {}")
    rejects("duplicate enum member", "enum mode { Fast, Fast }")
    rejects("mixed enums", "enum a { Fast } enum b { Fast } aMode = b.Fast;")
    rejects("missing method", "interface spec { function count(intOut); } model item implements spec {}")
    rejects("wrong method", "interface spec { function count(intOut); } model item implements spec { function count(stringOut) {} }")
    rejects("unknown interface", "model item implements spec { intA; }")
    rejects("unrelated model", "interface spec { function count(intOut); } model item { intA; } function calc(intX, specY, intZ) {} itemA; intX; intXCalc(itemA,intN);")
    rejects("return outside function", "return 0;")
    rejects("wrong return type", 'function check(intX) { return "yes"; }')
    rejects("unknown owner", "intMissing::intTotalAdd(1);")
    rejects("expired owner", "listIntA(1); listIntAEach(intI) {} intI::intNAdd(1);")
    rejects("escaped value", "listIntA(1); listIntAEach(intI) { intI::intNAdd(1); } intNPrint();")
    rejects("unchecked read", "listIntA(1); listIntAEach(intI) { ifIntIOver(2) { intI::intNAdd(1); } intNPrint(); }")
    rejects("reserved parameter", "function f(intX, intY) { f::intYAdd(1); }")
    rejects("reserved item", "listIntA(1); listIntAEach(intI) { intI::intIAdd(1); }")
    rejects("cross function", "function f(intX, intY) {} function g(intX, intY) { f::intTAdd(1); }")
    rejects("unknown bound", "function f(intA : > intB, intB) {}")
    rejects("no requirement", "function f(intA ? 2, intB) {}")
    rejects("bad default", 'function f(intA, intB ?? "x", intC) {}')
    rejects("missing input", "function f(intA, intB : > 0 ? 1, intC) {} intD; intDF(intE);")
    rejects("required after optional", "function f(intA, intB ?? 1, intC, intD) {}")
    rejects("unhandled null", "function f(intA, intB : > 0 ? 1, intC) {} intD; int?X; intDF(int?X,intE);")
    rejects("module that runs code", "using run;")
    rejects("unknown library", "using nothing_here;")
    rejects("name clash", "function twice(intA, intB) { } using m;")
    rejects("library in a function", "using math; function f(intA, intB) { intB = math.factorial(intA); }")
    rejects("library for C#", "using math;", "csharp")
    out = compile_source((here/"modules.nl").read_text(), "csharp", here)
    (d/"Program.cs").write_text(out)
    (d/"t.csproj").write_text(PROJ)
    (d/"NuGet.config").write_text("<configuration><packageSources><clear /></packageSources></configuration>")
    b = sh(["dotnet", "build", str(d/"t.csproj"), "-o", str(d/"out"), "--nologo"])
    x = sh(["dotnet", str(d/"out"/"t.dll")])
    check("module in C#", x.stdout == "[12, 20]\n", (b.stdout[-800:], x))
    library = compile_source(planning, "csharp", library=True)
    check("WinUI generated source current", library == (here/"tutorial/JobPlanner/Planning.g.cs").read_text(encoding="utf-8"))
    (d/"Planning.g.cs").write_text(library, encoding="utf-8")
    (d/"Program.cs").write_text("""
using System;
foreach (M_timing plan in new M_timing[] { new M_single(), new M_fixture() })
{
    foreach (int count in new[] { -10, 0, 1001 })
    {
        try { plan.Minutes(M_operation.Pocket, count); return 1; }
        catch (ArgumentException e) when (e.Message.Contains("intParts")) { }
    }
    try { plan.Minutes((M_operation)999, 8); return 2; }
    catch (ArgumentOutOfRangeException) { }
    foreach (int count in new[] { 1, 4, 8, 1000 })
        Console.WriteLine(plan.Minutes(M_operation.Pocket, count));
}
return 0;
""")
    b = sh(["dotnet", "build", str(d/"t.csproj"), "-o", str(d/"out"), "--nologo"])
    x = sh(["dotnet", str(d/"out"/"t.dll")]) if not b.returncode else b
    check("direct C# timing contracts", not x.returncode and
          x.stdout.splitlines() == ["13","34","62","7006","22","34","50","4018"], x)
with tempfile.TemporaryDirectory() as temp:
    from nl import generate
    from winui import render
    from namelang import LangError
    import xml.etree.ElementTree as ET
    d = pathlib.Path(temp)
    for file in ("window.nl", "planning.nl"):
        (d/file).write_bytes((here/"tutorial"/file).read_bytes())
    project = generate(d/"window.nl")
    check("two NL inputs generate WinUI", project.name == "JobPlanner.csproj"
          and (project.parent/"app.manifest").is_file())
    for file in ("App.xaml", "MainWindow.xaml", "JobPlanner.csproj", "app.manifest"):
        ET.parse(project.parent/file)
    original = (d/"window.nl").read_text()
    for label, old, new in [
        ("number type", "numberbox intParts", "numberbox stringParts"),
        ("enum default", "operation.Pocket", "operation.Bore"),
        ("duplicate binding", "text stringDetail;", "text stringSummary;"),
        ("unknown event input", "intPartsEstimate", "intUnknownEstimate"),
        ("invalid dimension", "intWidth = 760", "intWidth = -1"),
    ]:
        (d/"window.nl").write_text(original.replace(old, new))
        try:
            render(d/"window.nl")
            check("rejects UI " + label, False)
        except LangError:
            check("rejects UI " + label, True)
    (d/"window.nl").write_text(original)
    try:
        generate(d/"window.nl", d)
        check("protect source directory", False)
    except LangError:
        check("protect source directory", True)
    (d/"other.nl").write_text((here/"tutorial/double.nl").read_text()
                              .replace('"Number"', '"A & B"'))
    name, other = render(d/"other.nl")
    check("independent click handler", name == "DoubleNumber" and "Run_calculate" in other["MainWindow.xaml.cs"]
          and "A &amp; B" in other["MainWindow.xaml"] and "JobPlanner" not in "".join(other.values()))
    host = d/"events"
    host.mkdir()
    (host/"test.csproj").write_text(PROJ)
    (host/"NuGet.config").write_text("<configuration><packageSources><clear /></packageSources></configuration>")
    for file in ("Logic.g.cs", "MainWindow.xaml.cs"):
        (host/file).write_bytes((project.parent/file).read_bytes())
    (host/"PlannerEvents.cs").write_bytes((here/"tests/PlannerEvents.cs").read_bytes())
    b = sh(["dotnet", "build", str(host/"test.csproj"), "-o", str(d/"out"), "--nologo"])
    x = sh(["dotnet", str(d/"out"/"test.dll")]) if not b.returncode else b
    check("generated C# events, errors and reset", not x.returncode and x.stdout == "ok\n", x)
sys.exit(1 if failed else 0)
