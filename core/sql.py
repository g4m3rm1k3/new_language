"""Databases: the SQL written in a .nl file. The generated Python gets a copy of the functions that use one."""
import contextlib
import json
import pathlib
import re
import sqlite3
import textwrap
import threading
from collections.abc import Callable
from typing import Any

from core.names import name_pattern, Ref
from core.reading import json_fields, json_value, reader
from core.source import ContractError as Failure, LangError
from core.values import element, EnumDef, Fields, is_group, is_list, KINDS, label, NOTHING

SKIP = r"'(?:[^']|'')*'|\"[^\"]*\"|--[^\n]*|/\*[\s\S]*?\*/"
VALUE = re.compile(SKIP + r"|(?<!:):([A-Za-z_]\w*(?:\?\w+)?(?:\.[A-Za-z_]\w*(?:\?\w+)?)*)")


class SqlFile:
    """What the .sql file of a database will hold."""
    def __init__(self, tables: str) -> None:
        self.tables, self.queries = tables, dict[str, tuple[str, str]]()       # name -> (its first line, its SQL)
        self.names: dict[str, dict[str, str]] = {}      # name -> its columns such as intTotal, and what they are without their type
        self.test = sqlite3.connect(":memory:", isolation_level=None)

    @property
    def text(self) -> str:
        return "\n\n".join([self.tables, *(f"-- function {head}\n{sql}" for head, sql in self.queries.values())]) + "\n"


def tidy(sql: str) -> str:
    """SQL as it goes into the file: without the room in front of it, and with notes the way SQL writes them."""
    sql = re.sub(SKIP + r"|//([^\n]*)|(?<![\w:.?])([a-z]+[A-Za-z]*\?[A-Z]\w*)",
                 lambda m: "--" + m[1] if m[1] is not None else f'"{m[2]}"' if m[2] else m[0], sql)        # AS double?Longest
    return textwrap.dedent(sql.rstrip().strip("\n")).strip()


def unnumbered(name: str) -> str:
    """rowLast instead of row1Last, the way it is written."""
    return re.sub(r"^((?:list)?[Rr]ow)\d+", r"\1", name)


def bare(sql: str) -> str:
    """SQL without its notes."""
    return re.sub(SKIP, lambda m: "" if m[0][0] in "-/" else m[0], tidy(sql)).strip()


def first_line(sql: str, line: int) -> int:
    return line + sql[:len(sql) - len(sql.lstrip())].count("\n")


def check_tables(sql: str, line: int) -> SqlFile:
    """Make the tables in an empty database, twice, as opening a file that has them does."""
    book = SqlFile(tidy(sql))
    for again in (False, True):
        waiting, start = "", line
        for number, row in enumerate(sql.split("\n"), line):
            waiting += row + "\n"
            if not bare(waiting):
                waiting = ""
                continue
            if not waiting.count("\n") > 1:
                start = number
            if sqlite3.complete_statement(tidy(waiting)):
                try:
                    book.test.executescript(tidy(waiting))
                except (sqlite3.Error, sqlite3.Warning) as why:
                    hint = "; write IF NOT EXISTS, because this runs every time the file is opened" if again else ""
                    raise LangError(f"line {start}: {why}{hint}", token=start) from None
                waiting = ""
        if waiting.strip():
            raise LangError(f"line {start}: end this SQL with ;", token=start)
    return book


def check_query(book: SqlFile, name: str, params: list[Ref], sql: str, line: int, models: dict[str, Any], actions: Any) -> tuple[Any, ...]:
    """The one query that is a whole function. Gives the piece of program that runs it."""
    inputs = {p.key: p for p in params[1:-1]}

    def named(word: str, at: int) -> Ref:
        if word.split(".")[0] not in inputs:
            known = ", ".join(":" + key for key in inputs) or "none"
            more = f"; the last name is where the answer goes, so end with null if {name} gives nothing back" if word == params[-1].key else ""
            raise LangError(f"line {at}: :{word} is not an input of {name}; it has {known}{more}", token=at)
        return Ref(word, at, actions, models)

    key = free_name(book, name)
    gives, values = try_query(book, key, f"{key}({', '.join('null' if p.type == NOTHING else p.key for p in params[1:])})", named, None if params[-1].type == NOTHING else params[-1], sql, line, models)
    used = {ref.key for ref in values.values()}
    unused = next((key for key in inputs if key not in used), None)
    if unused:
        raise LangError(f"line {first_line(sql, line)}: {name} does not use {unused}; write it in the SQL as :{unused}", token=first_line(sql, line))
    return ("sql", key, gives, list(values), [("ref", ref) for ref in values.values()], first_line(sql, line))


def free_name(book: SqlFile, name: str) -> str:
    """What this SQL is called in the .sql file: the second in one function is name_2."""
    key, count = name, 1
    while key in book.queries:
        count += 1
        key = f"{name}_{count}"
    return key


def inline_query(book: SqlFile, name: str, named: Callable[[str, int], Ref], result: Ref | None, sql: str, at: int, line: int,
                 models: dict[str, Any], me: Ref) -> tuple[Any, ...]:
    """A query between the statements of a function. Gives the value that runs it."""
    key = free_name(book, name)
    gives, values = try_query(book, key, "", named, result, sql, at, models)
    return ("rows", key, gives, list(values), [("ref", ref) for ref in values.values()], line, result.type if result else "int", me, bool(result and result.nullable))


def try_query(book: SqlFile, name: str, head: str, named: Callable[[str, int], Ref], result: Ref | None, sql: str, line: int,
              models: dict[str, Any]) -> tuple[bool, dict[str, Ref]]:
    """Try a query on the empty tables. Gives whether it has rows, and the values it takes."""
    line = first_line(sql, line)
    values: dict[str, Ref] = {}

    def wrong(why: object) -> LangError:
        return LangError(f"line {line}: {why}", token=line)

    def value(m: re.Match[str]) -> str:
        if m[1] is None:
            return m[0]
        at = line + sql[:m.start()].count("\n") - sql[:len(sql) - len(sql.lstrip())].count("\n")
        ref = named(m[1], at)
        if ref.action or isinstance(ref.fields, Fields) or is_group(ref.type) and element(ref.type) not in KINDS:
            raise LangError(f"line {at}: SQL can hold numbers, text, true, false and a list or map of those, "
                            f"so say which field, as in :{m[1]}.stringName", token=at)
        short = unnumbered(ref.path).replace("?", "_").replace(".", "_")
        values[short] = ref
        return ":" + short

    ready = tidy(VALUE.sub(value, sql))
    if not bare(ready):
        raise wrong(f"{name} has no SQL")
    book.queries[name] = (head or f"{name}({', '.join(unnumbered(ref.path) for ref in values.values())})", ready)
    samples = {short: "[]" if is_list(ref.type) else "{}" if is_group(ref.type) else {"int": 1, "double": 1.0, "bool": 0}.get(ref.type, "")
               for short, ref in values.items()}
    try:
        book.test.execute("EXPLAIN " + ready, samples).fetchall()
    except (sqlite3.Error, sqlite3.Warning) as why:
        raise wrong(why) from None
    columns: list[str] | None = None
    book.test.execute("BEGIN")
    try:
        columns = [c[0] for c in book.test.execute(ready, samples).description or []]
    except (sqlite3.Error, sqlite3.Warning):
        pass                    # the tables refuse the made-up values, which says nothing about the query
    book.test.execute("ROLLBACK")
    pattern = name_pattern(kind for kind, d in models.items() if isinstance(d, EnumDef))
    typed = {c: m for c in columns or [] if (m := pattern.match(c)) and not m[1] and m[2][0].islower()}
    if typed:
        book.names[name] = {c: m[4] for c, m in typed.items()}
        columns = [book.names[name].get(c, c) for c in columns or []]
    gives = bool(columns) if columns is not None else re.search(r"(?i)\breturning\b", re.sub(SKIP, "", ready)) is not None
    if result is None:
        if gives:
            raise wrong(f"{name} gives rows, so end it with where they go instead of null" if head else
                        "this SQL gives rows, so say where they go, as in self.sql(listRowAll) { ... }")
        return gives, values
    kind = element(result.type) if is_list(result.type) else result.type
    definition = models.get(kind)
    if result.nullable and is_group(result.type):
        raise wrong(f"a list is never empty like that; write {result.key.replace('?', '')}")
    if not gives:
        if result.type != "int":
            raise wrong(f"{name} gives no rows, only how many it changed, so end it with an int instead of {result.key}")
    elif is_group(kind):
        raise wrong(f"{name} gives rows, so end it with a model, one value, or a list of those")
    elif isinstance(definition, Fields):
        inner = next((key for key, k in definition.types.items() if isinstance(models.get(element(k) if is_group(k) else k), Fields)), None)
        if inner:
            raise wrong(f"a row cannot fill {inner} of {kind}, because it is a model itself")
        try:
            json_fields(tuple((c, None) for c in columns or []), "", kind, [label(key) for key in definition],
                        [label(key) for key, (_, optional) in definition.items() if not optional] if columns else [])
        except Failure as why:
            missing = re.search(r'"(\w+)" is missing', str(why))
            raise wrong(f"{name} has no {missing[1].lower()} column, and every {kind} needs one" if missing else why) from None
        for m in typed.values():
            key = next((k for k in definition if label(k).lower() == m[4].lower()), None)
            if key and (definition.types[key] != m[2] or m[3] and "?" not in key):
                raise wrong(f"{m[0]} cannot go into {key} of {kind}")
    elif columns and len(columns) != 1:
        raise wrong(f"{result.key} holds one value for each row, and this gives {len(columns)}: {', '.join(columns)}")
    return gives, values


def special(kind: str, models: dict[str, Any]) -> dict[str, str]:
    """The columns SQL holds in its own way: true as 1, and a list as JSON."""
    kind = element(kind) if is_list(kind) else kind
    fields = models.get(kind)
    if isinstance(fields, Fields):
        return {label(key).replace("_", "").lower(): "bool" if k == "bool" else "json"
                for key, k in fields.types.items() if k == "bool" or is_group(k)}
    return {"*": "bool"} if kind == "bool" else {}


def read_rows(rows: list[Any], kind: str, models: dict[str, Any], empty: bool = False) -> Any:
    """The answer of a query, for the interpreter."""
    one = element(kind) if is_list(kind) else kind
    read = reader(one, models)
    if empty and not rows or empty and len(rows) == 1 and len(rows[0]) == 1 and rows[0][0][1] is None and not isinstance(models.get(one), Fields):
        return None
    if isinstance(models.get(one), Fields):
        return [read(row, f"[{i}]") for i, row in enumerate(rows)] if is_list(kind) else read(sql_one(rows), "")
    return [read(*sql_cell(row)) for row in rows] if is_list(kind) else read(*sql_cell(sql_one(rows)))


def sql_text(file: Any) -> str:
    return str(file.text)


def sql_book(file, path, close=False, known={}, lock=threading.Lock()):
    place = path if path == ":memory:" else str(pathlib.Path(path).resolve())
    with lock:
        if close:
            if (file, place) in known:
                known.pop((file, place))[0].close()
            return None
        if (file, place) not in known:
            if path == "":
                raise Failure("a database needs a file")
            try:
                if path != ":memory:":
                    pathlib.Path(place).parent.mkdir(parents=True, exist_ok=True)
                link = sqlite3.connect(place, check_same_thread=False, isolation_level=None)
                parts = re.split(r"(?m)^-- function (\w+)\(.*\n", sql_text(file))
                link.execute("PRAGMA foreign_keys = ON")
                link.executescript(parts[0])
            except (sqlite3.Error, OSError) as why:
                raise Failure(str(why)) from None
            known[file, place] = link, threading.RLock(), dict(zip(parts[1::2], parts[2::2]))
        return known[file, place]


def sql_run(file, path, name, values):
    link, lock, queries = sql_book(file, path)
    ready = {key: json.dumps(value, default=str) if isinstance(value, (list, dict)) else value
             if value is None or type(value) in (int, float, str, bool) else str(value) for key, value in values.items()}
    with lock:
        try:
            found = link.execute(queries[name], ready)
            return [c[0] for c in found.description or []], found.fetchall(), found.rowcount
        except sqlite3.Error as why:
            raise Failure(str(why)) from None


def sql_change(file, path, name, values):
    return sql_run(file, path, name, values)[2]


def sql_rows(file, path, name, values, special, names={}):
    def tidy(column, value):
        how = special.get(column.replace("_", "").lower()) or special.get("*")
        if how == "bool" and value in (0, 1):
            return bool(value)
        return json_value(value) if how == "json" and type(value) is str else value

    columns, rows, _ = sql_run(file, path, name, values)
    columns = [names.get(c, c) for c in columns]
    return [tuple((c, tidy(c, value)) for c, value in zip(columns, row)) for row in rows]


def sql_one(rows):
    if len(rows) != 1:
        raise Failure("there is no such row" if not rows else f"there are {len(rows)} rows, not one")
    return rows[0]


def sql_cell(row):
    return row[0][1], row[0][0]


def sql_together(file, path):
    @contextlib.contextmanager
    def block():
        link, lock, _ = sql_book(file, path)
        with lock:
            start, keep, undo = ("SAVEPOINT nl", "RELEASE nl", "ROLLBACK TO nl; RELEASE nl") if link.in_transaction \
                else ("BEGIN IMMEDIATE", "COMMIT", "ROLLBACK")
            try:
                link.execute(start)
                yield
                link.execute(keep)
            except BaseException as why:
                if link.in_transaction:
                    for step in undo.split("; "):
                        link.execute(step)
                if isinstance(why, sqlite3.Error):
                    raise Failure(str(why)) from None
                raise

    return block()


FUNCTIONS = (sql_book, sql_run, sql_change, sql_rows, sql_one, sql_cell, sql_together)
