"use strict";
// Autocomplete. You type the part of a name that means something (Names) and choose
// the whole name (listStringNames), or an action on it (listStringNamesEach).
// Nothing here needs VS Code, so test.js can check every offer with the compiler.

const dotnet = require("./dotnet");
const PLAIN = ["string", "int", "double", "bool"];
const NUMBERS = ["int", "double"];
const capital = name => name[0].toUpperCase() + name.slice(1);
const small = name => name[0].toLowerCase() + name.slice(1);
const isList = type => /^list[A-Z]/.test(type);
const isMap = type => /^map[A-Z]/.test(type);
const element = type => small(type.slice(isMap(type) ? 3 : 4));

// Every built-in action. `use` says where it can stand: an answer has a value, a test is
// true or false, a line stands alone. `in` lists its inputs and `out` its answers.
const text = t => t === "string";
const number = t => NUMBERS.includes(t);
const real = t => t === "double";
const numbers = t => t === "listInt" || t === "listDouble";
const sized = t => text(t) || isList(t) || isMap(t);
const same = t => (isList(t) || isMap(t) ? element(t) : t);
/** A model of your own: not an enum, an interface or a database. */
const isModel = (defs, type) => defs.models[type]?.is === "model";
const ACTIONS = {
  Each: { on: t => isList(t) || isMap(t), use: "line", doc: "Do something with every item.", example: "listStringNamesEach(printLine);" },
  Add: { on: isList, use: "line", in: ["item"], doc: "Add an item at the end.", example: "listIntPricesAdd(20);" },
  Length: { on: sized, use: "answer", type: () => "int", out: "intCount", doc: "How many items, or how many letters.", example: "printLine listStringNamesLength();" },
  Split: { on: t => text(t) || t === "listString", use: "answer", type: () => "listString", in: ["newLine"], out: "listStringPieces", doc: "Cut text into a list: at `newLine`, at any text such as \" \", or leave it out to get the letters.", example: 'stringPageSplit(newLine, listStringRows)Split(" ", listStringWords)Split(, listStringLetters);' },
  Sum: { on: numbers, use: "answer", type: same, out: "Total", doc: "All the items added up.", example: "printLine listIntPricesSum();" },
  Max: { on: numbers, use: "answer", type: same, out: "Highest", doc: "The highest item.", example: "printLine listIntPricesMax();" },
  Where: { on: isList, use: "answer", type: t => t, in: ["test"], out: "New", doc: "The items that pass a test.", example: "listIntPricesWhere(Over(10), listIntHigh);" },
  Every: { on: isList, use: "answer", type: () => "bool", in: ["test"], out: "boolResult", doc: "Does every item pass? An empty list does.", example: "if(listIntPricesEvery(Over(10))) { }" },
  Any: { on: isList, use: "answer", type: () => "bool", in: ["test"], out: "boolResult", doc: "Does at least one item pass?", example: "if(listIntPricesAny(Over(10))) { }" },
  At: { on: t => isList(t) || isMap(t), use: "answer", type: element, in: ["place"], out: "Item", doc: "One item of a list by its place (the first is 0, `end` is the last), or one value of a map by its text.", example: 'printLine listStringNamesAt(0);\nprintLine mapIntAgesAt("Ann")Or(0);' },
  Trim: { on: text, use: "answer", type: same, out: "Tidy", doc: "The text without the spaces and line ends around it.", example: "printLine stringRowTrim();" },
  Upper: { on: text, use: "answer", type: same, out: "Big", doc: "The text in capitals.", example: "printLine stringRowUpper();" },
  Lower: { on: text, use: "answer", type: same, out: "Small", doc: "The text in small letters.", example: "printLine stringRowLower();" },
  Before: { on: text, use: "answer", type: same, in: ['":"'], out: "Start", doc: "What comes before the first one of these. It fails when there is none.", example: 'printLine stringRowBefore(";")Or(stringRow);' },
  After: { on: text, use: "answer", type: same, in: ['":"'], out: "Rest", doc: "What comes after the first one of these. It fails when there is none.", example: 'printLine stringRowAfter(";")Or("");' },
  RemoveStart: { on: text, use: "answer", type: same, in: ['"("'], out: "Rest", doc: "The text without this at its start. The same text when it isn't there.", example: 'printLine stringRowRemoveStart("(");' },
  RemoveEnd: { on: text, use: "answer", type: same, in: ['")"'], out: "Start", doc: "The text without this at its end. The same text when it isn't there.", example: 'printLine stringRowRemoveEnd(")");' },
  StartsWith: { on: text, use: "answer", type: () => "bool", in: ['"text"'], out: "boolResult", doc: "Does the text start with this?", example: 'if(stringRowStartsWith("G")) { }' },
  EndsWith: { on: text, use: "answer", type: () => "bool", in: ['"text"'], out: "boolResult", doc: "Does the text end with this?", example: 'if(stringRowEndsWith(".nc")) { }' },
  Has: { on: t => isMap(t) || text(t), use: "answer", type: () => "bool", in: ['"text"'], out: "boolResult", doc: "Is this in the text, or is there a value under this text in the map?", example: 'if(mapIntAgesHas("Ann")) { }' },
  Keys: { on: isMap, use: "answer", type: () => "listString", out: "listStringKeys", doc: "The texts of a map, in the order they came.", example: "mapIntAgesKeys()Each(printLine);" },
  Values: { on: isMap, use: "answer", type: t => "list" + t.slice(3), out: "All", doc: "The values of a map, in the order they came.", example: "mapIntAgesValues(listIntAges);" },
  Remove: { on: isMap, use: "line", in: ['"text"'], doc: "Take a value out. Nothing happens when it isn't there.", example: 'mapIntAgesRemove("Ann");' },
  Over: { on: number, use: "test", in: ["0"], doc: "Is it more than this?", example: "if(intAgeOver(17)) { }" },
  Under: { on: number, use: "test", in: ["0"], doc: "Is it less than this?", example: "if(intAgeUnder(18)) { }" },
  Equals: { on: t => !real(t) && t !== "listDouble" && !isMap(t), use: "test", in: ["value"], doc: "Is it exactly this?", example: "if(intAgeEquals(18)) { }" },
  Not: { on: t => !real(t) && t !== "bool" && t !== "listDouble" && !isMap(t), use: "test", in: ["value"], doc: "Is it anything else than this?", example: "if(intAgeNot(18)) { }" },
  Near: { on: real, use: "test", in: ["value", "0.001"], doc: "Is it the first value, plus or minus the second?", example: "if(doubleSizeNear(4.5, 0.01)) { }" },
  Within: { on: number, use: "test", in: ["0", "100"], doc: "Is it from the first value up to the second? Both count.", example: "if(intAgeWithin(13, 19)) { }" },
  HasValue: { on: (t, empty) => empty, use: "test", doc: "Is there a value?", example: "if(int?AgeHasValue()) { }" },
  Or: { on: (t, empty) => empty, use: "answer", type: same, in: ["value"], out: "Value", doc: "The value, or this one when it is empty.", example: 'printLine string?NameOr("Guest");' },
  AtLeast: { on: number, use: "answer", type: same, in: ["0"], out: "Result", doc: "The number, but never lower than this.", example: "printLine intSpeedAtLeast(10);" },
  AtMost: { on: number, use: "answer", type: same, in: ["100"], out: "Result", doc: "The number, but never higher than this.", example: "printLine intSpeedAtMost(100);" },
  Abs: { on: number, use: "answer", type: same, out: "Result", doc: "The number without its minus sign.", example: "printLine intChangeAbs();" },
  Round: { on: real, use: "answer", type: (t, args = "") => (/^\s*\d/.test(args) ? "double" : "int"), out: "intResult", doc: "The nearest whole number. Round(2) keeps two decimals.", example: "printLine doubleSizeRound();\nprintLine doubleSizeRound(2);" },
  Floor: { on: real, use: "answer", type: () => "int", out: "intResult", doc: "Rounded down.", example: "printLine doubleSizeFloor();" },
  Ceiling: { on: real, use: "answer", type: () => "int", out: "intResult", doc: "Rounded up.", example: "printLine doubleSizeCeiling();" },
  Sqrt: { on: real, use: "answer", type: same, out: "Result", doc: "The square root.", example: "printLine doubleAreaSqrt();" },
  Sin: { on: real, use: "answer", type: same, out: "Result", doc: "The sine. The angle is in radians.", example: "printLine doubleAngleSin();" },
  Cos: { on: real, use: "answer", type: same, out: "Result", doc: "The cosine. The angle is in radians.", example: "printLine doubleAngleCos();" },
  Tan: { on: real, use: "answer", type: same, out: "Result", doc: "The tangent. The angle is in radians.", example: "printLine doubleAngleTan();" },
  Atan2: { on: real, use: "answer", type: same, in: ["1.0"], out: "Angle", doc: "The angle of a point: up, then across.", example: "printLine doubleUpAtan2(doubleAcross);" },
  DivMod: { on: t => t === "int", use: "line", in: ["1", "intTimes", "intLeft"], doc: "Divide: how many times, and what is left.", example: "intSecondsDivMod(60, intMinutes, intLeft);" },
  Int: { on: text, use: "line", in: ["int?Number"], doc: "Turn text into a whole number. Empty when it is not one.", example: "stringAgeInt(int?Age);" },
  ToDouble: { on: text, use: "line", in: ["double?Number"], doc: "Turn text into a number. Empty when it is not one.", example: "stringSizeToDouble(double?Size);" },
  FromJson: { on: text, use: "line", in: ["Answer"], doc: "Fill a model or a list from JSON. It fails when anything in the JSON is wrong.", example: "stringBodyFromJson(orderNew)Failed(stringWhy) { }" },
  ToJson: { on: t => isList(t) || isMap(t), models: true, use: "answer", type: () => "string", out: "stringBody", doc: "Write a model, a list or a map as JSON.", example: "printLine orderNewToJson();" },
  Read: { on: text, use: "line", in: ['"Name? "'], doc: "Wait for someone to type.", example: 'stringNameRead("Name? ");' }
};

/** Blank out comments and strings, keeping every offset. */
const mask = source =>
  withoutSql(source).text.replace(/\/\/[^\n]*|\/\*[^]*?(?:\*\/|$)|"[^"\n]*"|'[^'\n]*'/g, found => found.replace(/[^\n]/g, " "));

/** Whether an offset is inside a comment, a string or SQL. */
function insideText(source, offset) {
  if (withoutSql(source).blocks.some(([a, b]) => a <= offset && offset <= b)) return true;
  for (const m of source.matchAll(/\/\/[^\n]*|\/\*[^]*?(?:\*\/|$)|"[^"\n]*(?:"|$|(?=\n))|'[^'\n]*(?:'|$|(?=\n))/g)) {
    const end = m.index + m[0].length;
    const closed = `"'`.includes(m[0][0]) ? m[0].length > 1 && m[0].endsWith(m[0][0]) : m[0].startsWith("/*") && m[0].endsWith("*/");
    if (m.index < offset && (offset < end || offset === end && !closed)) return true;
  }
  return false;
}

// How the block of a database's function starts when it holds statements, not one piece of SQL.
const STATEMENT = /^(?:\s|\/\/[^\n]*|\/\*[^]*?\*\/)*(?:(?:self|this|if|loop|return|fail|print|printLine)(?![a-z0-9_])|[a-z]+\??[A-Z]|[a-z]\w*::)/;

/** The source with the SQL of every database blank, and where that SQL is. */
function withoutSql(source) {
  const note = "'(?:[^']|'')*'|\"[^\"]*\"|--[^\\n]*|//[^\\n]*|/\\*[^]*?\\*/", blocks = [];
  const tables = new RegExp(`(?:${note}|(?!\\b(?:(?:private|public|protected)\\s+)?function\\s+\\w+\\s*\\()[^}])*`, "y"), query = new RegExp(`(?:${note}|[^}])*`, "y");
  const take = (how, from) => { how.lastIndex = from; const end = from + how.exec(source)[0].length; blocks.push([from, end]); return end; };
  const statements = from => { // to the end of a block of statements, with SQL only after self.sql(...)
    let depth = 1, asks = false;
    for (const m of source.slice(from).matchAll(/\/\/[^\n]*|\/\*[^]*?\*\/|"[^"\n]*"|'[^'\n]*'|self\.sql\b|[{};]/g)) {
      const at = from + m.index;
      if (at < (blocks.at(-1)?.[1] ?? 0)) continue; // in the SQL
      if (m[0] === "self.sql") asks = true;
      else if (m[0] === ";") asks = false;
      else if (m[0] === "{" && asks) { take(query, at + 1); asks = false; depth++; }
      else if (m[0] === "{") depth++;
      else if (m[0] === "}" && --depth === 0) return at;
    }
    return source.length;
  };
  for (const m of source.matchAll(/^[ \t]*database\s+[a-z]+\s*\{/gm)) {
    let at = take(tables, m.index + m[0].length);
    while (/^(?:(?:private|public|protected)\s+)?function\b/.test(source.slice(at, at + 40))) {
      const open = source.indexOf("{", at);
      if (open < 0) break;
      at = take(tables, (STATEMENT.test(source.slice(open + 1)) ? statements(open + 1) : take(query, open + 1)) + 1);
    }
  }
  let text = source;
  for (const [a, b] of blocks) text = text.slice(0, a) + source.slice(a, b).replace(/[^\n]/g, " ") + text.slice(b);
  return { text, blocks };
}

/** The bracket that closes the one at `open`, or the end of the text. */
function closing(code, open) {
  let depth = 0;
  for (let i = open; i < code.length; i++) {
    if ("({".includes(code[i])) depth++;
    else if (")}".includes(code[i]) && --depth === 0) return i;
  }
  return code.length;
}

/** The end of a { } block. One still missing its } ends at the next definition at the start of a line. */
function bodyEnd(code, open) {
  const end = closing(code, open);
  if (end < code.length) return end;
  const next = code.slice(open).search(/\n(?:function|model|enum|interface|example)\b/);
  return next < 0 ? end : open + next;
}

/** The bracket that opens the one closed at `close`, or -1. */
function opening(code, close) {
  let depth = 0;
  for (let i = close; i >= 0; i--) {
    if (")}".includes(code[i])) depth++;
    else if ("({".includes(code[i]) && --depth === 0) return i;
  }
  return -1;
}

/** Split "a, b(c, d)" at its own commas. A text is blank in masked code, and still counts. */
function parts(code) {
  const found = [];
  let depth = 0, from = 0;
  for (let i = 0; i <= code.length; i++) {
    if (i === code.length || code[i] === "," && depth === 0) { found.push(code.slice(from, i).trim()); from = i + 1; }
    else if (code[i] === "(") depth++;
    else if (code[i] === ")") depth--;
  }
  return found.some(Boolean) ? found : [];
}

/** Split a whole name: listStringNames is a list of string called Names. */
function split(word, types) {
  const plain = [...PLAIN, ...types].sort((a, b) => b.length - a.length);
  const isGlobal = /^global[A-Z]/.test(word);
  const m = new RegExp(`^((?:list|map)(?:${plain.map(capital).join("|")})|${plain.join("|")})(\\??)([A-Z]\\w*)$`)
    .exec(isGlobal ? small(word.slice(6)) : word);
  return m && { name: m[1] + m[2] + m[3], type: m[1], empty: !!m[2], rest: m[3], global: isGlobal };
}

/** What the SQL of a file gives: a type for each named row, such as listToolAll, and the fields of every plain row.
    core/rows.py has the full rules. A column this cannot work out is left out, and the compiler says what to write. */
function sqlRows(source, code, types) {
  const { blocks } = withoutSql(source), tables = {}, named = {}, plain = [];
  const clean = text => text.replace(/--[^\n]*|\/\/[^\n]*|\/\*[^]*?\*\/|'(?:[^']|'')*'/g, found => (found[0] === "'" ? "0" : " "));
  const field = (type, title, empty) => split(type + (empty ? "?" : "") + title, types);
  const titled = name => name.split("_").map(part => part && capital(part)).join("");
  const columns = sql => {
    const words = [...sql.matchAll(/\b(SELECT|FROM|RETURNING|WHERE|GROUP|ORDER|LIMIT|HAVING|UNION|EXCEPT|INTERSECT)\b/gi)]
      .filter(m => { let depth = 0; for (const c of sql.slice(0, m.index)) depth += (c === "(") - (c === ")"); return depth === 0; });
    const start = words.find(m => /select|returning/i.test(m[0]));
    if (!start) return [];
    const next = words.find(m => m.index > start.index), changed = /^returning$/i.test(start[0]);
    const from = changed ? /\b(?:INTO|UPDATE|FROM)\s+(\w+)/i.exec(sql)?.[0].replace(/^\w+/, "FROM") ?? ""
      : /^from$/i.test(next?.[0] ?? "") ? sql.slice(next.index, words.find(m => m.index > next.index)?.index) : "";
    const sources = [...from.matchAll(/(LEFT\s+(?:OUTER\s+)?JOIN|FROM|JOIN|,)\s*(\w+)(?:\s+(?:AS\s+)?(?!(?:LEFT|RIGHT|FULL|INNER|CROSS|NATURAL|JOIN|ON|USING|AS)\b)(\w+))?/gi)]
      .map(m => ({ name: (m[3] ?? m[2]).toLowerCase(), has: (tables[m[2].toLowerCase()] ?? []).map(c => (/^left/i.test(m[1]) ? { ...c, empty: true } : c)) }));
    return parts(sql.slice(start.index + start[0].length, next?.index).replace(/^\s*(DISTINCT|ALL)\b/i, "")).flatMap(item => {
      const all = /^(?:(\w+)\s*\.\s*)?\*$/.exec(item);
      if (all) return sources.filter(s => !all[1] || s.name === all[1].toLowerCase()).flatMap(s => s.has);
      const [, table, column, alias] = /^(?:(\w+)\s*\.\s*)?"?(\w+)"?(?:\s+(?:AS\s+)?"?([\w?]+)"?)?$/i.exec(item) ?? [, , , /\bAS\s+"?([\w?]+)"?$/i.exec(item)?.[1]];
      const own = split(alias ?? column ?? "", types);
      if (own) return [{ name: alias ?? column, type: own.type, title: own.rest, empty: own.empty }];
      const found = sources.filter(s => !table || s.name === table.toLowerCase()).flatMap(s => s.has).find(c => c.name.toLowerCase() === column?.toLowerCase());
      return found ? [alias ? { ...found, name: alias, title: titled(alias) } : found] : [];
    });
  };
  for (const [from, to] of blocks) {
    const sql = clean(source.slice(from, to));
    for (const m of sql.matchAll(/\bCREATE\s+(?:TEMP\w*\s+)?(TABLE|VIEW)\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)\s*(\(|AS\b)/gi)) {
      const open = m.index + m[0].length;
      tables[m[2].toLowerCase()] = /view/i.test(m[1]) ? (m[3] === "(" ? [] : columns(sql.slice(open, (sql.indexOf(";", open) + 1 || sql.length + 1) - 1)))
        : parts(sql.slice(open, closing(sql, open - 1))).flatMap(part => {
          const [, name, declared] = /^"?(\w+)"?\s*(\w*)/.exec(part) ?? [];
          if (!name || /^(PRIMARY|UNIQUE|CHECK|FOREIGN|CONSTRAINT)$/i.test(name)) return [];
          const own = split(name, types), type = own?.type ?? (types.includes(declared.toLowerCase()) ? declared.toLowerCase()
            : /INT/i.test(declared) ? "int" : /CHAR|CLOB|TEXT/i.test(declared) ? "string" : /REAL|FLOA|DOUB/i.test(declared) ? "double" : /^BOOL/i.test(declared) ? "bool" : "");
          return type ? [{ name, type, title: own?.rest ?? titled(name), empty: own?.empty ?? !/\bNOT\s+NULL\b|\bPRIMARY\s+KEY\b/i.test(part) }] : [];
        });
    }
    const name = /(?:\bself\.sql\s*\(|\bfunction\s+\w+\s*\((?:[^()]*,)?)\s*([a-z][\w?]*)\s*\)\s*\{$/.exec(code.slice(0, from))?.[1];
    const made = name && !split(name, types) && /^(?:list([A-Z][a-z]*)|([a-z]+))\??[A-Z]\w*$/.exec(name);
    if (!made) continue;
    const type = small(made[1] ?? made[2]);
    const fields = columns(sql).map(c => field(c.type, c.title, c.empty)).filter(Boolean);
    if (type === "row") plain.push({ at: from, rest: name.replace(/^listRow|^row\??/, ""), fields });
    else if (!/^(list|map|null|self|this)$/.test(type)) named[type] ??= { is: "model", fields, methods: {}, rules: [] };
  }
  return { named, plain };
}

/** The functions, models, enums and interfaces a file defines or imports. */
function definitions(source, read, loading = []) {
  const code = mask(source);
  const found = { functions: {}, models: {}, enums: {} };
  const kinds = Object.keys(found);
  const load = name => (loading.includes(name) ? null : definitions(read(name), read, [...loading, name]));

  for (const m of code.matchAll(/^[ \t]*using\s+(\w+)\s*;/gm)) {
    const other = load(m[1]);
    if (other) for (const kind of kinds) Object.assign(found[kind], other[kind]);
    for (const [name, f] of Object.entries(other?.functions ?? {})) { f.at = -1; if (f.private) delete found.functions[name]; }
  }
  for (const m of code.matchAll(/\bfrom\s+(\w+)\s+using\s+(\w+)(?:\s+as\s+(\w+))?\s*;/g)) {
    const other = load(m[1]);
    for (const kind of other ? kinds : []) {
      const key = kind === "functions" ? capital(m[2]) : m[2];
      const as = m[3] ? (kind === "functions" ? capital(m[3]) : m[3]) : key;
      if (other[kind][key] && !other[kind][key].private) found[kind][as] = kind === "functions" ? { ...other[kind][key], at: -1 } : other[kind][key];
    }
  }

  // Whether a line makes or changes a model that has rules.
  const breaksRule = inside => Object.entries(found.models).some(([type, m]) => m.rules.length
    && (new RegExp(`(^|[;{}])\\s*${type}[A-Z]\\w*\\s*\\(`).test(inside)
      || m.rules.some(f => new RegExp(`(^|[;{}])\\s*[\\w.?]+\\.${f.replace("?", "\\?")}\\s*[=(]`).test(inside))));

  // Whether a call can fail: a fail line, a requirement without a fallback, or a call that can fail and is not handled.
  const canFail = (from, open, methods = {}) => {
    const close = closing(from, open), block = from.indexOf("{", close), stop = from.indexOf(";", close);
    if (parts(from.slice(open + 1, close)).some(p => /:/.test(p) && (/\?\s*fail\b/.test(p) || !/\?\?\?|[^?]\?(?!\?)/.test(p.slice(p.indexOf(":")))))) return true;
    const inside = block >= 0 && (stop < 0 || block < stop) ? from.slice(block, closing(from, block)) : "";
    return /\bfail\b/.test(inside) || !/\bFailed\b/.test(inside) && /FromJson\s*\(/.test(inside) || !/\bFailed\b|\)\s*Or\s*\(/.test(inside) && /\bmap[A-Z]\w*At\s*\(|(Before|After)\s*\(/.test(inside) || !/\bFailed\b/.test(inside) && breaksRule(inside) || !/\bFailed\b|\)\s*Or\s*\(/.test(inside)
      && (Object.entries(found.functions).some(([name, f]) => f.fails && new RegExp(`${name}\\s*\\(`).test(inside))
        || Object.entries(methods).some(([name, f]) => f.fails && inside.includes(`.${name}(`)));
  };

  const heads = [...code.matchAll(/\b(enum|model|interface|database)\s+([a-z]+)\b[^{;]*\{/g)];
  for (const m of heads) if (m[1] !== "enum") {
    const open = m.index + m[0].length - 1;
    found.models[m[2]] = { is: m[1], fields: [], methods: {}, sql: m[1] === "database", rules: m[1] === "model"
      ? [...code.slice(open, closing(code, open)).matchAll(/[;{]\s*([a-z][\w?]*)\s*(?:=[^:;(]*)?:/g)].map(f => f[1]) : [] };
  }
  for (const m of heads) if (m[1] === "enum") found.enums[m[2]] = [];
  const { named, plain } = sqlRows(source, code, [...Object.keys(found.models), ...Object.keys(found.enums)]);
  found.models = { ...named, ...found.models };
  found.rows = plain;
  const types = [...Object.keys(found.models), ...Object.keys(found.enums)];
  const readFunction = (m, base) => {
    const open = m.index + m[0].length - 1 + base;
    const params = parts(code.slice(open + 1, closing(code, open)))
      .map(p => (/^\s*null\s*$/.test(p) ? { type: "null", name: "", rest: "" } : split(/^[\w?]+/.exec(p)?.[0] ?? "", types))).filter(Boolean); // null: no answer
    return { params, open };
  };
  const bodies = [];
  for (const m of heads) {
    const open = m.index + m[0].length - 1, end = closing(code, open), body = code.slice(open + 1, end);
    bodies.push([m.index, end]);
    if (m[1] === "enum") { found.enums[m[2]] = body.match(/[A-Z]\w*/g) ?? []; continue; }
    const model = found.models[m[2]];
    let flat = body; // fields are what is left without the methods
    for (const f of body.matchAll(/\bfunction\s+(\w+)\s*\(/g)) {
      const { params } = readFunction(f, open + 1);
      const result = params.at(-1)?.type ?? "int";
      model.methods[f[1]] = { inputs: params.slice(0, -1), type: result, maybe: !!params.at(-1)?.empty, out: params.at(-1)?.name, private: /\bprivate\s+$/.test(body.slice(0, f.index)),
        fails: model.sql || canFail(body, f.index + f[0].length - 1, model.methods) };
      const block = body.indexOf("{", f.index), stop = body.indexOf(";", f.index);
      const last = block >= 0 && (stop < 0 || block < stop) ? closing(body, block) : stop < 0 ? body.length : stop;
      flat = flat.slice(0, f.index) + " ".repeat(Math.max(0, last + 1 - f.index)) + flat.slice(last + 1);
    }
    for (const f of flat.matchAll(/(?:^|;)\s*([\w?]+)\s*(?=[=:;])/g)) {
      const field = split(f[1], types);
      if (field) model.fields.push(field);
    }
  }
  for (const m of code.matchAll(/\bfunction\s+(\w+)\s*\(/g)) {
    if (bodies.some(([a, b]) => a < m.index && m.index < b)) continue;
    const { params } = readFunction(m, 0);
    if (!params.length) continue;
    const result = params.length > 1 ? params.at(-1) : null; // one place: the answer is an int
    found.functions[capital(m[1])] = { on: params[0].type, empty: params[0].empty,
      inputs: params.slice(1, -1), type: result?.type ?? "int", maybe: !!result?.empty, out: result?.name, at: m.index, private: /\bprivate\s+$/.test(code.slice(0, m.index)),
      fails: canFail(code, m.index + m[0].length - 1) };
  }
  return found;
}

/** Every variable that can be used at `offset`, nearest first. */
function variables(code, offset, types, actions) {
  const blocks = []; // [open, close, kind]
  for (let i = 0; i < code.length; i++)
    if (code[i] === "{") {
      const head = code.slice(Math.max(0, code.lastIndexOf(";", i), code.lastIndexOf("{", i - 1), code.lastIndexOf("}", i)), i);
      blocks.push([i, bodyEnd(code, i), /\bfunction\s+\w+\s*\(/.test(head) ? "function" : /\b(model|interface|enum|database)\s+[a-z]+/.test(head) ? "type" : ""]);
    }
  const inside = (at, kind) => blocks.filter(([a, b, k]) => a < at && at <= b && (kind === undefined || k === kind)).at(-1);
  const home = inside(offset, "function");
  const found = new Map();
  const declare = (variable, at, scope) => {
    const region = inside(at, "function");
    const visible = variable.global ? !home : region === home && (!scope || scope[0] < offset && offset <= scope[1]);
    if (!visible || at >= offset) return;
    const first = found.get(variable.name)?.at ?? at; // where it was made
    found.delete(variable.name);
    found.set(variable.name, { ...variable, at: first });
  };

  for (const m of code.matchAll(/\bfunction\s+(\w+)\s*\(/g)) {
    const open = m.index + m[0].length - 1, end = closing(code, open);
    const body = blocks.find(([a]) => a > end);
    if (!home || body !== home) continue;
    const owner = blocks.filter(([a, b, k]) => k === "type" && a < m.index && m.index < b).at(-1);
    const model = owner && /\b(?:model|database)\s+([a-z]+)[^{}]*$/.exec(code.slice(0, owner[0]));
    if (model) found.set("self", { name: "self", type: model[1], empty: false, rest: "Self" });
    for (const p of parts(code.slice(open + 1, end))) {
      const variable = split(/^[\w?]+/.exec(p)?.[0] ?? "", types);
      if (variable) found.set(variable.name, { ...variable, at: open + code.slice(open).search(new RegExp(`(?<![\\w?])${variable.name.replace("?", "\\?")}`)) });
    }
  }

  for (const m of code.matchAll(/(?<![\w?.])(\w+::)?([a-z][A-Za-z]*\??[A-Z][\w]*|[a-z]+\?[A-Z]\w*)(?![\w?])/g)) {
    const at = m.index, end = at + m[0].length;
    if (at < offset && offset <= end) continue; // the word being typed
    const variable = split(m[2], types);
    if (!variable) continue;
    const block = inside(at), before = code.slice(0, at).trimEnd(), after = code.slice(end).trimStart();
    if (block?.[2] === "type" || home && at < home[0]) continue;
    if (before.endsWith("self.sql(") && after[0] === ")") { declare(variable, at, block); continue; }
    const called = after[0] === "(" && actions.some(a => variable.rest.endsWith(a) && variable.rest.length > a.length);
    if (after.startsWith("=>")) {
      let open = at, depth = 0;
      for (open = at - 1; open >= 0; open--) {
        if (code[open] === ")") depth++;
        else if (code[open] === "(" && depth-- === 0) break;
      }
      declare(variable, at, [end, closing(code, open)]);
    } else if (!before || /[;{}]$/.test(before)) {
      if (!called && /^(=(?!=)|;|\((?!\s*[+*\/%]))/.test(after)
          && !(after[0] === "=" && !code.slice(end, offset).includes(";"))) declare(variable, at, m[1] ? null : block);
    } else if (/(?:^|[;{}])\s*(?!print\b|printLine\b|return\b|else\b)[a-z]+$/.test(before) && /^[{;(]/.test(after)) {
      declare(variable, at, block); // a window control: numberbox intParts { }
    } else if (/[(,]$/.test(before) && after[0] === ")") {
      const close = code.indexOf(")", end), open = opening(code, close);
      const next = code.slice(close + 1).trimStart()[0];
      const head = /([\w?.]+)\s*$/.exec(code.slice(0, open))?.[1] ?? "";
      const method = /\.[a-z]\w*$/.test(head);
      const chained = !/^Or$/.test(head) && (actions.includes(head) || method) && /\)\s*$/.test(code.slice(0, open).trimEnd().slice(0, -head.length));
      if (next === "{" && /(^loop|Each|^Failed)$/.test(head)) declare(variable, at, blocks.find(([a]) => a > close));
      else if ((next === ";" || /^\s*[A-Z.]/.test(code.slice(close + 1))) && (method || /[A-Z]/.test(head)) && !/(Add|Equals|Not|Each)$/.test(head) && (chained || split(head.split(".")[0], types))
          && (method || actions.some(a => head.endsWith(a))) || next === ";" && /Each$/.test(head) && before.endsWith(",")) declare(variable, at, block);
    } else if (/Each\s*\($/.test(before) && /^,\s*[a-z]\w*\s*\)\s*\{/.test(after)) { // mapIntAgesEach(stringName, intAge) { }
      declare(variable, at, blocks.find(([a]) => a > end));
    } else if (/,$/.test(before) && /^,\s*[\w?]+\s*\)\s*;/.test(after) && /DivMod\s*\([^()]*,$/.test(before)) declare(variable, at, block);
  }
  return [...found.values()].reverse();
}

/** Where the cursor is: the word being typed and what surrounds it. */
function place(code, offset) {
  const before = code.slice(0, offset);
  const word = /[\w?]*$/.exec(before)[0];
  const start = offset - word.length;
  let lead = before.slice(0, start), path = null, chain = null;
  const dotted = /(?<![\w?.])([A-Za-z][\w?]*(?:\.[\w?]+)*)\.$/.exec(lead);
  if (dotted) { path = dotted[1]; lead = lead.slice(0, dotted.index); }
  const own = !dotted && /\)\.$/.test(lead); // .label after an answer
  if (own) lead = lead.slice(0, -1);
  if (dotted) { /* the path is known */ }
  else if (/\.$/.test(lead)) return null;
  else if (/\)$/.test(lead)) {
    chain = lead.length - 1;
    // walk back to where the chain starts, so its place in the line is known
    let at = lead.length;
    while (at > 0 && lead[at - 1] === ")") {
      const open = opening(lead, at - 1);
      if (open < 0) return null;
      at = open - /[\w?.:]*$/.exec(lead.slice(0, open))[0].length;
    }
    lead = lead.slice(0, at);
  }
  const opens = [];
  for (let i = 0; i < lead.length; i++) {
    if ("({".includes(lead[i])) opens.push(i);
    else if (")}".includes(lead[i])) opens.pop();
  }
  const open = opens.at(-1) ?? -1, bracket = lead[open] === "(";
  const head = bracket ? /([\w?.]*)\s*$/.exec(lead.slice(0, open))[1] : "";
  const args = bracket ? lead.slice(open + 1) : "";
  const trimmed = lead.trimEnd();
  const statement = !bracket && (!trimmed || /[;{}]$/.test(trimmed));
  const line = lead.slice(Math.max(lead.lastIndexOf(";"), lead.lastIndexOf("{"), lead.lastIndexOf("}")) + 1);
  return { word, start, path, chain, own, lead, open, bracket, head, args, statement, line, opens };
}

/** What to offer at `offset`: { start, items }. `auto` is the character that opened the list. */
function suggest(source, offset, read = () => "", auto = "") {
  const none = { start: offset, items: [] };
  if (insideText(source, offset)) return none;
  const code = mask(source), at = place(code, offset);
  if (!at || /\b(enum|model|interface|function|window|handler|using|from|target|example|as|implements)\s+\w*$/.test(at.lead + at.word)
      && !at.bracket || /^\d/.test(at.word)) return none;

  const ends = /^[\w?]*\s*(\)*;?\s*)?(\n|$)/.test(code.slice(offset)) && !/^[\w?]*\s*;/.test(code.slice(offset));
  const net = dotnet.suggest(code, offset, at, ends ? ";" : "");
  if (net) return net;

  const defs = definitions(source, read);
  const types = [...Object.keys(defs.models), ...Object.keys(defs.enums)];
  if (defs.rows.length) { types.push("row"); defs.models.row = { is: "row", fields: [], methods: {}, rules: [] }; }
  // A plain row has the fields of its own SQL: the nearest above with its name, or else the nearest.
  const fieldsOf = v => {
    if (v.type !== "row") return defs.models[v.type]?.fields ?? [];
    const above = defs.rows.filter(r => r.at < offset);
    return (above.findLast(r => r.rest === v.rest) ?? above.at(-1))?.fields ?? [];
  };
  // A function cannot print, and can only use the functions above it.
  const heads = [...code.slice(0, offset).matchAll(/\bfunction\s+\w+\s*\(/g)];
  const own = heads.findLast(m => { const open = code.indexOf("{", closing(code, m.index + m[0].length - 1));
    return open >= 0 && open < offset && offset <= bodyEnd(code, open); });
  if (own) for (const [name, f] of Object.entries(defs.functions)) if (f.at >= own.index) delete defs.functions[name];
  // A double is never compared exactly, not even inside a model.
  const exact = type => !["double", "listDouble"].includes(type)
    && !isMap(type) && (isList(type) ? exact(element(type)) : (defs.models[type]?.fields ?? []).every(f => !isList(f.type) && !isMap(f.type) && (f.type === type || exact(f.type))));
  const names = [...Object.keys(ACTIONS), ...Object.keys(defs.functions)].sort((a, b) => b.length - a.length);
  const known = variables(code, offset, types, names);
  const typed = at.word.toLowerCase();
  const items = [];
  const offer = (label, insert, detail, rank, more = {}) => {
    if (!items.some(i => i.label === label)) items.push({ label, insert, detail, rank, ...more });
  };
  const fits = word => word.toLowerCase().startsWith(typed);
  const alone = /^[\w?]*\s*(\)*;?\s*)?(\n|$)/.test(code.slice(offset));
  const stop = alone && !/^[\w?]*\s*;/.test(code.slice(offset)) ? ";" : "";

  // What may stand here?
  const outer = at.opens.map(i => code.slice(0, i)).at(-1) ?? "";
  const inBlock = at.open < 0 || code[at.open] === "{";
  const holder = inBlock ? /\b(model|interface|enum)\s+[a-z]+[^{}();]*$/.exec(outer)?.[1] : null;
  if (holder === "enum") return none;
  const isHeader = at.bracket && /\bfunction\s+\w+\s*$/.test(code.slice(0, at.open));
  const isIf = at.bracket && /^(if|elseIf|ElseIf)$/.test(at.head) && !parts(at.args + "x").slice(1).length;
  let isTest = isIf || !at.bracket && /^\s*bool\??[A-Z]\w*\s*=/.test(at.line);
  const isSet = !at.bracket && /^\s*[\w?.:]+\s*=\s*$/.test(at.line); // an answer is never set with =
  const isEach = at.bracket && /Each$/.test(at.head);
  const eachWhat = isEach && /^\s*(-?\w+\s*,\s*-?\w+\s*,\s*-?\w+\s*,\s*)?$/.test(at.args);

  // The type of a name, a field path or this.
  const typeOf = path => {
    const [first, ...rest] = path.split(".");
    let found = first === "this" ? thisHere() : known.find(v => v.name === first);
    for (const name of rest) found = found && fieldsOf(found).find(f => f.name === name);
    return found ?? null;
  };
  // A row that may be missing has no fields until HasValue.
  const checkedRow = v => !v.empty || code.slice(0, offset).includes(`${v.name}HasValue`);
  const base = head => { // listStringNamesEach gives listStringNames
    for (const a of ["", ...names]) {
      const cut = head.endsWith(a) ? head.slice(0, head.length - a.length) : "";
      const found = cut && typeOf(cut);
      if (found) return { ...found, action: a };
    }
    return null;
  };
  const itemTest = at.bracket && /(Where|Every|Any)$/.test(at.head) && !/,/.test(at.args) && base(at.head);
  isTest ||= !!itemTest;
  // After |: what can be done with the calculation on the left.
  if (!at.path && at.chain === null && /\|\s*$/.test(at.lead)) {
    const answers = { ...defs.functions, ...ACTIONS };
    let type = null;
    for (const [i, piece] of calculation(at.lead).split("|").slice(0, -1).entries()) {
      const name = /^\s*(\w+)/.exec(piece)?.[1], how = answers[name];
      type = i ? (typeof how?.type === "function" ? how.type(type) : how?.type) ?? null : kindOf(piece);
      if (!type) return none;
    }
    const space = /\|$/.test(at.lead) ? " " : "";
    const add = (name, inputs, found, more) => fits(name) && offer(name,
      `${space}${name}${inputs.length ? `(${inputs.map((p, i) => `\${${i + 1}:${p}}`).join(", ")})` : ""}`, found, items.length, { kind: "action", ...more });
    for (const name of ["Round", "Floor", "Ceiling", ...Object.keys(ACTIONS)]) {
      const how = ACTIONS[name];
      if (how.use === "answer" && how.on(type, false)) add(name, how.in ?? [], how.type(type), { doc: how.doc, example: `printLine intPrice / 2 | ${name}${how.in ? "(1)" : ""};` });
    }
    for (const [name, f] of Object.entries(defs.functions))
      if (f.on === type && f.type !== "null" && !f.maybe) add(name, f.inputs.map(p => p.name), f.type, { doc: `Your function ${small(name)}.` });
    return { start: at.start, items };
  }

  /** The calculation a line ends with: what follows its last =, comma, bracket or print. */
  function calculation(lead) {
    let depth = 0, i = lead.length - 1;
    for (; i >= 0; i--) {
      if (lead[i] === ")") depth++;
      else if (lead[i] === "(" && depth-- === 0) break;
      else if (!depth && /[=>,;{}]/.test(lead[i])) break;
    }
    return lead.slice(i + 1).replace(/^\s*(printLine|print|return)\b/, "");
  }

  /** The type of a calculation: text, a double when it divides or holds one, otherwise an int. */
  function kindOf(piece) {
    const own = [...piece.matchAll(/(?<![\w?.])[a-z][\w?.]*/g)].map(m => base(m[0])).filter(Boolean)
      .map(v => (v.action ? defs.functions[v.action]?.type ?? ACTIONS[v.action]?.type?.(v.type) : v.type));
    const from = source.slice(at.lead.length - calculation(at.lead).length).slice(0, piece.length);
    if (own.includes("string") || /"/.test(from)) return "string";
    return /\/|\d\.\d|\bpi\b/.test(piece) || own.includes("double") ? "double" : "int";
  }

  let looking = false;
  function thisHere() {
    if (looking) return null;
    looking = true;
    try {
      for (const open of [...at.opens].reverse()) {
        const isBlock = code[open] === "{";
        let front = code.slice(0, open).trimEnd();
        if (isBlock) {
          if (!front.endsWith(")")) continue;
          front = front.slice(0, opening(front, front.length - 1));
        }
        const head = /([\w?.]*)\s*$/.exec(front)[1];
        const own = !isBlock && !/=>/.test(code.slice(open, offset)) || /\(\s*\)$/.test(code.slice(0, open).trimEnd()) || head === "loop";
        if (head === "loop" && isBlock) return { type: "int", empty: false };
        const on = /(Each|Where|Every|Any)$/.test(head) && base(head);
        if (on && isList(on.type)) return own ? { type: element(on.type), empty: false } : null;
      }
      return null;
    } finally { looking = false; }
  }

  let placed = false; // after a call: whether it already says where its answer goes
  /** Offer the actions that fit a type, after `owner` (a name, or nothing in a chain). */
  const act = (owner, on, partial, rank) => {
    const want = partial.toLowerCase();
    const lead = owner.replace(/\$/g, "\\$");
    const add = (name, how, order) => {
      if (!name.toLowerCase().startsWith(want)) return;
      const label = owner + name, more = { kind: "action", doc: how.doc, example: how.example };
      if (how.use === "test" && !isTest) return;
      if (name === "Add" && !owner && !placed) return; // an answer without a name has nothing to add to
      if (how.use === "line" && !at.statement || how.use === "answer" && isSet) return;
      if (/[-+*\/%]\s*$/.test(at.lead) && how.type?.(on.type) === "bool") return;
      if (name === "Each" && isMap(on.type)) {
        offer(`${label} { }`, `${lead}Each(\${1:stringKey}, \${2:${element(on.type)}Value}) {\n\t$0\n}`, "every text and its value", rank + order, { ...more, example: "mapIntAgesEach(stringName, intAge) { printLine stringName; }" });
        return;
      }
      if (name === "Each") {
        offer(label, `${lead}Each($0)${stop}`, "every item", rank + order, { ...more, again: true });
        const one = split(small(on.type.slice(4)) + singular(on.rest), types)?.name ?? "";
        offer(`${label} { }`, `${lead}Each(${one ? `\${1:${one}}` : ""}) {\n\t$0\n}`, "a block for every item", rank + order + 0.5, more);
        return;
      }
      const jsonType = Object.keys(defs.models).findLast(m => defs.models[m].is !== "row") ?? "listString"; // what JSON fills: the nearest model, or a list
      const inputs = (how.in ?? []).map(p => (p === "Answer" ? jsonType + "New" : p === "place" ? (isMap(on.type) ? '"text"' : "0") : p === "test" ? testFor(element(on.type)) : p === "item" ? sample(element(on.type)) : p === "value" ? (on.type === "bool" ? "false" : sample(same(on.type))) : p));
      if (at.statement && how.use === "answer" && how.out !== "")
        inputs.push(/^[a-z]/.test(how.out) ? how.out : how.type(on.type) + how.out);
      const filled = inputs.map((p, i) => `\${${i + 1}:${p.replace(/[$}\\]/g, "\\$&")}}`).join(", ");
      offer(label, `${lead}${name}(${filled})${how.after ?? ""}${at.statement ? stop : ""}`, how.use === "test" ? "test" : how.type?.(on.type) ?? "", rank + order,
        { ...more, again: defs.enums[on.type] && how.in?.includes("value") });
    };
    // An enum can only be compared, so show its choices at once.
    const choices = defs.enums[on.type] ?? [];
    if (isTest) choices.forEach((c, i) => {
      if ("equals".startsWith(want) || c.toLowerCase().startsWith(want))
        offer(`${owner}Equals(${on.type}.${c})`, `${lead}Equals(${on.type}.${c})`, "test", rank + i / 100, { kind: "choice" });
    });
    if (at.statement && owner && !want && choices.length)
      offer(`${owner}: if for every choice`, choices.map((c, i) =>
        `${i ? "elseIf" : "if"}(${lead}Equals(${on.type}.${c})) {\n\t\$${i + 1}\n}`).join("\n"),
        choices.join(", "), rank, { kind: "word", doc: "One block for each choice, so none is forgotten." });
    const checked = !on.empty || code.slice(0, offset).includes(`${on.name}HasValue`);
    const yours = Object.entries(defs.functions).filter(([, f]) => f.on === on.type && (f.empty || checked) && (at.statement || f.type !== "null"));
    for (const [name, f] of yours)
      add(name, { use: "answer", after: afterMaybe(f), type: () => f.type, in: f.inputs.map(p => p.name), out: f.out ?? "intResult",
        doc: `Your function ${small(name)}.` }, 1);
    let order = 2;
    for (const [name, how] of Object.entries(ACTIONS))
      if ((how.on(on.type, on.empty) || how.models && isModel(defs, on.type)) && (checked || !how.on(on.type, false)) && (!/^(Equals|Not)$/.test(name) || exact(on.type))) add(name, how, order++);
  };
  /** What must follow an answer that may be missing, when it is used as a value. */
  const afterMaybe = f => !f.maybe || at.statement ? "" : isTest ? "HasValue()" : `Or(${sample(f.type)})`;
  const sample = type => defs.enums[type] ? `${type}.${defs.enums[type][0]}`
    : { int: "0", double: "0.0", string: '"text"', bool: "true" }[type] ?? known.find(v => v.type === type)?.name ?? `${type}Name`;

  /** A test that fits an item of a list. */
  const testFor = (type, by = "") => {
    if (defs.models[type]) {
      const first = defs.models[type].fields.find(f => !f.empty && !isList(f.type) && !isMap(f.type) && !defs.models[f.type]);
      return first ? testFor(first.type, `this.${first.name}`) : "test";
    }
    return type === "bool" ? `${by}Equals(false)` : NUMBERS.includes(type) ? `${by}Over(0)` : `${by}Equals(${sample(type)})`;
  };

  /** Offer variables (or fields) by any part of their name, then what they can do. */
  const offerNames = (list, prefix, rank) => {
    const hits = list.map(v => {
      const name = v.name.toLowerCase(), rest = v.rest.toLowerCase();
      const exact = typed === name || typed === rest;
      const humps = [...v.rest.matchAll(/[A-Z]/g)].some(m => m.index && v.rest.slice(m.index).toLowerCase().startsWith(typed));
      const partial = exact ? "" : typed.startsWith(name) ? at.word.slice(name.length)
        : rest && typed.startsWith(rest) ? at.word.slice(rest.length) : null;
      return { v, exact, partial, close: rest.startsWith(typed) ? 0 : name.startsWith(typed) ? 1 : typed && humps ? 2 : 3 };
    });
    const matching = hits.filter(h => h.close < 3);
    matching.sort((a, b) => a.close - b.close);
    matching.forEach(({ v, exact, close }, i) =>
      offer(prefix + v.name, (prefix + v.name).replace(/\$/g, "\\$"), say(v), rank + (exact ? 0 : 100 + close * 100) + i / 100, { kind: "variable" }));
    for (const { v, partial } of hits)
      if (partial !== null && (typed || prefix)) act(prefix + v.name, v, partial, rank + 10);
    for (const { v, partial } of hits)
      if (at.statement && !prefix && defs.models[v.type]?.sql && (partial !== null ? "together".startsWith(partial.toLowerCase()) : matching.length === 1 && typed && hits.find(h => h.v === v).close < 3))
        offer(`${v.name}Together { }`, `${v.name}Together {\n\t$0\n}`, "all of the changes, or none", rank + 20, { kind: "word",
          doc: "Keep every change in the block, or none when something fails.", example: "shopMainTogether { shopMain.add(\"Drill\", intDone); }" });
    if (matching.length === 1 && typed && matching[0].partial === null) act(prefix + matching[0].v.name, matching[0].v, "", rank + 500);
  };

  // After a dot: a model's fields and functions, or an enum's choices.
  if (at.path) {
    if (defs.enums[at.path]) {
      defs.enums[at.path].filter(fits).forEach((c, i) => offer(c, c, at.path, i, { kind: "choice" }));
      return { start: at.start, items };
    }
    const on = typeOf(at.path);
    if (!on || !defs.models[on.type]) return none;
    offerNames(checkedRow(on) ? fieldsOf(on) : [], "", 0);
    offerOwn(methodsOf(on.type).filter(([name]) => fits(name)), "", on.type, 400);
    if (at.path === "self" && defs.models[on.type].sql && at.statement && fits("sql"))
      offer("sql", "sql(${1:intChanged}) {\n\t$0\n}", "one piece of SQL", 0, { kind: "word", doc: "Run SQL here. The answer goes into the name in the brackets.",
        example: "self.sql(intGone) { DELETE FROM tools WHERE id = :intId; }" });
    return { start: at.start, items };
  }

  // After a closing bracket: what the answer so far can do.
  if (at.chain !== null) {
    const calls = [];
    let end = at.chain + 1;
    while (end > 0 && code[end - 1] === ")") {
      const open = opening(code, end - 1), head = /[\w?.]*$/.exec(code.slice(0, open))[0];
      calls.unshift({ head, args: code.slice(open + 1, end - 1) });
      end = open - head.length;
    }
    if (/^if$/.test(calls[0].head)) {
      if (parts(calls[0].args).length < 2 || calls.at(-1).head === "Else") return none;
      if (fits("ElseIf")) offer("ElseIf", "ElseIf(${1:test}, ${2:value})", "another choice", 0, { kind: "word" });
      if (fits("Else")) offer("Else", "Else(${1:value})", "the value otherwise", 1, { kind: "word" });
      return { start: at.start, items };
    }
    // A model with rules can refuse its values, and so can a field with a rule.
    const hasRule = (path, whole) => {
      const dot = path.lastIndexOf(".");
      if (dot < 0) return !!whole && !whole.action && !!defs.models[whole.type]?.rules.length;
      return !!defs.models[typeOf(path.slice(0, dot))?.type]?.rules.includes(path.slice(dot + 1));
    };
    let on = null, fails = false;
    for (const { head, args } of calls) {
      if (head === "Failed") return none;
      if (on && head === "Or") { fails = false; placed = parts(args).length > 1; continue; }
      const from = on ? { ...on, action: head.replace(/^\./, "") } : base(head)
        ?? (/\./.test(head) && typeOf(head.slice(0, head.lastIndexOf("."))) && { ...typeOf(head.slice(0, head.lastIndexOf("."))), action: head.split(".").at(-1) });
      if (!from) return none;
      if (at.statement && !at.own && calls.length === 1 && hasRule(head, from)) { fails = placed = true; on = { type: "" }; continue; }
      if (!from.action) { on = /^\s*[-+*\/%]/.test(args) ? { ...from, steps: true } : null; if (!on) return none; continue; }
      const type = defs.functions[from.action]?.type ?? defs.models[from.type]?.methods[from.action]?.type
        ?? (ACTIONS[from.action]?.use === "answer" ? ACTIONS[from.action].type(from.type, args) : null);
      if (from.action === "FromJson" && args.trim()) { fails = placed = true; on = { type: "", rest: "Result" }; continue; }
      if (!type) return none;
      const yours = defs.functions[from.action] ?? defs.models[from.type]?.methods[from.action];
      fails ||= !!yours?.fails || from.action === "At" && isMap(from.type) || /^(Before|After)$/.test(from.action);
      placed = type === "null" || parts(args).length > (yours?.inputs ?? (from.action === "Round" && type === "double" ? ["2"] : ACTIONS[from.action].in) ?? []).length;
      on = { type, empty: false, maybe: !!yours?.maybe, rest: "Result" };
    }
    const last = parts(calls.at(-1).args).at(-1);
    fails ||= !!last && /\./.test(last) && hasRule(last);
    if (placed) {
      if (at.statement && !at.own && last !== "this" && !/=>/.test(last ?? "") && calls.at(-1).head !== "Or" && on.type && !on.maybe) { // it named its answer, and the line may go on
        const methods = methodsOf(on.type).filter(([name]) => fits(name));
        if (!typed) offerOwn(methods, ".", on.type, 1);
        if (!defs.models[on.type]) act("", on, at.word, 1);
      }
      if (fails && !at.own && at.statement && fits("Failed"))
        offer("Failed", "Failed(${1:stringWhy}) {\n\t$0\n}", "when it fails", 0, { kind: "word",
          doc: "What to do when the call fails. The reason is text.", example: "intWalletWithdraw(500, intLeft)Failed(stringWhy) { printLine stringWhy; }" });
    } else if (on.steps) { // steps can only be followed by a test
      for (const test of isTest ? ["Equals", "Not", "Over", "Under", "Within", "Near"] : [])
        if (fits(test) && ACTIONS[test].on(on.type)) offer(test, `${test}(${ACTIONS[test].in.map((p, i) => `\${${i + 1}:${/^\d/.test(p) ? p : "0"}}`).join(", ")})`, "test", 0, { kind: "action", ...ACTIONS[test], in: undefined });
    } else if (on.maybe) { // there may be no answer, so say what then
      if (isTest && fits("HasValue")) offer("HasValue", "HasValue()", "test", 0, { kind: "action", doc: "Whether there is an answer." });
      if (!at.own && !at.statement && !isSet && !isTest && fits("Or"))
        offer("Or", `Or(\${1:${sample(on.type)}})`, on.type, 1, { kind: "action", doc: "The value to use when there is no answer, or when the call fails.",
          example: "printLine intNineHalf()Or(0);" });
    } else {
      const methods = methodsOf(on.type).filter(([name]) => fits(name));
      if (at.own || !typed) offerOwn(methods, at.own ? "" : ".", on.type, 0);
      if (!at.own && !defs.models[on.type]) act("", on, at.word, 0);
      if (fails && !at.own && !at.statement && !isSet && fits("Or"))
        offer("Or", `Or(\${1:${sample(on.type)}})`, on.type, -1, { kind: "action",
          doc: "The value to use when the call fails.", example: "printLine intWalletWithdraw(500)Or(0);" });
    }
    return { start: at.start, items };
  }

  const inModel = holder === "model" || holder === "interface";
  if (inModel || isHeader) {
    if (at.statement && fits("function") && typed) offer("function", "function ${1:name}($2) {\n\t$0\n}", "", 5, { kind: "word" });
    if (isHeader && /[^?]\?\s*$/.test(at.args) && fits("fail")) { // a bad value stops the function
      offer("fail", 'fail "$0"', "say why it is wrong", 0, { kind: "word", doc: "Stop and say why, when the requirement is broken.", example: 'function withdraw(intBalance, intAmount : <= intBalance ? fail "Not enough money", intLeft) { }' });
      return { start: at.start, items };
    }
    if (inModel && !at.statement && /:[^;{}]*[^?]\?\s*$/.test(at.line) && fits("fail")) {
      offer("fail", 'fail "$0"', "say why it is wrong", 0, { kind: "word", doc: "Stop and say why, when the field's rule is broken.", example: 'model tool { intFlutes : > 0 ? fail "A tool needs flutes"; }' });
      return { start: at.start, items };
    }
    if (isHeader && !/(^|,)\s*$/.test(at.args) || inModel && !at.statement) return none;
    if (isHeader && typed && fits("null")) offer("null", "null", "in place of the answer: it gives nothing back", 0, { kind: "word" });
    offerNew(true);
    return { start: at.start, items };
  }

  // A choice of an enum, by its own name: Rush gives priority.Rush.
  const target = isSet && (() => {
    const name = /^\s*([\w?.:]+)/.exec(at.line)[1].split("::").at(-1);
    return typeOf(name) ?? split(name, types);
  })();
  const compared = /(Equals|Not)$/.test(at.head) ? base(at.head)?.type : target?.type;
  if (!at.statement && !isIf && !eachWhat)
    for (const [type, choices] of Object.entries(defs.enums))
      choices.forEach((c, i) => {
        if (type === compared ? fits(c) || fits(`${type}.${c}`) : typed && fits(c) || typed && fits(type))
          offer(`${type}.${c}`, `${type}.${c}`, type, (type === compared ? -50 : 60) + i / 100, { kind: "choice" });
      });
  // null, where a value may be missing: after =, or as an input with a ? in its name.
  const goesTo = at.bracket && base(at.head);
  const input = goesTo?.action && (defs.functions[goesTo.action] ?? defs.models[goesTo.type]?.methods[goesTo.action])?.inputs[parts(at.args + "x").length - 1];
  if (typed && fits("null") && (target?.empty || input?.empty)) offer("null", "null", "nothing", 70, { kind: "word" });
  if (auto === "(" && !eachWhat && !itemTest && !defs.enums[compared]) return none; // no list on every bracket

  if (eachWhat) {
    const on = base(at.head);
    const item = on && isList(on.type) ? element(on.type) : null;
    if (item) {
      const one = split(item + singular(on.rest), types)?.name ?? `${item}Item`;
      if (!own && fits("printLine")) offer("printLine", "printLine", "each item on its own line", 0, { kind: "word" });
      if (!own && fits("print")) offer("print", "print", "all on one line", 1, { kind: "word" });
      if (fits(one) || singular(on.rest).toLowerCase().startsWith(typed) || on.rest.toLowerCase().startsWith(typed))
        offer(`${one} => ...`, `${one} => \${1:printLine} ${one}`, "name the item and use it", 2, { kind: "word" });
      const add = (name, f) => fits(name) && offer(name, `${name}${f.inputs.length ? `(${f.inputs.map((p, i) => `\${${i + 1}:${p.name}}`).join(", ")})` : ""}${f.type === "null" ? "" : `, \${${f.inputs.length + 1}:printLine}`}`,
        f.type === "null" ? "for every item" : `${f.type} from every item`, 3, { kind: "action" });
      for (const [name, f] of methodsOf(item)) if (!f.maybe) add(name, f);
      for (const [name, f] of Object.entries(defs.functions)) if (f.on === item && !f.maybe) add(name, f);
      for (const [name, a] of Object.entries(ACTIONS)) if (a.use === "answer" && !a.in && a.on(item, false)) add(name, { inputs: [], type: a.type(item) });
    }
    return { start: at.start, items };
  }
  if (isEach && /,\s*$/.test(at.args) && !/=>/.test(at.args)) { // where the answers go
    offerNames(known.filter(v => isList(v.type)), "", 100);
    for (const word of own ? ["this"] : ["printLine", "print", "this"])
      if (fits(word)) offer(word, word, word === "this" ? "back into the same list" : "show each answer", 50, { kind: "word" });
    offerNew(false, answerType());
    return { start: at.start, items };
  }

  if (itemTest) { // a test for each item: Over(10), or this... to join tests or use a field
    const on = { type: element(itemTest.type), empty: false, rest: "Item" };
    if (/^\s*$/.test(at.args)) {
      if (!defs.models[on.type]) act("", on, at.word, 0);
      for (const item of items) item.rank += item.detail === "test" ? 0 : item.detail !== "bool" ? 100 : defs.functions[item.label] ? 0 : 50; // these need a test after them
      for (const [name, m] of methodsOf(on.type))
        if (m.type === "bool" && !m.inputs.length && fits(name)) offer(name, name, "bool", 0, { kind: "action", doc: `A function of ${on.type}.` });
      if ("this".startsWith(typed)) offer("this", defs.models[on.type] ? "this." : "this", `the item (${say(on)})`, 50, { kind: "variable", again: true });
    }
    if (typed.startsWith("this")) act("this", on, at.word.slice(4), 0);
    if (!/=>/.test(at.args) || typed.startsWith("this")) return { start: at.start, items };
  }
  if (at.statement) offerWords();
  // Comparing or setting a choice: before you type, only show what has that type.
  // After = only what the variable can hold, or what a calculation could start with once you type.
  const checked = v => !v.empty || target.empty || code.slice(0, offset).includes(`${v.name}HasValue`);
  const holds = v => checked(v) && (v.type === target.type || target.type === "double" && v.type === "int"
    || !!defs.models[v.type] && typed || typed && !defs.enums[target.type] && (isList(v.type) || PLAIN.includes(v.type)));
  offerNames(target && target.type !== "bool" ? known.filter(holds)
    : defs.enums[compared] && !typed ? known.filter(v => v.type === compared) : known, "", 100);
  if (typed.length > 1)
    for (const v of known)
      for (const f of checkedRow(v) ? fieldsOf(v) : [])
        if (f.rest.toLowerCase().startsWith(typed) || f.name.toLowerCase().startsWith(typed))
          offer(`${v.name}.${f.name}`, `${v.name}.${f.name}`, say(f), 450, { kind: "variable" });
  if (typed && ("this".startsWith(typed) || typed.startsWith("this"))) {
    const on = thisHere();
    if (on) {
      offer("this", "this", `the item (${say(on)})`, 90, { kind: "variable" });
      act("this", { ...on, rest: "Item" }, at.word.slice(4), 91);
    }
  }
  if (!at.statement && !isEach) {
    if (typed && fits("if") && !isIf) offer("if(test, value)Else(value)", "if(${1:test}, ${2:value})Else(${3:value})", "pick a value", 80, { kind: "word" });
    for (const word of ["true", "false", "pi"]) if (typed && fits(word)) offer(word, word, "", 85, { kind: "word" });
  }
  // A new name can be made at the start of a line, for an item, or for an answer.
  const lastPlace = at.bracket && /^\s*[a-z][\w?.:]*[A-Z]\w*\s*(\([^()]*\)[A-Z]\w*)*\(([^()]|\([^()]*\))*$/.test(at.line)
    && names.some(a => at.head.endsWith(a)) && !/(Add|Equals|Not)$/.test(at.head);
  if (at.statement || lastPlace || at.bracket && at.head === "loop" && parts(at.args + "x").length === 3)
    offerNew(false, at.statement ? null : lastPlace ? answerType() : ["int"]);
  return { start: at.start, items };

  /** The functions of a model that can be used here: its private ones only inside it. */
  function methodsOf(type) {
    return Object.entries(defs.models[type]?.methods ?? {}).filter(([, f]) => !f.private || known.some(v => v.name === "self" && v.type === type));
  }

  /** Offer a model's own functions, which follow a dot. */
  function offerOwn(methods, dot, type, rank) {
    for (const [name, f] of methods) {
      if (isSet || f.type === "null" && !at.statement) continue;
      const inputs = f.inputs.map(p => p.name).concat(at.statement && f.type !== "null" ? [f.out ?? "intResult"] : []);
      offer(dot + name, `${dot}${name}(${inputs.map((p, i) => `\${${i + 1}:${p}}`).join(", ")})${afterMaybe(f)}${at.statement ? stop : ""}`, f.type, rank,
        { kind: "action", doc: `A function of ${type}.` });
    }
  }

  /** The types an answer can have, from the action that gives it. */
  function answerType() {
    const on = base(at.head);
    if (!on || !on.action) return null;
    const item = on.action === "Each" && /^\s*([A-Z]\w*)\s*(\([^()]*\))?\s*,\s*$/.exec(at.args)?.[1];
    if (item) return ["list" + capital(defs.functions[item]?.type ?? ACTIONS[item]?.type?.(element(on.type)) ?? "int")];
    if (on.action === "Each") return [...PLAIN, ...types].map(t => "list" + capital(t));
    const how = ACTIONS[on.action];
    if (on.action === "FromJson") return [...Object.keys(defs.models).filter(m => m !== "row"), ...[...PLAIN, ...types].flatMap(t => ["list" + capital(t), "map" + capital(t)])];
    if (how?.use === "line") return how.in.at(-1).startsWith("int") ? [on.action === "Int" ? "int?" : "int"] : ["double?"];
    const yours = defs.functions[on.action];
    return [yours ? yours.type + (yours.maybe ? "?" : "") : how?.type?.(on.type)].filter(Boolean);
  }

  /** Offer a name that does not exist yet, once for each type it could have. */
  function offerNew(all, allowed = null) {
    if (!/^[A-Z]\w*$/.test(at.word)) return;
    const seen = [...code.matchAll(/(?<![\w?.])[a-z][A-Za-z]*\??[A-Z]\w*/g)]
      .filter(m => m.index !== at.start).map(m => split(m[0], types)).filter(v => v?.rest === at.word);
    const plain = [...PLAIN, ...types], lists = plain.map(t => "list" + capital(t));
    const many = /[^s]s$/.test(at.word);
    const elsewhere = new Set(seen.map(v => v.name)); // a name from another function would look as if it exists here
    const order = [...(all ? seen : []).map(v => v.type + (v.empty ? "?" : "")), ...(many ? [...lists, ...plain] : [...plain, ...lists]), ...plain.map(t => t + "?"), ...plain.map(t => "map" + capital(t))];
    [...new Set(order)].forEach((type, i) => {
      const name = type + at.word;
      if (allowed && !allowed.includes(type)) return;
      if (!all && (known.some(v => v.rest === at.word) || elsewhere.has(name))) return;
      offer(name, name, `new ${say({ type: type.replace("?", ""), empty: type.endsWith("?") })}`, 700 + i, { kind: "new" });
    });
  }

  function offerWords() {
    const add = (word, insert, detail, when = true) =>
      when && typed && fits(word) && offer(word, insert, detail, 50, { kind: "word" });
    const top = at.open < 0, afterBlock = at.lead.trimEnd().endsWith("}");
    add("printLine", "printLine $0" + stop, "print and end the line", !own);
    add("print", "print $0" + stop, "print and stay on the line", !own);
    add("if", "if(${1:test}) {\n\t$0\n}", "do something when a test is true");
    add("elseIf", "elseIf(${1:test}) {\n\t$0\n}", "", afterBlock);
    add("else", "else {\n\t$0\n}", "", afterBlock);
    add("loop", "loop(${1:1}, ${2:10}) {\n\t$0\n}", "count from one number to another");
    add("return", "return $0" + stop, "give the answer and leave", !!own);
    add("fail", 'fail "$0"' + stop, "stop this function and say why", !!own);
    add("private", "private function ${1:name}(${2:intValue}, ${3:intResult}) {\n\t$0\n}", "a function only this file can use", top);
    add("function", "function ${1:name}(${2:intValue}, ${3:intResult}) {\n\t$0\n}", "", top);
    add("model", "model ${1:name} {\n\t$0\n}", "a group of values", top);
    add("enum", "enum ${1:name} { ${2:First}, ${3:Second} }", "a fixed set of choices", top);
  }
}

/** Names becomes Name, Boxes stays readable, and Data becomes DataItem. */
function singular(rest = "Item") {
  if (/ies$/.test(rest)) return rest.slice(0, -3) + "y";
  if (/(x|ch|sh|ss)es$/.test(rest)) return rest.slice(0, -2);
  return /[^s]s$/.test(rest) ? rest.slice(0, -1) : rest + "Item";
}

/** A type in plain words: listString is "list of string". */
function say({ type, empty }) {
  return (isList(type) ? `list of ${element(type)}` : isMap(type) ? `map of ${element(type)}` : type) + (empty ? ", may be empty" : "");
}

module.exports = { suggest, isModel, definitions, variables, mask, insideText, closing, bodyEnd, split, say, ACTIONS };
