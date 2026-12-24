# Native prototypes

Use this guide when the result depends on the OS, a native shell, or a device. Choose checks for the behavior under review. A single material study and a multi-window workflow need different evidence.

## Find the code that determines the result

Follow presentation from the launch action into the controller, window or screen, view hierarchy, and any renderer or service bridge. Inspect both sides of the boundary for hybrid apps.

| What to judge | Where to look | A revealing check |
| --- | --- | --- |
| Material and edges | Window background, compositor effect, view fill, clipping mask, rim, shadow | Move the surface from a plain backdrop to a busy one and check all four corners for duplicate layers. |
| Placement and resizing | Anchor, work area, safe insets, layout constraints, scale conversion | Open near an edge and change the available space while content grows. |
| Input and dismissal | Activation policy, focus chain, hit testing, event routing, draft store | Trigger by pointer and shortcut while another field has an unfinished draft. |
| Motion | Presentation controller, view identity, effect clock, visibility callbacks | Interrupt entry, change phase, dismiss, and reopen before the previous exit would finish. |
| Shared activity | Command dispatch, operation ID, subscriptions, result delivery | Show one operation in two places, hide one, and check where the result appears. |

Render the existing owner unchanged where possible. Preserve its presentation and input paths. Adding a drag handle, forcing an overlay open, or activating a passive window changes what the study measures.

## Isolate the runtime

- Use a small native host for a self-contained view, material, or transition. Load its actual resources, type, localization, and appearance. Stub only the dependencies outside the question.
- Use an isolated app instance when launch handling, permissions, lifecycle, or a bridge matters. A web development URL exercises only the renderer. If the required environment is unavailable, identify what the smaller host can still establish.
- Check for file watchers and shared build or packaging paths before editing. Use a separate snapshot or checkout if an edit could restart a user's session. Give the prototype its own app identity, storage, build output, and any needed ports. Keep it away from production startup, single-instance forwarding, telemetry, and update services.
- For example, on macOS a focused view may compile directly with Swift. Use a package or app target for dependencies and bundled resources. For app-level activation checks, build a distinct local `.app` with its own bundle identifier and appropriate signing, then open the bundle through LaunchServices. Record the launch command and the instance it started.

## Verify the composed experience

**Desktop.** Check the intended activation rules for each window. A passive status panel may need to leave typing in the underlying editor uninterrupted. An input panel needs a working keyboard path, composition, and predictable focus after dismissal. Use a test editor with disposable text. Try the affected shortcuts, pointer actions, menus, drag targets, and scrolling. Test clicks through transparent regions directly. Visual transparency alone says nothing about hit testing.

Check anchoring against each display's usable bounds in logical units, including negative origins and differing scale factors where relevant. Compare focused and inactive states over contrasting backgrounds. Capture the OS-composited window with controlled content when assessing material, edge fill, shadows, or blur. A view snapshot omits the surrounding desktop.

**Mobile.** Exercise the target screen size with safe areas and the software keyboard visible. Check whether the focused field and primary action stay reachable. Try relevant back gestures, sheet detents, text scaling, rotation, and background/resume. Identify simulator-only evidence when hardware input, haptics, or system performance matters.

**Continuous effects.** For example, a progress indicator may span processing and result delivery. Initialize it before showing the window, keep its phase while labels or colors change, and carry the final appearance through dismissal. Trace both the parent's opacity and the effect's own activity. Pause work after exit or while occluded, then resume according to the current operation. Check reduced motion, transparency, and contrast settings where they affect the result.

Report the actual platform and host, the parts exercised through real system APIs, and the limits of any substitute. Keep unrelated windows, notifications, and private data out of evidence.
