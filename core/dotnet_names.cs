// Writes the public names of .NET as JSON, one file for each namespace. core/dotnet.py runs this once.
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Text.Json;

var words = new Dictionary<Type, string>
{
    [typeof(void)] = "void", [typeof(string)] = "string", [typeof(int)] = "int", [typeof(double)] = "double",
    [typeof(bool)] = "bool", [typeof(long)] = "long", [typeof(short)] = "short", [typeof(byte)] = "byte",
    [typeof(sbyte)] = "sbyte", [typeof(uint)] = "uint", [typeof(ulong)] = "ulong", [typeof(ushort)] = "ushort",
    [typeof(float)] = "float", [typeof(decimal)] = "decimal", [typeof(char)] = "char", [typeof(object)] = "object",
};
var nulls = new NullabilityInfoContext();
const BindingFlags All = BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.FlattenHierarchy;

// A type as C# writes it, such as System.Collections.Generic.List<string>.
string Name(Type t)
{
    if (words.TryGetValue(t, out var word)) return word;
    if (t.IsArray) return Name(t.GetElementType()!) + "[" + new string(',', t.GetArrayRank() - 1) + "]";
    if (Nullable.GetUnderlyingType(t) is { } inner) return Name(inner) + "?";
    if (t.IsGenericParameter) return t.Name;
    var own = t.IsGenericType ? t.GetGenericArguments() : [];
    var name = t.Name.Split('`')[0];
    if (t.IsNested) name = Name(t.DeclaringType!).Split('<')[0] + "." + name;
    else if (t.Namespace is { Length: > 0 }) name = t.Namespace + "." + name;
    return own.Length > 0 ? $"{name}<{string.Join(", ", own.Select(Name))}>" : name;
}

bool Usable(Type t) => !t.IsByRef && !t.IsPointer && !t.IsFunctionPointer && !t.IsByRefLike && !t.ContainsGenericParameters;
bool Old(MemberInfo m) => m.IsDefined(typeof(ObsoleteAttribute), false);

// Whether an answer can be null. A Task tells it about the value inside.
bool Empty(NullabilityInfo info) => info.Type.Name.StartsWith("Task`") || info.Type.Name.StartsWith("ValueTask`")
    ? info.GenericTypeArguments[0].ReadState == NullabilityState.Nullable : info.ReadState == NullabilityState.Nullable;

object[] Inputs(MethodBase m) => m.GetParameters().Select(p => (object)new object[]
    { Name(p.ParameterType), p.Name ?? "", p.IsOptional, p.IsDefined(typeof(ParamArrayAttribute)) }).ToArray();
bool Fits(MethodBase m) => !Old(m) && m.GetParameters().All(p => Usable(p.ParameterType));

object Describe(Type t)
{
    var make = t.IsAbstract ? [] : t.GetConstructors().Where(Fits).Select(Inputs).ToList();
    if (t.IsValueType && !t.IsEnum && !make.Any(m => m.Length == 0)) make.Add([]);
    var from = t.IsInterface ? t.GetInterfaces().Append(t) : [t];
    var members = new SortedDictionary<string, object>(StringComparer.Ordinal);
    foreach (var group in from.SelectMany(i => i.GetMethods(All)).Where(m => !m.IsSpecialName).GroupBy(m => m.Name))
    {
        if (group.Key is "Equals" or "GetHashCode" or "GetType" or "ReferenceEquals") continue;
        var forms = group.Where(m => !m.IsGenericMethod && Fits(m) && Usable(m.ReturnType)).Select(m => new Dictionary<string, object>
        {
            ["in"] = Inputs(m), ["out"] = Name(m.ReturnType), ["static"] = m.IsStatic,
            ["null"] = !m.ReturnParameter.IsDefined(typeof(System.Diagnostics.CodeAnalysis.NotNullIfNotNullAttribute)) && Empty(nulls.Create(m.ReturnParameter)),
        }).ToList();
        members[group.Key] = new Dictionary<string, object> { ["forms"] = forms };
    }
    foreach (var p in from.SelectMany(i => i.GetProperties(All)))
        if (p.GetIndexParameters().Length == 0 && p.GetMethod is { IsPublic: true } get && Usable(p.PropertyType) && !Old(p))
            members.TryAdd(p.Name, new Dictionary<string, object>
            {
                ["out"] = Name(p.PropertyType), ["static"] = get.IsStatic, ["null"] = Empty(nulls.Create(p)),
                ["set"] = p.SetMethod is { IsPublic: true } set && !set.ReturnParameter.GetRequiredCustomModifiers().Contains(typeof(IsExternalInit)),
            });
    foreach (var f in t.GetFields(All))
        if (!f.IsSpecialName && Usable(f.FieldType) && !Old(f))
            members[f.Name] = new Dictionary<string, object>
            {
                ["out"] = Name(f.FieldType), ["static"] = f.IsStatic, ["null"] = Empty(nulls.Create(f)),
                ["set"] = !f.IsInitOnly && !f.IsLiteral,
            };
    foreach (var e in t.GetEvents(All)) members[e.Name] = new Dictionary<string, object> { ["event"] = true };
    foreach (var n in t.GetNestedTypes().Where(n => !n.IsGenericType)) members[n.Name] = new Dictionary<string, object> { ["type"] = Name(n) };
    var bases = t.GetInterfaces().ToList();
    for (var b = t.BaseType; b is not null && b != typeof(object); b = b.BaseType) bases.Add(b);
    return new Dictionary<string, object> { ["name"] = Name(t), ["make"] = make, ["members"] = members, ["bases"] = bases.Select(Name) };
}

var folder = args[0];
var types = new Dictionary<string, Type>();
foreach (var file in Directory.GetFiles(Path.GetDirectoryName(typeof(object).Assembly.Location)!, "*.dll"))
{
    Assembly found;
    try { found = Assembly.Load(Path.GetFileNameWithoutExtension(file)); }
    catch (Exception e) when (e is BadImageFormatException or FileNotFoundException or FileLoadException) { continue; }     // not .NET code
    foreach (var t in found.GetExportedTypes())
        if (t.Namespace is { Length: > 0 } && !t.Namespace.StartsWith("System.Runtime.Intrinsics") && !t.IsGenericType && !t.IsByRefLike && !Old(t) && !typeof(Delegate).IsAssignableFrom(t))
            types.TryAdd(t.FullName!.Replace('+', '.'), t);
}
var index = new SortedDictionary<string, List<string>>(StringComparer.Ordinal);
foreach (var space in types.Values.GroupBy(t => t.Namespace!))
{
    var described = new SortedDictionary<string, object>(StringComparer.Ordinal);
    foreach (var t in space)
    {
        described[t.FullName![(space.Key.Length + 1)..].Replace('+', '.')] = Describe(t);
        if (t.IsNested) continue;
        if (!index.TryGetValue(t.Name, out var where)) index[t.Name] = where = [];
        where.Add(space.Key);
    }
    File.WriteAllText(Path.Combine(folder, space.Key + ".json"), JsonSerializer.Serialize(described));
}
File.WriteAllText(Path.Combine(folder, "names.json"), JsonSerializer.Serialize(index));
