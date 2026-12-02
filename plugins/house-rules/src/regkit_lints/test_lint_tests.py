from __future__ import annotations

from pathlib import Path

import pytest

from regkit_lints import lint_tests

pytestmark = pytest.mark.req("SH-TESTLINT")
ROOT = Path(__file__).resolve().parents[4]
HEAD = "import pytest\npytestmark = pytest.mark.req('X')\n"


def _rules(tmp_path: Path, body: str, head: str = HEAD) -> list[str]:
    (tmp_path / "test_x.py").write_text(head + body)
    return [p.rule for p in lint_tests.lint(tmp_path)]


def test_real_repo_is_clean() -> None:
    assert lint_tests.main(["--root", str(ROOT)]) == 0


def test_sleep_is_flagged_unless_opted_out(tmp_path: Path) -> None:
    assert "TL-01" in _rules(tmp_path, "import time\ndef test_a():\n    time.sleep(1)\n    assert True\n")
    body = "import time\ndef test_a():\n    time.sleep(1)  # lint-tests: ok measured budget\n    assert True\n"
    assert "TL-01" not in _rules(tmp_path, body)


def test_asyncio_sleep_in_a_fake_model_is_flagged(tmp_path: Path) -> None:
    body = "import asyncio\nasync def fn():\n    await asyncio.sleep(1)\ndef test_a():\n    assert fn\n"
    assert "TL-01" in _rules(tmp_path, body)


def test_unseeded_random_is_flagged(tmp_path: Path) -> None:
    assert "TL-02" in _rules(tmp_path, "import random\ndef test_a():\n    assert random.random() < 2\n")
    seeded = "import random\nrandom.seed(1)\ndef test_a():\n    assert random.random() < 2\n"
    assert "TL-02" not in _rules(tmp_path, seeded)


def test_network_only_in_opt_in_tests(tmp_path: Path) -> None:
    body = "import httpx\ndef test_a():\n    assert httpx.get('http://x')\n"
    assert "TL-03" in _rules(tmp_path, body)
    marked = "import httpx\n@pytest.mark.model\ndef test_a():\n    assert httpx.get('http://x')\n"
    assert "TL-03" not in _rules(tmp_path, marked)


def test_test_without_assert_is_flagged(tmp_path: Path) -> None:
    assert "TL-04" in _rules(tmp_path, "def test_a():\n    x = 1\n")
    raises = "def test_a():\n    with pytest.raises(ValueError):\n        int('x')\n"
    assert "TL-04" not in _rules(tmp_path, raises)


def test_missing_requirement_id_is_flagged(tmp_path: Path) -> None:
    assert "TL-05" in _rules(tmp_path, "def test_a():\n    assert 1\n", head="import pytest\n")
    decorated = "@pytest.mark.req('R-M1')\ndef test_a():\n    assert 1\n"
    assert "TL-05" not in _rules(tmp_path, decorated, head="import pytest\n")
