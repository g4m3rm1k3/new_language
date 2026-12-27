"""Reading JSON into models and lists. The generated Python gets a copy of these functions."""
import dataclasses
import json
import math
import typing
from typing import Any

from core.nodes import broken_rule
from core.source import ContractError as Failure, LangError
from core.values import display as text, element, EnumDef, EnumValue, Fields, is_group, is_list, is_map, label, Map, Record, snake


def json_value(text):
    def refuse(_):
        raise ValueError

    try:
        return json.loads(text, object_pairs_hook=tuple, parse_constant=refuse)
    except (ValueError, RecursionError):
        raise Failure("this is not JSON") from None


def json_wrong(at, wanted):
    return Failure(f"{chr(34) + at + chr(34) if at else 'this JSON'} must be {wanted}")


def json_word(text):
    if any("\ud800" <= letter <= "\udfff" for letter in text):
        raise Failure("this is not JSON")
    return text


def json_text(value, at):
    if type(value) is not str:
        raise json_wrong(at, "text")
    return json_word(value)


def json_bool(value, at):
    if type(value) is not bool:
        raise json_wrong(at, "true or false")
    return value


def json_int(value, at):
    if type(value) is not int or not -2**31 <= value < 2**31:
        raise json_wrong(at, "a whole number")
    return value


def json_double(value, at):
    if type(value) not in (int, float) or not abs(value) < 2**1024 or not math.isfinite(value):
        raise json_wrong(at, "a number")
    return float(value)


def json_enum(members, value, at):
    for member in members:
        if type(value) is str and str(member).lower() == value.strip().lower():
            return member
    raise json_wrong(at, "one of " + ", ".join(map(str, members)))


def json_list(read, value, at):
    if type(value) is not list:
        raise json_wrong(at, "a list")
    return [read(item, f"{at}[{i}]") for i, item in enumerate(value)]


def json_map(read, value, at):
    if type(value) is not tuple:
        raise json_wrong(at, "an object")
    found = {}
    for key, inside in value:
        path = f"{at}.{json_word(key)}" if at else json_word(key)
        if key in found:
            raise Failure(f'"{path}" is given twice')
        found[key] = read(inside, path)
    return found


def json_or_null(read, value, at):
    return None if value is None else read(value, at)


def json_fields(value, at, model, names, required):
    if type(value) is not tuple:
        raise json_wrong(at, "an object")
    found = {}
    for key, inside in value:
        path = f"{at}.{json_word(key)}" if at else json_word(key)
        name = next((n for n in names if n.replace("_", "").lower() == key.replace("_", "").lower()), None)
        if name is None:
            raise Failure(f'there is no "{path}" in {model}; it has {", ".join(names)}')
        if name in found:
            raise Failure(f'"{path}" is given twice')
        found[name] = (inside, path)
    for name in required:
        if name not in found:
            raise Failure(f'"{at + "." if at else ""}{name}" is missing')
    return found


def json_rule(at, why):
    return Failure(f'"{at}": {why}')


def json_write(value):
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json_write(key)}: {json_write(inside)}" for key, inside in value.items()) + "}"
    if isinstance(value, list):
        return f"[{', '.join(map(json_write, value))}]"
    return text(value) if value is None or isinstance(value, (bool, int, float)) else json.dumps(str(value), ensure_ascii=False)


def json_names(kind):
    """The names of a model's fields in JSON. One that may be left out ends with ?."""
    own = getattr(kind, "json_names", "")
    if own:
        return own.split()
    found = []
    for name, hint in typing.get_type_hints(kind).items():
        empty = type(None) in typing.get_args(hint) or typing.get_origin(hint) in (list, dict)
        found.append("".join(part[:1].upper() + part[1:] for part in name.split("_")) + "?" * empty)
    return found


def json_reader(hint):
    """What reads a value of this Python type, given the value and where it stands."""
    inside = [json_reader(part) for part in typing.get_args(hint) if part is not type(None)]
    if dataclasses.is_dataclass(hint):
        return json_model(hint)
    if typing.get_origin(hint) is list:
        return lambda value, at: json_list(inside[-1], value, at)
    if typing.get_origin(hint) is dict:
        return lambda value, at: json_map(inside[-1], value, at)
    if type(None) in typing.get_args(hint):
        return lambda value, at: json_or_null(inside[-1], value, at)
    if hasattr(hint, "__members__"):
        return lambda value, at: json_enum(hint, value, at)
    if hint is str:
        return lambda value, at: json_text(value, at)
    if hint is bool:
        return lambda value, at: json_bool(value, at)
    return lambda value, at: json_int(value, at) if hint is int else json_double(value, at)


def json_model(kind):
    """What reads a model from JSON, or from a row of a database."""
    hints, parts = typing.get_type_hints(kind), dataclasses.fields(kind)
    names = dict(zip(json_names(kind), parts))
    readers = {f.name: json_reader(hints[f.name]) for f in parts}

    def read(value, at):
        found = json_fields(value, at, kind.__name__.rstrip("_").lower(), [n.rstrip("?") for n in names], [n for n in names if n[-1] != "?"])
        made = kind.__new__(kind)
        for name, part in names.items():
            if name.rstrip("?") not in found:
                setattr(made, part.name, part.default if part.default_factory is dataclasses.MISSING else part.default_factory())
                continue
            inside, path = found[name.rstrip("?")]
            ready = readers[part.name](inside, path)
            try:
                setattr(made, part.name, ready)
            except Failure as why:
                raise json_rule(path, why) from None
        return made

    return read


def json_plain(value):
    """A value with models in it as dicts and lists."""
    if dataclasses.is_dataclass(value):
        return {snake(name.rstrip("?")): json_plain(getattr(value, part.name)) for name, part in zip(json_names(type(value)), dataclasses.fields(value))}
    if isinstance(value, dict):
        return {key: json_plain(inside) for key, inside in value.items()}
    return [json_plain(inside) for inside in value] if isinstance(value, list) else value


SHARED = (snake, json_names, json_reader, json_model, json_plain)      # only the modules of a project use these
FUNCTIONS = (json_write, json_rule, json_value, json_wrong, json_word, json_text, json_bool, json_int, json_double, json_enum, json_list,
             json_map, json_or_null, json_fields)
PLAIN = {"string": "text", "bool": "bool", "int": "int", "double": "double"}


def json_models(kind: str, models: dict[str, Any], line: int, does: str = "FromJson fills") -> list[str]:
    """The models inside this type, or an error when it cannot be JSON."""
    definition = models.get(kind)
    if not is_group(kind) and (not isinstance(definition, Fields) or definition.sql):
        raise LangError(f"line {line}: {does} a model, a list or a map, not {'an' if kind[0] in 'aeiou' else 'a'} {kind}", token=line)
    found: list[str] = []

    def add(kind: str) -> None:
        if is_group(kind):
            return add(element(kind))
        fields = models.get(kind)
        if not isinstance(fields, Fields) or kind in found:
            return
        found.append(kind)
        names = [label(key).replace("_", "").lower() for key in fields]
        for key, name in zip(fields, names):
            if names.count(name) > 1:
                raise LangError(f"line {line}: two fields of {kind} are called {label(key)}, so JSON cannot tell "
                                "them apart; rename one", token=line)
            add(fields.types[key])

    add(kind)
    return found


def write_json(value: Any) -> str:
    """The JSON of a value, for the interpreter."""
    def plain(value: Any) -> Any:
        if isinstance(value, list):
            return [plain(v) for v in value]
        if isinstance(value, dict):
            return {snake(label(key)) if isinstance(value, Record) else key: plain(v) for key, v in value.items()}
        return str(value) if isinstance(value, EnumValue) else value

    return json_write(plain(value))


def read_json(text: str, kind: str, models: dict[str, Any]) -> Any:
    """The value a text holds, for the interpreter."""
    return reader(kind, models)(json_value(text), "")


def reader(kind: str, models: dict[str, Any]) -> Any:
    """What reads a value of this type, given the value and where it stands."""
    def reader(kind: str) -> Any:
        definition = models.get(kind)
        if is_list(kind):
            return lambda value, at: json_list(reader(element(kind)), value, at)
        if is_map(kind):
            return lambda value, at: Map(json_map(reader(element(kind)), value, at))
        if isinstance(definition, EnumDef):
            return lambda value, at: json_enum([EnumValue(kind, m) for m in definition.members], value, at)
        if isinstance(definition, Fields):
            return lambda value, at: model(kind, definition, value, at)
        return globals()["json_" + PLAIN[kind]]

    def model(kind: str, fields: Fields, value: Any, at: str) -> Record:
        found = json_fields(value, at, kind, [label(key) for key in fields],
                            [label(key) for key, (_, optional) in fields.items() if not optional])
        made = Record(kind, {key: default for key, (default, _) in fields.items()}).copy()
        for key in fields:
            if label(key) in found:
                read = reader(fields.types[key])
                made[key] = json_or_null(read, *found[label(key)]) if "?" in key else read(*found[label(key)])
                broken = broken_rule(fields.rules.get(key, ()), key, made[key])
                if broken:
                    raise json_rule(found[label(key)][1], broken)
        return made

    return reader(kind)

