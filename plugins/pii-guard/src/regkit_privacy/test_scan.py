"""The repo scan reports places and kinds outside allowed folders. pii-scan: synthetic"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from regkit_config import apps, project_root, table
from regkit_privacy import scan

pytestmark = pytest.mark.req("PII-SCAN")
EMAIL = "a.person" + "@example.se"
PHONE = "070-123 " + "45 67"


def test_scan_counts_only_outside_synthetic(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "app/data/synthetic").mkdir(parents=True)
    (tmp_path / "app/data/synthetic/a.txt").write_text(f"x {EMAIL}\n")
    (tmp_path / "doc.md").write_text(f"call {PHONE}\n")
    (tmp_path / "marked.py").write_text(f"# pii-scan: synthetic\n{EMAIL}\n")
    assert scan.scan(tmp_path) == [("doc.md", 1, "phone")]
    assert scan.main(["--root", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "doc.md:1: phone" in out and "070" not in out


def test_scan_without_git_reads_a_project_under_a_skip_folder(tmp_path: Path) -> None:
    root = tmp_path / ".venv/proj"
    root.mkdir(parents=True)
    (root / "doc.md").write_text(f"call {PHONE}\n")
    (root / ".venv").mkdir()
    (root / ".venv/lib.md").write_text(f"call {PHONE}\n")
    assert scan.scan(root) == [("doc.md", 1, "phone")]


def test_scan_allowlist_file_and_clean_exit(tmp_path: Path) -> None:
    (tmp_path / ".pii-allowlist").write_text(f"# brief contact\n{EMAIL}\n")
    (tmp_path / "README.md").write_text(f"mail {EMAIL}\n")
    assert scan.scan(tmp_path) == []
    assert scan.main(["--root", str(tmp_path)]) == 0


def test_config_finds_the_nearest_regkit_toml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    (tmp_path / "regkit.toml").write_text('[project]\napps = ["a", "b"]\n[privacy]\nallowlist = "x"\n')
    deep = tmp_path / "a/src/pkg"
    deep.mkdir(parents=True)
    assert project_root(deep) == tmp_path.resolve()
    assert apps(tmp_path) == ["a", "b"]
    assert table(tmp_path, "privacy", {"allowlist": "y", "k": 1}) == {"allowlist": "x", "k": 1}


def test_config_rejects_a_bad_shape(tmp_path: Path) -> None:
    (tmp_path / "regkit.toml").write_text('privacy = 3\n[project]\napps = "a"\n')
    with pytest.raises(ValueError, match="must be a table"):
        table(tmp_path, "privacy")
    with pytest.raises(ValueError, match="list of folder names"):
        apps(tmp_path)


def test_claude_project_dir_wins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    assert project_root() == tmp_path.resolve()


def _git_repo(root: Path) -> None:
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)


def test_scan_in_a_git_repo_lists_tracked_and_untracked_files_but_not_ignored(tmp_path: Path) -> None:
    _git_repo(tmp_path)
    (tmp_path / ".gitignore").write_text("ignored.md\n")
    (tmp_path / "ignored.md").write_text(f"{EMAIL}\n")
    (tmp_path / "a.png").write_text(f"{EMAIL}\n")
    (tmp_path / "b.txt").write_bytes(b"\xff\xfe")
    (tmp_path / "c.md").write_text(f"pii-scan: synthetic\n{EMAIL}\n")
    (tmp_path / "d.md").write_text(f"one\ntwo\nthree\npii-scan: synthetic\n{EMAIL}\n")
    (tmp_path / "e.md").write_text(f"call {PHONE}\n")
    assert scan.scan(tmp_path) == [("d.md", 5, "email"), ("e.md", 1, "phone")]


def test_scan_outside_git_skips_tool_folders(tmp_path: Path) -> None:
    for folder in (".venv/lib", ".git"):
        (tmp_path / folder).mkdir(parents=True)
        (tmp_path / folder / "x.txt").write_text(f"{EMAIL}\n")
    (tmp_path / "doc.md").write_text(f"{EMAIL}\n")
    assert scan.scan(tmp_path) == [("doc.md", 1, "email")]


def test_main_prints_the_total_and_help(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "doc.md").write_text(f"{EMAIL}\n{PHONE}\n")
    assert scan.main(["--root", str(tmp_path)]) == 1
    assert capsys.readouterr().out.splitlines()[-1] == "pii-scan: 2 PII-shaped strings outside synthetic data"
    with pytest.raises(SystemExit):
        scan.main(["--help"])
    assert "Find PII-shaped strings in a repo" in capsys.readouterr().out
