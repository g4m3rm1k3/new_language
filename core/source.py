"""Errors, source positions and the tokenizer."""
import re
from typing import Any
from core.types import Token


TOKEN = re.compile(r"""
    (?P<skip>[ \t\r]+|//[^\n]*) | (?P<comment>/\*(?s:.*?)\*/) | (?P<unclosed>/\*) |
    (?P<nl>\n) | (?P<num>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?) |
    (?P<str>"[^"\n]*"|'[^'\n]*') | (?P<word>(?:[A-Za-z_]\w*::)?[A-Za-z_]\w*(?:\?[A-Z]\w*)?(?:\.[A-Za-z_]\w*(?:\?[A-Z]\w*)?)*|\.[A-Za-z_]\w*) |
    (?P<sym>=>|<=|>=|==|!=|\?{1,3}|\|\||[-+*/%(){},;=:<>|]) | (?P<bad>.)""", re.X)


NOTE = r"""'(?:[^']|'')*'|"[^"]*"|--[^\n]*|//[^\n]*|/\*(?s:.*?)\*/"""
SQL = {"query": re.compile(rf"(?:{NOTE}|[^}}])*"), "tables": re.compile(rf"(?:{NOTE}|(?!\bfunction\s+\w+\s*\()[^}}])*")}


class LangError(Exception):
    def __init__(self, message: str, *, code: str = "NL100", token: int | None = None, file: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.token = token
        self.file = file or getattr(token, "file", None)

    def diagnostic(self, path: object) -> dict[str, Any]:
        match = re.search(r"line (\d+):", str(self))
        return {"file": str(self.file or path), "code": self.code, "message": str(self),
                "line": int(self.token) if self.token is not None else int(match[1]) if match else None,
                "column": getattr(self.token, "column", None),
                "length": getattr(self.token, "length", None)}


class SourceLine(int):
    """A one-based line number retaining the original token's location."""
    column: int
    length: int
    file: Any

    def __new__(cls, line: int, column: int, length: int, file: Any = None) -> "SourceLine":
        value = super().__new__(cls, line)
        value.column, value.length = column, length
        value.file = file
        return value


class ContractError(LangError):
    """A failure a program can handle: a fail line, or a requirement without a fallback."""

    @property
    def why(self) -> str:
        return re.sub(r"^line \d+: ", "", str(self))


def tokenize(src: str, file: Any = None) -> list[Token]:
    tokens: list[Token] = []
    line, start, at = 1, 0, 0
    inside = ""         # a database holds "tables", with a function's "head" and "query" in between
    while m := TOKEN.match(src, at):
        kind, text = str(m.lastgroup), m.group()
        at = m.end()
        if kind == "nl":
            line += 1
            start = m.end()
        elif kind == "comment":
            line += text.count("\n")
            if "\n" in text:
                start = m.start() + text.rindex("\n") + 1
        elif kind == "unclosed":
            raise LangError(f"line {line}: this comment is never closed with */",
                            token=SourceLine(line, m.start() - start + 1, len(text), file))
        elif text in ("&", "||"):
            raise LangError(f"line {line}: write '{'and' if text == '&' else 'or'}' between two tests, not '{text}'",
                            token=SourceLine(line, m.start() - start + 1, len(text), file))
        elif kind == "bad":
            raise LangError(f"line {line}: unexpected character {text!r}",
                            token=SourceLine(line, m.start() - start + 1, len(text), file))
        elif kind != "skip":
            if text[0] == "'":          # only for text that holds a "
                if '"' not in text:
                    raise LangError(f'line {line}: write "{text[1:-1]}"; single quotes are only for text with a " in it',
                                    token=SourceLine(line, m.start() - start + 1, len(text), file))
                tokens.append((kind, f'"{text[1:-1]}"', SourceLine(line, m.start() - start + 1, len(text), file)))
                continue
            tokens.append((kind, text, SourceLine(line, m.start() - start + 1, len(text), file)))
            if text == "{" and (inside == "head" or [t[1] for t in tokens[-3:-1]][:1] == ["database"] and tokens[-2][0] == "word"):
                inside = "query" if inside == "head" else "tables"
            elif text == "}" and inside:
                inside = "tables" if inside == "query" else ""
            if inside in ("tables", "query"):       # up to the } or the next function, this is SQL
                sql = str(SQL[inside].match(src, at)[0])        # type: ignore[index]
                tokens.append(("sql", sql, SourceLine(line, at - start + 1, 1, file)))
                at += len(sql)
                line += sql.count("\n")
                if "\n" in sql:
                    start = at - len(sql) + sql.rindex("\n") + 1
                if inside == "tables" and src[at:at + 1] != "}":
                    inside = "head"
    tokens.append(("eof", "", line))
    return tokens
