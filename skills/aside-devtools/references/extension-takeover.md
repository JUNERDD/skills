# ChatGPT extension takeover in Aside (Codex only)

If the current harness is unknown or is not Codex, skip extension discovery
and return to [channel selection](../SKILL.md#choose-the-channel).

In Codex, load the [official Aside foundation](../SKILL.md#load-the-official-foundation)
first. Follow this procedure only for the external ChatGPT browser extension.
Verify that the current runtime exposes the target Aside tab before claiming it.

## Locate the Browser instructions

"Browser skill" means the installed Codex Browser plugin's usage instructions.
It does not specify a second file bundled with this skill.

1. Check the current skill catalog and exposed tools for Browser instructions.
   Read the advertised entry point. When `mcp__cua_repl` is exposed, follow its
   instructed first call and live browser documentation. Its documented
   `cua.getBrowser(...)` route can return the Browser binding used below;
   use its discovery APIs only after they have been documented. This is a
   supported setup route even when a separate Browser `SKILL.md` is absent.
   Do not initialize a second Node runtime when that route provides the
   required APIs. Use skill-discovery tools only if actually available.
2. If no entry is exposed, inspect the installed Browser plugin's metadata and
   its declared skill location. Search that location for `SKILL.md`, including
   hidden paths. Resolve the active installation from available metadata;
   do not hardcode a cache version or assume the newest cached copy is active.
3. If the skill entry is absent, check current tool-provided or installed
   plugin documentation for an explicitly documented runtime entry point and
   required setup instructions. Follow that supported path when available.
   A missing filename alone does not establish that the runtime is unavailable.
4. Reuse an existing runtime only when its documented setup is known from this
   conversation. Otherwise, if setup guidance remains unavailable, leave
   initialization blocked and report "Browser setup instructions not located;
   runtime and CDP access not verified." Continue eligible work through the
   routing rules in `SKILL.md`.

Do not infer bootstrap calls from bundled implementation code, fabricate an
import path, or install a replacement to work around missing instructions.
Record which instruction source was used. This discovery does not authorize
browser configuration changes or establish a broken Native Messaging bridge.
Documentation emitted automatically by a setup or selection call satisfies
the read-once requirement; do not request the same documentation again.

## Confirm the target in Aside

Use the current official REPL guide for setup and tab enumeration. Follow its
documented API if it differs from the examples here; do not duplicate its
initialization or update procedure in this supplement.

Use `listBrowserTabs()` without attaching as a read-only oracle. Match the
user's exact target URL and any supplied title or tab identity; require the
active tab when the user asked for "current" or "active." Record only the
target's URL, title, active state, and runtime target ID.

Preserve meaningful query and fragment values when matching URLs. Resolve any
listing normalization or redirect through documented current-page evidence;
do not silently discard a mismatch. If the target is missing or still
ambiguous, block only that claim and request the missing target choice.
Opening a new page must be within the user's request; do not substitute a new
tab for a request to attach to an existing one.

For a temporary evaluation page, account for the creating session's lifetime.
If a page disappears after a one-shot Aside REPL session ends, refresh the
Aside oracle before diagnosing extension discovery. Use a documented tab
creation route whose lifetime covers the evaluation, then verify it again.

## Select the current extension instance

After documented setup, inspect the available browsers and select an external
`extension` surface, not `iab`.

- Read the selected browser's complete `documentation()` once and name the
  session according to that runtime's instructions.
- Use `browser.user.openTabs()` to match the target URL and title. If it is
  absent, inspect other connected extension instances read-only, loading the
  documentation for each newly selected instance before using it.
- Identify Aside from the tab evidence confirmed by the oracle. The displayed
  name or family is insufficient: Aside and Arc may both appear as Chrome.
- If several instances still match, obtain the user's tab choice before
  claiming. Do not repeatedly enumerate unchanged instances.

Browser, extension, and tab IDs are live identities, not saved configuration.
Keep the verified binding until evidence shows it is stale or disconnected.

## Claim and verify

Verify only the levels needed for the task.

1. **Page access.** Reuse the task's existing claim if it still matches.
   Otherwise refresh `openTabs()` and pass the exact match to
   `browser.user.claimTab()`. Verify `tab.url()`, `tab.title()` and a usable
   `tab.playwright.domSnapshot()`. This confirms the extension can read the page.
2. **CDP availability.** Check `tab.capabilities.list()` on that tab. If
   `cdp` is absent, report the limitation for this session. When permitted,
   release the tab and try [native Aside CDP](aside-native-cdp.md) for the
   missing operation. For extension-specific diagnosis, follow
   [CDP permission recovery](connection-recovery.md#cdp-permission-recovery).
   If `cdp` is present, get the capability and read its complete
   `documentation()` before issuing commands.
3. **Command access.** Start with `DOM.getDocument` at depth 0 and
   `Runtime.evaluate` of `document.title`. Check the document root and compare
   the title with the verified tab. For deeper inspection, verify the specific
   command or event required on the current origin. A working baseline alone
   cannot establish support for tracing or breakpoints.

If a check fails, identify the failing level before switching channels. An
empty snapshot alone does not prove disconnection. Refresh target state after
navigation and reselect the browser only when connection evidence requires it.

## Gather bounded evidence

- Prefer DOM snapshots and locators for page structure. Use screenshots when
  visual appearance matters; do not request both by default.
- For existing console output, prefer the selected runtime's higher-level log
  API when available, such as `tab.dev.logs()`. Use raw events when the task
  requires capture timing, exception details, or protocol-specific evidence.
- Enable only the CDP domains needed: `DOM`/`CSS` for layout,
  `Runtime`/`Log` for errors, `Network` for requests, `Performance` for
  metrics, or `Debugger` for breakpoints.
- For event-based evidence, enable the needed domains and call
  `cdp.readEvents()` before the triggering action. Read with `afterSequence`
  and page through `hasMore` within the relevant time window and payload
  bounds. Report incomplete capture instead of implying there were no events.
- For an uncaught exception, inspect `Runtime.exceptionThrown`. For a pausing
  breakpoint, verify the bound script and location, then match the breakpoint
  ID in `Debugger.paused` and check the call frame. Resume a task-induced pause
  and verify `Debugger.resumed` unless the user requested a paused handoff.
- For an HTTP error, inspect `Network.responseReceived` status and the relevant
  response body. A completed HTTP 4xx/5xx response can emit `loadingFinished`;
  absence of `loadingFailed` does not prove success. Console API calls and
  uncaught exceptions use different Runtime events; select those needed for
  the reported failure.
- Keep evaluation read-only. Perform authorized mutations through documented
  page actions. After each action, check the specific expected effect; if it
  did not occur, inspect the cause before retrying.
- For responsive QA, read the viewport capability documentation. Use requested
  dimensions or relevant breakpoints supported by page evidence. Record the
  prior viewport state and check only the affected layouts.
- Avoid unrelated message bodies, credentials, cookies, tokens, and tabs.
  Stop gathering evidence once the requested result is supported, unless a
  new contradiction or change requires another check.

Keep capability claims specific to the operation exercised. For example,
`Performance.getMetrics` establishes metric access, not trace analysis or
Lighthouse availability. A working `cdp` capability does not guarantee that
every CDP domain or command is permitted.

## Finish cleanly

Remove breakpoints and temporary overrides created by this task, disable
domains enabled for it, and restore recorded viewport state. Preserve the
user's pre-existing debugger state and leave the tab open. Follow the runtime's
documented release behavior; do not mark a claimed tab for continued control
unless the user needs it.

Report what was verified, any remaining limitation, and cleanup that could not
be completed. Do not claim a connection or debugging result that was not checked.
