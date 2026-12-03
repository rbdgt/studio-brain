"""The one way this project puts text on disk.

A rig, a device class, a layout, the inventory and a collection proposal are all written beside
their target and then replaced, so a crash mid-write can never leave half a file behind - and a
half-written `inventory.yaml` would be a studio that no longer loads. It lives in its own module
because the three layer writers share it (`setupfile`, `devicefile`, `inventoryfile`) and must not
import each other to reach it.
"""

from __future__ import annotations

import os
from pathlib import Path

#: A crash mid-write must never leave half a file: write a sibling, then replace.
TEMP_SUFFIX = ".tmp"


def atomic_write(path: Path, text: str) -> Path:
    """Write beside `path`, then replace it: a crash can never leave half a file behind.

    The one way this project puts text on disk, so a rig, a class, a layout and the inventory
    cannot disagree about what "saved" means.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + TEMP_SUFFIX)
    temporary.write_text(text, encoding="utf-8", newline="\n")
    os.replace(temporary, path)
    return path
