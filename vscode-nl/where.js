"use strict";
// Hover and Ctrl+click: what the name under the cursor is, and where it was made.
// Nothing here needs VS Code, so test.js can check it.
const { ACTIONS, isModel, mask, insideText, closing, bodyEnd, split, say, definitions, variables } = require("./completion");
const capital = name => name[0].toUpperCase() + name.slice(1);

/** The // lines right above an offset. */
function comment(source, at) {
  const lines = source.slice(0, at).split("\n").slice(0, -1), found = [];
  while (/^\s*\/\//.test(lines.at(-1) ?? "")) found.unshift(lines.pop().trim().replace(/^\/\/\s?/, ""));
  return found.join(" ");
}

/** The functions and types a file makes or imports, by the name it uses for them. */
function made(file, read, loading = []) {
  const source = read(file + ".nl"), code = mask(source);
  const found = { functions: {}, methods: {}, types: {} };
  const load = name => (loading.includes(name) ? null : made(name, read, [...loading, name]));
  for (const m of code.matchAll(/^[ \t]*using\s+(\w+)\s*;/gm)) {
    const other = load(m[1]);
    if (other) for (const kind of Object.keys(found)) Object.assign(found[kind], other[kind]);
  }
  for (const m of code.matchAll(/\bfrom\s+(\w+)\s+using\s+(\w+)(?:\s+as\s+(\w+))?\s*;/g)) {
    const other = load(m[1]), as = m[3] || m[2];
    if (other?.functions[capital(m[2])]) found.functions[capital(as)] = other.functions[capital(m[2])];
    if (other?.types[m[2]]) { found.types[as] = other.types[m[2]]; found.methods[as] = other.methods[m[2]]; }
  }
  const note = (at, length, show) => ({ file: file + ".nl", at, length, show, doc: comment(source, source.lastIndexOf("\n", at) + 1) });
  const types = [...code.matchAll(/\b(enum|model|interface|database)\s+([a-z]+)\b[^{;]*\{/g)].map(m => {
    const open = m.index + m[0].length - 1, end = bodyEnd(code, open), name = m[2];
    const lines = source.slice(m.index, end + 1).split("\n");
    const show = lines.length > 12 ? [...lines.slice(0, 12), "    ..."].join("\n") : lines.join("\n");
    found.types[name] = note(m.index + m[0].indexOf(name, m[1].length), name.length, show);
    found.methods[name] = {};
    return { name, open, end };
  });
  for (const m of code.matchAll(/\bfunction\s+(\w+)\s*\(/g)) {
    const show = source.slice(m.index, closing(code, m.index + m[0].length - 1) + 1).replace(/\s+/g, " ");
    const it = note(m.index + m[0].indexOf(m[1], 8), m[1].length, show);
    const owner = types.find(t => t.open < m.index && m.index < t.end);
    if (owner) found.methods[owner.name][m[1]] = it;
    else found.functions[capital(m[1])] = it;
  }
  return found;
}

/** The function of a Python file beside the program, for a name such as shop.with_tax. */
function python(code, word, read) {
  const [base, name] = [word.slice(0, word.lastIndexOf(".")), word.slice(word.lastIndexOf(".") + 1)];
  for (const m of code.matchAll(/^[ \t]*using\s+([\w.]+)(?:\s+as\s+(\w+))?\s*;/gm)) {
    if ((m[2] || m[1]) !== base) continue;
    const file = m[1].replace(/\./g, "/") + ".py", text = read(file);
    const def = new RegExp(`^(?:async )?(?:def|class) ${name}\\b[^\\n]*`, "m").exec(text);
    if (def) return [{ file, at: def.index + def[0].indexOf(name, 4), length: name.length, show: def[0].trim().replace(/:$/, ""), language: "python", doc: "" }];
  }
  return [];
}

/**
 * What the name at `offset` is: { from, to, places }. A place has what to show, and where it was
 * made as { file, at, length }; something built in has no file. `file` is this file without .nl.
 */
function find(source, offset, file, readOther) {
  if (insideText(source, offset)) return null;
  const read = name => (name === file + ".nl" ? source : readOther(name));
  const code = mask(source);
  const word = [...code.matchAll(/(?<![\w?.])(?:\w+::)?[A-Za-z][\w?]*(?:\.[\w?]+)*|\.[a-z]\w*/g)]
    .find(m => m.index <= offset && offset <= m.index + m[0].length && offset - m.index <= m[0].length);
  if (!word) return null;
  const all = made(file, read), types = Object.keys(all.types);
  const defs = definitions(source, name => read(name + ".nl"));
  const names = [...Object.keys(all.functions), ...Object.keys(ACTIONS)].sort((a, b) => b.length - a.length);
  const vars = variables(code, word.index + word[0].length + 1, types, names);

  // The part between dots that the cursor is on, and what stands before it.
  let from = word.index + (/^\w+::/.exec(word[0])?.[0].length ?? 0);
  const steps = code.slice(from, word.index + word[0].length).split(".");
  let i = 0;
  while (i < steps.length - 1 && offset > from + steps[i].length) from += steps[i++].length + 1;
  const part = steps[i], to = from + part.length;
  const answer = (a, b, ...places) => (places[0] ? { from: a, to: b, places } : null);

  const before = code.slice(0, from).trimEnd();
  if (/\b(enum|model|interface|as|implements)$/.test(before) && all.types[part]) return answer(from, to, all.types[part]);
  if (/\bfunction$/.test(before)) {
    const here = [...Object.values(all.functions), ...Object.values(all.methods).flatMap(Object.values)].find(f => f.file === file + ".nl" && f.at === from);
    return answer(from, to, here);
  }
  if (!i && all.types[part]) return answer(from, to, all.types[part]); // kind in kind.Same

  // The type of what stands before the dot, when it is known.
  let type = null;
  if (i && steps[0]) {
    type = steps[0] === "self" || steps[0] === "this" ? vars.find(v => v.name === steps[0])?.type : all.types[steps[0]] ? steps[0] : split(steps[0], types)?.type;
    for (const step of steps.slice(1, i)) type = split(step, types)?.type;
  }
  if (i && defs.enums[type]?.includes(part)) return answer(from, to, all.types[type]);
  if (i && /^\s*\(/.test(code.slice(to))) {
    const own = type ? [all.methods[type]?.[part]] : Object.values(all.methods).map(m => m[part]);
    if (own.some(Boolean)) return answer(from, to, ...own.filter(Boolean));
  }
  if (i) {
    const [other] = python(code, code.slice(word.index, to), read);
    if (other) return answer(from, to, other);
  }

  // A name: a type, a variable and maybe an action. After a call, | or in Each(...) an action stands alone.
  const variable = split(part, types), isThis = /^this/i.test(part);
  const rest = variable?.rest ?? (isThis ? part.slice(4) : part);
  const alone = !variable && !isThis;
  if (alone && !/^[A-Z]/.test(part)) return null;
  const action = names.find(n => rest.endsWith(n) && (alone ? rest === n : isThis || rest.length > n.length)
    && (all.functions[n] || !variable || ACTIONS[n].on(variable.type, variable.empty) || ACTIONS[n].models && isModel(all, variable.type)));
  const start = action ? to - action.length : to;
  if (action && (offset >= start)) {
    if (all.functions[action]) return answer(start, to, all.functions[action]);
    return answer(start, to, { show: ACTIONS[action].example, doc: `Built in. ${ACTIONS[action].doc}` });
  }
  if (!variable) return null;
  const kind = isListOf(variable.type), name = action ? part.slice(0, -action.length) : part;
  if (all.types[kind] && offset < from + part.indexOf(variable.rest)) return answer(from, start, all.types[kind]);
  const field = i || /\b(model|interface)\s+[a-z]+[^{}]*\{[^{}]*$/.test(code.slice(0, from)) && !/\([^)]*$/.test(before);
  if (field) {
    const at = type && all.types[type] ? all.types[type] : null;
    return answer(from, start, { show: name, doc: `A field: ${say(variable)}.`, ...(at && { file: at.file, at: at.at, length: at.length }) });
  }
  const at = vars.find(v => v.name === (variable.global ? small(name.slice(6)) : name))?.at ?? from;
  const line = source.slice(source.lastIndexOf("\n", at) + 1).split(/\r?\n/, 1)[0].trim();
  return answer(from, start, { file: file + ".nl", at, length: name.length, show: line, doc: `${capital(say(variable))}. Made here:` });
}
const small = name => name[0].toLowerCase() + name.slice(1);
const isListOf = type => (/^(list|map)[A-Z]/.test(type) ? small(type.replace(/^(list|map)/, "")) : type);

/** The line number of an offset, from 1. */
const lineOf = (source, at) => source.slice(0, at).split("\n").length;

module.exports = { find, lineOf };
