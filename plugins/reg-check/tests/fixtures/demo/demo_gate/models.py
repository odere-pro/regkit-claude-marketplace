"""Load models.yaml and refuse a route without zero data retention."""

from pathlib import Path

import yaml


def load(path: Path) -> dict[str, object]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    for name, route in data["routes"].items():
        if not route.get("zdr"):
            raise ValueError(f"route {name} has no zdr")
    return dict(data)
