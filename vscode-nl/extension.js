"use strict";
// The grammar colours everything that can be recognized by shape. This adds the
// one thing it cannot: actions that are user functions, such as Estimate in
// intPartsEstimate(...), which are only known from their definitions.
const fs = require("fs");
const path = require("path");

// Blank out comments and strings, keeping every offset.
const mask = text =>
  text.replace(/\/\/[^\n]*|\/\*[^]*?(?:\*\/|$)|"[^"\n]*"/g, found => found.replace(/[^\n]/g, " "));
const capital = name => name[0].toUpperCase() + name.slice(1);

/** Action names of the free functions a file defines or imports. */
function functionNames(source, folder, loading = [], read = readModule) {
  const text = mask(source);
  const names = new Set();
  const load = name =>
    loading.includes(name)
      ? new Set()
      : functionNames(read(folder, name), folder, [...loading, name], read);

  for (const m of text.matchAll(/^[ \t]*using\s+(\w+)\s*;/gm))
    for (const name of load(m[1])) names.add(name);
  for (const m of text.matchAll(/\bfrom\s+(\w+)\s+using\s+(\w+)(?:\s+as\s+(\w+))?\s*;/g))
    if (load(m[1]).has(capital(m[2]))) names.add(capital(m[3] || m[2]));

  let depth = 0; // methods sit inside a model and are called with a dot
  for (const m of text.matchAll(/[{}]|\bfunction\s+(\w+)/g)) {
    if (m[0] === "{") depth++;
    else if (m[0] === "}") depth--;
    else if (depth === 0) names.add(capital(m[1]));
  }
  return names;
}

function readModule(folder, name) {
  try {
    return fs.readFileSync(path.join(folder, name + ".nl"), "utf8");
  } catch {
    return ""; // a library, or a file that does not exist yet
  }
}

/** The folder holding namelang.py: the nearest one above the file, or an open folder. */
function toolFolder(file, folders = []) {
  const candidates = [];
  for (let at = path.dirname(file); ; at = path.dirname(at)) {
    candidates.push(at);
    if (path.dirname(at) === at) break;
  }
  return [...candidates, ...folders].find(at => fs.existsSync(path.join(at, "namelang.py")));
}

/** The Python arguments that run a file, or only its examples. */
function runArguments(source, file, tools, examples) {
  if (examples) return [path.join(tools, "compiler.py"), "--examples", file];
  const isWindow = /^\s*using\s+winui\s*;/m.test(mask(source));
  return isWindow ? [path.join(tools, "nl.py"), "run", file] : [path.join(tools, "namelang.py"), file];
}

let running; // only one NL program runs at a time

async function run(vscode, examples) {
  const document = vscode.window.activeTextEditor?.document;
  if (document?.languageId !== "nl") return vscode.window.showErrorMessage("Open an .nl file first.");
  if (document.isUntitled) return vscode.window.showErrorMessage("Save the file first.");
  await document.save();
  const file = document.uri.fsPath;
  const folders = (vscode.workspace.workspaceFolders ?? []).map(f => f.uri.fsPath);
  const tools = toolFolder(file, folders);
  if (!tools) return vscode.window.showErrorMessage("Could not find namelang.py in this folder or above it.");

  const python = vscode.workspace.getConfiguration("nl").get("python") || "python";
  const process = new vscode.ProcessExecution(python, runArguments(document.getText(), file, tools, examples),
    { cwd: path.dirname(file), env: { PYTHONUTF8: "1", PYTHONDONTWRITEBYTECODE: "1" } });
  const task = new vscode.Task({ type: "nl" }, vscode.TaskScope.Workspace,
    examples ? "examples" : "run", "NL", process, []);
  task.presentationOptions = { clear: true, focus: true, echo: false, showReuseMessage: false,
    panel: vscode.TaskPanelKind.Dedicated };
  if (running) {
    const ended = new Promise(done => {
      const old = running;
      const listener = vscode.tasks.onDidEndTask(e => {
        if (e.execution === old) { listener.dispose(); done(); }
      });
      setTimeout(() => { listener.dispose(); done(); }, 2000);
    });
    running.terminate();
    await ended;
  }
  running = await vscode.tasks.executeTask(task);
}

/** Where user functions are used as actions: [{ start, length }]. */
function userActions(source, names) {
  const found = [];
  const ordered = [...names].sort((a, b) => b.length - a.length);
  const word = /(?<![\w?])((?:if|elseIf)(?=[A-Z])|global(?=[A-Z]))?([Ll]ist[A-Z][a-z]*(?=[A-Z])|this|This|[A-Za-z][a-z]*)(\??)([A-Z]\w*)/g;
  for (const m of mask(source).matchAll(word)) {
    const [all, , type, , rest] = m;
    const isThis = type.toLowerCase() === "this";
    const action = ordered.find(n => rest.endsWith(n) && (isThis || rest.length > n.length));
    if (action && !source.startsWith("::", m.index + all.length))
      found.push({ start: m.index + all.length - action.length, length: action.length });
  }
  return found;
}

function activate(context) {
  const vscode = require("vscode");
  const legend = new vscode.SemanticTokensLegend(["nlAction"]);
  const provider = {
    provideDocumentSemanticTokens(document) {
      const source = document.getText();
      const names = functionNames(source, path.dirname(document.uri.fsPath));
      const builder = new vscode.SemanticTokensBuilder(legend);
      for (const { start, length } of userActions(source, names)) {
        const at = document.positionAt(start);
        builder.push(at.line, at.character, length, 0, 0);
      }
      return builder.build();
    }
  };
  context.subscriptions.push(
    vscode.commands.registerCommand("nl.run", () => run(vscode, false)),
    vscode.commands.registerCommand("nl.examples", () => run(vscode, true)),
    vscode.tasks.onDidEndTask(e => { if (e.execution === running) running = undefined; }),
    vscode.languages.registerDocumentSemanticTokensProvider({ language: "nl" }, provider, legend));
}

module.exports = { activate, functionNames, userActions, toolFolder, runArguments };
