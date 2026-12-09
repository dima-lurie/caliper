import json
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

HOOK = Path(__file__).parents[3] / "plugin" / "hooks" / "requirements.sh"
# The system tools the hook uses, and nothing else: each test adds the fakes it needs, so a tool the machine
# happens to have (gh is in /usr/bin on GitHub's runners) never reaches the hook.
SYSTEM_TOOLS = ("sh", "sed", "awk", "sort", "tr", "head", "uname", "dirname", "pwd")

GOOD = {
    "uvx": "#!/bin/sh\nexit 0\n",
    "git": """#!/bin/sh
case "$*" in
  *core.hooksPath*) echo "${FAKE_HOOKS-.githooks}" ;;
  *user.name*) echo "${FAKE_NAME-Ada}" ;;
  *user.email*) echo "${FAKE_EMAIL-ada@example.com}" ;;
esac
""",
    "gh": """#!/bin/sh
case "$*" in
  "auth token") [ -z "$FAKE_LOGGED_OUT" ] && echo tok || exit 1 ;;
  "api -i user") printf 'HTTP/2.0 200 OK\\r\\nX-Oauth-Scopes: %s\\r\\n\\r\\n' "${FAKE_SCOPES-gist, project, repo}" ;;
esac
""",
    "claude": '#!/bin/sh\necho "${FAKE_CLAUDE-2.1.335} (Claude Code)"\n',
}


def tool(folder: Path, name: str, text: str) -> None:
    (folder / name).write_text(text)
    (folder / name).chmod((folder / name).stat().st_mode | stat.S_IEXEC)


@pytest.fixture
def bin_dir(tmp_path: Path) -> Path:
    folder = tmp_path / "bin"
    folder.mkdir()
    for name in SYSTEM_TOOLS:
        found = shutil.which(name)
        assert found, name
        (folder / name).symlink_to(found)
    return folder


def run(bin_dir: Path, cwd: Path, fakes: dict[str, str] | None = None, /, **env: str) -> dict | None:
    for name, text in (GOOD if fakes is None else fakes).items():
        tool(bin_dir, name, text)
    result = subprocess.run(
        ["sh", str(HOOK)],
        input=json.dumps({"session_id": "s", "cwd": str(cwd), "hook_event_name": "SessionStart"}),
        env={"PATH": str(bin_dir), "CLAUDE_PLUGIN_ROOT": "/plugin", **env},
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout) if result.stdout else None


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    folder = tmp_path / "repo"
    (folder / "sub").mkdir(parents=True)
    (folder / ".caliper.toml").write_text('[caliper]\nversion = "0.2.0"\n')
    return folder


def note(reply: dict | None) -> str:
    assert reply is not None
    assert reply["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    assert reply["systemMessage"] in reply["hookSpecificOutput"]["additionalContext"]
    return reply["systemMessage"]


def test_all_well_in_a_caliper_repo_says_nothing(bin_dir: Path, repo: Path) -> None:
    assert run(bin_dir, repo / "sub") is None


def test_all_well_outside_a_caliper_repo_says_nothing_and_asks_no_scopes(bin_dir: Path, tmp_path: Path) -> None:
    assert run(bin_dir, tmp_path, FAKE_SCOPES="repo") is None


@pytest.mark.parametrize(
    ("missing", "says"),
    [("uvx", "uv is not installed"), ("git", "git is not installed"), ("gh", "gh, is not installed")],
)
def test_a_missing_tool_is_named_with_its_fix(bin_dir: Path, tmp_path: Path, missing: str, says: str) -> None:
    message = note(run(bin_dir, tmp_path, {k: v for k, v in GOOD.items() if k != missing}))

    assert says in message
    assert message.count("\n- ") == 1


@pytest.mark.parametrize(
    ("env", "says"),
    [
        ({"FAKE_LOGGED_OUT": "1"}, "gh auth login"),
        ({"FAKE_NAME": ""}, "user.name or user.email"),
        ({"FAKE_EMAIL": ""}, "user.name or user.email"),
    ],
)
def test_a_setup_gap_is_named_with_its_fix(bin_dir: Path, tmp_path: Path, env: dict[str, str], says: str) -> None:
    assert says in note(run(bin_dir, tmp_path, None, **env))


@pytest.mark.parametrize(
    ("env", "says"),
    [
        ({"FAKE_HOOKS": ""}, "git config core.hooksPath .githooks"),
        ({"FAKE_SCOPES": "gist, repo"}, "gh auth refresh -s project"),
        ({"FAKE_CLAUDE": "2.1.300"}, "update Claude Code"),
    ],
)
def test_in_a_caliper_repo_its_own_needs_are_checked(bin_dir: Path, repo: Path, env: dict[str, str], says: str) -> None:
    assert says in note(run(bin_dir, repo / "sub", None, **env))


@pytest.mark.parametrize("scopes", ["", "project", "repo, project, gist"])
def test_a_token_with_the_project_scope_or_no_list_of_scopes_passes(bin_dir: Path, repo: Path, scopes: str) -> None:
    assert run(bin_dir, repo, FAKE_SCOPES=scopes) is None


def test_a_newer_claude_code_passes(bin_dir: Path, repo: Path) -> None:
    assert run(bin_dir, repo, FAKE_CLAUDE="2.10.0") is None


def test_a_caliper_ahead_of_the_plugins_is_named(bin_dir: Path, repo: Path) -> None:
    tool(bin_dir, "caliper", "#!/bin/sh\n")

    assert f"({bin_dir}/caliper)" in note(run(bin_dir, repo))


def test_the_plugins_own_caliper_passes(bin_dir: Path, repo: Path, tmp_path: Path) -> None:
    plugin = tmp_path / "plugin"
    (plugin / "bin").mkdir(parents=True)
    tool(plugin / "bin", "caliper", "#!/bin/sh\n")

    assert run(bin_dir, repo, PATH=f"{bin_dir}:{plugin / 'bin'}", CLAUDE_PLUGIN_ROOT=str(plugin)) is None


def test_several_problems_make_one_note(bin_dir: Path, repo: Path) -> None:
    message = note(run(bin_dir, repo, {"git": GOOD["git"]}, FAKE_HOOKS=""))

    assert message.startswith("caliper: some of what it needs is missing.")
    assert message.count("\n- ") == 3  # uv, gh and the hooks path; with no claude, its version is not judged
    assert "Claude Code" not in message


def test_a_quote_in_a_path_keeps_the_reply_json(bin_dir: Path, repo: Path) -> None:
    odd = bin_dir.parent / 'odd"dir'
    odd.mkdir()
    tool(odd, "caliper", "#!/bin/sh\n")

    reply = run(bin_dir, repo, PATH=f"{odd}:{bin_dir}")

    assert 'odd"dir/caliper' in note(reply)


def test_without_a_cwd_it_checks_its_own_folder(bin_dir: Path, tmp_path: Path) -> None:
    for name, text in GOOD.items():
        tool(bin_dir, name, text)
    result = subprocess.run(
        ["sh", str(HOOK)], input="{}", env={"PATH": str(bin_dir)}, cwd=tmp_path,
        capture_output=True, text=True, check=False, timeout=10,
    )  # fmt: skip

    assert result.returncode == 0
    assert not result.stdout
