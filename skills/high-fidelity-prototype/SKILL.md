---
name: high-fidelity-prototype
description: Build or refine a high-fidelity UI prototype from a brief, design reference, or existing product. Use for clickable flows, replayable interaction or motion studies, and web or native prototypes where layout, input, and state changes matter. Routine production changes and standalone films are outside this workflow.
---

# High Fidelity Prototype

Build the smallest experience that lets someone judge the proposed change at its intended size. Default to something they can operate. Respect a request for a specific medium, a static comparison, or a limited study. Keep production integration and publication separate unless requested.

## Decide what the prototype must prove

Start with the user's latest decisions and the available references. Identify the starting context, the action someone will try, the visible outcome, and how they can try again. Decide which parts must be real and which can use fixtures. A transition study may need just one control and a replay. A change to an existing workflow may need several connected surfaces.

| Question | Suitable artifact | What remains unproven |
| --- | --- | --- |
| Can people distinguish the states or follow the hierarchy? | Design frames or a static comparison | Input, timing, and runtime behavior |
| Can people navigate the proposed sequence? | Linked design prototype with working targets and a return path | Real typing, layout reflow, and service behavior |
| Does the flow work with real input, resizing, or interrupted motion? | Executable web prototype or the product renderer | Native shell behavior outside that renderer |
| Does a system gesture, window, or material behave correctly? | Native component host or isolated app on the target platform | Any replaced controller, service, or device feature |
| Does the operation reach the intended service and produce the result? | Isolated product runtime with the required integration and test data | Anything simulated along that path |

When the requested format limits the evidence, deliver it and name the limit. For example, a browser can approximate a floating panel but cannot demonstrate focus between desktop applications. For native or hybrid work, read [Native prototypes](references/native-prototypes.md).

## Establish a baseline

**Existing product.** Trace the affected path from entry point through the view, event handler, draft or selection, operation, and displayed result. Include alternate entry points such as shortcuts, menus, and drops where they matter. For a complex change, keep a short map of existing behavior, proposed differences, and how each will be checked. A familiar icon with a different callback can conceal a broken path.

Try the unchanged component with fixtures at the service boundary, or run an isolated copy of the app if the surrounding controller matters. Inspect it at the target size and operate it before applying the change. Reuse the components, assets, type, tokens, and behavior that determine the comparison. If a baseline cannot run, use the strongest available evidence, explain the gap, and identify reconstructed behavior. Avoid restructuring production code to support a demo.

**Design or recording only.** Match the reference viewport, scale, content, and state. Use shared components and variants where available. Infer transitions only where the reference leaves a gap. In a design tool, inspect instance overrides and resizing constraints, then try the links in presentation mode.

**Brief only.** Pick a representative user task, device, and realistic content. Establish a coherent visual hierarchy, type scale, spacing, and feedback in one complete scene. Treat those choices as proposals. Avoid inventing a full app around a single decision.

For a visual match, compare the reference and render side by side at the same logical size. Check the outer frame, key alignments, text wrapping, and control heights before refining color, corners, and shadows. A substituted font or missing asset can shift a whole layout. Correct that cause before nudging individual elements.

Use the requested destination or a separate, reproducible project location. Keep prototype files and test data apart from live builds and profiles. For copied source, retain attribution and record the relative origin and revision or content hash locally. Keep private paths and data out of shareable artifacts.

## Build the interaction

For a static deliverable, show the requested states and skip runtime steps. For an interactive prototype, implement only the paths needed to judge the proposal.

- Implement the meaningful path from entry through feedback and outcome to dismissal or retry. Use the user's actual choices in the result. Make visible controls along the path work and identify any intentionally unavailable branches.
- Simulate external effects where the real request would leave the UI. Preserve the selected action, arguments, and identity. Use local fixtures for demos involving purchases, messages, uploads, or other live writes.
- Link views of the same operation by ID. Keep the selected item, draft, and panel visibility independent of unrelated progress. Follow the product's rules for replacing an operation or handing it to another view. A closed panel need not cancel work, and a stop request may still be awaiting confirmation. Mark disconnected or stale previews visibly.
- Keep replay, scenario selection, and tuning outside the product UI. On reset, cancel pending work or ignore callbacks from earlier runs, restore the starting state, and make another attempt possible. Keep any chosen tuning values reproducible.
- For web flows, use real controls and test the relevant keyboard, pointer, and touch paths. Check that focus returns on dismissal, Enter can confirm input method composition without submitting, drafts survive the intended handoff, and actions remain reachable when the viewport narrows or the keyboard opens.

For example, in an upload prototype, let the picker and drop target feed the same queue. Simulate transfer after the file is chosen. Close the detail panel, start a second upload, then reopen the first and cancel it. Verify that the list and detail agree after acknowledgement and the second upload continues. This exposes errors that a sequence of success screens would miss.

## Check motion in context

Use timing and easing from the product or reference when available. Prepare the starting state before first paint. Check the combined timing of the container, content, and effects for doubled fades or late entrances. Keep continuous effects mounted across related phases, independent of progress messages. Let the exit finish before stopping hidden work.

Separate animation time from operation state. A reduced-motion path or interrupted transition must still reach the right result. Watch the whole interaction at normal speed, then inspect early or intermediate frames if timing is in question. Try rapid reversal or a parameter change while moving when relevant.

## Verify and hand off

1. Inspect one rendered scene with realistic content and its intended background before repeating the design. Compare hierarchy, spacing, legibility, alignment, clipping, and control bounds to the baseline at the same size. Stress the relevant edges, such as a narrow width, a long label, or an open overlay.
2. For interactive work, use the actual entry points and controls. Check results, focus, and return paths. Exercise the most consequential interruption or overlap, then replay. When adding a mode, try the existing workflow while the new one is active. Fix discrepancies at their source and recheck the affected path.
3. Reopen the delivered artifact from its documented starting point. Provide its location, editable source, any launch or replay steps, and requested captures. Distinguish unchanged components, adaptations, simulated effects, observed results, and checks that could not run. A build proves compilation, a still shows composition, and an exercised flow supports behavioral claims.
4. Clean up only task-owned verification processes and temporary data. Preserve the deliverable and identify any preview intentionally left running.
