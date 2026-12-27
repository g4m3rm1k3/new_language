"""Writes C#. The rules are checked in compiler.py."""

import re
from typing import Any
from core import reading
from core.helpers import only_used
from core.nodes import INVERSE
from core.values import element, EnumDef, EnumValue, Fields, is_group, is_list, is_map, label, snake, NOTHING
from core.types import Functions, Models

CS_TYPE = {"int": "int", "string": "string", "double": "double", "bool": "bool"}
null = "null"
# Names the generated code needs itself.
USED = ("Console", "Exception", "Failure", "Math", "Program", "Rt", "System")
DEFAULT = {"int": "0", "string": '""', "double": "0.0", "bool": "false"}

# One method each; only the ones a program uses are written.
HELPERS = r'''    public static List<int> Indexes(int count, (int Start, int End, int Step) r)
    {
        var result = new List<int>();
        if (count == 0) return result;
        long start = r.Start == -1 ? count - 1 : r.Start;
        long end = r.End == -1 ? count - 1 : r.End;
        if (r.Step == 0) throw new Exception("the step cannot be 0");
        for (long i = start; r.Step > 0 ? i <= end : i >= end; i += r.Step)
        {
            if (i < 0 || i >= count) throw new Exception("range goes outside the list");
            result.Add((int)i);
        }
        return result;
    }
    public static int Quotient(int a, int b)
    {
        if (b == 0) throw new DivideByZeroException("cannot divide by 0");
        return checked((int)(((long)a - Remainder(a, b)) / b));
    }
    public static int Remainder(int a, int b)
    {
        if (b == 0) throw new DivideByZeroException("cannot take a remainder by 0");
        long r = (long)a % b;
        return (int)(r != 0 && r < 0 != b < 0 ? r + b : r);
    }
    public static T OrElse<T>(Func<T> call, Func<T> fallback)
    {
        try { return call(); } catch (Failure) { return fallback(); }
    }
    // The same, after a call to .NET, where anything may fail.
    public static T OrAny<T>(Func<T> call, Func<T> fallback)
    {
        try { return call(); } catch (Exception) { return fallback(); }
    }
    public static T At<T>(List<T> items, int at) =>
        at < 0 || at >= items.Count ? throw new ArgumentOutOfRangeException(null, $"there is no item {at} in a list of {items.Count}; the first is 0") : items[at];
    public static T Find<T>(Dictionary<string, T> items, string key) =>
        items.TryGetValue(key, out var item) ? item : throw new Failure($"there is no \"{key}\" in the map");
    public static string Before(string text, string part) => text.Contains(part) ? text[..text.IndexOf(part, StringComparison.Ordinal)] : throw new Failure($"there is no \"{part}\" in the text");
    public static string After(string text, string part) => text.Contains(part) ? text[(text.IndexOf(part, StringComparison.Ordinal) + part.Length)..] : throw new Failure($"there is no \"{part}\" in the text");
    public static string RemoveStart(string text, string part) => text.StartsWith(part, StringComparison.Ordinal) ? text[part.Length..] : text;
    public static string RemoveEnd(string text, string part) => text.EndsWith(part, StringComparison.Ordinal) ? text[..^part.Length] : text;
    public static string ShowMap<T>(Dictionary<string, T> items) => "{" + string.Join(", ", items.Select(pair => pair.Key + ": " + Text(pair.Value))) + "}";
    // Put the rest back, because a Dictionary gives a new key the place of a removed one.
    public static void Remove<T>(Dictionary<string, T> items, string key)
    {
        if (!items.Remove(key)) return;
        var rest = items.ToList();
        items.Clear();
        foreach (var pair in rest) items.Add(pair.Key, pair.Value);
    }
    public static List<string> Lines(string text)
    {
        var found = new List<string>(System.Text.RegularExpressions.Regex.Split(text, "\r\n|\n|\r"));
        if (found[^1] == "") found.RemoveAt(found.Count - 1);
        return found;
    }
    public static List<string> Letters(string text) => text.EnumerateRunes().Select(letter => letter.ToString()).ToList();
    public static List<string> Split(string text, string by) =>
        by == "" ? throw new ArgumentException("cannot split on an empty text; leave it out to get the letters") : text == "" ? new List<string>() : new List<string>(text.Split(by));
    public static string ToJson(object? value) => value switch
    {
        string text => JsonQuote(text),
        Enum choice => JsonQuote(choice.ToString()),
        System.Collections.IDictionary map => "{" + string.Join(", ", map.Keys.Cast<string>().Select(key => JsonQuote(key) + ": " + ToJson(map[key]))) + "}",
        System.Collections.IList list => "[" + string.Join(", ", list.Cast<object?>().Select(ToJson)) + "]",
        _ => Text(value),
    };
    static string JsonQuote(string text) => "\"" + string.Concat(text.Select(letter => letter switch
    {
        '"' => "\\\"", '\\' => "\\\\", '\n' => "\\n", '\r' => "\\r", '\t' => "\\t", '\b' => "\\b", '\f' => "\\f",
        < ' ' => $"\\u{(int)letter:x4}", _ => letter.ToString(),
    })) + "\"";
    public static JsonElement Json(string text)
    {
        try { return JsonDocument.Parse(text).RootElement; } catch (JsonException) { throw new Failure("this is not JSON"); }
    }
    static Failure JsonWrong(string at, string wanted) => new Failure((at == "" ? "this JSON" : $"\"{at}\"") + $" must be {wanted}");
    static string JsonWord(Func<string?> read)
    {
        try { return read() ?? ""; } catch (InvalidOperationException) { throw new Failure("this is not JSON"); }
    }
    public static string JsonText(JsonElement value, string at) =>
        value.ValueKind == JsonValueKind.String ? JsonWord(value.GetString) : throw JsonWrong(at, "text");
    public static bool JsonBool(JsonElement value, string at) =>
        value.ValueKind is JsonValueKind.True or JsonValueKind.False ? value.GetBoolean() : throw JsonWrong(at, "true or false");
    public static int JsonInt(JsonElement value, string at) =>
        value.ValueKind == JsonValueKind.Number && value.GetRawText().IndexOfAny(['.', 'e', 'E']) < 0 && value.TryGetInt32(out var n) ? n : throw JsonWrong(at, "a whole number");
    public static double JsonDouble(JsonElement value, string at) =>
        value.ValueKind == JsonValueKind.Number && value.TryGetDouble(out var n) && double.IsFinite(n) ? n : throw JsonWrong(at, "a number");
    public static T JsonEnum<T>(JsonElement value, string at) where T : struct, Enum
    {
        string text = value.ValueKind == JsonValueKind.String ? JsonWord(value.GetString).Trim() : "";
        foreach (var member in Enum.GetValues<T>())
            if (string.Equals(member.ToString(), text, StringComparison.OrdinalIgnoreCase)) return member;
        throw JsonWrong(at, "one of " + string.Join(", ", Enum.GetNames<T>()));
    }
    public static void JsonRule<T>(string at, T value, Action<T> put)
    {
        try { put(value); }
        catch (Failure why) { throw new Failure($"\"{at}\": {why.Message}"); }
    }
    public static List<T> JsonList<T>(Func<JsonElement, string, T> read, JsonElement value, string at) =>
        value.ValueKind == JsonValueKind.Array ? value.EnumerateArray().Select((item, i) => read(item, $"{at}[{i}]")).ToList() : throw JsonWrong(at, "a list");
    public static Dictionary<string, T> JsonMap<T>(Func<JsonElement, string, T> read, JsonElement value, string at)
    {
        if (value.ValueKind != JsonValueKind.Object) throw JsonWrong(at, "an object");
        var found = new Dictionary<string, T>();
        foreach (var part in value.EnumerateObject())
        {
            string key = JsonWord(() => part.Name), path = at == "" ? key : $"{at}.{key}";
            if (found.ContainsKey(key)) throw new Failure($"\"{path}\" is given twice");
            found.Add(key, read(part.Value, path));
        }
        return found;
    }
    public static Dictionary<string, (JsonElement Value, string At)> JsonFields(JsonElement value, string at, string model, string[] names, string[] required)
    {
        if (value.ValueKind != JsonValueKind.Object) throw JsonWrong(at, "an object");
        var found = new Dictionary<string, (JsonElement Value, string At)>();
        foreach (var part in value.EnumerateObject())
        {
            string key = JsonWord(() => part.Name), path = at == "" ? key : $"{at}.{key}";
            var name = names.FirstOrDefault(n => string.Equals(n.Replace("_", ""), key.Replace("_", ""), StringComparison.OrdinalIgnoreCase));
            if (name == null) throw new Failure($"there is no \"{path}\" in {model}; it has {string.Join(", ", names)}");
            if (!found.TryAdd(name, (part.Value, path))) throw new Failure($"\"{path}\" is given twice");
        }
        foreach (var name in required)
            if (!found.ContainsKey(name)) throw new Failure($"\"{(at == "" ? "" : at + ".")}{name}\" is missing");
        return found;
    }
    public static int? ToInt(string text) =>
        System.Text.RegularExpressions.Regex.IsMatch(text.Trim(), @"^[+-]?[0-9]+\z")
        && int.TryParse(text.Trim(), out var n) ? n : null;
    public static string Show<T>(List<T> list) => "[" + string.Join(", ", list.Select(item => Text(item))) + "]";
    public static double? ToDouble(string text) =>
        System.Text.RegularExpressions.Regex.IsMatch(text.Trim(), @"^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?\z")
        && double.TryParse(text.Trim(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var n)
        && double.IsFinite(n) ? n : null;
    // Doubles are always finite, as ints never wrap around.
    public static double Fin(double x) => double.IsFinite(x) ? x : throw new OverflowException("double overflow");
    public static double Divide(double a, double b) =>
        b == 0 ? throw new DivideByZeroException("cannot divide by 0") : Fin(a / b);
    public static double RemainderDouble(double a, double b)
    {
        if (b == 0) throw new DivideByZeroException("cannot take a remainder by 0");
        double r = a % b;
        return r != 0 && r < 0 != b < 0 ? r + b : r;
    }
    public static bool Within(double value, double low, double high) =>
        low > high ? throw new ArgumentException("Within takes the lower value first") : low <= value && value <= high;
    public static double Sqrt(double x) =>
        x < 0 ? throw new ArgumentException("cannot take the square root of a negative number") : Math.Sqrt(x);
    // Rounds the digits you see, so 2.675 is 2.68. Halves go up.
    public static double RoundTo(double x, int places)
    {
        if (Math.Abs(x) >= 1e15) return x;
        var plain = System.Globalization.CultureInfo.InvariantCulture;
        decimal size = 1;
        for (int i = 0; i < places; i++) size *= 10;
        decimal value = decimal.Parse(x.ToString("R", plain), System.Globalization.NumberStyles.Float, plain);
        return double.Parse((decimal.Floor(value * size + 0.5m) / size).ToString(plain), plain);
    }
    public static int Round(double x) => checked((int)(Math.Floor(x) + (x - Math.Floor(x) >= 0.5 ? 1 : 0)));
    public static string Text(object? value) => value switch
    {
        null => "null", bool b => b ? "true" : "false", double d => Number(d), _ => value.ToString() ?? "",
    };
    // The shortest digits that give back this double, written as JavaScript writes them.
    static string Number(double value)
    {
        if (value == 0) return "0";
        var parts = Math.Abs(value).ToString("R", System.Globalization.CultureInfo.InvariantCulture).Split('E');
        var halves = parts[0].Split('.');
        int point = halves[0].Length + (parts.Length > 1 ? int.Parse(parts[1], System.Globalization.CultureInfo.InvariantCulture) : 0);
        string digits = string.Concat(halves), sign = value < 0 ? "-" : "";
        point -= digits.Length - digits.TrimStart('0').Length;
        digits = digits.Trim('0');
        int size = digits.Length;
        if (size <= point && point <= 21) return sign + digits.PadRight(point, '0');
        if (0 < point && point <= 21) return sign + digits[..point] + "." + digits[point..];
        if (-6 < point && point <= 0) return sign + "0." + new string('0', -point) + digits;
        return sign + digits[0] + (size > 1 ? "." + digits[1..] : "") + "e" + (point > 0 ? "+" : "-") + Math.Abs(point - 1);
    }
    public static int Length(string s) => s.EnumerateRunes().Count();
'''
HELPER = re.compile(r"(?:    //[^\n]*\n)?    (?:public )?static [^\n]*?(\w+)(?:<T>)?\((?:[^\n]*\n)(?:(?!    (?:public |static |//))[^\n]*\n)*")
METHODS = {m[1]: m[0] for m in HELPER.finditer(HELPERS)}


depth, close = 2, ["}"]
pass_line: list[str] = []
read_line = 'Console.ReadLine() ?? ""'


def cs_type(kind: str) -> str:
    if kind == NOTHING:
        return "void"
    if is_list(kind):
        return f"List<{cs_type(element(kind))}>"
    if is_map(kind):
        return f"Dictionary<string, {cs_type(element(kind))}>"
    title = kind[0].upper() + kind[1:]
    return CS_TYPE.get(kind, title + "Type" if title in USED else title)
def property_names(model: str, fields: Fields, methods: list[str]) -> dict[str, str]:
    """doubleSpeed becomes Speed, unless the record already uses that name for something else."""
    taken = [cs_type(model), *methods, "Copy", "ToString", "Equals", "GetHashCode", "GetType", *map(label, fields)]
    return {key: label(key) if taken.count(label(key)) == 1 else key[0].upper() + key[1:].replace("?", "OrNull")
            for key in fields}


def declare(name: str, kind: str, nullable: bool) -> str:
    if nullable:
        return f"{cs_type(kind)}? {name} = null;"
    return f"{cs_type(kind)} {name} = {DEFAULT.get(kind, f'new {cs_type(kind)}()')};"


def start(name: str, kind: str, nullable: bool, code: str) -> str:
    return f"{cs_type(kind)}{'?' if nullable else ''} {name} = {code};"


def create(model: str, values: list[Any]) -> str:
    inside = ", ".join(f"{k} = {v}" for k, v in values)
    return f"new {cs_type(model)} {{ {inside} }}"


def enum_value(name: str, member: str) -> str:
    return f"{cs_type(name)}.{member}"


def check_enum(name: str, kind: str, nullable: bool = False) -> str:
    return (f"if ({name + ' != null && ' if nullable else ''}!Enum.IsDefined(typeof({cs_type(kind)}), {name})) "
            f"throw new ArgumentOutOfRangeException(nameof({name}));")


def enum_type(name: str, members: tuple[str, ...], library: bool = False) -> list[str]:
    return [f"{'public ' if library else ''}enum {cs_type(name)} {{ {', '.join(members)} }}"]


def method_header(method: str, params: list[Any]) -> str:
    args = ", ".join(f"{cs_type(p.type)}{'?' if p.optional else ''} {p.code}"
                     for p in params[:-1])
    return f"{cs_type(params[-1].type)}{'?' if params[-1].nullable else ''} {method}({args})"


def interface(name: str, methods: Any, library: bool = False) -> list[str]:
    return [f"{'public ' if library else ''}interface {cs_type(name)}", "{",
            *[f"    {method_header(m, ps)};" for m, ps in methods.items()], "}"]


def model(name: str, fields: Fields, api: Any, library: bool, methods: dict[str, Any]) -> list[str]:
    lines, shown, copies = [], [], []
    access = "public " if library else ""
    for key, (default, _) in fields.items():
        kind, own = fields.types[key], fields.names[key]
        value = "null" if default is None else string(default) if isinstance(default, str) else \
            truth(default) if isinstance(default, bool) else enum_value(kind, default.name) if isinstance(default, EnumValue) else \
            repr(default) if isinstance(default, (int, float)) and kind in CS_TYPE else f"new {cs_type(kind)}()"
        shape = cs_type(kind) + ("?" if "?" in key else "")
        if key in fields.rules:
            tests = " ".join(f"if (value {INVERSE[rule.op]} {rule.bound}) {fail(string(rule.reason(key)))}" for rule in fields.rules[key])
            lines += [f"    {shape} _{own} = {value};", f"    public {shape} {own}", "    {", f"        get => _{own};",
                      f"        set {{ {tests} _{own} = value; }}", "    }"]
        else:
            lines.append(f"    public {shape} {own} {{ get; set; }} = {value};")
        if is_group(kind) or value.startswith("new "):
            copies.append(f"{own} = {copy(own, kind)}")
        part = f"Rt.Show({own})" if is_list(kind) else f"Rt.ShowMap({own})" if is_map(kind) else own if kind in ("int", "string") and "?" not in key else \
            f"Rt.Text({own})"
        shown.append(f'"{label(key)}=" + {part}')
    title = name[0].upper() + name[1:]
    text = ' + ", " + '.join(shown) or '""'
    parent = " : " + cs_type(fields.implements) if fields.implements else ""
    host = "NameLangApi" if library else "Program"
    for method, params in methods.items():
        if library or api and method in api.methods:
            args = ", ".join(["Copy()", *[copy_or_null(p.code) if p.nullable and isinstance(p.fields, Fields) else copy(p.key, p.type) if is_group(p.type) or isinstance(p.fields, Fields) else p.code
                                          for p in params[1:-1]]])     # the caller's values stay its own
            lines.append(f"    public {method_header(method, params[1:])} => {host}.fn_{name}_{method}({args});")
    return [f"{access}record {cs_type(name)}{parent}", "{", *lines,
            f"    public {cs_type(name)} Copy() => this with {{ {', '.join(copies)} }};",
            f'    public override string ToString() => "{title}(" + {text} + ")";', "}"]


def prompt(code: str) -> str: return f"Console.Write({code});"
def local(name: str, code: str) -> str: return f"var {name} = {code};"
def hold(name: str, kind: Any) -> str: return f"{kind.code} {name};"        # its value follows
def letter(text: str) -> str: return "'" + (string(text)[1:-1] if text not in ("'", '"') else "\\" + text) + "'"
def nothing(what: str) -> str: return f'throw new Failure("{what} gave nothing")'
def run(code: str) -> str: return f"{code};"
def assign(name: str, code: str) -> str: return f"{name} = {code};"
def initialize(name: str, kind: str) -> str:
    return f"{name} ??= {DEFAULT.get(kind, f'new {cs_type(kind)}()')};"
def append(name: str, code: str) -> str: return f"{name}.Add({code});"
def extend(name: str, code: str) -> str: return f"{name}.AddRange({code});"
def open(header: str) -> list[str]: return [header, "{"]
def if_(test: str) -> str: return f"if ({test})"
def else_if(test: str) -> str: return f"else if ({test})"
else_ = "else"
def until_header(n: str, count: str, test: str) -> str:
    return f"for (int tries{n} = 0, max{n} = {count}; tries{n} < max{n} && !({test}); tries{n}++)"
def until_check(test: str) -> list[str]: return []
def loop(i: str, items: str, bounds: str) -> str:
    return f"foreach (var {i} in Rt.Indexes({items}.Count, {bounds}))"
def count(n: str, first: str, last: str) -> str:
    return f"for (long i{n} = {first}, last{n} = {last}; i{n} <= last{n}; i{n}++)"
def count_item(n: str) -> str: return f"(int)i{n}"
def value(name: str, kind: str) -> str: return name + ("!" if kind in ("string", "") else ".Value")       # "" is a model
def where_(items: str, name: str, test: str) -> str: return f"{items}.Where({name} => {test}).ToList()"
def every_(items: str, name: str, test: str) -> str: return f"{items}.All({name} => {test})"
def any_(items: str, name: str, test: str) -> str: return f"{items}.Any({name} => {test})"
def once(code: str) -> str: return code.removesuffix(".ToList()")
def each_(items: str, name: str, answer: str, many: bool) -> str:
    return f"{items}.Select{'Many' if many else ''}({name} => {answer}).ToList()"
def copy(code: str, kind: str) -> str:
    if is_list(kind) and (code.startswith("new List<") and code.endswith("}") or code.endswith(".ToList()")):
        return code         # already a list of its own
    if is_map(kind) and code.startswith("new Dictionary<") and code.endswith("}"):
        return code
    return f"new {cs_type(kind)}({code})" if is_group(kind) else f"({code}).Copy()" if " " in code else f"{code}.Copy()"
def copy_or_null(code: str) -> str: return f"{code}?.Copy()"
def map_of(pairs: list[tuple[str, str]], kind: str) -> str:
    return f"new {cs_type(kind)} {{ " + ", ".join(f"[{k}] = {v}" for k, v in pairs) + " }"
def map_put(name: str, key: str, code: str) -> str: return f"{name}[{key}] = {code};"
def map_at(items: str, key: str) -> str: return f"Rt.Find({items}, {key})"
def map_or(items: str, key: str, fallback: str) -> str: return f"{items}.GetValueOrDefault({key}, {fallback})"
def map_has(items: str, key: str) -> str: return f"{items}.ContainsKey({key})"
def map_keys(items: str) -> str: return f"{items}.Keys.ToList()"
def map_values(items: str) -> str: return f"{items}.Values.ToList()"
def map_remove(items: str, key: str) -> str: return f"Rt.Remove({items}, {key});"
def entries(items: str, key: str, item: str, pair: str) -> tuple[str, str, str]:
    """The loop over a map, and where its two names get their value."""
    return f"foreach (var {pair} in {items}.ToList())", f"{pair}.Key", f"{pair}.Value"
def list_of(items: str, kind: str) -> str: return f"new {cs_type(kind)} {{ " + ", ".join(items) + " }"
def math(op: str, a: str, b: str, kind: str) -> str:
    if op == "/":
        return f"Rt.Divide({a}, {b})"
    if op == "%":
        return f"Rt.Remainder{'Double' if kind == 'double' else ''}({a}, {b})"
    return f"Rt.Fin({a} {op} {b})" if kind == "double" else f"({a} {op} {b})"
def quotient(a: str, b: str) -> str: return f"Rt.Quotient({a}, {b})"
def widen(code: str) -> str: return f"(double)({code})"
def truth(value: bool) -> str: return "true" if value else "false"
def within(value: str, low: str, high: str) -> str: return f"Rt.Within({value}, {low}, {high})"
def near(value: str, other: str, limit: str) -> str: return f"Math.Abs({value} - {other}) <= {limit}"
def maths(action: str, values: list[str], kind: str) -> str:
    inside = ", ".join(values)
    if action in ("Sqrt", "Round"):
        return f"Rt.{action}({inside})"
    if action in ("Floor", "Ceiling"):
        return f"checked((int)Math.{action}({inside}))"
    return f"Math.{ {'AtLeast': 'Max', 'AtMost': 'Min'}.get(action, action)}({inside})"
def worded(action: str, code: str, part: str = "") -> str:
    """An action on text. part is what it looks for."""
    if action in ("StartsWith", "EndsWith"):
        return f"{code}.{action}({part}, StringComparison.Ordinal)"
    if action in ("Trim", "Upper", "Lower", "Has"):
        return f"{code}.{ {'Trim': 'Trim', 'Upper': 'ToUpperInvariant', 'Lower': 'ToLowerInvariant', 'Has': 'Contains'}[action]}({part})"
    return f"Rt.{action}({code}, {part})"
def item_at(items: str, at: str) -> str: return f"Rt.At({items}, {at})"
def text_split(code: str, how: str, by: str, many: bool) -> str:
    def split(text: str) -> str:
        return f"Rt.Lines({text})" if how == "newline" else f"Rt.Letters({text})" if how == "letters" else f"Rt.Split({text}, {by})"
    return f"{code}.SelectMany(each => {split('each')}).ToList()" if many else split(code)
def json_read(kind: str, models: Models, value: str) -> str:
    """The call that reads one JSON value. value is the JSON and where it stands."""
    if is_map(kind):
        return f"Rt.JsonMap({json_function(element(kind), models)}, {value})"
    if is_list(kind):
        return f"Rt.JsonList({json_function(element(kind), models)}, {value})"
    return f"{json_function(kind, models)}({value})"
def json_function(kind: str, models: Models) -> str:
    if is_group(kind):
        return f"(value, at) => {json_read(kind, models, 'value, at')}"
    if isinstance(models.get(kind), EnumDef):
        return f"Rt.JsonEnum<{cs_type(kind)}>"
    return f"JsonReader.{cs_type(kind)}" if kind in models else f"Rt.Json{reading.PLAIN[kind].capitalize()}"
def from_json(code: str, kind: str, models: Models) -> str: return json_read(kind, models, f'Rt.Json({code}), ""')
def json_plain(code: str, kind: str, models: Models) -> str:
    """The value as dictionaries and lists."""
    one = element(kind) if is_group(kind) else kind
    if not isinstance(models.get(one), Fields):
        return code
    write = f"JsonWriter.{cs_type(one)}"
    return f"{code}.ToDictionary(pair => pair.Key, pair => {write}(pair.Value))" if is_map(kind) else \
        f"{code}.Select({write}).ToList()" if is_list(kind) else f"{write}({code})"
def to_json(code: str, kind: str, models: Models) -> str: return f"Rt.ToJson({json_plain(code, kind, models)})"
def json_writer(name: str, fields: Fields, models: Models) -> list[str]:
    return ["static partial class JsonWriter", "{",
            f"    public static Dictionary<string, object?> {cs_type(name)}({cs_type(name)} value) => new()", "    {",
            *[f"        [{string(snake(label(key)))}] = {json_plain('value.' + fields.names[key], fields.types[key], models)}," for key in fields],
            "    };", "}"]
def json_reader(name: str, fields: Fields, models: Models) -> list[str]:
    names = ", ".join(string(label(k)) for k in fields)
    required = ", ".join(string(label(k)) for k, (_, optional) in fields.items() if not optional)
    lines = [f"    public static {cs_type(name)} {cs_type(name)}(JsonElement value, string at)", "    {",
             f"        var found = Rt.JsonFields(value, at, {string(name)}, [{names}], [{required}]);", f"        var made = new {cs_type(name)}();"]
    for key in fields:
        own = f"json{label(key)}"
        read = json_read(fields.types[key], models, f"{own}.Value, {own}.At")
        if "?" in key:
            read = f"{own}.Value.ValueKind == JsonValueKind.Null ? null : {read}"
        put = f"Rt.JsonRule<{cs_type(fields.types[key])}{'?' if '?' in key else ''}>({own}.At, {read}, value => made.{fields.names[key]} = value)" if key in fields.rules else \
            f"made.{fields.names[key]} = {read}"
        lines.append(f"        if (found.TryGetValue({string(label(key))}, out var {own})) {put};")
    return ["static partial class JsonReader", "{", *lines, "        return made;", "    }", "}"]
def to_double(code: str) -> str: return f"Rt.ToDouble({code})"
def text(code: str, kind: str) -> str:
    return f"Rt.Text({code})" if kind in ("double", "bool") else f"({code}).ToString()"
def has_value(name: str) -> str: return f"{name} != null"
def differs(a: str, b: str, kind: str) -> str: return f"!{a}.SequenceEqual({b})" if is_list(kind) else f"{a} != {b}"
def round_to(code: str, places: int) -> str: return f"Rt.RoundTo({code}, {places})"
def equals(a: str, b: str, kind: str) -> str: return f"{a}.SequenceEqual({b})" if is_list(kind) else f"{a} == {b}"
def show(code: str, kind: str, ends: bool) -> str:
    code = f"Rt.Show({code})" if is_list(kind) else f"Rt.ShowMap({code})" if is_map(kind) else f"Rt.Text({code})" if kind in ("double", "bool") else code
    return f"Console.{'WriteLine' if ends else 'Write'}({code});"
def to_int(code: str) -> str: return f"Rt.ToInt({code})"
def or_(name: str, fallback: str) -> str: return f"{name} ?? {fallback}"
def length(code: str, kind: str) -> str: return f"{code}.Count" if is_group(kind) else f"Rt.Length({code})"
def total(action: str, code: str, kind: str) -> str:
    return f"Rt.Fin({code}.Aggregate(0.0, (a, b) => a + b))" if (action, kind) == ("Sum", "double") else f"{code}.{action}()"
def give_back(name: str) -> str: return f"return {name};"
try_ = "try"
def caught(name: str, anything: bool = False) -> str:
    kind = "Exception" if anything else "Failure"
    return f"catch ({kind} {name})" if name else f"catch ({kind})"
def reason(name: str) -> str: return f"{name}.Message"
def fail(why: str, line: int = 0) -> str: return f"throw new Failure({why});" + (f" // line {line}" if line else "")
def or_failed(call: str, fallback: str, anything: bool = False) -> str:
    return f"Rt.Or{'Any' if anything else 'Else'}(() => {call}, () => {fallback})"
def or_empty(call: str, fallback: str, fails: bool) -> str:
    """The value to use when there is no answer, or when the call fails."""
    return f"({or_failed(call, null) if fails else call} ?? {fallback})"
def pick(tests: list[str], values: list[str]) -> str:
    return "(" + "".join(f"{test} ? {value} : " for test, value in zip(tests, values)) + values[-1] + ")"
def joined(word: str, tests: list[str]) -> str: return {"and": " && ", "or": " || "}[word].join(tests)
def any_failed(tests: list[str]) -> str: return " || ".join(tests)


def function(name: str, params: list[tuple[str, str, bool]], result: Any, lines: list[str], library: bool = False) -> list[str]:
    head = ", ".join(f"{cs_type(kind)}{'?' if optional else ''} {p}"
                     for p, kind, optional in params)
    return [f"    {'public' if library else 'internal'} static {cs_type(result.type)}{'?' if result.nullable else ''} {name}({head})", "    {",
            "        checked", "        {", *["    " + line for line in lines],
            "        }", "    }"]


def string(text: str) -> str:
    return '"' + "".join(
        "\\" + c if c in '\\"' else c if 32 <= ord(c) < 127 else f"\\U{ord(c):08x}"
        for c in text) + '"'


def wrap(lines: list[str], functions: Functions, types: list[str], library: bool = False, space: str = "",
         beside: str = "", names: list[str] | None = None) -> str:
    """The whole file. beside is code in another file that uses the same helpers."""
    entry = ["public static class NameLangApi", "{"] if library else [
        "class Program", "{", "    static void Main()", "    {",
        "        checked", "        {", *["    " + line for line in lines], "        }", "    }"]
    code = "\n".join([
        *([f"namespace {space};", ""] if space else []),
        *entry,
        *[line for f in functions for line in f],
        "}", *[line for t in types for line in t], ""])
    helpers = only_used(METHODS, code + beside, r"\bRt\.NAME\b")
    if helpers:
        code += f"\nstatic class Rt\n{{\n{helpers}}}\n"
    if "new Failure(" in code + helpers or "catch (Failure" in code + beside:
        code += f"\n// What a .nl program can handle with Failed or Or.\n{'public ' if library else ''}class Failure(string why) : ArgumentException(why);\n"
    usings = ["using System;"]
    if "JsonElement" in code:
        usings.append("using System.Text.Json;")
    if "List<" in code or "Dictionary<" in code:
        usings.append("using System.Collections.Generic;")
    if re.search(r"(?<!Math)\.(Select|SelectMany|Where|All|Any|Sum|Max|Aggregate|SequenceEqual|Count|FirstOrDefault|ToList|ToArray|ToDictionary|Cast)\(", code):
        usings.append("using System.Linq;")
    usings += [line for line in names or [] if line not in usings]
    return "\n".join(["// Generated from a .nl file. Edit that instead.", "#nullable enable", *usings, "", code])
