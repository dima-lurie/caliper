"""plugin/hooks/contracts.sh, run as Claude Code runs it: a command with its args, the hook's input on stdin."""

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

PLUGIN = Path(__file__).parents[3] / "plugin"
HOOK = PLUGIN / "hooks" / "contracts.sh"
MARK = (
    "<!-- caliper 0.9.0 wrote this file (caliper repo setup); to keep your own copy, edit it and delete this line. -->"
)


def run(project: Path, event: str = "SessionStart", slot: int = 1, slots: int = 5) -> dict[str, Any] | None:
    result = subprocess.run(
        [str(HOOK), event, str(slot), str(slots)],
        input="{}",
        capture_output=True,
        text=True,
        check=True,
        env={"PATH": "/usr/bin:/bin", "CLAUDE_PROJECT_DIR": str(project)},
    )
    return json.loads(result.stdout) if result.stdout else None


def context(reply: dict[str, Any] | None) -> str:
    assert reply is not None
    return reply["hookSpecificOutput"]["additionalContext"]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def contracts(repo: Path, files: dict[str, bytes], index: str | None = None) -> None:
    folder = repo / ".caliper" / "contracts"
    folder.mkdir(parents=True)
    index = index if index is not None else "# index\n\n" + "".join(f"@contracts/{n}\n" for n in files)
    (repo / ".caliper" / "CONTRACTS.md").write_text(f"{MARK}\n{index}")
    for name, data in files.items():
        (folder / name).write_bytes(f"{MARK}\n".encode() + data)


def rule(n: int, size: int) -> bytes:
    return f"## E{n}. Rule {n}\n\n- {'z' * size}\n\n".encode()


def test_outside_a_repo_with_contracts_it_says_nothing(tmp_path: Path, repo: Path) -> None:
    assert run(tmp_path) is None
    assert run(repo) is None


def test_the_contracts_load_whole_and_without_marks(repo: Path) -> None:
    contracts(repo, {"a.md": rule(1, 10), "b.md": b'Say "hi" \\ there\n'})
    reply = run(repo, "SubagentStart")
    assert reply is not None
    assert reply["hookSpecificOutput"]["hookEventName"] == "SubagentStart"
    text = context(reply)
    assert text.startswith("caliper's contracts, part 1 of 1:")
    assert "wrote this file" not in text
    assert "@contracts" not in text
    assert "## E1. Rule 1" in text
    assert 'Say "hi" \\ there' in text
    assert run(repo, slot=2) is None


def test_large_contracts_are_cut_at_rule_boundaries_under_the_cap(repo: Path) -> None:
    contracts(repo, {"a.md": b"".join(rule(n, 3000) for n in range(1, 7))})
    texts = [context(r) for k in range(1, 6) if (r := run(repo, slot=k)) is not None]
    assert len(texts) == 3
    assert all(len(t) < 9500 for t in texts)
    assert all(f"## E{n}. Rule {n}" in "".join(texts) for n in range(1, 7))


def test_parts_beyond_the_slots_are_named(repo: Path) -> None:
    contracts(repo, {"a.md": b"".join(rule(n, 8000) for n in range(1, 4))})
    assert "Parts 3 to 3 of caliper's contracts did not fit" in context(run(repo, slot=2, slots=2))


def test_a_path_that_leaves_caliper_or_cannot_be_read_says_so(repo: Path) -> None:
    contracts(repo, {"a.md": rule(1, 10)}, index="@contracts/a.md\r\n@../../secret.md\n@contracts/missing.md\n")
    (repo / "secret.md").write_text("SECRET\n")
    text = context(run(repo))
    assert "## E1. Rule 1" in text
    assert "SECRET" not in text
    assert "../../secret.md, named in .caliper/CONTRACTS.md, leaves .caliper/" in text
    assert "contracts/missing.md, named in .caliper/CONTRACTS.md, could not be read" in text


def test_control_characters_and_long_non_ascii_rules_stay_valid(repo: Path) -> None:
    contracts(repo, {"a.md": b"## E1\n- a\x0cb\x07c\n", "b.md": ("## E2\n" + "↔" * 7000 + "\n").encode()})
    texts = [context(r) for k in range(1, 6) if (r := run(repo, slot=k)) is not None]
    assert "abc" in texts[0]
    assert "".join(texts).count("↔") == 7000


@pytest.mark.parametrize("memory", ["CLAUDE.md", "CLAUDE.local.md"])
def test_a_repo_that_still_imports_the_index_gets_nothing(repo: Path, memory: str) -> None:
    contracts(repo, {"a.md": rule(1, 10)})
    (repo / memory).write_text("# rules\n@.caliper/CONTRACTS.md\n")
    assert run(repo) is None


def test_the_hooks_run_every_slot_for_sessions_and_subagents() -> None:
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())["hooks"]
    loaders = [e for e in hooks["SessionStart"] if e["hooks"][0]["command"].endswith("/contracts.sh")]
    assert [e["matcher"] for e in loaders] == ["startup|resume|clear|compact|fork"]
    for event, entry in (("SessionStart", loaders[0]), ("SubagentStart", hooks["SubagentStart"][0])):
        assert [h["args"] for h in entry["hooks"]] == [[event, str(k), "5"] for k in range(1, 6)]


def test_the_hook_is_executable() -> None:
    assert HOOK.stat().st_mode & 0o111


@pytest.mark.parametrize(
    ("memory", "line"),
    [
        ("CLAUDE.md", "  @.caliper/CONTRACTS.md  "),
        ("CLAUDE.md", "- rules: @./.caliper/CONTRACTS.md"),
        ("CLAUDE.md", "@.caliper/CONTRACTS.md\r"),
        (".claude/CLAUDE.md", "@../.caliper/CONTRACTS.md"),
    ],
)
def test_an_import_in_any_form_claude_code_reads_silences_the_hook(repo: Path, memory: str, line: str) -> None:
    contracts(repo, {"a.md": rule(1, 10)})
    (repo / memory).parent.mkdir(exist_ok=True)
    (repo / memory).write_text(f"# rules\n{line}\n")
    assert run(repo) is None


@pytest.mark.parametrize(
    ("memory", "text"),
    [
        (".claude/CLAUDE.md", "@.caliper/CONTRACTS.md\n"),  # read from .claude/, so it names no file
        ("CLAUDE.md", "```\n@.caliper/CONTRACTS.md\n```\n"),  # a code block is not imported
    ],
)
def test_a_line_that_imports_nothing_does_not_silence_the_hook(repo: Path, memory: str, text: str) -> None:
    contracts(repo, {"a.md": rule(1, 10)})
    (repo / memory).parent.mkdir(exist_ok=True)
    (repo / memory).write_text(text)
    assert "## E1. Rule 1" in context(run(repo))


def test_the_contracts_caliper_ships_fit_the_slots(repo: Path) -> None:
    shipped = Path(__file__).parents[3] / "src" / "caliper" / "files"
    folder = repo / ".caliper" / "contracts"
    folder.mkdir(parents=True)
    (repo / ".caliper" / "CONTRACTS.md").write_text((shipped / "caliper" / "CONTRACTS.md").read_text())
    for path in (shipped / "contracts").iterdir():
        (folder / path.name).write_text(path.read_text())
    texts = [context(r) for k in range(1, 6) if (r := run(repo, slot=k)) is not None]
    assert 1 <= len(texts) < 5
    assert "did not fit" not in "".join(texts)
