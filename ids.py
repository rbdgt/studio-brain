"""The shape of an id: a rig id, a device id and a unit id are one token.

An id is a file name (`setups/<id>.yaml`, `devices/<id>.yaml`), a YAML key and a string quoted in
prose, so all three layers need exactly one rule for it. The rule lives here rather than three
times, because three copies drift and an id is the one thing every document points at.
"""

from __future__ import annotations


def slug(*parts: object, prefix: str = "") -> str:
    """The id a label suggests: `slug("Studio B!")` -> `studio_b`, `slug("ZOOM", "L6max")` -> `zoom_l6max`.

    Non-ASCII characters and punctuation become separators, runs collapse, and a slug that would
    start with a digit is prefixed (`prefix`, e.g. `rig_`) because an id which cannot start a file
    name is not an id. It never makes the result unique: a clash is the caller's refusal to give,
    since ids are quoted in prose and a silent `_2` would make those references point at the wrong
    machine.
    """
    words: list[str] = []
    for part in parts:
        text = part.strip() if isinstance(part, str) else ""
        cleaned = "".join(
            character if (character.isascii() and character.isalnum()) else "_"
            for character in text.lower()
        )
        words.extend(word for word in cleaned.split("_") if word)
    result = "_".join(words)
    if result and result[0].isdigit():
        result = prefix + result
    return result


def is_token(text: object) -> bool:
    """True when `text` can be an id: ascii, starting with a letter, letters/digits/underscore only."""
    return (
        isinstance(text, str)
        and bool(text)
        and text[0].isascii()
        and text[0].isalpha()
        and all(
            character.isascii() and (character.isalnum() or character == "_") for character in text
        )
    )
