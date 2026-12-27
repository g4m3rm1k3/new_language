"""What the rows of a query hold: each column's name, its type, and whether it may be empty.

A plain column gets these from its table. Anything else says so in its own name, as in COUNT(*) AS intTotal.
"""
import difflib
import re
import sqlite3
import zlib
from collections.abc import Callable, Collection
from dataclasses import dataclass, replace
from typing import Any

from core.names import BUILTIN_TYPES, name_pattern, Ref
from core.source import LangError
from core.sql import first_line, tidy, VALUE
from core.values import EnumDef, EnumValue, Fields, is_group

PIECE = re.compile(r"""(?P<skip>\s+|--[^\n]*|//[^\n]*|/\*[\s\S]*?\*/)|(?P<text>'(?:[^']|'')*')
    |(?P<quoted>"[^"]*"|\[[^\]]*\]|`[^`]*`)|(?P<input>:[\w?.]+)|(?P<word>[A-Za-z_]\w*(?:\?[A-Z]\w*)?)|(?P<other>[\d.]*\d[\w.]*|.)""", re.X)
JOINS = ("NATURAL", "LEFT", "RIGHT", "FULL", "OUTER", "INNER", "CROSS", "JOIN", ",")
AFTER_FROM = ("WHERE", "GROUP", "HAVING", "WINDOW", "ORDER", "LIMIT")
ARMS = ("UNION", "INTERSECT", "EXCEPT")


@dataclass(frozen=True)
class Piece:
    text: str
    at: int             # where it starts in the SQL
    name: str = ""      # what it names, when it is a word

    @property
    def word(self) -> str:
        return self.text.upper()


@dataclass(frozen=True)
class Column:
    name: str
    type: str = ""      # empty when only the writer can say it
    empty: bool = True
    at: int = 0
    source: str = ""    # what gives it
    shared: bool = False        # USING joins it with one before it, so * leaves it out


Pieces = list[Piece]
Source = tuple[str, list[Column]]       # what a table is called here, and its columns


def pieces(sql: str) -> Pieces:
    return [Piece(m[0], m.start(), m[0] if m["word"] else m[0][1:-1] if m["quoted"] else "")
            for m in PIECE.finditer(sql) if not m["skip"]]


def closing(t: Pieces, i: int) -> int:
    """The place of the bracket that closes the one at i."""
    depth = 0
    for j in range(i, len(t)):
        depth += (t[j].text == "(") - (t[j].text == ")")
        if depth == 0:
            return j
    return len(t) - 1


def find(t: Pieces, words: Collection[str], start: int = 0) -> int:
    """The first of these words that is not inside brackets."""
    i = start
    while i < len(t):
        if t[i].word in words:
            return i
        i = closing(t, i) + 1 if t[i].text == "(" else i + 1
    return len(t)


def split(t: Pieces, words: Collection[str]) -> list[Pieces]:
    out, start = [], 0
    while start <= len(t):
        end = find(t, words, start)
        out.append(t[start:end])
        start = end + 1
    return out


def table_type(declared: str, types: Collection[str]) -> str:
    if declared.lower() in types:           # an enum, written as the type of its column
        return declared.lower()
    kinds = {"BOOL": "bool", "INT": "int", "CHAR": "string", "CLOB": "string", "TEXT": "string", "REAL": "double", "FLOA": "double", "DOUB": "double"}
    return next((kind for word, kind in kinds.items() if word in declared.upper()), "")


class Reader:
    """Reads SELECTs on the tables of one database."""
    def __init__(self, link: sqlite3.Connection, types: Collection[str]) -> None:
        self.link, self.types, self.pattern = link, types, name_pattern(types)

    def typed(self, name: str) -> tuple[str, bool, str] | None:
        """intTotal is an int called Total."""
        m = self.pattern.match(name)
        return (m[2], bool(m[3]), m[4]) if m and not m[1] and m[2][0].islower() else None

    def query(self, t: Pieces, known: dict[str, list[Column]]) -> list[Column]:
        known = dict(known)
        if t and t[0].word == "WITH":
            i = 2 if t[1].word == "RECURSIVE" else 1
            while i < len(t):
                name, i = t[i].name.lower(), i + 1
                names = []
                if t[i].text == "(":
                    end = closing(t, i)
                    names, i = [p.name for p in t[i:end] if p.name], end + 1
                i = find(t, ("(",), i)
                end = closing(t, i)
                known[name] = []                # it may read itself
                known[name] = self.called(self.query(t[i + 1:end], known), names)
                i = end + 1
                if i >= len(t) or t[i].text != ",":
                    break
                i += 1
            t = t[i:]
        if not t:
            return []
        if t[0].word in ("INSERT", "REPLACE", "UPDATE", "DELETE"):
            at = find(t, ("RETURNING",))
            into = find(t, ("INTO", "FROM")) if t[0].word != "UPDATE" else 2 if t[1].word == "OR" else 0
            return self.items(t[at + 1:], [("", self.table(t[into + 1].name, known))]) if into + 1 < at < len(t) else []
        found: list[Column] = []
        for number, arm in enumerate(split(t, ARMS)):
            arm = arm[1:] if arm and arm[0].word == "ALL" else arm
            these = self.select(arm, known)
            found = these if not number else [
                replace(a, type=a.type if a.type == b.type else "", empty=a.empty or b.empty) for a, b in zip(found, these)]
        return found

    @staticmethod
    def called(columns: list[Column], names: list[str]) -> list[Column]:
        return [replace(c, name=name) for c, name in zip(columns, names)] if names else columns

    def select(self, t: Pieces, known: dict[str, list[Column]]) -> list[Column]:
        if not t or t[0].word != "SELECT":
            return []
        start = 2 if len(t) > 1 and t[1].word in ("DISTINCT", "ALL") else 1
        middle = find(t, ("FROM",), start)
        end = find(t, AFTER_FROM, start)
        return self.items(t[start:min(middle, end)], self.sources(t[middle + 1:end], known) if middle < end else [])

    def items(self, t: Pieces, sources: list[Source]) -> list[Column]:
        out: list[Column] = []
        for item in split(t, (",",)):
            if not item:
                continue
            words = [p.text for p in item]
            if words[-1] == "*" and len(item) in (1, 3) and (len(item) == 1 or words[1] == "."):
                for name, columns in sources:
                    if len(item) == 1 or name == item[0].name.lower():
                        out += [replace(c, at=item[0].at) for c in columns if not c.shared or len(item) == 3]
                continue
            alias = ""
            if len(item) > 2 and item[-2].word == "AS":
                alias, item = item[-1].name, item[:-2]
            elif len(item) in (2, 4) and item[-1].name and item[-2].name:
                alias, item = item[-1].name, item[:-1]
            text = " ".join(p.text for p in item)
            text = re.sub(r"(?<=\.) ", "", re.sub(r" (?=[).,])", "", re.sub(r"\( ", "(", re.sub(r"(?<=\w) \(", "(", text))))
            plain, single = None, item[-1].name and (len(item) == 1 or len(item) == 3 and item[1].text == ".")
            if single:
                table = item[0].name.lower() if len(item) == 3 else None
                plain = next((c for name, columns in sources if table in (None, name)
                              for c in columns if c.name.lower() == item[-1].name.lower()), None)
            name = alias or (plain.name if plain else item[-1].name if single else "")
            typed = self.typed(name)
            out.append(Column(name, typed[0], typed[1], item[0].at, text) if typed else
                       Column(name, plain.type if plain else "", plain.empty if plain else True, item[0].at, text))
        return out

    def sources(self, t: Pieces, known: dict[str, list[Column]]) -> list[Source]:
        out: list[Source] = []
        i = 0
        while i < len(t):
            how = set()
            while i < len(t) and t[i].word in JOINS:
                how.add(t[i].word)
                i += 1
            if i >= len(t):
                break
            inner: list[Source] = []
            if t[i].text == "(":
                end = closing(t, i)
                inside = t[i + 1:end]
                if inside and inside[0].word in ("SELECT", "WITH", "VALUES"):
                    inner = [("", self.query(inside, known))]
                else:
                    inner = self.sources(inside, known)
                i = end + 1
            else:
                if i + 2 < len(t) and t[i + 1].text == ".":
                    i += 2
                name = t[i].name
                i += 1
                if i < len(t) and t[i].text == "(":     # a function such as json_each, whose columns have no type
                    i, columns = closing(t, i) + 1, [Column(c) for c in ("key", "value", "type", "atom")]
                else:
                    columns = self.table(name, known)
                inner = [(name.lower(), columns)]
            if i < len(t) and t[i].word == "AS":
                i += 1
            if i < len(t) and t[i].name and t[i].word not in (*JOINS, "ON", "USING", "INDEXED", "NOT"):
                inner = [(t[i].name.lower(), [c for _, columns in inner for c in columns])]
                i += 1
            if how & {"LEFT", "FULL"}:
                inner = [(name, [replace(c, empty=True) for c in columns]) for name, columns in inner]
            if how & {"RIGHT", "FULL"}:
                out = [(name, [replace(c, empty=True) for c in columns]) for name, columns in out]
            shared: list[str] = []
            if i + 1 < len(t) and t[i].word == "USING":
                shared = [p.name.lower() for p in t[i + 1:closing(t, i + 1)] if p.name]
            elif "NATURAL" in how:
                before = {c.name.lower() for _, columns in out for c in columns}
                shared = [c.name.lower() for _, columns in inner for c in columns if c.name.lower() in before]
            out += [(name, [replace(c, shared=c.shared or c.name.lower() in shared) for c in columns]) for name, columns in inner]
            i = find(t, JOINS, i)
        return out

    def table(self, name: str, known: dict[str, list[Column]]) -> list[Column]:
        if name.lower() in known:
            return known[name.lower()]
        row = self.link.execute("SELECT type, sql FROM sqlite_master WHERE lower(name) = ? AND type IN ('table', 'view')", (name.lower(),)).fetchone()
        if row and row[0] == "view":
            t = pieces(row[1])
            start = find(t, ("AS",))
            head = find(t, ("(",)) if any(p.text == "(" for p in t[:start]) else start
            return self.called(self.query(t[start + 1:], {}), [p.name for p in t[head:start] if p.name])
        found = self.link.execute(f"PRAGMA table_xinfo(\"{name}\")").fetchall()
        return [Column(c[1], (typed := self.typed(c[1])) and typed[0] or table_type(c[2], self.types), not (c[3] or c[5])) for c in found]


def row_fields(reader: Reader, sql: str, line: int, models: dict[str, Any], name: str) -> Fields:
    """The fields of a row, for a type nobody has to write."""
    text = sql[len(sql) - len(sql.lstrip()):]

    def wrong(column: Column, why: str) -> LangError:
        at = line + text[:column.at].count("\n")
        return LangError(f"line {at}: {why}", token=at)

    fields = Fields()
    columns = reader.query(pieces(text), {})
    if not columns:
        raise LangError(f"line {line}: this SQL gives no rows for {name}", token=line)
    for c in columns:
        typed = reader.typed(c.name)
        title = typed[2] if typed else "".join(part[:1].upper() + part[1:] for part in c.name.split("_"))
        if not c.type or not re.fullmatch(r"[A-Z]\w*", title):
            if c.name and c.source in (c.name, ""):
                raise wrong(c, f"say what type {c.name} is, as in {c.name} AS string{title or 'Name'}")
            raise wrong(c, f"say what type {c.source} is, as in {c.source} AS int{title or 'Total'}")
        key = f"{c.type}{'?' if c.empty and not is_group(c.type) else ''}{title}"
        if any(re.sub(r"^((list|map)[A-Z])?[a-z]+\??", "", k).lower() == title.lower() for k in fields):
            raise wrong(c, f"two columns are called {title}; give one another name with AS")
        kind = models.get(c.type)
        default = None if "?" in key else EnumValue(c.type, kind.members[0]) if isinstance(kind, EnumDef) else \
            {"int": 0, "string": "", "double": 0.0, "bool": False}.get(c.type)
        if is_group(c.type):
            default = Ref(key, line, (), models).base_default()
        fields[key], fields.types[key] = (default, "?" in key or is_group(c.type)), c.type
    return fields


class RowTypes:
    """Gives the rows of every database in a file their types, before the rest is read.

    A result called listRevisionAll makes a type revision, unless the file has one. A plain row gets a hidden type
    with a number, such as row1, and the names for it in that function are changed to match."""
    def __init__(self, tokens: list[Any], models: dict[str, Any], tables: Callable[[str, int], Any], actions: Collection[str]) -> None:
        self.t, self.models, self.actions = tokens, models, actions
        self.books: dict[int, Any] = {}             # the place of a database's tables -> its SqlFile
        self.optional: set[str] = set()             # the models that a name with ? may hold
        self.made: dict[str, int] = {}              # a type made here -> its line
        self.enums: dict[str, Any] = {}
        own, depth = set(), 0
        for i, (kind, text, _) in enumerate(tokens[:-1]):
            if kind == "word" and depth == 0 and text in ("model", "interface"):
                own.add(tokens[i + 1][1])
            if kind == "word" and depth == 0 and text == "enum":
                names = [w for _, w, _ in tokens[i + 3:next((j for j in range(i, len(tokens)) if tokens[j][1] == "}"), i)] if w != ","]
                if names:
                    self.enums[tokens[i + 1][1]] = EnumDef(tuple(names))
            depth += (text == "{") - (text == "}") if kind != "str" else 0
        self.written = own | set(models)
        if "row" in self.written | set(self.enums):
            line = next((tokens[i + 1][2] for i in range(len(tokens) - 1) if tokens[i][1] in ("model", "interface", "enum") and tokens[i + 1][1] == "row"), 1)
            raise LangError(f"line {line}: row is the word for what SQL gives; give this type another name", token=line)
        for i in range(len(tokens) - 3):
            if [w for _, w, _ in tokens[i:i + 3:2]] == ["database", "{"] and tokens[i + 3][0] == "sql":
                self.books[i + 3] = tables(tokens[i + 3][1], tokens[i + 3][2])
                self.database(i + 4, Reader(self.books[i + 3].test, {*self.enums, *(m for m, d in models.items() if isinstance(d, EnumDef))}))

    def database(self, i: int, reader: Reader) -> None:
        depth = 1
        while depth and self.t[i][0] != "eof":
            if depth == 1 and self.t[i][1] == "function":
                end = self.end(i)
                self.function(i, end, reader)
                i = end
                continue
            depth += (self.t[i][1] == "{") - (self.t[i][1] == "}") if self.t[i][0] == "word" or self.t[i][1] in "{}" else 0
            i += 1

    def end(self, i: int) -> int:
        """Just after the } of the function at i."""
        while self.t[i][1] not in ("{", "") or self.t[i][0] == "sql":
            i += 1
        depth = 0
        while self.t[i][0] != "eof":
            if self.t[i][0] not in ("sql", "str"):
                depth += (self.t[i][1] == "{") - (self.t[i][1] == "}")
            i += 1
            if depth == 0:
                return i
        return i

    def function(self, start: int, end: int, reader: Reader) -> None:
        t = self.t
        body = next((i for i in range(start, end) if t[i][1] == "{"), end)
        for i in range(start, body):
            if re.match(r"(list|map)?[Rr]ow\??[A-Z]", t[i][1]) and t[i - 1][1] in ("(", ","):
                raise LangError(f"line {t[i][2]}: a plain row stays inside its function; name what it is, as in "
                                f"{'listToolAll' if t[i][1][0] == 'l' else 'toolOne'}", token=t[i][2])
        name = t[start + 1][1]
        if body + 1 < end and t[body + 1][0] == "sql":
            self.result(t[body - 2], t[body + 1], reader, name)
            return
        mine: dict[str, str] = {}               # a plain row in this function -> its type
        begin = body
        for i in range(body, end):
            kind, text, line = t[i]
            if text in (";", "{", "}") and kind != "sql":
                begin = i
            if kind == "word" and text == "self.sql" and i + 5 < end and t[i + 5][0] == "sql":
                if re.match(r"(listRow|row\??)[A-Z]", t[i + 2][1]):
                    self.plain(t[i + 2], t[i + 5], reader, mine, f"{t[i + 2][1]}")
                elif t[i + 2][0] == "word":
                    self.result(t[i + 2], t[i + 5], reader, name)
            if kind == "sql":
                t[i] = (kind, re.sub(r"(?<=:)((?:list)?[Rr]ow\??[A-Z]\w*)", lambda m: self.known(m[1], mine) or m[1], text), line)
            elif kind == "word" and re.match(r"(list)?[Rr]ow\??[A-Z]", text.split("::")[-1]):
                scope, _, word = text.rpartition("::")
                fresh = "." not in word and (t[i + 1][1] == "=>" or t[i + 1][1] == ")" and t[i + 2][1] == "{" and t[i - 1][1] != "self.sql"
                                             and any(w.endswith("Each") for _, w, _ in t[begin:i]) and t[i - 2][1] != "self.sql")
                found = None if fresh else self.known(word, mine)
                if not found:                   # it holds what the rest of the line works on
                    near = [w for k, w, _ in t[begin:i][::-1] + t[i + 1:next((j for j in range(i, end) if t[j][1] in (";", "{")), end)] if k == "word"]
                    other = next((m[1] for w in near if (m := re.match(r"(?:list)?[Rr](ow\d+)\??[A-Z]", w.split("::")[-1])) or
                                  (m := re.match(r"(?:list)?[Rr](ow\d+)", self.known(w.split("::")[-1], mine) or ""))), None)
                    if other is None:
                        raise LangError(f"line {line}: {word} is not a row yet; fill it with self.sql({word}) {{ SELECT ... }}", token=line)
                    plain = re.sub(r"^(list)?[Rr]ow", "", word.partition(".")[0])
                    mine[("list" if word[0] == "l" else "") + plain] = "r" + other
                    found = self.known(word, mine)
                t[i] = (kind, f"{scope}::{found}" if scope else str(found), line)

    def known(self, word: str, mine: dict[str, str]) -> str | None:
        """rowLast.stringName as row1Last.stringName, when rowLast is a row here."""
        m = re.match(r"(list)?[Rr]ow(\??[A-Z]\w*)(.*)$", word)
        if not m:
            return None
        head = m[1] or ""
        for size in range(len(m[2]), 0, -1):
            kind = mine.get(head + m[2][:size])
            if kind and (size == len(m[2]) or m[2][size:] in self.actions):
                return f"{head}{kind.capitalize() if head else kind}{m[2]}{m[3]}"
        return None

    def fields(self, sql: Any, reader: Reader, name: str) -> Fields:
        """Try the SQL first, so a wrong column is reported by its own name."""
        text = tidy(VALUE.sub(lambda m: "NULL" if m[1] else m[0], sql[1]))
        line = first_line(sql[1], sql[2])
        try:
            reader.link.execute("EXPLAIN " + text).fetchall()
        except (sqlite3.Error, sqlite3.Warning) as why:
            raise LangError(f"line {line}: {why}", token=line) from None
        return row_fields(reader, sql[1], line, {**self.models, **self.enums}, name)

    def result(self, place: Any, sql: Any, reader: Reader, function: str) -> None:
        """A type for the rows that go to a name such as listRevisionAll."""
        word, line = place[1], place[2]
        m = re.fullmatch(r"list([A-Z][a-z]*)[A-Z]\w*|([a-z]+)(\??)[A-Z]\w*", word)
        if not m or word.startswith("map"):
            return
        kind = (m[1] or m[2]).lower()
        if m[3]:
            self.optional.add(kind)
        if kind in (*BUILTIN_TYPES, *self.enums, *self.written):
            return
        close = [t for t in BUILTIN_TYPES if sorted(t) == sorted(kind)] or difflib.get_close_matches(kind, BUILTIN_TYPES, 1, 0.8)
        if close:
            raise LangError(f"line {line}: there is no type {kind}; did you mean {word.replace(m[1] or m[2], close[0].capitalize() if m[1] else close[0], 1)}?", token=line)
        fields = self.fields(sql, reader, word)
        before = self.models.get(kind)
        if before is None:
            self.models[kind], self.made[kind] = fields, line
        elif dict(before.types) != dict(fields.types):
            raise LangError(f"line {line}: {kind} already holds {', '.join(before)} on line {self.made[kind]}, and here it would hold "
                            f"{', '.join(fields)}; use another name", token=line)

    def plain(self, place: Any, sql: Any, reader: Reader, mine: dict[str, str], word: str) -> None:
        fields = self.fields(sql, reader, word)
        rest = ("list" if word[0] == "l" else "") + re.sub(r"^(list)?[Rr]ow", "", word)
        same = next((kind for kind, d in self.models.items() if re.match(r"row\d", kind) and list(d.types.items()) == list(fields.types.items())), None)
        if mine.get(rest) and mine[rest] != same:
            raise LangError(f"line {place[2]}: {word} already holds {', '.join(self.models[mine[rest]])}, and here it would hold {', '.join(fields)}; "
                            "use another name", token=place[2])
        if same is None:
            file = getattr(place[2], "file", None)      # a file that uses this one has rows of its own
            number = len([k for k in self.models if re.match(r"row\d", k)]) + 1
            same = f"row{zlib.crc32(f'{file}{number}'.encode()) if file else number}"
            fields.title = "Row" + re.sub(r"^\??", "", rest.removeprefix("list"))
            self.models[same] = fields
        mine[rest] = same
        self.optional.add(same)
