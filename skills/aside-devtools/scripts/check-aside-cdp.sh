#!/usr/bin/env bash
# Read-only macOS diagnosis of the chrome-devtools-mcp -> Aside CDP route.
# Checks the Aside process, its remote-debugging endpoint, and which configured
# chrome-devtools-mcp servers would attach to Aside. Never connects over CDP,
# never prints MCP env values, and never edits configuration.
# Usage: check-aside-cdp.sh [aside-user-data-dir] [project-dir]
set -u
DATA_DIR="${1:-$HOME/Library/Application Support/Aside}"
PROJECT_DIR="${2:-$PWD}"

echo "== Aside process"
if pgrep -x Aside >/dev/null; then
  echo "running (pid $(pgrep -x Aside | head -1))"
else
  echo "NOT running"
fi

echo "== Remote debugging endpoint ($DATA_DIR)"
PORT_FILE="$DATA_DIR/DevToolsActivePort"
PORT=""
if [ -f "$PORT_FILE" ]; then
  PORT=$(head -1 "$PORT_FILE")
  if [[ ! "$PORT" =~ ^[1-9][0-9]{0,4}$ ]] || (( PORT > 65535 )); then
    echo "Invalid DevToolsActivePort; skipping endpoint check"
    PORT=""
  else
    echo "DevToolsActivePort: port=$PORT"
    OWNER=$(lsof -nP -iTCP:"$PORT" -sTCP:LISTEN 2>/dev/null | awk 'NR>1{print $1; exit}')
    if [ -z "$OWNER" ]; then
      echo "listening: NO -> stale DevToolsActivePort (Aside restarted or debugging turned off)"
    elif [ "$OWNER" != "Aside" ]; then
      echo "listener is not verified as Aside; skipping HTTP discovery"
    else
      echo "listening: yes (owner: $OWNER)"
      CODE=$(curl -q --noproxy '*' -s -m 3 -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/json/version")
      case "$CODE" in
        200) echo "HTTP discovery: 200 -> verify target identity and CDP access separately" ;;
        404) echo "HTTP discovery: 404 -> possible consent mode; check --autoConnect --userDataDir" ;;
        *)   echo "HTTP discovery: $CODE (unexpected)" ;;
      esac
    fi
  fi
else
  echo "DevToolsActivePort missing -> check the data directory and chrome://inspect/#remote-debugging in Aside"
fi

echo "== chrome-devtools-mcp servers (Antigravity & Claude)"
python3 - "$DATA_DIR" "$PORT" "$PROJECT_DIR" <<'PY'
import json, os, shlex, sys
from urllib.parse import urlsplit
data_dir, port, project = sys.argv[1], sys.argv[2], os.path.realpath(sys.argv[3])
found = []

SHELLS = {"sh", "bash", "zsh", "dash"}
OPERATORS = {"&&", "||", ";", "|", "&"}

def shell_wrapped_args(command, args):
    if os.path.basename(command) not in SHELLS or "-c" not in args:
        return None
    i = args.index("-c")
    if i + 1 >= len(args):
        return None
    lexer = shlex.shlex(args[i + 1], posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    segment = []
    for tok in tokens + [";"]:
        if tok in OPERATORS:
            if any("chrome-devtools-mcp" in t for t in segment):
                return segment
            segment = []
        else:
            segment.append(tok)
    return None

def collect(servers, scope):
    for name, cfg in (servers or {}).items():
        command = str(cfg.get("command", ""))
        args = [str(a) for a in cfg.get("args", [])]
        if "chrome-devtools-mcp" not in " ".join([command] + args):
            continue
        wrapped = shell_wrapped_args(command, args)
        found.append((scope, name, wrapped if wrapped is not None else args,
                      wrapped is not None))

# 1. Antigravity configuration
agy_cfg = os.path.expanduser("~/.gemini/config/mcp_config.json")
if os.path.exists(agy_cfg):
    try:
        cfg = json.load(open(agy_cfg))
        collect(cfg.get("mcpServers"), "antigravity")
    except (OSError, ValueError, AttributeError, TypeError):
        print("Could not read Antigravity MCP configuration")

# 2. Claude configuration
cfg_path = os.path.expanduser("~/.claude.json")
if os.path.exists(cfg_path):
    try:
        cfg = json.load(open(cfg_path))
        collect(cfg.get("mcpServers"), "claude-user")
        for path, proj in (cfg.get("projects") or {}).items():
            if os.path.realpath(path) == project:
                collect(proj.get("mcpServers"), "claude-local")
    except (OSError, ValueError, AttributeError, TypeError):
        print("Could not read Claude MCP configuration")

mcp_json = os.path.join(project, ".mcp.json")
if os.path.exists(mcp_json):
    try:
        collect(json.load(open(mcp_json)).get("mcpServers"), "project")
    except (OSError, ValueError, AttributeError, TypeError):
        print("Could not read project MCP configuration")

def value(args, *flags):
    for i, a in enumerate(args):
        for f in flags:
            if a == f and i + 1 < len(args):
                return args[i + 1]
            if a.startswith(f + "="):
                return a.split("=", 1)[1]
    return None

def matches_local_port(endpoint):
    try:
        parsed = urlsplit(endpoint)
        return parsed.hostname in {"localhost", "127.0.0.1", "::1"} and str(parsed.port) == port
    except ValueError:
        return False

aside = os.path.realpath(data_dir)
if not found:
    print("none found in scanned configurations")
for scope, name, args, via_shell in found:
    udd = value(args, "--userDataDir", "--user-data-dir")
    ws = value(args, "--wsEndpoint", "--ws-endpoint", "-w")
    url = value(args, "--browserUrl", "--browser-url", "-u")
    auto = any(a in ("--autoConnect", "--auto-connect") for a in args)
    if ws or url:
        if port and matches_local_port(ws or url):
            target = f"fixed endpoint matches port file ({port}); verify browser identity"
        else:
            target = "unverified fixed browser endpoint"
    elif udd and os.path.realpath(os.path.expanduser(os.path.expandvars(udd))) == aside and auto:
        target = "Aside (autoConnect via DevToolsActivePort)"
    elif auto:
        target = "autoConnect without a verified Aside data directory"
    else:
        target = "launches its OWN Chrome profile, not Aside"
    privacy = []
    if not any(a in ("--no-performance-crux", "--performanceCrux=false", "--performance-crux=false") for a in args):
        privacy.append("CrUX may be enabled: traces may send page URLs to Google")
    if not any(a in ("--no-usage-statistics", "--usageStatistics=false", "--usage-statistics=false") for a in args):
        privacy.append("usage statistics may be enabled")
    print(f"- [{scope}] {name}: {target}" + (" [via shell -c]" if via_shell else ""))
    if privacy:
        print("    privacy: " + "; ".join(privacy))
PY
