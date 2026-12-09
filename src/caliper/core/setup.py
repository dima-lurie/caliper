"""`caliper repo setup`: write the files a repo holds itself, and pin this version (agent-contracts/core.md E2).

caliper ships, under caliper/files, what a repo must hold in its own tree: the git hooks, the workflows, the issue
forms, the PR template, the contracts and .caliper.example.toml. `repo setup` writes each into the repo with a mark
on its first line (after a shebang) saying caliper wrote it. A file that is missing or still carries the mark is
written; a file without the mark is the repo's own copy, and is kept. It then sets `[caliper] version` in
.caliper.toml to this version, so the repo runs on it, and points git at .githooks/.

Run it again after installing another version, and commit what it changed.
"""

import subprocess
from dataclasses import dataclass
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

import tomlkit

from caliper.core import settings
from caliper.releases import commits

REPO_URL = "https://github.com/dima-lurie/caliper"
MARK = "wrote this file (caliper repo setup); to keep your own copy, edit it and delete this line."
USAGE = "Run `caliper repo setup`, with no arguments, from inside the repo."

# Each folder of caliper/files, and where its files go in the repo.
PLACES = {
    "githooks": ".githooks",
    "workflows": ".github/workflows",
    "ISSUE_TEMPLATE": ".github/ISSUE_TEMPLATE",
    "github": ".github",
    "contracts": "agent-contracts",
    "root": ".",
}
EXECUTABLE = {"githooks"}


def source(version: str) -> str:
    """What `uv tool install` takes to install this version of caliper."""
    return f"git+{REPO_URL}@caliper--v{version}"


@dataclass(frozen=True)
class Shipped:
    folder: str
    name: str
    text: str

    @property
    def target(self) -> str:
        name = "." + self.name.removeprefix("dot-") if self.name.startswith("dot-") else self.name
        return f"{PLACES[self.folder]}/{name}".removeprefix("./")


def shipped() -> list[Shipped]:
    root: Traversable = files("caliper").joinpath("files")
    return [
        Shipped(folder, entry.name, entry.read_text(encoding="utf-8"))
        for folder in PLACES
        for entry in sorted(root.joinpath(folder).iterdir(), key=lambda e: e.name)
        if entry.is_file()
    ]


def mark_line(name: str, version: str) -> str:
    text = f"caliper {version} {MARK}"
    return f"<!-- {text} -->" if name.endswith(".md") else f"# {text}"


def marked(text: str) -> bool:
    return any(MARK in line for line in text.splitlines()[:2])


def render(item: Shipped, values: dict[str, str]) -> str:
    text = item.text
    for key, value in values.items():
        text = text.replace(f"@caliper.{key}@", value)
    lines = text.splitlines(keepends=True)
    at = 1 if lines and lines[0].startswith("#!") else 0
    lines.insert(at, mark_line(item.name, values["version"]) + "\n")
    return "".join(lines)


def pin(path: Path, version: str) -> bool:
    document = tomlkit.parse(path.read_text(encoding="utf-8"))
    table = document.get("caliper")
    if table is not None and table.get("version") == version:
        return False
    if table is None:
        table = tomlkit.table()
        table.add(tomlkit.comment("The release of caliper the repo runs on; caliper repo setup writes it."))
        document.add("caliper", table)
    table["version"] = version
    path.write_text(tomlkit.dumps(document), encoding="utf-8")
    return True


def write(root: Path, item: Shipped, text: str) -> str:
    path = root / item.target
    if path.exists():
        current = path.read_text(encoding="utf-8")
        if not marked(current):
            return "kept"
        if current == text:
            return "unchanged"
    state = "updated" if path.exists() else "written"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if item.folder in EXECUTABLE:
        path.chmod(0o755)
    return state


def execute(argv: list[str], cwd: Path, version: str) -> dict[str, Any]:
    try:
        return run(argv, cwd, version)
    except Exception as e:  # the caller gets an envelope, never a traceback
        return {
            "ok": False,
            "error": "internal",
            "message": f"{type(e).__name__}: {e}",
            "hint": "This is a bug in caliper.",
        }


def run(argv: list[str], cwd: Path, version: str) -> dict[str, Any]:
    if argv:
        return {"ok": False, "error": "usage", "message": f"Unknown arguments: {argv}.", "hint": USAGE}
    try:
        path = settings.find(cwd.resolve())
        release = commits.parse_release(settings.load(path.parent).table(commits.TABLE))
    except settings.SettingsError as e:
        return e.envelope()
    root = path.parent
    values = {"version": version, "source": source(version), "release_version_file": release.version.file}
    report: dict[str, list[str]] = {"written": [], "updated": [], "unchanged": [], "kept": []}
    for item in shipped():
        report[write(root, item, render(item, values))].append(item.target)
    pinned = pin(path, version)
    subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=root, check=True, capture_output=True)
    return {"ok": True, "version": version, "pinned": pinned, **report}
