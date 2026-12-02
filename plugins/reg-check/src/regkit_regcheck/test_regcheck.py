"""Each code check catches a planted violation in a copy of the fixture project. pii-scan: synthetic"""

from __future__ import annotations

import shutil
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from regkit_regcheck import checks
from regkit_regcheck.__main__ import check_app, main
from regkit_regcheck.config import Config
from regkit_regcheck.core import Ctx, Finding, load_declared
from regkit_regcheck.rules import REGISTRY

pytestmark = pytest.mark.req("REG-CHECK")
FIXTURE = Path(__file__).resolve().parents[2] / "tests/fixtures/demo"
APP = "app"
EMAIL = "a.person" + "@example.se"


def _copy(root: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    shutil.copytree(FIXTURE, root, ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.syspath_prepend(str(root))
    yield root
    for name in [m for m in sys.modules if m.startswith("demo_gate")]:
        del sys.modules[name]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    yield from _copy(tmp_path / "demo", monkeypatch)


@pytest.fixture
def nested(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """The fixture project under folders named like skip and prompt folders."""
    yield from _copy(tmp_path / "tmp/prompts/demo", monkeypatch)


def _run(root: Path, reg: str = "all") -> list[Finding]:
    return check_app(Config.for_root(root), APP, reg)


def _fails(findings: list[Finding], rule: str) -> list[Finding]:
    return [f for f in findings if f.rule == rule and f.status == "FAIL"]


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def _ctx(root: Path) -> Ctx:
    cfg = Config.for_root(root)
    return Ctx(cfg=cfg, app=APP, declared=load_declared(cfg, APP) or {})


def test_clean_fixture_has_no_failures(repo: Path) -> None:
    assert [f for f in _run(repo) if f.status == "FAIL"] == []


def test_provider_import_outside_gateway_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/bad.py", "import openai\n")
    found = checks.model_calls_outside_gateway("X")(_ctx(repo))
    assert [f.where for f in found] == [f"{APP}/src/pkg/bad.py:1"]


def test_skip_folders_above_the_project_root_do_not_hide_app_files(nested: Path) -> None:
    _write(nested, f"{APP}/src/pkg/bad.py", "import openai\n")
    _write(nested, f"{APP}/src/pkg/prompts/extract@v1.md", "Suggest a diagnosis for the patient.\n")
    _write(nested, f"{APP}/docs/leak.md", f"mail {EMAIL}\n")
    _write(nested, f"{APP}/docs/notes.md", "Suggest a diagnosis.\n")
    found = _run(nested)
    assert _fails(found, "GDPR-10") and _fails(found, "GDPR-02")
    assert [f.where for f in _fails(found, "MDR-02")] == [f"{APP}/src/pkg/prompts/extract@v1.md:1"]


def test_trace_content_on_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/t.py", "s = dict(include_content=True)\n")
    assert _fails(_run(repo, "gdpr"), "GDPR-04")


def test_pii_outside_synthetic_fails_but_synthetic_passes(repo: Path) -> None:
    _write(repo, f"{APP}/data/synthetic/ok.txt", f"mail {EMAIL}\n")
    assert not _fails(_run(repo, "gdpr"), "GDPR-02")
    _write(repo, f"{APP}/docs/leak.md", f"mail {EMAIL}\n")
    assert _fails(_run(repo, "gdpr"), "GDPR-02")


def test_unknown_endpoint_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/u.py", 'URL = "https://api.openai.com/v1"\n')
    assert _fails(_run(repo, "gdpr"), "GDPR-06")


def test_models_loader_error_is_a_finding(repo: Path) -> None:
    (repo / "models.yaml").write_text("routes:\n  cloud: {base_url: x, zdr: false}\n")
    found = _fails(_run(repo, "gdpr"), "GDPR-06")
    assert found and "zdr" in found[0].detail


def test_free_text_logging_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/l.py", 'logger.info(f"got {referral}")\n')
    assert _fails(_run(repo, "gdpr"), "GDPR-07")


def test_clinical_advice_in_prompt_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/prompts/extract@v1.md", "Suggest a diagnosis for the patient.\n")
    assert _fails(_run(repo, "mdr"), "MDR-02")


def test_unversioned_prompt_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/prompts/extract.md", "List elements.\n")
    assert _fails(_run(repo, "mdr"), "MDR-03")


def test_medical_purpose_true_fails(repo: Path) -> None:
    p = repo / APP / "spec/regulations.yaml"
    p.write_text(p.read_text().replace("medical_purpose: false", "medical_purpose: true"))
    assert _fails(_run(repo, "mdr"), "MDR-01")


def test_unknown_regulation_and_untraced_requirement_fail(repo: Path) -> None:
    p = repo / APP / "spec/regulations.yaml"
    p.write_text(p.read_text().replace("{id: pdl,", "{id: hipaa,").replace("met_by: [A-M1]}", "met_by: [A-M9]}", 1))
    details = [f.detail for f in _fails(_run(repo, "gdpr"), "GDPR-01")]
    assert "unknown regulation id hipaa" in details and "gdpr: met_by A-M9 not in requirements" in details


def test_code_without_audit_or_fallback_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/core.py", "def run() -> None: ...\n")
    found = _run(repo)
    assert _fails(found, "PDL-01") and _fails(found, "NIS2-01") and _fails(found, "AIA-03")


def test_scaffold_stage_skips_code_rules_until_the_build(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/core.py", "def run() -> None: ...\n")
    p = repo / APP / "spec/regulations.yaml"
    p.write_text(p.read_text() + "stage: scaffold\n")
    found = {f.rule: f for f in _run(repo)}
    assert found["PDL-01"].status == "SKIP" and found["PDL-01"].detail.startswith("stage scaffold")
    assert found["AIA-03"].status == "SKIP"
    p.write_text(p.read_text().replace("stage: scaffold", "stage: build"))
    assert _fails(_run(repo), "PDL-01")


def test_secret_in_code_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/k.py", 'KEY = "sk-or-v1-' + "a" * 40 + '"\n')
    assert _fails(_run(repo, "nis2"), "NIS2-02")


def test_unconfigured_gateway_fails_with_the_key_to_set(repo: Path) -> None:
    (repo / "regkit.toml").write_text('[project]\napps = ["app"]\n')
    found = _fails(_run(repo, "gdpr"), "GDPR-03")
    assert found and "gateway_client" in found[0].detail


def test_unknown_config_key_is_refused(repo: Path) -> None:
    (repo / "regkit.toml").write_text('[project]\napps = ["app"]\n[regcheck]\ngatway = "x"\n')
    with pytest.raises(ValueError, match="unknown keys gatway"):
        Config.for_root(repo)


def test_missing_regulations_file_fails(repo: Path) -> None:
    (repo / APP / "spec/regulations.yaml").unlink()
    assert _run(repo)[0].rule == "CASE-01"


def test_undeclared_regulation_is_skipped(repo: Path) -> None:
    p = repo / APP / "spec/regulations.yaml"
    p.write_text("\n".join(line for line in p.read_text().splitlines() if "id: pdl" not in line))
    assert _run(repo, "pdl")[0].status == "SKIP"


def test_written_answer_turns_review_into_answered(repo: Path) -> None:
    assert {f.status for f in _run(repo, "gdpr") if f.rule == "GDPR-08"} == {"REVIEW"}
    _write(repo, f"{APP}/docs/reg-review.md", "| GDPR-08 | Send needs a click; see app/src/send.py:12 |\n")
    _write(repo, f"{APP}/docs/x.md", "| GDPR-09 | no |\n")
    found = {f.rule: f.status for f in _run(repo, "gdpr")}
    assert found["GDPR-08"] == "ANSWERED" and found["GDPR-09"] == "REVIEW"


def test_cli_lists_findings_and_never_claims_compliance(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--reg", "mdr", "--app", APP, "--root", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "PASS     MDR-01" in out and "is not a compliance statement" in out
    assert main(["--app", "nope", "--root", str(repo)]) == 2


def test_cli_exit_code_is_1_on_a_failure(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/bad.py", "import openai\n")
    assert main(["--reg", "gdpr", "--root", str(repo)]) == 1


def test_skill_files_match_the_registry() -> None:
    from regkit_regcheck import skills

    assert skills.stale() == []
    assert set(skills.META) == set(REGISTRY)


def test_reference_tables_list_exactly_the_registry_ids() -> None:
    import re

    from regkit_regcheck import skills

    for reg, rules in REGISTRY.items():
        text = (skills.SKILLS / reg / "references/rules.md").read_text(encoding="utf-8")
        assert set(re.findall(r"^\| ([A-Z0-9]+-\d+) \|", text, re.M)) == {r.id for r in rules}, reg


def _tie(root: Path, mapping: str) -> None:
    p = root / APP / "spec/regulations.yaml"
    p.write_text(p.read_text() + f"built_by: {mapping}\n")


def test_rule_tied_to_a_requirement_skips_until_that_requirement_has_a_test(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/core.py", "def run() -> None: ...\n")
    _tie(repo, "{PDL-01: A-M1, AIA-04: A-M1}")
    found = {f.rule: f for f in _run(repo)}
    assert found["PDL-01"].status == "SKIP" and found["PDL-01"].detail.startswith("not built yet: A-M1")
    assert found["AIA-04"].status == "SKIP" and found["NIS2-01"].status == "FAIL"
    test_code = 'import pytest\n\n\n@pytest.mark.req("A-M1")\ndef test_a() -> None: ...\n'
    _write(repo, f"{APP}/tests/test_core.py", test_code)
    assert _fails(_run(repo), "PDL-01") and _fails(_run(repo), "AIA-04")
    _write(repo, f"{APP}/src/pkg/core.py", "from x import AuditWriter\n\n\ndef run() -> None: AuditWriter()\n")
    assert not _fails(_run(repo), "PDL-01")


def test_rule_tied_to_an_unknown_requirement_fails(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/core.py", "def run() -> None: ...\n")
    _tie(repo, "{PDL-01: A-M9}")
    found = _fails(_run(repo, "pdl"), "PDL-01")
    assert found and "A-M9" in found[0].detail


def test_presence_checks_ignore_comments_and_docstrings(repo: Path) -> None:
    _write(repo, f"{APP}/src/pkg/core.py", '"""Uses AuditWriter."""\n\n# degraded path: AuditWriter\nX = 1\n')
    (repo / "demo_gate/client.py").write_text('"""find_pii( and PiiRefusedError."""\n# find_pii( PiiRefusedError\n')
    (repo / "demo_gate/tracing.py").write_text("# include_content=False\nX = 1\n")
    found = _run(repo)
    for rule in ("PDL-01", "NIS2-01", "GDPR-03", "GDPR-04"):
        assert _fails(found, rule), rule
