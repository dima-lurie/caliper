# caliper

A repo's own tooling for working with an AI coding agent, installed by version. Repo: https://github.com/dima-lurie/caliper. Blueprint (https://github.com/dima-lurie/blueprint) runs on it.

**No backward compatibility while caliper is young.** It has one user, its author. A change may break the files and replies an earlier version made, with no migration path, and such a break is not a breaking change in E7's sense. Until the user says otherwise.

caliper runs on a released version of itself: `[caliper] version` in `.caliper.toml` pins it, as in any repo that uses it. Install it with `uv tool install git+https://github.com/dima-lurie/caliper@caliper--v<version>`; the code in `src/` is what the tests run.

This repository keeps its design in Blueprint records in `blueprint/`; they change only through the `blueprint` command.

Agent contracts are numbered rules with a why, each binding the agent in one area. They add to the agent's usual way of working and to any personal configuration it runs with, and win where they disagree. Where a rule departs from a practice the agent might otherwise follow, its **Departs from:** line names it.

caliper's own rules are in `.claude/rules/code.md`, which Claude Code loads by itself.

The rules caliper ships, which `caliper repo setup` writes here as in any repo:

@agent-contracts/core.md
@agent-contracts/issues.md
@agent-contracts/releases.md
@agent-contracts/gate.md
@agent-contracts/agreements.md

Read on demand:
- `agent-contracts/issue-forms.md` — before filing or editing an issue.
