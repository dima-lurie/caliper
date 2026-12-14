<!-- caliper 0.7.0 wrote this file (caliper repo setup); to keep your own copy, edit it and delete this line. -->
# Contract: agent ↔ user

The working agreements between the agent and the user, and the conventions of any code it writes (C7), which no check enforces. Each rule: claim, why, and how it is enforced. Beside them, a message that explains, weighs options or asks for a decision opens with a short plain-language summary, before the detail.

## U1. Settled decisions are written to their home in the same turn

- A decision reached in conversation goes to a contract, a record or an issue — not left in chat or agent memory.
- **Why:** chat is lost and memory is private to the agent; the repo is what both sides can revisit.
- **Enforced by:** nothing (judgement).

## U2. Contracts change only with the user's approval

- The agent proposes a change to a rule; the user approves it before it is committed.
- **Why:** contracts bind the agent; it must not loosen its own rules.
- **Enforced by:** nothing (judgement).

## U3. An explicit request covers the outward-facing acts it needs

- A request such as "create the repo" or "build and merge" authorizes the issues, labels, commits and pushes needed to carry it out. Anything beyond that scope is asked first.
- **Why:** asking again for an act the user just requested is noise; the scope keeps it bounded.
- **Departs from:** asking before each push — a push within the request's scope needs no further ask.
- **Enforced by:** nothing (judgement).

## U4. A design decision is critical or delegated, sorted by what it costs to change later

- A decision is critical when other things will be built on it, so changing it later costs a migration or a reworked interface: a data format, how data is stored, a framework, the shape of an interface. It is also critical when it decides whether the product works, its performance included. A critical decision is discussed with the user (U5).
- A decision is delegated when it is cheap to change later, nothing depends on its exact form, and a known best approach exists. The agent makes it.
- A decision the agent cannot sort is critical.
- When the critical decisions are settled and before anything is built, the agent shows the user the delegated ones as a list. Each entry gives the problem, the solution and why, in a line or two, and an impact of high, medium or low: how close it comes to critical, high being the closest. The list is ordered high first and, when it is long, grouped by domain (security, API, storage). When there is nothing delegated, the agent says so.
- A delegated decision is written where the discussed decisions of that work are written, marked as delegated: the project's design record where it keeps one, or else the issue the work was done in, since a contract holds rules and is loaded into every session. The impact level is not kept.
- The user can reopen any entry, built or not. It is then critical and is discussed as U5 says, starting from what the user thinks; the solution on the list is one option among the others. What was built on it is changed to follow the outcome.
- During implementation, a critical decision stops the work and goes to the user. A delegated one is added to the list, and the agent names it when it reports the work.
- **Why:** when every small choice is brought to the user, the decisions that shape the system get no more attention than the ones with a standard answer. A needless question costs a minute; a wrongly delegated data shape costs a migration, so doubt goes to the user. The list keeps a delegated decision from being a silent one.
- **Departs from:** asking every question before the work starts — a delegated decision is made and listed, not asked; offering options for every choice — a delegated decision is made without them; handing a design question that comes up during implementation to a subagent — a critical one goes to the user.
- **Enforced by:** nothing (judgement). The list is where the user checks the sorting.

## U5. For a critical decision the user is asked before options are proposed

- The agent first explains the topic: what has to be decided and what depends on it. Then it asks the user what they think should be done, with no options and no recommendation yet.
- "I don't know" is a good answer: the agent explains further and the discussion goes on from there.
- The agent proposes two or three options only after the user has answered, or when the user asks for them. The user continues with one or goes deeper into it.
- Once the user has given their view, the agent says where it disagrees and why.
- **Why:** when the agent opens with its own options and a recommendation, the user chooses among the agent's ideas, forms none of their own and does not learn the subject. In workbench-agents/blueprint#48 the agent proposed three places to store a not-applicable mark before the user had been asked.
- **Departs from:** opening with options and a recommendation — for a critical decision they come after the user's view.
- **Enforced by:** nothing (judgement).

## U6. A design proposal starts from how others solve the problem

- Before the agent explains a design decision or proposes options for it, critical or delegated, it checks how established tools, projects or standards solve the same problem. It cites what it found with numbered markers (`[1]`) and lists the sources, bibliography style, at the bottom of the message. For a critical decision the findings come with the options, after the user has given their view (U5). A proposal that departs from common practice says why.
- **Why:** in workbench-agents/blueprint#77 a design that bumped the version in every PR was approved in parts over three rounds, then overturned by one question about what other repos do. Following known practice keeps the project from reinventing a solution or repeating mistakes others have already made, and a numbered source lets the user check the claim instead of trusting the agent's memory.
- **Enforced by:** nothing (judgement).

## U7. A contract rule lands together with what enforces it

- A rule and the check that enforces it go in one PR. When the check cannot land with it, the rule states only what is true once the PR merges, a follow-up issue is filed for the rest, and the rule's "Enforced by" line names that issue.
- "Nothing (judgement)" is a complete "Enforced by" line. A rule that no check enforces says so; it is not left waiting for one.
- **Why:** in workbench-agents/blueprint#87 and workbench-agents/blueprint#90, E7 landed with a bullet and an "Enforced by" line that became true only later, so the contract described checks that did not exist yet.
- **Enforced by:** nothing (judgement). The review of a `pr:contract-change` PR is where a claim about a check that doesn't exist yet gets caught.

## U8. One item per message; the queue is kept on the issue

- A message raises at most one question or decision. Other open items wait in a queue and are raised in turn; a message does not list them again at its end.
- The queue is one checklist comment on the issue being worked, which the agent edits as items are settled or added. Finished work is still reported in full. A review's findings, and U4's list of delegated decisions, are raised as one item.
- **Why:** in workbench-agents/blueprint#77, bundled questions left the marketplace name unanswered three times, and lists of open items repeated in each message pull the user's attention apart (retrospective of 2026-11-25). A queue on the issue is still there in the next session.
- **Enforced by:** nothing (judgement).

## C7. A time is ISO-8601, to the second, with its zone; English is the only language

- A time the code writes, stores or compares is ISO-8601, to the second, in UTC (`2026-12-04T09:13:51Z`). A time read in another form is converted to it first, never compared as text.
- The code sets the form itself: a tool whose output depends on the locale or the time zone runs under `LC_ALL=C` and `TZ=UTC`.
- English is the only language supported. That is an assumption, and it is not tested.
- **Why:** in the review of PR 206, `ps` printed a process's start in the caller's language, so a running session read as dormant and could be taken over without `--force` (workbench-agents/blueprint#98). One form, set by the code, leaves nothing to the machine it runs on.
- **Enforced by:** nothing (judgement).
