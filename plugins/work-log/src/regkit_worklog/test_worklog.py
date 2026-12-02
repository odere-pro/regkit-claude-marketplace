"""Outcome tests for the work log CLI. pii-scan: synthetic"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from regkit_worklog.__main__ import main
from regkit_worklog.config import Config
from regkit_worklog.report import active_minutes, hours
from regkit_worklog.store import Activity, Event, Measured, read

pytestmark = pytest.mark.req("WORK-LOG")
REQS = """# Requirements

| ID | Requirement | Done when | Verify |
|---|---|---|---|
| A-M1 | Read input | loads | test |
| A-M2 | Score it | threshold | eval |
| A-S1 | Page | shown | demo |
"""
ROW = ["--app", "app", "--ref", "A-M1", "--task", "status per element", "--tool", "Claude Code", "--asked"]
ROW += ["extract prompt v1", "--got", "Please assess read as present", "--decision", "changed", "--why"]
ROW += ["added a prompt example", "--minutes", "12"]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "regkit.toml").write_text('[project]\napps = ["app"]\n')
    (tmp_path / "app/spec").mkdir(parents=True)
    (tmp_path / "app/spec/2-requirements.md").write_text(REQS)
    return tmp_path


def _run(repo: Path, *args: str) -> int:
    return main(["--root", str(repo), *args])


def _ts(minute: int) -> str:
    return f"2026-12-02T10:{minute:02d}:00+00:00"


def test_row_is_rendered_in_the_template_with_reflection_and_hours(repo: Path) -> None:
    assert _run(repo, "add", *ROW, "--ai-wrong", "called a vague question present", "--not-delegated", "labels") == 0
    assert _run(repo, "reflect", "--helped", "scaffolding", "--misled", "a vague label", "--next", "more cases") == 0
    assert _run(repo, "render", "--app", "app") == 0
    md = (repo / "app/docs/ai-work-log.md").read_text()
    assert "| 1 | A-M1: status per element | Claude Code |" in md and "changed: added a prompt example" in md
    assert "- A-M1: called a vague question present" in md and "- A-M1: labels" in md
    assert "**Where did AI help most?** scaffolding" in md
    assert "**What would you do differently with another 3 hours?** more cases" in md
    assert "- Total: 0 min (0.0 h)." in md


def test_status_reports_prep_build_total_trace_and_gaps(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _run(repo, "add", *ROW)
    _run(repo, "status", "--app", "app")
    out = capsys.readouterr().out
    assert "build     0 min of 180" in out and "musts     traced 0 of 2; eval not run 0" in out
    assert "gap       no row says where AI was wrong" in out and "gap       no reflection yet" in out
    assert "minutes   A-M1 12" in out


@pytest.mark.parametrize(
    ("change", "reason"),
    [(("--ref", "R-X9"), "ref must be"), (("--app", "other"), "app must be"), (("--minutes", "900"), "less than")],
)
def test_bad_rows_are_refused(
    repo: Path, change: tuple[str, str], reason: str, capsys: pytest.CaptureFixture[str]
) -> None:
    args = list(ROW)
    args[args.index(change[0]) + 1] = change[1]
    assert _run(repo, "add", *args) == 2
    assert reason in capsys.readouterr().out
    assert not (repo / "docs/work-log.jsonl").exists()


def test_personal_data_is_refused_in_rows_and_reflections(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    args = list(ROW)
    args[args.index("--got") + 1] = "mail " + "a.person" + "@example.se"
    assert _run(repo, "add", *args) == 2
    assert _run(repo, "reflect", "--helped", "ring 070-123 " + "45 67", "--misled", "x", "--next", "y") == 2
    assert capsys.readouterr().out.count("personal data") == 2


def test_unknown_app_and_unknown_setting_are_refused(repo: Path) -> None:
    assert _run(repo, "status", "--app", "nope") == 2
    (repo / "regkit.toml").write_text('[project]\napps = ["app"]\n[worklog]\nbudget = 1\n')
    with pytest.raises(ValueError, match="unknown keys budget"):
        Config.for_root(repo)


def test_unknown_minutes_show_a_dash_not_a_number(repo: Path) -> None:
    args = list(ROW)
    i = args.index("--minutes")
    del args[i : i + 2]
    assert _run(repo, "add", *args) == 0 and _run(repo, "render", "--app", "app") == 0
    assert "| changed: added a prompt example | - |" in (repo / "app/docs/ai-work-log.md").read_text()


def test_active_minutes_skip_breaks() -> None:
    assert active_minutes([_ts(0), _ts(10), _ts(40), _ts(45)], 20) == 15


def test_prep_and_build_split_at_the_last_start(repo: Path) -> None:
    cfg = Config.for_root(repo)
    events = [
        Activity(kind="activity", ts=_ts(0)),
        Activity(kind="activity", ts=_ts(15)),
        Activity(kind="start", ts=_ts(30)),
        Activity(kind="activity", ts=_ts(42)),
    ]
    h = hours(cfg, events)
    assert (h.prep, h.build, h.total) == (15, 12, 27)
    measured: list[Event] = [*events, Measured(source="claude-sessions", minutes=400, until=_ts(30))]
    assert hours(cfg, measured).prep == 400 and "claude-sessions" in hours(cfg, measured).prep_source


def test_activity_goes_to_its_own_file_and_rows_to_the_log(repo: Path) -> None:
    from regkit_worklog.store import append

    cfg = Config.for_root(repo)
    append(cfg, Activity(kind="activity", ts=_ts(5)))
    append(cfg, Activity(kind="start", ts=_ts(9)))
    append(cfg, Activity(kind="activity", ts=_ts(1)))
    log = [json.loads(x)["kind"] for x in (repo / "docs/work-log.jsonl").read_text().splitlines()]
    assert log == ["start"]
    assert (repo / "out/worklog-activity.jsonl").read_text().count('"activity"') == 2
    assert [(e.kind, e.ts) for e in read(cfg)] == [("activity", _ts(1)), ("activity", _ts(5)), ("start", _ts(9))]


def test_sessions_measures_prep_from_timestamps_only(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from regkit_worklog.sessions import slug

    folder = repo / "home/.claude/projects" / slug(repo)
    folder.mkdir(parents=True)
    lines = [{"timestamp": "2026-12-01T09:00:00.000Z", "message": "secret text"}]
    lines += [{"timestamp": "2026-12-01T09:25:00.000Z"}, {"no": "ts"}, {"timestamp": "2026-12-01T09:40:00.000Z"}]
    (folder / "s1.jsonl").write_text("\n".join(json.dumps(x) for x in lines) + "\nnot json\n")
    assert _run(repo, "sessions", "--home", str(repo / "home"), "--record") == 0
    out = capsys.readouterr().out
    assert "sessions  15 min active" in out and "secret" not in out
    assert hours(Config.for_root(repo), read(Config.for_root(repo))).prep == 15


def test_trace_writes_the_ac_report(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "app/test_x.py").write_text('import pytest\npytestmark = pytest.mark.req("A-M1")\n')
    assert _run(repo, "trace", "--app", "app", "--strict") == 1
    text = (repo / "out/app-ac-report.md").read_text()
    assert "| A-M1 | test | 1 | - | traced |" in text and "| A-M2 | eval | 0 | - | not built |" in text
    assert "| A-S1 | demo | 0 | - | demo only |" in text
    (repo / "app/eval").mkdir()
    (repo / "app/eval/thresholds.yaml").write_text("recall: {min: 0.9, req: A-M2}\n")
    assert _run(repo, "trace", "--app", "app", "--strict") == 0


def test_trace_finds_tests_in_a_project_under_a_skip_folder(tmp_path: Path) -> None:
    root = tmp_path / ".venv/proj"
    (root / "app/spec").mkdir(parents=True)
    (root / "regkit.toml").write_text('[project]\napps = ["app"]\n')
    (root / "app/spec/2-requirements.md").write_text(REQS)
    (root / "app/test_x.py").write_text('import pytest\npytestmark = pytest.mark.req("A-M1")\n')
    (root / "app/.venv").mkdir()
    (root / "app/.venv/test_y.py").write_text('import pytest\npytestmark = pytest.mark.req("A-M2")\n')
    assert _run(root, "trace", "--app", "app") == 0
    text = (root / "out/app-ac-report.md").read_text()
    assert "| A-M1 | test | 1 | - | traced |" in text and "| A-M2 | eval | 0 | - | not built |" in text


def test_trace_shows_eval_not_run_until_eval_results_exist(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "app/eval").mkdir()
    (repo / "app/eval/thresholds.yaml").write_text("recall: {min: 0.9, req: A-M2}\n")
    assert _run(repo, "trace", "--app", "app") == 0
    text = (repo / "out/app-ac-report.md").read_text()
    assert "| A-M2 | eval | 0 | yes | eval not run |" in text and "eval not run: 1." in text
    capsys.readouterr()
    _run(repo, "status", "--app", "app")
    assert "musts     traced 0 of 2; eval not run 1" in capsys.readouterr().out
    (repo / "app/eval/RESULTS.md").write_text(_results(("recall", "A-M2", "PASS")))
    assert _run(repo, "trace", "--app", "app") == 0
    assert "| A-M2 | eval | 0 | yes | traced |" in (repo / "out/app-ac-report.md").read_text()


THRESHOLDS = "recall: {min: 0.9, req: A-M2}\nfalse_alarms: {max: 0.2, req: A-M2}\nkappa: {min: 0.6, req: A-M3}\n"
REQS_TEST_EVAL = REQS.replace("| A-S1 |", "| A-M3 | Label | agree | test + eval |\n| A-S1 |")


def _results(*rows: tuple[str, str, str]) -> str:
    lines = ["# Eval results: app", "", "## Thresholds", "", "| Metric | Req | Target | Value | Status |"]
    lines += ["|---|---|---|---|---|", *(f"| {m} | {r} | >= 0.9 | 0.950 | {st} |" for m, r, st in rows), ""]
    return "\n".join(lines) + "\n"


def _trace_row(repo: Path, rid: str) -> str:
    text = (repo / "out/app-ac-report.md").read_text()
    return next(line for line in text.splitlines() if line.startswith(f"| {rid} |"))


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        (("NO DATA", "NO DATA"), "eval no data"),
        (("PASS", "NO DATA"), "eval no data"),
        (("PASS", "FAIL"), "eval failed"),
        (("NO DATA", "FAIL"), "eval failed"),
        (("PASS", "REPORT"), "traced"),
        ((), "eval not run"),
    ],
)
def test_trace_status_follows_each_threshold_in_the_eval_results(
    repo: Path, statuses: tuple[str, ...], expected: str
) -> None:
    (repo / "app/eval").mkdir()
    (repo / "app/eval/thresholds.yaml").write_text(THRESHOLDS)
    rows = [(m, "A-M2", st) for m, st in zip(("recall", "false_alarms"), statuses, strict=False)]
    (repo / "app/eval/RESULTS.md").write_text(_results(*rows, ("kappa", "A-M3", "PASS")))
    assert _run(repo, "trace", "--app", "app") == 0
    assert _trace_row(repo, "A-M2").endswith(f"| {expected} |")


def test_threshold_row_for_several_requirements_counts_for_each(repo: Path) -> None:
    (repo / "app/eval").mkdir()
    (repo / "app/eval/thresholds.yaml").write_text("recall: {min: 0.9, req: [A-M2, A-M3]}\n")
    (repo / "app/eval/RESULTS.md").write_text(_results(("recall", "A-M2, A-M3", "FAIL")))
    _run(repo, "trace", "--app", "app")
    assert _trace_row(repo, "A-M2").endswith("| eval failed |")


def test_test_plus_eval_is_traced_only_with_a_test_and_passing_thresholds(repo: Path) -> None:
    (repo / "app/spec/2-requirements.md").write_text(REQS_TEST_EVAL)
    (repo / "app/eval").mkdir()
    (repo / "app/eval/thresholds.yaml").write_text(THRESHOLDS)
    (repo / "app/eval/RESULTS.md").write_text(_results(("kappa", "A-M3", "PASS")))
    _run(repo, "trace", "--app", "app")
    assert _trace_row(repo, "A-M3") == "| A-M3 | test + eval | 0 | yes | not built |"
    (repo / "app/test_x.py").write_text('import pytest\npytestmark = pytest.mark.req("A-M3")\n')
    (repo / "app/eval/RESULTS.md").write_text(_results(("kappa", "A-M3", "NO DATA")))
    _run(repo, "trace", "--app", "app")
    assert _trace_row(repo, "A-M3") == "| A-M3 | test + eval | 1 | yes | eval no data |"
    (repo / "app/eval/RESULTS.md").write_text(_results(("kappa", "A-M3", "PASS")))
    _run(repo, "trace", "--app", "app")
    assert _trace_row(repo, "A-M3") == "| A-M3 | test + eval | 1 | yes | traced |"


def test_eval_requirement_counts_its_tests_before_a_threshold_exists(repo: Path) -> None:
    (repo / "app/test_x.py").write_text('import pytest\npytestmark = pytest.mark.req("A-M2")\n')
    assert _run(repo, "trace", "--app", "app", "--strict") == 1
    assert _trace_row(repo, "A-M2") == "| A-M2 | eval | 1 | - | no threshold |"


def test_trace_writes_to_out_and_prints_the_table(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(repo, "trace", "--app", "app") == 0
    assert "| A-S1 | demo | 0 | - | demo only |" in capsys.readouterr().out
    assert (repo / "out/app-ac-report.md").is_file() and not (repo / "app/docs/ac-report.md").exists()
