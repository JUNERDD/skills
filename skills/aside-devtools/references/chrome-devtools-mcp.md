# Chrome DevTools MCP for Aside

Follow [channel selection](../SKILL.md#choose-the-channel). Before setup,
identify the dedicated tool or existing capture needed for this task.
Check the available tool descriptions before requesting remote debugging.
For raw events or pausing breakpoints, proceed only if the server explicitly
supports the required operation. `set_logpoints` logs without pausing.

Use the server configured for the user's running Aside, conventionally
`chrome-devtools-aside`. A generic `chrome-devtools` server can launch a
separate Chrome profile. Neither a server name nor a matching URL alone
establishes browser identity.

## Check the connection without attaching

On macOS, resolve [the diagnostic script](../scripts/check-aside-cdp.sh)
relative to the installed `aside-devtools/SKILL.md` directory. Run it with
Bash and Python 3. Set `skill_dir` to that resolved directory before running
the following command from the relevant project.

```bash
bash "$skill_dir/scripts/check-aside-cdp.sh"
```

The optional arguments are the Aside user data directory and the project
directory, in that order. Defaults are `$HOME/Library/Application Support/Aside`
and the current working directory. Supply the actual data directory for a
custom installation. The script checks the process, `DevToolsActivePort`,
local HTTP discovery and common Antigravity, Claude and project MCP configs.
It does not attach over CDP or edit settings. On other hosts or for unscanned
configs, check the active host's MCP settings and exposed tools directly.
Do not assume a missing config entry proves the server is unavailable.

| Observation | Interpretation and next step |
| --- | --- |
| Aside absent, port file missing or listener stale | Confirm the running instance, data directory and remote-debugging setting. If needed, have the user enable it in Aside at `chrome://inspect/#remote-debugging`. |
| HTTP 404 from Aside's `/json/version` | Consistent with consent mode. Check `--autoConnect` with Aside's `--userDataDir`. A 404 from an MCP endpoint is a separate issue. |
| Aside (autoConnect via DevToolsActivePort) | Confirm the matching server is available to this session. Configuration alone does not prove attachment. |
| Fixed endpoint or other profile | Verify the actual listener and browser identity. A fixed port can change after a restart. Skip any unverified server. |
| CrUX may be enabled | Performance traces can send page URLs to Google. Avoid disclosing private URLs without authorization. |

For an authorized Antigravity setup on macOS, adapt the data directory as
needed. This example disables usage statistics and CrUX lookups. Running
`npx` from the home directory avoids project-specific npm configuration.

```bash
agy mcp add chrome-devtools-aside /bin/sh -c 'cd "$HOME" && exec npx -y chrome-devtools-mcp@latest --autoConnect --userDataDir "$HOME/Library/Application Support/Aside" --no-usage-statistics --no-performance-crux'
```

## Connect and select the target

1. Before the first MCP call, tell the user that Aside may ask them to allow
   remote debugging and that the connection can expose all tabs across
   profiles. Only the user can accept that prompt. If the call stalls or is
   declined, check the consent state before retrying. Respect a refusal.
2. Use `list_pages` on the verified server. Page management tools can return
   every tab. Never repeat or act on unrelated entries. For an existing tab,
   match the URL including meaningful query and fragment values, and the
   title. Confirm the active tab when requested using the official Aside
   `listBrowserTabs()` without attaching. Select the relevant account when
   necessary. Resolve ambiguity before acting. Aside IDs and MCP page IDs
   are independent.
3. Follow the live tool schema. Pass `pageId` explicitly where supported,
   otherwise select the page with `select_page`. Avoid bringing it to the
   foreground unless requested. Verify with read-only `evaluate_script`,
   using `waitForStableDom: false` if supported.

   ```javascript
   () => ({ href: location.href, title: document.title, visibility: document.visibilityState })
   ```

## Capture and clean up

- Inspect existing evidence before reproducing. Use `list_console_messages`
  and `list_network_requests`, then fetch only relevant entries via
  `get_console_message` or `get_network_request`. Check response status and
  the necessary portion of the body. Redact credentials, tokens and sensitive
  query values. Missing pre-attachment events may reflect incomplete capture.
- For layout issues, use `get_css_styles`, `take_snapshot` or `take_screenshot`
  as supported. For traces, heap snapshots and Lighthouse, verify that the
  requested tool exists and report only the measurements actually obtained.
  Keep snapshots with potentially sensitive data local and scoped.
- Navigation, reloads, traces with reload, Lighthouse navigation mode,
  `emulate` and `resize_page` can disrupt the tab. Prefer `new_page` for
  reproduction unless the specific live page is required. Record existing
  settings before overriding them.
- Stop task-owned recordings, restore prior emulation and viewport settings,
  and use `close_page` only on task-owned pages. The server connection may
  persist for its lifetime. After remote debugging, remind the user it stays
  enabled until disabled at `chrome://inspect/#remote-debugging`.
