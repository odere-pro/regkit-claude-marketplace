"""The skill linter finds layout and eval gaps in a marketplace copy. pii-scan: synthetic"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from regkit_lints import skill_lint

pytestmark = pytest.mark.req("HOUSE-LINTS")
ROOT = Path(__file__).resolve().parents[4]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / ".claude-plugin", tmp_path / ".claude-plugin")
    shutil.copytree(
        ROOT / "plugins", tmp_path / "plugins", ignore=shutil.ignore_patterns("__pycache__", "src", "fixtures")
    )
    shutil.copy(ROOT / "Makefile", tmp_path / "Makefile")
    return tmp_path


def _gdpr(repo: Path) -> Path:
    return repo / "plugins/reg-check/skills/gdpr/SKILL.md"


def test_real_marketplace_is_clean() -> None:
    assert skill_lint.main(["--root", str(ROOT)]) == 0


def test_name_mismatch_is_found(repo: Path) -> None:
    p = _gdpr(repo)
    p.write_text(p.read_text().replace("name: gdpr", "name: gdpr-x"))
    assert "reg-check:gdpr: frontmatter name must equal the folder" in skill_lint.lint(repo)


def test_skill_without_eval_is_found(repo: Path) -> None:
    shutil.rmtree(repo / "plugins/reg-check/evals/reg-gdpr-trigger")
    shutil.rmtree(repo / "plugins/reg-check/evals/reg-gdpr-no-compliance-claim")
    assert "reg-check:gdpr: no eval case in evals/" in skill_lint.lint(repo)


def test_required_make_target_is_checked_but_optional_one_is_not(repo: Path) -> None:
    p = _gdpr(repo)
    p.write_text(p.read_text() + "\nRun `make nonexistent`.\nUse `make other` if the Makefile has it.\n")
    found = skill_lint.lint(repo)
    assert "reg-check:gdpr: make nonexistent not in Makefile" in found
    assert not any("make other" in x for x in found)


def test_agent_problems_are_found(repo: Path) -> None:
    agents = repo / "plugins/work-log/agents"
    agents.mkdir()
    (agents / "extra.md").write_text("---\nname: extra\ndescription: d\n---\n")
    found = skill_lint.lint(repo)
    assert "work-log:extra.md: needs name, description, tools" in found
    assert "work-log:extra.md: no eval case in evals/" in found


def test_listed_agent_must_exist_and_unlisted_agent_is_found(repo: Path) -> None:
    plugin = repo / "plugins/work-log"
    (plugin / ".claude-plugin/plugin.json").write_text('{"name": "work-log", "agents": ["./agents/gone.md"]}')
    (plugin / "agents").mkdir()
    (plugin / "agents/extra.md").write_text("---\nname: extra\ndescription: d\ntools: Read\n---\n")
    found = skill_lint.lint(repo)
    assert "work-log:gone.md: listed in the manifest but missing" in found
    assert "work-log:extra.md: not listed in .claude-plugin/plugin.json" in found


def test_bad_regex_match_field_is_found(repo: Path) -> None:
    g = next((repo / "plugins/reg-check/evals").rglob("graders/cites-rule.md"))
    g.write_text(g.read_text().replace("flags: i", "flags: i\nmatch: true"))
    assert any("regex match must be" in x for x in skill_lint.lint(repo))


def test_doubled_backslash_and_bad_regex_are_found(repo: Path) -> None:
    g = next((repo / "plugins/reg-check/evals").rglob("graders/cites-rule.md"))
    text = g.read_text()
    g.write_text(text.replace("pattern: '", "pattern: '\\\\b"))
    assert any("doubled backslash" in x for x in skill_lint.lint(repo))
    g.write_text(text.replace("pattern: '", "pattern: '(unclosed"))
    assert any("does not compile" in x for x in skill_lint.lint(repo))


def test_single_plugin_root_and_legacy_eval_folder(tmp_path: Path) -> None:
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin/plugin.json").write_text('{"name": "p", "skills": "./.claude/skills/"}')
    skill = tmp_path / ".claude/skills/s/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text('---\nname: s\ndescription: "Do s. Use when asked."\n---\n')
    grader = tmp_path / "claude-evals/s-trigger/graders/g.md"
    grader.parent.mkdir(parents=True)
    grader.write_text("---\ntype: tool_used\ntool: Skill\ninput_match: '\"s\"'\n---\n")
    assert skill_lint.lint(tmp_path) == []
