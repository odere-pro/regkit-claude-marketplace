from __future__ import annotations

from pathlib import Path

import pytest

from regkit_lints import lint_code

pytestmark = pytest.mark.req("SH-STYLE")
ROOT = Path(__file__).resolve().parents[4]


def test_real_repo_has_no_comments() -> None:
    assert lint_code.main(["--root", str(ROOT)]) == 0


def test_comment_is_found_but_directives_and_strings_are_not(tmp_path: Path) -> None:
    f = tmp_path / "a.py"
    f.write_text(
        "#!/usr/bin/env python3\n"
        "x = 1  # explain x\n"
        "y = 2  # noqa: E501\n"
        "z = '# not a comment'\n"
        "w = 3  # lint-tests: ok measured budget\n"
    )
    assert [line for line, _ in lint_code.comments(f)] == [2]
    assert lint_code.main(["--root", str(tmp_path)]) == 1
