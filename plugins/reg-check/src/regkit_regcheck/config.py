"""The `[regcheck]` table of `regkit.toml`: where a project keeps the files the rules read.

Paths are relative to the project root. `{app}` becomes the app folder. An empty path means the
project did not name the file, and the rule that needs it fails with a message that names the key.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import regkit_config

DEFAULTS: dict[str, object] = {
    "regulations": "{app}/spec/regulations.yaml",
    "requirements": "{app}/spec/2-requirements.md",
    "readme": "{app}/spec/README.md",
    "answers": "{app}/docs/reg-review.md",
    "app_src": "{app}/src",
    "eval_dir": "{app}/eval",
    "code_dirs": [],
    "secret_dirs": [],
    "gateway_factory": "",
    "gateway_client": "",
    "tracing": "",
    "audit": "",
    "models": "",
    "models_loader": "",
    "allowed_hosts": ["localhost", "127.0.0.1", "example.com", "example.se"],
}


@dataclass(frozen=True)
class Config:
    root: Path
    values: dict[str, object]

    @classmethod
    def for_root(cls, root: Path) -> Config:
        values = regkit_config.table(root, "regcheck", DEFAULTS)
        unknown = sorted(set(values) - set(DEFAULTS))
        if unknown:
            raise ValueError(f"regkit.toml [regcheck]: unknown keys {', '.join(unknown)}")
        return cls(root=root, values=values)

    def text(self, key: str) -> str:
        return str(self.values[key])

    def path(self, key: str, app: str = "") -> Path | None:
        raw = self.text(key)
        return self.root / raw.format(app=app) if raw else None

    def paths(self, key: str) -> list[Path]:
        raw = self.values[key]
        return [self.root / str(p) for p in raw] if isinstance(raw, list) else []

    def hosts(self) -> set[str]:
        raw = self.values["allowed_hosts"]
        return {str(h) for h in raw} if isinstance(raw, list) else set()
