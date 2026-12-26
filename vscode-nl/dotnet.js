"use strict";
// Autocomplete for .NET: File. offers ReadAllText, and netFile. offers Name.
// The names are the ones the checker saved in ~/.namelang/names (see core/dotnet.py).
const fs = require("fs");
const os = require("os");
const path = require("path");

const kept = new Map();
/** Everything in a namespace, or null when it is unknown or the checker has not saved the names yet. */
function names(space, folder = path.join(os.homedir(), ".namelang", "names")) {
  const file = path.join(folder, space + ".json");
  if (!kept.has(file)) {
    try { kept.set(file, JSON.parse(fs.readFileSync(file, "utf8"))); } catch { return null; }
  }
  return kept.get(file);
}

const FULL = { string: "System.String", int: "System.Int32", double: "System.Double", bool: "System.Boolean" };
/** What .NET says about a type such as System.IO.FileInfo. */
function described(code) {
  code = FULL[code] ?? code;
  for (let space = code; space.includes(".");) {
    space = space.slice(0, space.lastIndexOf("."));
    const found = names(space);
    if (found) return found[code.slice(space.length + 1)];
  }
  return undefined;
}

const SAMPLES = { string: '"text"', int: "1", long: "1", double: "1.0", bool: "true", char: '"x"' };
const short = code => code.replace(/\b[A-Z]\w*\.(?=\w)/g, "");
/** The brackets to write: the shortest form whose values are easy to fill in. */
function brackets(forms) {
  const wanted = f => (f.in ?? f).filter(p => !p[2] && !p[3]);
  const easy = forms.map(wanted).filter(f => f.every(p => SAMPLES[p[0]])).sort((a, b) => a.length - b.length);
  const form = easy.find(f => f.some(p => p[0] === "string")) ?? easy[0];
  return form ? `(${form.map((p, i) => `\${${i + 1}:${SAMPLES[p[0]]}}`).join(", ")})` : "($0)";
}
const inputs = form => `(${(form.in ?? form).map(p => `${short(p[0])} ${p[1]}`).join(", ")})`;

/** What a file brings in: { spaces, picked, objects }, before `offset`. */
function using(code, offset) {
  const spaces = [...code.matchAll(/^[ \t]*using\s+([A-Z][\w.]*)\s*;/gm)].map(m => m[1]);
  const picked = {};
  for (const m of code.matchAll(/\bfrom\s+([A-Z][\w.]*)\s+using\s+([A-Z]\w*)(?:\s+as\s+([A-Z]\w*))?\s*;/g))
    picked[m[3] ?? m[2]] = `${m[1]}.${m[2]}`;
  const found = { spaces, picked, objects: {} };
  // The type of netFile = FileInfo(...); or netParent = netFile.Directory;
  for (const m of code.slice(0, offset).matchAll(/\b(net[A-Z]\w*)\s*=\s*([A-Za-z][\w.]*)/g))
    found.objects[m[1]] ??= typeAt(found, m[2])?.code;
  return found;
}

/** The type a dotted path ends at: { code, onType }. */
function typeAt(found, dotted) {
  const [head, ...rest] = dotted.split(".");
  let code, onType = false;
  if (/^[A-Z]/.test(head)) {
    code = found.picked[head] ?? found.spaces.filter(s => names(s)?.[head]).map(s => `${s}.${head}`)[0];
    onType = rest.length > 0 || null; // a type by itself, or with brackets
  } else code = head.startsWith("net") ? found.objects[head] : /^string[A-Z]/.test(head) ? "string" : undefined;
  for (const name of rest) {
    const member = described(code ?? "")?.members[name];
    if (!member) return null;
    if (member.type) { code = member.type; onType = true; continue; }
    code = member.forms ? member.forms[0]?.out : member.out;
    code = /^System\.Threading\.Tasks\.(?:Value)?Task<(.*)>$/.exec(code ?? "")?.[1] ?? code;
    onType = false;
  }
  return code ? { code, onType } : null;
}

/** The offers after a dot, or for a name that starts with a capital or net. Null when .NET has no part in it. */
function suggest(code, offset, at, stop) {
  const found = using(code, offset);
  if (!found.spaces.length && !Object.keys(found.picked).length) return null;
  const typed = at.word.toLowerCase(), items = [];
  const offer = (label, insert, detail, kind, more) => {
    if (label.toLowerCase().startsWith(typed)) items.push({ label, insert, detail, kind, rank: items.length, ...more });
  };
  const members = (code, onType) => {
    for (const [name, member] of Object.entries(described(code)?.members ?? {})) {
      if (code === "System.Console" && /^(Write|WriteLine|ReadLine)$/.test(name) || member.event) continue;
      if (member.type) { if (onType) offer(name, name + ".", "type", "word", { again: true }); continue; }
      const forms = member.forms?.filter(f => f.static === onType);
      if (forms ? !forms.length : member.static !== onType) continue;
      const waits = /^System\.Threading\.Tasks\.(?:Value)?Task(?:<(.*)>)?$/.exec(forms ? forms[0].out : "");
      const answer = waits ? waits[1] ?? "void" : forms ? forms[0].out : member.out;
      // An answer that may be empty needs an Or, unless it goes into a name with ?
      const empty = !at.statement && (forms ? forms[0].null : member.null) && SAMPLES[answer] && !/\?[A-Z]\w*\s*=\s*$/.test(at.line);
      if (at.statement ? !forms && !member.set : answer === "void") continue;
      offer(name, name + (forms ? brackets(forms) + (at.statement ? stop : "") : at.statement ? " = $0" + stop : "") + (empty ? `Or(\${9:${SAMPLES[answer]}})` : ""),
        answer === "void" ? "" : short(answer), forms ? "action" : "variable",
        { doc: forms ? forms.slice(0, 4).map(f => `\`${name}${inputs(f)}\``).join("  \n") : "" });
    }
  };
  if (at.path) {
    const type = typeAt(found, at.path);
    if (!type) return null;
    members(type.code, type.onType !== false);
    return { start: at.start, items };
  }
  if (at.chain !== null || !/^([A-Z]|net)/.test(at.word)) return null;
  if (/^net/.test(at.word)) for (const name of Object.keys(found.objects)) offer(name, name, short(found.objects[name] ?? ""), "variable");
  else {
    const types = [...Object.keys(found.picked).map(n => [n, found.picked[n]]),
      ...found.spaces.flatMap(s => Object.keys(names(s) ?? {}).filter(n => !n.includes(".")).map(n => [n, `${s}.${n}`]))].sort(([a], [b]) => (a < b ? -1 : 1));
    for (const [name, code] of types) {
      if (!name.toLowerCase().startsWith(typed)) continue;
      const about = described(code);
      if (Object.values(about.members).some(m => m.type || m.static || m.forms?.some(f => f.static))) offer(name, name + ".", code, "word", { again: true });
      else if (about.make.length && !at.statement) offer(name, name + brackets(about.make), code, "action", { doc: about.make.slice(0, 4).map(f => `\`${name}${inputs(f)}\``).join("  \n") });
    }
  }
  return items.length ? { start: at.start, items } : null;
}

module.exports = { suggest, names };
