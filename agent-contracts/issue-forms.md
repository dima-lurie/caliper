<!-- caliper 0.3.0 wrote this file (caliper repo setup); to keep your own copy, edit it and delete this line. -->
# Contract: the issue flow — filing issues

Read on demand, before filing or editing an issue; extends `issues.md`. Each rule: claim, why, and how it is enforced.

## I1. An issue is a frozen snapshot of the ask

- It says what is wanted and how to tell it is done. Intent, constraints, decisions and rejected approaches belong in the record; the issue links to it.
- The ask is edited only when the user agrees that an addition stays in the issue (E9).
- **Why:** one fact, one home — a design restated in an issue drifts from the record.
- **Enforced by:** nothing (judgement).

## I2. Every issue follows a form in `.github/ISSUE_TEMPLATE/`

- Forms: Ask, Drift, Chore, Phase, Proposal, Bug report. Blank issues are disabled.
- An agent filing from the CLI bypasses the form, so its body uses the form's headings in order (`### Ask`, `### Done when`, `### Record`, …) and applies the form's label.
- **Why:** issues read the same whoever filed them, and can later be linted.
- **Enforced by:** the forms in the web UI; nothing for CLI-filed issues.

## I3. The build is planned as phases: parent issues with ordered sub-issues

- A phase is an issue filed with the Phase form by someone with write access, titled `Phase <n>: <name>`. An open issue labelled `phase` that someone else filed is not a phase: `next` passes over it and names it in the skip list, with how to remove the label. A phase's issues are its sub-issues, in the order they are built. A "blocked by" link marks an issue that needs another one done first, and each phase is blocked by the one before it.
- The next issue to work on is what `caliper issue next` returns: in the lowest open phase, the first open sub-issue, in order, with no open blocker and not held by another session (a claim that is not `yours`, or a branch with no claim). When that issue was split (E9), `next` returns the first free one of its open sub-issues. If none is free, the open blockers they name from outside the phase come first, one level deep; a phase is never one of them. If none of those is free either, `next` is null and the skip list says why; it does not move to a later phase. In the skip list, the claim of a held issue names its holder's state (E4), and a gone holder's entry says how to take it over; an issue held by a branch with no claim names no state. A phase with no open sub-issue is reported, to be closed.
- An open issue without a phase is not scheduled; it joins a phase when it is planned. Chores need no phase.
- An issue filed for a planned phase uses its form's headings (I2), gets `--parent <phase>`, is moved to its place in the order, and gets its "blocked by" links. A phase filed from the CLI uses the Phase form's headings, `### Goal` and `### Done when`, and the label `phase`.
- The `finish` of a phase's last open sub-issue closes the phase (E9).
- **Why:** the order is decided once and anyone, a fresh session included, can read the next step from GitHub without asking.
- **Enforced by:** nothing (judgement), except that an outsider's phase or claim is ignored — caliper's `tests/issues/test_issue.py`.
