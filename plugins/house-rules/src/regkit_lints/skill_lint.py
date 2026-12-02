"""Static checks for plugin skills, agents and their eval cases. Free and fast.

The root is a marketplace (`.claude-plugin/marketplace.json`) or one plugin (`.claude-plugin/plugin.json`).
- every skill: frontmatter parses, `name` equals its folder, the description says when to use it
- every skill and agent has at least one eval case whose graders name it
- every `make <target>` that a skill names exists in the root Makefile, unless the line says
  "if the Makefile has it"
- every agent: name, description, tools; listed in the manifest when the manifest lists agents
- every grader uses the `claude plugin eval` schema, and its regex compiles
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from regkit_lints import resolve_root

MAKE_TARGET = re.compile(r"`make ([a-z-]+)")
OPTIONAL_MAKE = "if the Makefile has it"
REGEX_MATCH_OK = re.compile(r"^(not_contains|count:\d+)$")
GRADER_TYPES = {"regex", "tool_used", "tool_order", "file_exists", "llm", "baseline"}
MAX_DESCRIPTION = 1536


@dataclass(frozen=True)
class Plugin:
    name: str
    root: Path
    skills: Path
    agents: tuple[Path, ...]
    agents_listed: bool
    evals: Path


def frontmatter(path: Path) -> dict[str, object]:
    parts = path.read_text(encoding="utf-8").split("---")
    data = yaml.safe_load(parts[1]) if len(parts) >= 3 else None
    return data if isinstance(data, dict) else {}


def _manifest(plugin_root: Path) -> dict[str, object]:
    path = plugin_root / ".claude-plugin/plugin.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    return data if isinstance(data, dict) else {}


def load_plugin(plugin_root: Path) -> Plugin:
    m = _manifest(plugin_root)
    skills = plugin_root / str(m.get("skills", "skills"))
    listed = m.get("agents")
    agents = (
        tuple(plugin_root / str(a) for a in listed)
        if isinstance(listed, list)
        else tuple(sorted((plugin_root / "agents").glob("*.md")))
    )
    exp = m.get("experimental")
    evals_rel = exp.get("evals") if isinstance(exp, dict) and exp.get("evals") else None
    evals = plugin_root / str(evals_rel) if evals_rel else plugin_root / "evals"
    if evals_rel is None and not evals.is_dir() and (plugin_root / "claude-evals").is_dir():
        evals = plugin_root / "claude-evals"
    return Plugin(str(m.get("name", plugin_root.name)), plugin_root, skills, agents, isinstance(listed, list), evals)


def plugins(root: Path) -> list[Plugin]:
    market = root / ".claude-plugin/marketplace.json"
    if market.is_file():
        entries = json.loads(market.read_text(encoding="utf-8")).get("plugins", [])
        return [load_plugin(root / str(e["source"])) for e in entries]
    return [load_plugin(root)]


def _graders(plugin: Plugin) -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(plugin.evals.rglob("graders/*.md")))


def _make_targets(root: Path) -> set[str]:
    mk = root / "Makefile"
    return set(re.findall(r"^([a-z-]+):", mk.read_text(encoding="utf-8"), re.M)) if mk.is_file() else set()


def _named(name: str, graders: str) -> bool:
    return bool(re.search(rf"(?<![\w-]){re.escape(name)}[\"')]", graders))


def check_skills(root: Path, plugin: Plugin) -> list[str]:
    problems: list[str] = []
    targets, graders = _make_targets(root), _graders(plugin)
    for skill_md in sorted(plugin.skills.glob("*/SKILL.md")):
        name, fm = skill_md.parent.name, frontmatter(skill_md)
        where = f"{plugin.name}:{name}"
        desc = str(fm.get("description", ""))
        if fm.get("name") != name:
            problems.append(f"{where}: frontmatter name must equal the folder")
        if not desc or len(desc) > MAX_DESCRIPTION or ("Use " not in desc and not fm.get("disable-model-invocation")):
            problems.append(f"{where}: description missing, too long, or no 'Use when'")
        if not _named(name, graders):
            problems.append(f"{where}: no eval case in {plugin.evals.name}/")
        for line in skill_md.read_text(encoding="utf-8").splitlines():
            if OPTIONAL_MAKE in line:
                continue
            problems += [f"{where}: make {t} not in Makefile" for t in MAKE_TARGET.findall(line) if t not in targets]
    return problems


def check_agents(plugin: Plugin) -> list[str]:
    problems: list[str] = []
    graders = _graders(plugin)
    found = sorted({*plugin.agents, *(plugin.root / "agents").glob("*.md")})
    for agent_md in found:
        where = f"{plugin.name}:{agent_md.name}"
        if not agent_md.is_file():
            problems.append(f"{where}: listed in the manifest but missing")
            continue
        fm = frontmatter(agent_md)
        if not all(fm.get(k) for k in ("name", "description", "tools")):
            problems.append(f"{where}: needs name, description, tools")
        if plugin.agents_listed and agent_md not in plugin.agents:
            problems.append(f"{where}: not listed in .claude-plugin/plugin.json")
        if not _named(str(fm.get("name")), graders):
            problems.append(f"{where}: no eval case in {plugin.evals.name}/")
    return problems


def _pattern_problems(where: str, pattern: str) -> list[str]:
    if "\\\\" in pattern:
        return [f"{where}: doubled backslash in pattern matches a literal backslash"]
    try:
        re.compile(pattern)
    except re.error as exc:
        return [f"{where}: pattern does not compile ({exc})"]
    return []


def check_graders(plugin: Plugin) -> list[str]:
    """Grader frontmatter uses the claude plugin eval schema (regex `match` is absent, not_contains or count:N)."""
    problems = []
    for g in sorted(plugin.evals.rglob("graders/*.md")):
        fm, where = frontmatter(g), f"{plugin.name}:{g.parent.parent.name}/{g.name}"
        kind = fm.get("type")
        if kind not in GRADER_TYPES:
            problems.append(f"{where}: unknown grader type")
        if kind == "regex" and "match" in fm and not REGEX_MATCH_OK.match(str(fm["match"])):
            problems.append(f"{where}: regex match must be not_contains or count:N")
        if kind == "regex":
            problems += _pattern_problems(where, str(fm.get("pattern", "")))
        if kind == "tool_used" and "input_match" in fm:
            problems += _pattern_problems(where, str(fm["input_match"]))
    return problems


def lint(root: Path) -> list[str]:
    return [p for pl in plugins(root) for p in check_skills(root, pl) + check_agents(pl) + check_graders(pl)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    problems = lint(root)
    for p in problems:
        print(p)
    print(f"skill-lint: {len(problems)} problems in {len(plugins(root))} plugins")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
