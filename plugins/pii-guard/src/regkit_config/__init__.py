"""Read `regkit.toml` from the project root. Standard library only, so hooks can use it.

The project root is `CLAUDE_PROJECT_DIR` when Claude runs a hook, else the nearest folder upward that
holds `regkit.toml`, else the current folder. A missing file or table gives the defaults of the caller.
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

FILE = "regkit.toml"


def project_root(start: Path | None = None) -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env and start is None:
        return Path(env).resolve()
    here = (start or Path.cwd()).resolve()
    for folder in (here, *here.parents):
        if (folder / FILE).is_file():
            return folder
    return here


def load(root: Path) -> dict[str, Any]:
    path = root / FILE
    if not path.is_file():
        return {}
    with path.open("rb") as f:
        return tomllib.load(f)


def table(root: Path, name: str, defaults: dict[str, Any] | None = None) -> dict[str, Any]:
    """The `[name]` table merged over ``defaults``. Unknown keys are kept, so callers can check them."""
    data = load(root).get(name, {})
    if not isinstance(data, dict):
        raise ValueError(f"{FILE}: [{name}] must be a table")
    return {**(defaults or {}), **data}


def apps(root: Path) -> list[str]:
    value = load(root).get("project", {}).get("apps", [])
    if not isinstance(value, list) or not all(isinstance(a, str) for a in value):
        raise ValueError(f"{FILE}: [project] apps must be a list of folder names")
    return list(value)
