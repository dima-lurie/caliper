import os
from pathlib import Path

import pytest

from caliper.core import cli, setup
from caliper.core.setup import MARK, execute
from tests.support import git, write_settings

pytestmark = pytest.mark.usefixtures("isolated_git", "isolated_claude")

SHIPPED = {item.target for item in setup.shipped()}


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    folder = tmp_path / "repo"
    folder.mkdir()
    git(folder, "init", "-q", "-b", "main")
    write_settings(folder)
    return folder


def test_it_writes_every_shipped_file_with_the_mark(repo: Path) -> None:
    result = execute([], repo, "1.2.3")

    assert result["ok"] is True
    assert set(result["written"]) == SHIPPED
    for target in SHIPPED:
        assert f"caliper 1.2.3 {MARK}" in "".join((repo / target).read_text().splitlines(keepends=True)[:2]), target


def test_what_it_writes_covers_each_piece(repo: Path) -> None:
    execute([], repo, "1.2.3")

    for target in (
        ".githooks/pre-commit",
        ".githooks/commit-msg",
        ".githooks/pytest",
        ".githooks/isolate.sh",
        ".github/workflows/issue-link.yml",
        ".github/workflows/release.yml",
        ".github/workflows/tests.yml",
        ".github/ISSUE_TEMPLATE/ask.yml",
        ".github/pull_request_template.md",
        "agent-contracts/core.md",
        "agent-contracts/agreements.md",
        ".caliper.example.toml",
    ):
        assert (repo / target).is_file(), target


def test_a_hook_keeps_its_shebang_first_and_is_executable(repo: Path) -> None:
    execute([], repo, "1.2.3")

    hook = repo / ".githooks" / "commit-msg"
    assert hook.read_text().startswith("#!/bin/sh\n# caliper 1.2.3 ")
    assert os.access(hook, os.X_OK)


def test_the_placeholders_are_filled_from_the_version_and_the_settings(repo: Path) -> None:
    execute([], repo, "1.2.3")

    release = (repo / ".github" / "workflows" / "release.yml").read_text()
    assert "paths: [plugin/.claude-plugin/plugin.json]" in release
    assert 'uv tool install "git+https://github.com/dima-lurie/caliper@caliper--v1.2.3"' in release
    for target in SHIPPED:
        assert "@caliper." not in (repo / target).read_text(), target


def test_it_pins_its_version_and_points_git_at_the_hooks(repo: Path) -> None:
    result = execute([], repo, "1.2.3")

    assert result["pinned"] is True
    assert '[caliper]\nversion = "1.2.3"' in (repo / ".caliper.toml").read_text().replace(
        "# The release of caliper the repo runs on; caliper repo setup writes it.\n", ""
    )
    assert git(repo, "config", "core.hooksPath") == ".githooks"


def test_the_pin_it_writes_is_the_one_the_commands_accept(repo: Path) -> None:
    execute([], repo, cli.version())

    assert cli.pinned(repo) is None


def test_a_second_run_changes_nothing(repo: Path) -> None:
    execute([], repo, "1.2.3")

    result = execute([], repo, "1.2.3")

    assert set(result["unchanged"]) == SHIPPED
    assert result["written"] == result["updated"] == result["kept"] == []
    assert result["pinned"] is False


def test_another_version_updates_the_marked_files_and_the_pin(repo: Path) -> None:
    execute([], repo, "1.2.3")

    result = execute([], repo, "1.3.0")

    assert set(result["updated"]) == SHIPPED
    assert result["pinned"] is True
    assert 'version = "1.3.0"' in (repo / ".caliper.toml").read_text()


def test_a_file_without_the_mark_is_the_repos_own_and_is_kept(repo: Path) -> None:
    ask = repo / ".github" / "ISSUE_TEMPLATE" / "ask.yml"
    ask.parent.mkdir(parents=True)
    ask.write_text("name: Ask\n# my own\n")

    result = execute([], repo, "1.2.3")

    assert ".github/ISSUE_TEMPLATE/ask.yml" in result["kept"]
    assert ask.read_text() == "name: Ask\n# my own\n"


def test_arguments_are_refused(repo: Path) -> None:
    result = execute(["--force"], repo, "1.2.3")

    assert result["error"] == "usage"
    assert not (repo / ".githooks").exists()


def test_settings_without_a_release_table_are_refused_before_anything_is_written(repo: Path) -> None:
    (repo / ".caliper.toml").write_text('[repo]\nowner = "octocat"\nproject = 7\n')

    result = execute([], repo, "1.2.3")

    assert result["error"] == "bad_settings"
    assert result["field"] == "release"
    assert not (repo / ".githooks").exists()


def test_a_crash_is_reported_as_internal(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def crash() -> list[setup.Shipped]:
        raise OSError("disk")

    monkeypatch.setattr(setup, "shipped", crash)

    result = execute([], repo, "1.2.3")

    assert result["error"] == "internal"
    assert "caliper" in result["hint"]
