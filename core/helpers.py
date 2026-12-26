"""Keeping only the runtime helpers a generated program uses."""
import re


def only_used(helpers: dict[str, str], code: str, call: str) -> str:
    """The helpers that code calls, and the ones those call, in their written order.

    call matches the use of a helper, with NAME where its name goes. Inside the helpers
    themselves they are called by their plain name.
    """
    def uses(name: str, text: str, pattern: str) -> bool:
        return re.search(pattern.replace("NAME", re.escape(name)), text) is not None

    wanted = {name for name in helpers if uses(name, code, call)}
    waiting = list(wanted)
    while waiting:
        body = helpers[waiting.pop()]
        for name in helpers:
            if name not in wanted and uses(name, body, r"(?<![\w.])NAME\("):
                wanted.add(name)
                waiting.append(name)
    return "".join(text for name, text in helpers.items() if name in wanted)
