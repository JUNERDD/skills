# ChatGPT extension recovery in Aside (Codex only)

If the current harness is unknown or is not Codex, skip extension and Native
Messaging checks and return to [channel selection](../SKILL.md#choose-the-channel).

In Codex, use this reference for extension diagnosis or repair, or when the
task requires the extension and it fails. For ordinary debugging, identify
the failing step and follow [channel selection](../SKILL.md#choose-the-channel)
before considering a session reset or permission change. Follow the official
`aside-browser` skill for Aside CLI installation, updates or guide failures.

Missing Browser setup documentation is a separate issue: resolve it through
[extension-takeover.md](extension-takeover.md) before diagnosing the bridge.

## Locate the failing boundary

Keep triage read-only and stop when the next action is supported by evidence.
Check only the boundaries relevant to the observed failure:

1. **Aside target:** confirm the requested tab through `listBrowserTabs()`
   without attaching.
2. **Extension discovery:** use the documented runtime to look for a current
   external extension exposing that target. Product names do not prove identity.
3. **Claim and capability:** where possible, verify the fresh claim, current
   page state, DOM snapshot, and required CDP capability.
4. **Native UI:** inspect Aside's toolbar or extension panel with Computer Use
   for a disconnected control or a specific error.
5. **Native Messaging:** when evidence points to the host bridge, check
   [Aside's registration](#native-messaging-registration) read-only.

Keep observations separate from possible causes:

| Observation | Next check |
| --- | --- |
| Setup instructions not found | Locate the documented entry point; runtime availability remains unverified. |
| Target exists in Aside, no matching extension exposed | Check the current runtime and native connection state; this alone does not prove a missing manifest. |
| Extension present, target absent | Reconcile a fresh Aside listing with extension identity and target scope. |
| Claim works, DOM fails | Check loading, stale state, and documented DOM alternatives. |
| DOM works, `cdp` absent | Follow [CDP permission recovery](#cdp-permission-recovery). The page connection is working. |
| `cdp` present, command fails | Check the protocol error, current origin and command support on this target. |

Do not repeatedly retry an unchanged failure, search unrelated browser data,
or begin persistent repairs based only on a suspected cause.

## CDP permission recovery

If the task needs raw CDP, check the extension's developer setting for full
CDP access using available evidence, including a user-provided screenshot.
Leave permission changes to the user unless explicitly authorized.

After the user enables access, an existing Browser Use session may still
advertise its old capabilities even after a fresh tab claim. If `cdp` is
still absent, refresh the task's browser automation session once when safe.
In Codex, `mcp__cua_repl.js_reset` discards all REPL bindings. Use it only
when the session is dedicated to this task and no active capture or cleanup
depends on those bindings. Leave Aside and the user's tabs running.

After a refresh, follow the runtime's first-call instructions again, match
the same Aside target and check `tab.capabilities.list()`. If `cdp` appears,
run the [read-only command checks](extension-takeover.md#claim-and-verify).
If it remains absent or a refresh is unsafe, report the session limitation
and follow the [channel guidance](../SKILL.md#choose-the-channel). Skip
Native Messaging repairs when the extension already reads the page.

## Native Messaging registration

If Aside sees the target but the extension remains disconnected, check
whether the installed desktop plugin registers Aside as a destination.
On macOS, check `~/Library/Application Support/Aside/NativeMessagingHosts/com.openai.codexextension.json`.
Chrome's manifest can pass validation while Aside's file is missing. Where
the installed checker supports `CODEX_CHROMIUM_NATIVE_HOST_MANIFEST_PATH`,
set it only for that check to the absolute Aside file path. Verify JSON,
host name and allowed origins against the installed plugin and extension.
Check the executable path, permissions and provenance separately. Do not
copy or edit the manifest during triage.

## Recover within the authorization

A debugging or connection-repair request permits relevant read-only diagnosis
and nonpersistent reconnection steps within that scope, such as opening Aside's
existing ChatGPT side panel. Respect any narrower read-only or channel limit.

Use the least change supported by the diagnosis:

1. Inspect the native control, then open or reconnect the existing side panel
   through the toolbar or extension menu when that addresses the observed issue.
2. Refresh the runtime's extension listing after the connection state changes.
3. Repeat the relevant target, claim, and capability checks from the takeover
   reference. Stop when the requested connection is verified.

Require explicit authorization covering Native Messaging manifest writes,
extension installation or reinstallation, security or permission changes, and
browser restarts. Check the conversation for authorization already given;
do not ask for it again. When authorization is missing, first prepare the
specific change, affected path or setting, and expected effect, then ask at
that step while continuing independent authorized work.

During an authorized host repair, resolve the currently installed executable
instead of embedding a versioned plugin-cache path. Verify the proposed target
before writing and validate the resulting manifest afterward. Do not restart
Aside or close user tabs as an unrequested repair shortcut.

## Verify the result

Follow the [verification steps](extension-takeover.md#claim-and-verify) on
the same Aside tab. Report page access, CDP availability and successful
commands separately.

Report the observed result, any unverified boundary, and native or persistent
changes made. Leave the user tab open and release temporary control according
to the runtime's documented behavior.
