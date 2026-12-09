---
name: init
description: "Set up a repo to use caliper, step by step with the user: check what caliper needs, make the repo a uv project with the gate's tools, write .caliper.toml, run caliper repo setup, add the contracts to CLAUDE.md, and set the GitHub side (Project, labels, ruleset, merge settings). Use it when the user wants to start using caliper in a repo, or a repo's caliper setup is incomplete."
---

# Setting up a repo for caliper

Walk the user through these steps in order, one at a time. Say what each step does before you run it, and skip a step the repo already meets. Anything that changes GitHub (a Project, labels, a ruleset, settings) waits for the user's yes.

## 1. What caliper needs

- uv (`uvx --version`), git with an identity (`git var GIT_AUTHOR_IDENT`), and gh logged in (`gh auth status`), its token with the `project` scope (`gh auth refresh -s project` adds it).
- The repo is a git repo with a GitHub remote: `gh repo view --json nameWithOwner,visibility,defaultBranchRef`. caliper acts on the repo whose root holds `.caliper.toml`, and refuses a repo nested in another.

## 2. A uv project with the gate's tools

caliper's gate runs ruff, ty, pytest and coverage through `uv run --locked`, on each commit and in CI. If the repo has no `pyproject.toml`, `uv init`; then `uv add --dev ruff ty pytest coverage`. Their settings go in `pyproject.toml`, and nowhere else: line length and rules for ruff, `[tool.pytest.ini_options]`, and `[tool.coverage.run] source` and `[tool.coverage.report] fail_under`, which the gate enforces. Offer caliper's own as a start, https://github.com/dima-lurie/caliper/blob/main/pyproject.toml, and agree the coverage minimum with the user. Pin the Python with `.python-version`.

## 3. A GitHub Project for the board

Issues live on a GitHub Project of the same account (E3). Ask whether to use one or create one: `gh project create --owner <owner> --title "<title>"` gives its number; link it with `gh project link <number> --owner <owner> --repo <owner>/<repo>`. On a public repo, make the Project public too (`gh project edit <number> --owner <owner> --visibility PUBLIC`), or the links to it lead nowhere.

## 4. `.caliper.toml`

Write it at the repo's root from https://github.com/dima-lurie/caliper/blob/main/.caliper.example.toml, with the user's answers:

- `[repo]`: the Project's owner and number.
- `[release]`: the project's name (tags are `<name>--v<version>`), the paths that ship (what a `feat` or `fix` must change), and the file and key of the version, such as `pyproject.toml` and `project.version`.
- `[gate]`: environment variables the tests must not see, often none: `unset = []`.

## 5. `caliper repo setup`

It writes the hooks, the workflows, the issue forms, the PR template and the contracts, pins its version in `.caliper.toml`, and points git at `.githooks/`. Read what it wrote with the user, then commit everything on a branch; the hooks check that commit. If a hook fails, fix what it names; never skip it with `--no-verify`.

Then `caliper project sync` sets the board's fields and views, and lists what only the web UI sets.

## 6. The contracts in `CLAUDE.md`

Add these lines to the repo's `CLAUDE.md`, creating it if there is none, so every session loads the rules:

```
@agent-contracts/core.md
@agent-contracts/issues.md
@agent-contracts/releases.md
@agent-contracts/gate.md
@agent-contracts/agreements.md
```

`agent-contracts/issue-forms.md` is read on demand, before filing an issue; say so in `CLAUDE.md`.

## 7. GitHub

With the user's yes, for `<owner>/<repo>`:

- **Labels** the forms and the flow use: `gh label create <name> --color <hex> --description "<what>" --force` for `ask`, `chore`, `phase`, `proposal`, `bug`, `pr:ai-reviewed`, `pr:contract-change` and `pr:dependencies`.
- **Merges**: squash only, branches deleted on merge: `gh repo edit --enable-squash-merge --enable-merge-commit=false --enable-rebase-merge=false --delete-branch-on-merge`.
- **The ruleset `protect-main`** on the default branch: no deletion, no force push, changes only through a pull request, and the checks `issue-link`, `commit-format` and `tests` required. Create it with `gh api -X POST repos/<owner>/<repo>/rulesets --input <file>`, from:

  ```json
  {"name": "protect-main", "target": "branch", "enforcement": "active",
   "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
   "rules": [{"type": "deletion"}, {"type": "non_fast_forward"},
     {"type": "pull_request", "parameters": {"required_approving_review_count": 0, "dismiss_stale_reviews_on_push": false,
       "require_code_owner_review": false, "require_last_push_approval": false,
       "required_review_thread_resolution": false, "allowed_merge_methods": ["squash"]}},
     {"type": "required_status_checks", "parameters": {"strict_required_status_checks_policy": false,
       "required_status_checks": [{"context": "issue-link"}, {"context": "commit-format"}, {"context": "tests"}]}}]}
  ```

  Merge the setup branch first: once the ruleset holds, main changes only through a PR whose branch is `<issue>-<slug>`, linked to an open issue.
- **On a public repo**, GitHub blocks `pull_request_target` by default, and `issue-link` and `commit-format` run on it. Add an Actions policy that allows it: `gh api -X POST repos/<owner>/<repo>/actions/policies --input <file>` with `{"name": "Allow the events caliper's workflows use", "enforcement": "active", "rules": [{"type": "restrict_action_events", "parameters": {"allowed_events": ["push", "pull_request", "pull_request_target", "issues", "workflow_dispatch", "schedule"]}}]}`. On a new repo, check that Actions runs at all; GitHub sometimes asks the owner to enable it in the Actions tab.

## 8. The first issue

From here on every change starts from an issue (E1). Offer to file the first one with the Ask or Chore form's headings, then `caliper issue start <n> <slug>`.
