from __future__ import annotations

from pathlib import Path

import pytest

from regkit_lints import lint_style

pytestmark = pytest.mark.req("SH-STYLE")
ROOT = Path(__file__).resolve().parents[4]
LONG = " ".join(["word"] * 30) + "."


def _rules(text: str) -> list[str]:
    return [p.rule for p in lint_style.check_text(text, "x.md")]


def test_real_repo_is_clean() -> None:
    assert lint_style.main(["--root", str(ROOT), "--summary"]) == 0


def test_long_sentence_is_flagged_but_not_in_tables_code_or_lists() -> None:
    assert _rules(LONG) == ["ST-01"]
    assert _rules(f"| {LONG} |") == []
    assert _rules(f"```\n{LONG}\n```") == []
    assert _rules(" · ".join(["four words here now"] * 10)) == []


def test_paragraph_over_six_sentences_is_flagged() -> None:
    assert "ST-02" in _rules(" ".join(["Run it."] * 7))
    assert "ST-02" not in _rules(" ".join(["Run it."] * 6))


def test_vague_word_and_passive_by_are_flagged() -> None:
    assert _rules("This is a robust design.") == ["ST-03"]
    assert _rules("The call is refused by the gateway.") == ["ST-04"]
    assert _rules("The gateway refuses the call.") == []


def test_file_can_opt_out_with_a_reason() -> None:
    assert _rules(f"<!-- lint-style: off quoted brief -->\n{LONG}") == []
