"""The policy decides which kinds count and which places and strings are allowed. pii-scan: synthetic"""

from __future__ import annotations

from pathlib import Path

import pytest

from regkit_privacy.policy import MAX_FILE_BYTES, Policy

pytestmark = pytest.mark.req("PII-SCAN")
EMAIL = "a.person" + "@example.se"
PHONE = "070-123 " + "45 67"


@pytest.mark.parametrize(
    ("place", "allowed"),
    [
        ("data/synthetic/x.txt", True),
        ("app/tests/fixtures/deep/x.txt", True),
        ("tests/fixtures", True),
        ("src/x.md", False),
        ("data/x/synthetic/x.txt", False),
        ("x.md", False),
    ],
)
def test_default_allowed_places(tmp_path: Path, place: str, allowed: bool) -> None:
    assert Policy.for_root(tmp_path).allowed_path(Path(place)) is allowed


def test_allowed_folders_above_the_project_root_do_not_allow_project_files(tmp_path: Path) -> None:
    root = tmp_path / "tests/fixtures/proj"
    root.mkdir(parents=True)
    policy = Policy.for_root(root)
    assert not policy.allowed_path(root / "src/x.md")
    assert policy.allowed_path(root / "data/synthetic/x.md")


def test_config_replaces_the_allowed_folders_and_the_allowlist(tmp_path: Path) -> None:
    (tmp_path / "regkit.toml").write_text('[privacy]\nallowed_dirs = [["docs", "samples"]]\nallowlist = "allow.txt"\n')
    (tmp_path / "allow.txt").write_text(f"{EMAIL}\n")
    policy = Policy.for_root(tmp_path)
    assert policy.allowed_path(Path("docs/samples/a.md"))
    assert not policy.allowed_path(Path("data/synthetic/a.md"))
    assert policy.kinds_in(f"mail {EMAIL}, call {PHONE}") == ["phone"]


def test_comments_and_blank_lines_in_the_allowlist_allow_nothing(tmp_path: Path) -> None:
    (tmp_path / ".pii-allowlist").write_text(f"# contacts\n\n# {EMAIL}\n")
    assert Policy.for_root(tmp_path).kinds_in(f"# {EMAIL}") == ["email"]


def test_pii_glued_to_an_allowlisted_string_is_still_found(tmp_path: Path) -> None:
    (tmp_path / ".pii-allowlist").write_text(f"{EMAIL}\n")
    assert Policy.for_root(tmp_path).kinds_in(f"{EMAIL}{PHONE}") == ["phone"]


def test_marker_after_the_third_line_does_not_exempt_text(tmp_path: Path) -> None:
    policy = Policy.for_root(tmp_path)
    assert policy.kinds_in(f"a\nb\npii-scan: synthetic\n{EMAIL}") == []
    assert policy.kinds_in(f"a\nb\nc\npii-scan: synthetic\n{EMAIL}") == ["email"]


def test_kinds_in_file_reports_kinds_outside_allowed_places(tmp_path: Path) -> None:
    (tmp_path / "data/synthetic").mkdir(parents=True)
    (tmp_path / "data/synthetic/a.txt").write_text(f"{EMAIL}\n")
    (tmp_path / "notes.txt").write_text(f"{EMAIL}\n{PHONE}\n")
    policy = Policy.for_root(tmp_path)
    assert policy.kinds_in_file(tmp_path / "notes.txt") == ["email", "phone"]
    assert policy.kinds_in_file(tmp_path / "data/synthetic/a.txt") == []


def test_kinds_in_file_skips_missing_and_binary_files(tmp_path: Path) -> None:
    (tmp_path / "blob.txt").write_bytes(b"\xff\xfe" + EMAIL.encode())
    policy = Policy.for_root(tmp_path)
    assert policy.kinds_in_file(tmp_path / "missing.txt") == []
    assert policy.kinds_in_file(tmp_path / "blob.txt") == []


def test_kinds_in_file_reads_up_to_the_size_limit(tmp_path: Path) -> None:
    body = f"{EMAIL}\n"
    (tmp_path / "limit.txt").write_text(body + " " * (MAX_FILE_BYTES - len(body)))
    (tmp_path / "over.txt").write_text(body + " " * (MAX_FILE_BYTES - len(body) + 1))
    policy = Policy.for_root(tmp_path)
    assert policy.kinds_in_file(tmp_path / "limit.txt") == ["email"]
    assert policy.kinds_in_file(tmp_path / "over.txt") == []
