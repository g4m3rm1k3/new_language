"use strict";
// Underlines. The language's own checker reads the text being edited, and its first
// problem is underlined. Nothing here needs VS Code, so test.js can check it.
const { spawn } = require("child_process");
const path = require("path");

/** Ask the checker about a program: gives its problem, or null. `stop` ends an old check. */
function check(python, tools, file, source) {
  let child;
  const done = new Promise(resolve => {
    child = spawn(python, ["-B", path.join(tools, "compiler.py"), "--check", file, "--json", "--stdin"],
      { cwd: path.dirname(file), env: { ...process.env, PYTHONUTF8: "1" }, windowsHide: true, timeout: 10000 });
    let out = "";
    child.stdout.setEncoding("utf8");
    child.stdout.on("data", text => { out += text; });
    child.stdin.on("error", () => {}); // it may stop before reading everything
    child.on("error", () => resolve(undefined));
    child.on("close", () => {
      try { resolve(JSON.parse(out).diagnostics[0] ?? null); } catch { resolve(undefined); } // it could not say
    });
    child.stdin.end(source);
  });
  return { done, stop: () => child.kill() };
}

/** Where to underline: { line, from, to, message, unfinished }, with everything counted from 0. */
function place(problem, source, file) {
  const lines = source.split(/\r?\n/);
  let message = problem.message.replace(/^line \d+: (?:NL\d+ )?/, "");
  const elsewhere = path.resolve(problem.file) !== path.resolve(file);
  if (elsewhere) { // the problem is in an imported file, so underline the import
    const name = path.basename(problem.file, ".nl");
    const at = lines.findIndex(text => new RegExp(`^\\s*(using|from)\\s+${name}\\b`).test(text));
    message = `${path.basename(problem.file)}, line ${problem.line}: ${message}`;
    return { ...whole(lines, Math.max(at, 0)), message, unfinished: false };
  }
  const line = Math.min(Math.max((problem.line ?? 1) - 1, 0), lines.length - 1);
  const unfinished = /is set but never used/.test(message);
  if (message.startsWith("end this line with ;")) {
    const end = lines[line].replace(/\s*(\/\/.*)?$/, "").length;
    return { line, from: Math.max(end - 1, 0), to: Math.max(end, 1), message, unfinished };
  }
  if (problem.column != null) { // Python counts letters, VS Code counts an emoji as two
    const letters = Array.from(lines[line]);
    const from = letters.slice(0, problem.column - 1).join("").length;
    const length = letters.slice(problem.column - 1, problem.column - 1 + problem.length).join("").length;
    if (length) return { line, from, to: from + length, message, unfinished };
  }
  // Without a place, the first name the message mentions that is on the line.
  for (const [name] of message.matchAll(/[a-z]\w*\??[A-Z]\w*(?:\.\w+)*/g)) {
    const from = lines[line].search(new RegExp(`(?<![\\w?])${name.replace(/[?.]/g, "\\$&")}`));
    if (from >= 0) return { line, from, to: from + name.length, message, unfinished };
  }
  return { ...whole(lines, line), message, unfinished };
}

/** A line without the spaces around it. */
function whole(lines, line) {
  const text = lines[line], from = text.length - text.trimStart().length;
  return { line, from, to: Math.max(text.trimEnd().length, from + 1) };
}

module.exports = { check, place };
