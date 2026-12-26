"use strict";
// The grammar colours everything that can be recognized by shape. This adds the
// one thing it cannot: actions that are user functions, such as Estimate in
// intPartsEstimate(...), which are only known from their definitions.
const fs = require("fs");
const path = require("path");
const { suggest, definitions } = require("./completion");
const problems = require("./problems");
const where = require("./where");

// Blank out comments and strings, keeping every offset.
const mask = text =>
  text.replace(/\/\/[^\n]*|\/\*[^]*?(?:\*\/|$)|"[^"\n]*"|'[^'\n]*'/g, found => found.replace(/[^\n]/g, " "));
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

const readModule = (folder, name) => readFile(path.join(folder, name + ".nl"));

function readFile(file) {
  try {
    return fs.readFileSync(file, "utf8");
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

/** The functions of every model a file defines or imports. */
function methodNames(source, folder) {
  return new Set(Object.values(definitions(source, name => readModule(folder, name)).models)
    .flatMap(model => Object.keys(model.methods)));
}

/** Where user functions are used as actions: [{ start, length }]. */
function userActions(source, names, methods = new Set()) {
  const found = [];
  for (const m of mask(source).matchAll(/(?<=\.)([a-z]\w*)(?=\s*\()/g))
    if (methods.has(m[1])) found.push({ start: m.index, length: m[1].length });
  const ordered = [...names].sort((a, b) => b.length - a.length);
  const word = /(?<![\w?])((?:if|elseIf)(?=[A-Z])|global(?=[A-Z]))?([Ll]ist[A-Z][a-z]*(?=[A-Z])|[Mm]ap[A-Z][a-z]*(?=[A-Z])|this|This|[A-Za-z][a-z]*)(\??)([A-Z]\w*)/g;
  for (const m of mask(source).matchAll(word)) {
    const [all, , type, , rest] = m;
    const isThis = type.toLowerCase() === "this";
    const action = ordered.find(n => rest.endsWith(n) && (isThis || rest.length > n.length));
    if (action && !source.startsWith("::", m.index + all.length))
      found.push({ start: m.index + all.length - action.length, length: action.length });
  }
  return found;
}

/** Turn the offers of completion.js into VS Code's own. */
function completions(vscode) {
  const kinds = { action: "Method", variable: "Variable", choice: "EnumMember", word: "Keyword", new: "Field" };
  return {
    provideCompletionItems(document, position, _token, { triggerCharacter }) {
      const source = document.getText(), folder = path.dirname(document.uri.fsPath);
      const offset = document.offsetAt(position);
      const read = name => vscode.workspace.textDocuments.find(d => d.uri.fsPath === path.join(folder, name + ".nl"))?.getText()
        ?? readModule(folder, name);
      const { start, items } = suggest(source, offset, read, triggerCharacter);
      const range = new vscode.Range(document.positionAt(start), position);
      const typed = source.slice(start, offset);
      const ordered = [...items].sort((a, b) => a.rank - b.rank).map((offer, i) => {
        const item = new vscode.CompletionItem(
          offer.kind === "new" ? { label: offer.label, description: "new" } : offer.label, vscode.CompletionItemKind[kinds[offer.kind]]);
        item.insertText = new vscode.SnippetString(offer.insert);
        item.detail = offer.detail;
        item.range = range;
        item.filterText = typed || offer.label; // already matched, on any part of the name
        item.sortText = String(i).padStart(4, "0");
        if (offer.doc) {
          item.documentation = new vscode.MarkdownString(offer.doc);
          if (offer.example) item.documentation.appendCodeblock(offer.example, "nl");
        }
        if (offer.again) item.command = { command: "editor.action.triggerSuggest", title: "Show what fits" };
        return item;
      });
      return new vscode.CompletionList(ordered, true); // ask again after every letter
    }
  };
}

/** What the name under the mouse is, and a jump to where it was made. */
function lookups(vscode) {
  const look = (document, position) => {
    const file = document.uri.fsPath, folder = path.dirname(file);
    const read = name => vscode.workspace.textDocuments.find(d => d.uri.fsPath === path.join(folder, name))?.getText()
      ?? readFile(path.join(folder, name));
    const found = where.find(document.getText(), document.offsetAt(position), path.basename(file, ".nl"), read);
    const range = found && new vscode.Range(document.positionAt(found.from), document.positionAt(found.to));
    const text = place => (place.file === path.basename(file) ? document.getText() : read(place.file));
    return found && { ...found, range, folder, text };
  };
  return {
    provideHover(document, position) {
      const found = look(document, position);
      if (!found) return null;
      const texts = found.places.map(place => {
        const text = new vscode.MarkdownString();
        if (place.doc) text.appendText(place.doc);
        text.appendCodeblock(place.show, place.language ?? "nl");
        if (place.file) text.appendText(`${place.file}, line ${where.lineOf(found.text(place), place.at)}`);
        return text;
      });
      return new vscode.Hover(texts, found.range);
    },
    provideDefinition(document, position) {
      const found = look(document, position);
      return (found?.places ?? []).filter(place => place.file).map(place => {
        const text = found.text(place), line = where.lineOf(text, place.at) - 1;
        const column = place.at - (text.lastIndexOf("\n", place.at - 1) + 1);
        const target = new vscode.Range(line, column, line, column + place.length);
        return { originSelectionRange: found.range, targetUri: vscode.Uri.file(path.join(found.folder, place.file)),
          targetRange: target, targetSelectionRange: target };
      });
    }
  };
}

/** Underline the first problem of each open NL file, a moment after typing stops. */
function underlines(vscode, context) {
  const shown = vscode.languages.createDiagnosticCollection("nl");
  const waiting = new Map(), checking = new Map(); // by file
  const forget = document => {
    const key = document.uri.toString();
    clearTimeout(waiting.get(key));
    checking.get(key)?.stop();
    waiting.delete(key);
    checking.delete(key);
  };
  const check = async document => {
    const key = document.uri.toString(), file = document.uri.fsPath, version = document.version;
    const tools = toolFolder(file, (vscode.workspace.workspaceFolders ?? []).map(f => f.uri.fsPath));
    if (!tools) return;
    const python = vscode.workspace.getConfiguration("nl").get("python") || "python";
    const source = document.getText();
    const running = problems.check(python, tools, file, source);
    checking.set(key, running);
    const problem = await running.done;
    if (checking.get(key) !== running) return; // a newer check has started
    checking.delete(key);
    if (document.isClosed || document.version !== version || problem === undefined) return;
    if (!problem) return shown.delete(document.uri);
    const { line, from, to, message, unfinished } = problems.place(problem, source, file);
    const found = new vscode.Diagnostic(new vscode.Range(line, from, line, to), message,
      unfinished ? vscode.DiagnosticSeverity.Warning : vscode.DiagnosticSeverity.Error);
    found.source = "NL";
    found.code = problem.code;
    shown.set(document.uri, [found]);
  };
  const soon = (document, wait) => {
    // The checker is a program in the folder, so it only runs in a trusted one.
    if (document.languageId !== "nl" || document.uri.scheme !== "file" || !vscode.workspace.isTrusted) return;
    forget(document);
    waiting.set(document.uri.toString(), setTimeout(() => check(document), wait));
  };
  const all = () => vscode.workspace.textDocuments.forEach(document => soon(document, 0));
  context.subscriptions.push(shown,
    vscode.workspace.onDidOpenTextDocument(document => soon(document, 0)),
    vscode.workspace.onDidChangeTextDocument(e => { if (e.contentChanges.length) soon(e.document, 300); }),
    vscode.workspace.onDidSaveTextDocument(document => { if (document.languageId === "nl") all(); }), // others may import it
    vscode.workspace.onDidCloseTextDocument(document => { forget(document); shown.delete(document.uri); }),
    vscode.workspace.onDidGrantWorkspaceTrust(all));
  all();
}

function activate(context) {
  const vscode = require("vscode");
  const legend = new vscode.SemanticTokensLegend(["nlAction"]);
  const provider = {
    provideDocumentSemanticTokens(document) {
      const source = document.getText();
      const folder = path.dirname(document.uri.fsPath);
      const actions = userActions(source, functionNames(source, folder), methodNames(source, folder))
        .sort((a, b) => a.start - b.start); // VS Code needs them in order
      const builder = new vscode.SemanticTokensBuilder(legend);
      for (const { start, length } of actions) {
        const at = document.positionAt(start);
        builder.push(at.line, at.character, length, 0, 0);
      }
      return builder.build();
    }
  };
  underlines(vscode, context);
  const names = lookups(vscode);
  context.subscriptions.push(
    vscode.commands.registerCommand("nl.run", () => run(vscode, false)),
    vscode.commands.registerCommand("nl.examples", () => run(vscode, true)),
    vscode.tasks.onDidEndTask(e => { if (e.execution === running) running = undefined; }),
    vscode.languages.registerCompletionItemProvider({ language: "nl" }, completions(vscode), ".", "(", "|"),
    vscode.languages.registerHoverProvider({ language: "nl" }, names),
    vscode.languages.registerDefinitionProvider({ language: "nl" }, names),
    vscode.languages.registerDocumentSemanticTokensProvider({ language: "nl" }, provider, legend));
}

module.exports = { activate, completions, lookups, underlines, functionNames, methodNames, userActions, toolFolder, runArguments };
