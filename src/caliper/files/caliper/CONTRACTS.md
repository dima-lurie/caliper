# caliper's contracts

The rules caliper ships, each numbered, binding the agent in one area of the repo's tooling. The reasons behind them are in caliper's design records (https://github.com/workbench-agents/caliper/tree/main/blueprint/caliper), which each rule's **Record:** line names, by record and unit: `caliper/issues D005` is unit D005 of `blueprint/caliper/issues/`. `caliper repo setup` writes them into `.caliper/contracts/`, and the repo's `CLAUDE.md` loads them through this file, with the line `@.caliper/CONTRACTS.md`. The repo's own rules are kept wherever the repo keeps them, never under `.caliper/`. How the agent works with the user (deciding, reviewing, splitting work) is not caliper's: a repo brings its own rules for it, or uses level (https://github.com/workbench-agents/level).

Loaded in every session:

@contracts/core.md
@contracts/issues.md
@contracts/releases.md
@contracts/gate.md

Read on demand:
- `.caliper/contracts/issue-forms.md` — before filing or editing an issue.
