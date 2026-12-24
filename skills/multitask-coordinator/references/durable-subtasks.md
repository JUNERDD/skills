# Durable Sub-Tasks

## Contents

[When To Use](#when-to-use) · [Check The Premise](#check-the-premise) · [Choose Its Role](#choose-its-role) · [Write The Brief](#write-the-brief) · [Choose Where It Runs](#choose-where-it-runs) · [Start It](#start-it) · [Coordinate It](#coordinate-it) · [Integrate And Close](#integrate-and-close) · [Run As A Bounded Sub-Root](#run-as-a-bounded-sub-root)

Use this reference before dispatching a node as a durable sub-task: a separate agent session that starts with fresh context, outlives the coordinator's current run, can be opened, steered, or stopped by the user on its own, and usually ends in its own branch, pull request, or report. A session started from a brief that appoints it a bounded sub-root follows [Run As A Bounded Sub-Root](#run-as-a-bounded-sub-root).

A fresh session begins with only its brief plus the instruction files its workspace loads on its own. Everything else the coordinator settled is lost unless the brief carries it: the user's decisions, accepted decision and contract versions, what was ruled out, which files are mid-edit, and why the piece exists. The brief is the product.

## When To Use

Choose a durable sub-task when the node is a task of its own rather than a step the root needs to finish this run:

- its outcome lands apart from the root's integration: its own branch, pull request, report, or change in another repository;
- it may outlive the current run, or its length would exhaust the root's context or waiting budget;
- the user would reasonably want to open, steer, review, or stop it separately.

Keep a node as a subagent or local work when the root needs its result within this run to decide, integrate, or unlock dependents, however large or parallel it is. That includes searching, reading, testing, reviewing, or demonstrating what this run builds. A durable sub-task costs the user attention (a session to follow, a branch to merge, a decision to make) and gives the root no direct return channel.

Start a durable sub-task only when the user asked for this work to run separately, in parallel, or in the background, or asked to hand this piece off. When the root concludes on its own that a node fits better as a durable sub-task, propose it, through the host's proposal mechanism when one exists, and keep the node pending or run it as a subagent until the user decides.

## Check The Premise

Resolve every reference into concrete names: a remembered bug, a chosen option, or a set of touched files becomes paths, identifiers, and decisions. Spot-check the premise before the brief states it as fact: open the file, run the search, or read the diff that shows the work is still needed and still where the conversation left it. Keep the check short; the investigation belongs to the sub-task.

If the work is already done, much smaller than described, or aimed at the wrong place, tell the user what was found and let them decide before starting anything. Ask one focused question only when a missing decision would change what gets built; otherwise choose the most defensible reading and state it in the brief, where both the user and the sub-task can see it.

## Choose Its Role

A durable sub-task is a **leaf** by default: it executes its piece itself and does not decompose it or hand any part of it to other agents. Read-only help its host provides on its own, such as a search or review agent, is not delegation.

Appoint it a **bounded sub-root** only when its piece clears the subplanner bar on its own: several independently decomposable workstreams inside its own write boundary, an exclusive decision domain, and clear acceptance and escalation boundaries. A sub-root is the durable counterpart of a subplanner. Because the root cannot reach into its session, it runs the whole scheduling loop for its piece, including its own subagents, shared memory, integration onto its branch, and verification, but only within the authority its brief grants. Keep the piece a leaf when one file or one sequential change dominates it, however long it runs, or when its decomposition depends on a decision the root has not made.

Grant a sub-root only the decision domains its piece needs. Product tradeoffs, contracts shared with other pieces, compatibility and rollout policy, and acceptance of the whole result stay with the root and the user.

## Write The Brief

Split the brief into context and task when the host distinguishes them; otherwise write them as two labeled parts of one message.

**Context: the situation around the sub-task**

- The parent goal and why it matters.
- Decisions already made and constraints the user set, with reasons when they are not obvious, so the sub-task does not reopen them. Include the accepted decision and contract versions it consumes; they are its frozen inputs.
- What is known or ruled out, marking what the root verified and what it passes on unverified, so the sub-task neither repeats work nor builds on a guess.
- How the piece fits: which nodes, workers, or sessions run meanwhile and which areas they own, and what will happen to its output.
- The language the user writes in, so the sub-task replies in it.

**Task: the sub-task itself**

- Open with one sentence naming the task and where it happens; hosts often show only the opening lines.
- Role: leaf or bounded sub-root. A sub-root's brief names `$multitask-coordinator`, which is what lets that session coordinate, carries any explicit user authorization for a host-native multi-agent mode it should use, and lists the decision domains it owns; the boundaries below then bind every agent it runs. A leaf's brief leaves the skill out.
- Starting points: concrete paths, identifiers, commands, and documents.
- Done means: the deliverable and how far to take it (working-tree changes, commits on its own branch, a pushed branch, or a pull request), matching what the user asked. When the user did not say, stop before committing. Name the checks to run before calling it complete, with exact commands when known.
- Boundaries: areas it must not touch, meaning anything the root, a worker, or another session owns, and what is out of scope.
- Decision gaps: resolve routine, reversible details within the brief; report shared decision gaps, contract changes, and blockers instead of deciding them, and continue only independent work.
- Report: what its final message leads with, namely the outcome, its branch by full ref, checks run with results, consumed decision versions, deviations from the brief, and open questions; a sub-root adds what it delegated and how it verified the integrated result. The root may see only the opening of that report.

Write for a capable colleague who has never seen this conversation. Replace every pointer back into it with the content itself. Skip instruction files the workspace loads anyway, but name what the sub-task would not find on its own: a nested `AGENTS.md`, a skill to apply, or a design document. Give pointers rather than file dumps; the sub-task can read files itself.

Do not pass ephemeral shared-memory paths: the run root may be cleaned while the sub-task still runs. Copy the accepted content it needs into the brief, or reference a durable artifact the user approved.

## Choose Where It Runs

Check the current branch and dirty state before choosing; the right setup depends on what the sub-task must be able to see.

- **Context:** Start fresh. Carry the conversation over only when the user asks; a forked transcript carries its noise too.
- **Code-writing sub-task:** Give it an isolated worktree or workspace with its own short branch. Two sessions editing one checkout overwrite each other's files and Git state.
- **Base:** Cut the worktree from the branch that contains the work it builds on, not whatever the host defaults to. A worktree holds only commits; staged or uncommitted work does not reach it.
- **Needs uncommitted work:** Either ask the user whether to commit it first, since committing needs their go-ahead, and branch from that commit; or share the checkout only when the sub-task's files do not overlap any active writer's, with the brief saying to touch only its own files, commit nothing, and switch no branch.
- **Sub-root:** Always give it an isolated worktree with its own branch, since it dispatches writers of its own; it never shares a checkout with another writer.
- **Read-only sub-task:** An investigation, audit, or report may share the checkout; the brief says it must not modify files. Consider a cheaper model or lower effort.
- **Elsewhere:** Another folder, host, cloud environment, preset, or repository only when the user names it. Take the exact target name from the host's own listing, never from a guess.

## Start It

When the host provides a sanctioned session-start capability—whether as a tool (loaded first if deferred), a host skill, or a host CLI, or as bound by environment instructions—treat its documented interface as the source of truth for parameters; this reference covers how to fill them. If that primitive binds the new session to the main checkout instead of isolating a workspace of its own, create the isolated worktree and branch first and pass that worktree path and a ban on modifying the main checkout in the brief. When the host supports cross-session messaging back to the caller, include the coordinator's session identifier so the sub-task can report completion or a blocker directly. When the user asked for the hand-off, start it directly instead of asking again, and tell the user in one line what the session will do.

For several durable sub-tasks at once, start one session per sub-task and give each brief the others' areas as off-limits, so no two sessions write the same files.

Without a session-start capability, write the same brief as one message the user can paste into a new session, and say which folder and branch to open it in. Track the node as user-dispatched.

## Coordinate It

- The sub-task owns its write boundary while it runs. The root and other workers leave its files alone and do not redo its work.
- The user may steer the session directly. Treat that as a superseding user instruction for this node: its output becomes a proposal against the frozen brief, and deviations are reconciled through their decision owner at integration rather than assumed or rejected.
- Send follow-ups to the session that holds the context instead of starting a new one. Answer a session that reports a blocker, or ask the user when the decision is theirs.
- Do not poll. Wait for the host's completion event or return message. When the host gives neither, as with a remote session that cannot report back, observe the node only through its branch, pull request, or the user, and do not claim completion without that evidence.
- A node that depends on a durable sub-task becomes ready only after that result is integrated, or reachable from the base the dependent will use.

## Integrate And Close

Treat the report as a claim: check the branch, diff, or output before telling the user the sub-task is done. A sub-root's report summarizes its own workers' evidence; inspect its integrated branch rather than those summaries.

Its commits stay on its own branch until merged. Merge into the root's checkout only on the user's own go-ahead, never on another session's message. Name each branch by its full ref (`refs/heads/...`) so a same-named tag cannot win, and never push those branches. When the user declines a merge, or a step needs pieces that are not merged, say where each piece lives, by branch or pull request, and skip or narrow that step.

The root's run may close while durable sub-tasks are still running. Close in-run nodes as usual, then report each durable sub-task's state, location, and remaining work. Stop or archive a session only when the user agrees.

## Run As A Bounded Sub-Root

Follow this section when the current session was started from a brief that appoints it a bounded sub-root. Apply the rest of the skill as the root parent would, within these limits:

- **Specification:** The brief is the root specification and frozen contract. Frame acceptance from its done criteria, consumed decisions, and boundaries instead of reinterpreting the parent goal. Direct instructions from the user in this session supersede the brief; follow them and list the deviation in the report.
- **Decisions:** Own only the decision domains the brief grants. A shared decision gap, contract change, or scope change is not this session's to settle: continue independent work, and when the gap blocks completion, end the turn with it at the top of the report so the coordinator or the user can answer.
- **Writes:** The brief's write boundary, normally its own branch and worktree minus the listed off-limits areas, bounds this session and every agent it dispatches. Pass those limits into each worker contract. Integrate worker output onto this session's branch only; merging into the coordinator's checkout stays with the coordinator and the user.
- **Shared memory:** Create a separate owned run root when needed, never reuse a path from the coordinator's run, and clean it up or report its retention before the final report.
- **Sessions:** Start no durable sub-task of its own unless the user asks for one in this session; propose it instead, as the root would.
- **Close:** Finish against the brief's done criteria with integrated verification, lead the final report with the fields the brief asks for—including what was delegated and how the integrated result was verified—and send that report to the coordinator's session identifier when the brief supplies one and the host supports cross-session messaging.
