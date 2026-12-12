<!-- caliper 0.6.0 wrote this file (caliper repo setup); to keep your own copy, edit it and delete this line. -->
# caliper's contracts

The rules caliper ships, each numbered, with a why, binding the agent in one area of the repo's tooling. `caliper repo setup` writes them into `.caliper/contracts/`, and the repo's `CLAUDE.md` loads them through this file, with the line `@.caliper/CONTRACTS.md`. The repo's own rules are kept wherever the repo keeps them, never under `.caliper/`.

Loaded in every session:

@contracts/core.md
@contracts/issues.md
@contracts/releases.md
@contracts/gate.md
@contracts/agreements.md

Read on demand:
- `.caliper/contracts/issue-forms.md` — before filing or editing an issue.
