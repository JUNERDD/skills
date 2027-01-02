---
name: how-why
description: >-
  Explain how the current project's code works, why a design decision was made,
  or both. Use for code walkthroughs, data flow, module or state ownership, and
  questions about the history of a specific implementation. Excludes live bug
  diagnosis, change requests, and research into third-party library behavior.
---

# How & Why

Choose the evidence by what the reader wants to understand. “Why does this call return early?” usually asks about a condition in the code. “Why did we add that guard?” asks about a decision. Answer just the requested part. When both matter, connect the decision to the exact step it explains.

Keep the investigation read-only. Inspect files, diffs, Git history, and relevant project records. Do not execute the project or its tests, start services, add probes, reproduce a symptom, or change files or Git state. If a conclusion depends on runtime state you cannot see, name that dependency and leave the outcome open.

## How it works

- Use the requested revision, otherwise the working tree. Distinguish local edits from committed behavior when they affect the answer.
- Follow one representative input from the caller or event through the decisive branch to its result. Identify who owns the state, who changes it, and how the next reader sees the change. For placement questions, show the existing boundary and a comparable caller.
- Check the wiring that selects the path, such as registration, configuration, or a feature flag. Explain alternate paths only when they change the answer. Cite the decisive symbols and file locations.

## Why it was designed this way

- Locate the choice in the code, then find the change that introduced it. A line's last edit may be a rename or formatting pass. Follow the symbol or changed expression across moves and check later changes that altered the decision.
- Read the relevant diff alongside its commit message, linked PR discussion, issue, or design record when available. Cite the commit or link next to the reason it supports. Distinguish a proposal from the decision that shipped.
- Separate documented intent from your inference. A benefit visible today does not establish the author's original motive. If the record is silent, conflicting, or unavailable, say what is known and what remains unresolved.

Lead with the answer. Use a short call chain or timeline only when it clarifies the explanation. If the original rationale no longer matches the current implementation, explain where they diverged.
