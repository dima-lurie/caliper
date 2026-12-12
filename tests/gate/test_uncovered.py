import json
import subprocess
import sys
from pathlib import Path

import pytest

from caliper.gate.uncovered import execute
from tests.support import git, write_settings


def report(tmp_path: Path, files: dict[str, tuple[int, int]]) -> str:
    path = tmp_path / "coverage.json"
    entries = {
        name: {"summary": {"num_statements": statements, "covered_lines": covered}}
        for name, (statements, covered) in files.items()
    }
    path.write_text(json.dumps({"meta": {}, "files": entries}), encoding="utf-8")
    return str(path)


def test_a_report_where_every_file_ran_passes(tmp_path):
    assert execute([report(tmp_path, {"a.py": (10, 1), "b.py": (4, 4)})]) == {"ok": True, "files": 2}


def test_a_file_without_statements_is_not_uncovered(tmp_path):
    assert execute([report(tmp_path, {"__init__.py": (0, 0)})])["ok"] is True


def test_every_file_at_zero_is_named(tmp_path):
    reply = execute([report(tmp_path, {"b.py": (3, 0), "a.py": (5, 5), "c.py": (1, 0)})])
    assert reply["ok"] is False
    assert reply["error"] == "uncovered"
    assert reply["uncovered"] == ["b.py", "c.py"]
    assert "Add a test" in reply["hint"]


@pytest.mark.parametrize("argv", [[], ["a.json", "b.json"], ["--report", "a.json"]])
def test_anything_but_one_report_is_refused(argv):
    assert execute(argv)["error"] == "usage"


def test_a_missing_report_is_refused(tmp_path):
    assert execute([str(tmp_path / "none.json")])["error"] == "no_file"


@pytest.mark.parametrize("content", ["not json", "[]", '{"files": []}', '{"files": {"a.py": {}}}'])
def test_a_report_not_in_coverage_form_is_refused(tmp_path, content):
    path = tmp_path / "coverage.json"
    path.write_text(content, encoding="utf-8")
    assert execute([str(path)])["error"] == "unreadable"


def test_a_crash_is_an_internal_error(tmp_path):
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps({"files": {"a.py": {"summary": {"num_statements": "x", "covered_lines": 0}}}}))
    reply = execute([str(path)])
    assert reply["error"] == "internal"
    assert "caliper" in reply["hint"]


def test_the_script_prints_the_reply_and_exits_1_on_a_refusal(tmp_path):
    # A repo of its own: caliper's own pins its last release, which the code under test need not be.
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    write_settings(repo)
    done = subprocess.run(
        [sys.executable, "-m", "caliper", "gate", "uncovered", report(tmp_path, {"a.py": (2, 0)})],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 1
    assert json.loads(done.stdout)["uncovered"] == ["a.py"]
