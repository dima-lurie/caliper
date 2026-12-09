---
name: caliper
description: How to work in a repo that uses caliper (a `.caliper.toml` at its root), or to set one up: start, review and finish work on an issue, sync the board, check commits, cut a release, and write caliper's hooks, workflows, forms and contracts into a repo, all through the `caliper` command. Use it before you file or start an issue, open or finish a PR, make a release, or set up a new repo for caliper.
allowed-tools: Bash(caliper *)
---

# Working with caliper

caliper is a repo's own tooling: every change starts from an issue on the repo's GitHub Project and lands through a reviewed PR, commits are Conventional Commits, a release is cut from their titles, and a Python gate (ruff, ty, pytest, coverage) runs the same way locally and in CI. A repo that uses it has `.caliper.toml` at its root, and its rules in `agent-contracts/`: read them, as the repo's `CLAUDE.md` imports them, before you act.

`caliper` runs the release the repo pins in `.caliper.toml`. Every command prints one JSON object: `{"ok": true, ...}`, or a refusal with `error`, `message` and a `hint` that says what to do instead. Follow the hint. `caliper` with no arguments lists the commands.

## The issue flow

- `caliper issue next`: the next issue to work on, from the board's build order.
- `caliper issue start <n> <slug>`: the branch `<n>-<slug>` and its worktree beside the main checkout; the issue moves to In Progress and is claimed for this session. Work in that worktree.
- Commit there; the hooks check each commit. Open the PR as a draft with `gh pr create --draft`, its body starting `Closes #<n>`.
- After the review, and once the agreed fixes are pushed: `caliper issue ready <n>`. `caliper issue draft <n>` takes it back.
- After the PR merges, from the main checkout: `caliper issue finish <n>`.
- `caliper issue status <n>` and `caliper issue list`: who holds what, and the branches, worktrees and PRs.
- `caliper project sync` after you file or close an issue, or reorder sub-issues.

Do not take over an issue another session holds (`caliper issue claim`) without the user's word.

## A release

Only when the user asks: `caliper release prepare` files the release's issue and opens its PR. Merging it publishes the release.

## Setting up a new repo

1. Copy `.caliper.example.toml` from https://github.com/dima-lurie/caliper to `.caliper.toml` at the repo's root and fill it in: the GitHub account and the number of its Project, what the repo releases, and the gate's variables. The repo must be a git repo with a GitHub remote.
2. `caliper repo setup` writes the hooks, the workflows, the issue forms, the PR template and the contracts, pins its version, and points git at `.githooks/`. Commit what it wrote.
3. Add the contracts to the repo's `CLAUDE.md`: `@agent-contracts/core.md`, `@agent-contracts/issues.md`, `@agent-contracts/releases.md`, `@agent-contracts/gate.md` and `@agent-contracts/agreements.md`; `agent-contracts/issue-forms.md` is read before filing an issue.
4. On GitHub, the checks `issue-link`, `commit-format` and `tests` are the ones to require on `main`, and a public repo needs an Actions policy that allows `pull_request_target`.

A file `repo setup` wrote has a mark on its first line; never edit it by hand. `caliper repo check` refuses one that differs from what the pinned version writes. To change a marked file, change it in caliper, or delete its mark to make it the repo's own.
