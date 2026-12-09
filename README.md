<p align="center"><img src="assets/banner.jpg" alt="caliper: a vernier caliper drawn as a blueprint" width="280"></p>

# caliper

**Issues, a board, commits and releases, run the same way by you and your AI agent.**

<div align="center">

[![Tests](https://github.com/dima-lurie/caliper/actions/workflows/tests.yml/badge.svg?branch=main&event=push)](https://github.com/dima-lurie/caliper/actions/workflows/tests.yml?query=branch%3Amain) [![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fdima-lurie%2Fcaliper%2Fbadges%2Fcoverage.json)](https://github.com/dima-lurie/caliper/actions/workflows/tests.yml?query=branch%3Amain) [![Release](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2Fdima-lurie%2Fcaliper%2Frelease%2Fpyproject.toml&query=%24.project.version&prefix=v&label=release&color=blue)](https://github.com/dima-lurie/caliper/releases) [![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/dima-lurie/caliper/badge)](https://scorecard.dev/viewer/?uri=github.com/dima-lurie/caliper)<br>
![macOS](https://img.shields.io/badge/macOS-supported-success?logo=apple) ![Linux](https://img.shields.io/badge/Linux-supported-success?logo=linux)<br>
[![License](https://img.shields.io/github/license/dima-lurie/caliper)](LICENSE) [![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/dimalurie)

</div>

A repo's own tooling for working with an AI coding agent: every change starts from an issue and lands through a reviewed PR, a GitHub Project holds the board and the build order, commits are Conventional Commits, a release is cut from them, and a Python gate (ruff, ty, pytest and coverage) runs the same locally and in CI. Each piece comes with the rules, in `agent-contracts/`, that an agent working in the repo follows.

caliper was split out of [Blueprint](https://github.com/dima-lurie/blueprint), which runs on it. It has one user, its author, and no backward compatibility yet.

## Pieces

| Piece | Commands | Rules |
|---|---|---|
| core | `caliper`, `caliper repo setup`, `.caliper.toml` | E2 |
| issue flow | `caliper issue …`, `caliper project sync`, the workflows issue-link, issue-recheck and pr-labels, the forms Ask, Chore and Phase, the PR template | E1, E3 to E6, E9, I1 to I3 |
| commits and release | `caliper commit check`, `caliper pr check`, `caliper release …`, the workflows commit-format and release | E7, E8 |
| Python gate | `caliper gate …`, the hooks, the workflow tests | C4 |
| hygiene | the workflows outsider-forms and lock-own-threads, the forms Proposal and Bug report | none yet |
| agreements | none | U1 to U8, C7 |

## Use it in a repo

It needs [uv](https://docs.astral.sh/uv/), git and the GitHub CLI, on macOS or Linux.

1. Install the Claude Code plugin, from the marketplace that also lists [Blueprint](https://github.com/dima-lurie/blueprint):

   ```
   /plugin marketplace add dima-lurie/claude-plugins
   /plugin install caliper@dima-lurie
   ```

   It puts `caliper` on the agent's PATH, running the release the repo pins (the latest, before the first `repo setup`), and adds a skill that tells the agent how to work with it. Without Claude Code, install a release: `uv tool install git+https://github.com/dima-lurie/caliper@caliper--v<version>`. The hooks and workflows `repo setup` writes run the version the repo pins through `uvx`, so each checkout runs its own pin.
2. Copy `.caliper.example.toml` from this repo to `.caliper.toml` at the root of yours, and fill it in.
3. Run `caliper repo setup`, from inside the repo. It writes the hooks, workflows, forms, PR template and contracts, pins its version in `.caliper.toml`, and points git at `.githooks/`. Commit what it wrote.
4. Import the contracts from your `CLAUDE.md`: `@agent-contracts/core.md`, `@agent-contracts/issues.md`, `@agent-contracts/releases.md`, `@agent-contracts/gate.md` and `@agent-contracts/agreements.md`; `agent-contracts/issue-forms.md` is read on demand.

A file `repo setup` wrote carries a mark on its first line. To keep your own copy of one, edit it and delete that line: `repo setup` then leaves it alone. `caliper repo check`, which the pre-commit hook runs, refuses while a marked file differs from what the pinned version writes. To move to another version, install it and run `caliper repo setup` again, in a PR of its own.

caliper's own repo runs on its last release too: its hooks and workflows are the ones that release wrote, and a change to what caliper ships reaches them when the next release is pinned here.

`caliper` with no arguments lists the commands. Every command prints one JSON object.

## Contributing

Proposals and bug reports are welcome as issues; pull requests are not open to others. See [CONTRIBUTING.md](CONTRIBUTING.md), and report a vulnerability privately, as [SECURITY.md](SECURITY.md) says.

## License

Apache-2.0.
