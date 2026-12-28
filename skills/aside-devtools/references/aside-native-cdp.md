# Native Aside CDP

Follow [channel selection](../SKILL.md#choose-the-channel) and the installed
`aside-browser` skill. Read `aside guide repl` before using the REPL. Native
CDP uses the verified Aside page directly. Skip Chrome DevTools MCP setup
and its remote-debugging checks for this route.

## Attach and capture

1. Use `listBrowserTabs()` without attaching. Match the full URL, title and,
   when requested, active state. Resolve ambiguity before calling
   `attachBrowserTab(targetId)`. Verify the attached page before debugging.
2. Inspect existing evidence first. Where available, use `page.console.logs()`
   for recorded console output and `page.on("response", handler)` for future
   responses. An empty console does not rule out an uncaught exception.
3. For protocol evidence, use `const session = await page.newCDPSession()`.
   Use it only for debugging, profiling or throttling. Within a `try` block,
   register `session.on(...)` handlers and enable only the required domains
   with `session.send(...)` before the authorized action. Keep collection and
   the action in the same REPL session. A one-shot invocation ends on return.
4. In `finally`, restore task-owned changes and always run
   `await session.detach()` before releasing the page. Follow the live guide
   for `closeTab(page)`, which detaches borrowed tabs and closes owned ones.

## Memory leaks and local imports

- **Memory leaks** — Enable `Performance` and compare `JSHeapUsedSize` from
  `Performance.getMetrics` with node and listener counts from
  `Memory.getDOMCounters` where supported. Warm up once, then repeat the same
  action and teardown in one page. For comparable post-GC samples, use
  `HeapProfiler.collectGarbage` at each settled checkpoint when supported.
  If unavailable, label samples as unforced. A single peak cannot establish
  a leak. Disable any domains you enabled before detaching.
- **Local imports** — Use the REPL's file input locator, for example
  `await page.locator(selector).setInputFiles(filePath)` when supported.
  Confirm the target input and whether selection triggers an upload. If the
  REPL needs a session-local path, stage only the authorized file under
  `./artifacts/` in the current session's `pwd`. Verify the import in the page
  and remove the temporary copy afterward. For combined profiling, collect
  the baseline before selecting the file.

## Match the operation to the evidence

- **Network** — Correlate `Network.requestWillBeSent`, `Network.responseReceived`
  and `Network.loadingFinished` or `Network.loadingFailed` by request ID.
  Check the HTTP status even on finished requests. If necessary, use
  `Network.getResponseBody` after completion for the relevant request only.
  Newly installed listeners cannot reconstruct a missed request.
- **CSS and performance** — Verify `DOM` and `CSS` access for computed styles.
  Use `Performance.getMetrics` for metrics or `Profiler` for CPU sampling.
  A performance trace or Lighthouse report needs its own capture.
- **Exceptions and breakpoints** — Some Aside sessions reject `Runtime.enable`,
  `Debugger.enable` or `Debugger.setBreakpointByUrl`. Check the specific
  operation on the target. If rejected, report the limit and avoid unchanged
  retries. A page read or console log cannot confirm `Runtime.exceptionThrown`
  or a debugger pause. Use another permitted channel only if it supports the
  missing operation. Preserve the [harness restrictions](../SKILL.md#choose-the-channel).
